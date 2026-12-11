"""Mejor duración: qué duración de vídeo largo consigue más visitas en sus primeras 48 h,
en el plan de la semana de JARVIS (solo si la diferencia es clara)."""

from app import assistant, best_day
from app.db import SessionLocal


def row(project_id, views):
    return {
        "project_id": project_id,
        "is_short": False,
        "exact_time": True,
        "views_48h": views,
        "weekday": 1,
        "days": 5,
    }


DURATIONS = {1: "10–15 min", 2: "10–15 min", 3: "10–15 min", 4: "5–10 min", 5: "5–10 min"}
DURATIONS |= {6: "5–10 min", 7: "Short"}
REAL = best_day.length_advice


def test_a_clearly_better_length_is_said():
    rows = [row(1, 900), row(2, 1000), row(3, 1100), row(4, 400), row(5, 500), row(6, 600)]
    found = best_day.best_length(rows, DURATIONS)
    assert found["status"] == "best" and found["length"] == "10–15 min"
    assert found["text"].startswith("Tus vídeos de 10–15 min consiguen unas 1.000 visitas")
    assert "un 100 % más" in found["text"]


def test_similar_lengths_or_few_videos_say_nothing():
    rows = [row(1, 500), row(2, 520), row(3, 480), row(4, 510), row(5, 490), row(6, 500)]
    assert best_day.best_length(rows, DURATIONS)["status"] == "same"
    few = [row(1, 900), row(2, 1000), row(4, 400), row(5, 500), row(6, 600)]
    assert best_day.best_length(few, DURATIONS)["status"] == "few"  # solo 2 de 10–15


def test_old_duration_labels_do_not_count():
    old = {**DURATIONS, 1: "10-15 minutos", 2: "10-15 minutos", 3: "10-15 minutos"}
    rows = [row(1, 900), row(2, 1000), row(3, 1100), row(4, 400), row(5, 500), row(6, 600)]
    assert best_day.best_length(rows, old)["status"] == "few"


def test_shorts_and_rows_without_numbers_do_not_count():
    rows = [row(1, 900), row(2, 1000), row(3, 1100), row(7, 99999), row(7, 99999)]
    rows += [row(7, 99999), {**row(4, 400), "views_48h": None}]
    assert best_day.best_length(rows, DURATIONS)["status"] == "few"


def test_it_shows_in_the_week_plan_and_errors_do_not_break_it(logged_in, monkeypatch):
    found = {"status": "best", "text": "Tus vídeos de 10–15 min van mejor."}
    monkeypatch.setattr(best_day, "length_advice", lambda db: found)
    with SessionLocal() as db:
        assert "📏 Tus vídeos de 10–15 min van mejor." in assistant.week_plan_reply(db).text

    def broken(db):
        raise RuntimeError("fallo")

    from app import analytics

    monkeypatch.setattr(best_day, "length_advice", REAL)
    monkeypatch.setattr(analytics, "video_rows", broken)
    with SessionLocal() as db:
        assert best_day.length_advice(db) is None
        text = assistant.week_plan_reply(db).text
        assert "Plan de la semana" in text and "📏" not in text
