"""El formato que mejor te funciona: qué estructura de guion (ascenso y caída, rivalidad…)
consigue más visitas en sus primeras 48 h, en el plan de la semana de JARVIS."""

from app import assistant, best_day, jobs
from app.db import SessionLocal
from app.models import Project
from tests.test_best_length import row
from tests.test_projects import create_channel, project_data

FORMATS = {1: "Rivalidad", 2: "Rivalidad", 3: "Rivalidad"}
FORMATS |= {4: "Cronológica", 5: "Cronológica", 6: "Cronológica"}
REAL = best_day.format_advice


def test_a_clearly_better_format_is_said():
    rows = [row(1, 900), row(2, 1000), row(3, 1100), row(4, 400), row(5, 500), row(6, 600)]
    found = best_day.best_format(rows, FORMATS)
    assert found["status"] == "best" and found["format"] == "Rivalidad"
    assert found["text"] == (
        "Tus vídeos con la estructura «Rivalidad» consiguen unas 1.000 visitas en 48 h (de 3 "
        "vídeos), un 100 % más que los de otras estructuras. Úsala en el próximo guion (en "
        "Guion, «Estructura»), pero no en dos vídeos seguidos. El tema y la miniatura "
        "también cuentan."
    )


def test_similar_formats_or_few_videos_say_nothing():
    rows = [row(1, 500), row(2, 520), row(3, 480), row(4, 510), row(5, 490), row(6, 500)]
    assert best_day.best_format(rows, FORMATS)["status"] == "same"
    few = [row(1, 900), row(2, 1000), row(4, 400), row(5, 500), row(6, 600)]
    assert best_day.best_format(few, FORMATS)["status"] == "few"
    unknown = [row(9, 9000), row(9, 9000), row(9, 9000), row(4, 400), row(5, 500)]
    assert best_day.best_format(unknown, FORMATS)["status"] == "few"  # sin guion: no cuenta


def test_each_channel_is_compared_with_its_own_videos():
    big = [{**row(p, v), "channel_id": 1} for p, v in ((1, 900), (2, 1000), (3, 1100))]
    small = [{**row(p, v), "channel_id": 2} for p, v in ((4, 400), (5, 500), (6, 600))]
    # Cada canal con una sola estructura: no hay con qué comparar (no gana el canal grande).
    assert best_day.best_format(big + small, FORMATS)["status"] == "few"
    more = [{**row(p, v), "channel_id": 2} for p, v in ((7, 1500), (8, 1600), (9, 1700))]
    formats = {**FORMATS, 7: "Rivalidad", 8: "Rivalidad", 9: "Rivalidad"}
    found = best_day.best_format(big + small + more, formats, {1: "Grande", 2: "Pequeño"})
    assert found["status"] == "best" and found["text"].startswith(
        "Tus vídeos en «Pequeño» con la estructura «Rivalidad» consiguen unas 1.600 visitas"
    )


def test_the_name_is_read_from_the_saved_script(logged_in, monkeypatch):
    create_channel(logged_in)
    for i in range(3):  # el 3.º es un «Top»: su formato se elige al crear el proyecto
        logged_in.post("/proyectos/nuevo", data=project_data(topic=f"Marca {i}"))
    with SessionLocal() as db:
        jobs._save_result(
            db, db.get(Project, 1), "script", {"params": {"structure_info": {"name": "Del nicho"}}}
        )
        jobs._save_result(db, db.get(Project, 2), "script", {"params": {"structure": "auge_caida"}})
        forced = {"structure": "formato_lista", "structure_info": {"name": "Top / lista"}}
        jobs._save_result(db, db.get(Project, 3), "script", {"params": forced})
        db.commit()
        captured = {}

        def fake(rows, formats, channels, allowed, last):
            captured.update(formats)
            captured["last"] = last
            captured["allowed"] = allowed
            return {"status": "few", "format": None, "text": ""}

        monkeypatch.setattr(best_day, "best_format", fake)
        best_day.format_advice(db)
    assert captured[1] == "Del nicho" and captured[2] == "Ascenso y caída" and 3 not in captured
    assert captured["last"] == {1: "Ascenso y caída"}  # el último proyecto con estructura
    assert captured["allowed"][1]  # los nombres que ofrece hoy la ficha del canal


def test_a_structure_no_longer_offered_or_just_used():
    rows = [row(1, 900), row(2, 1000), row(3, 1100), row(4, 400), row(5, 500), row(6, 600)]
    gone = best_day.best_format(rows, FORMATS, allowed={None: {"Cronológica"}})
    assert gone["status"] == "same"  # «Rivalidad» ya no está en la ficha: no se aconseja
    found = best_day.best_format(rows, FORMATS, last={None: "Rivalidad"})
    assert "Tu último guion ya la usó: en el próximo deja «Automática»" in found["text"]


def test_it_shows_in_the_week_plan_and_errors_do_not_break_it(logged_in, monkeypatch):
    found = {"status": "best", "text": "Tus vídeos con la estructura «Rivalidad» van mejor."}
    monkeypatch.setattr(best_day, "format_advice", lambda db: found)
    with SessionLocal() as db:
        assert "🧩 Tus vídeos con la estructura «Rivalidad»" in assistant.week_plan_reply(db).text

    def broken(db):
        raise RuntimeError("fallo")

    from app import analytics

    monkeypatch.setattr(best_day, "format_advice", REAL)
    monkeypatch.setattr(analytics, "video_rows", broken)
    with SessionLocal() as db:
        assert best_day.format_advice(db) is None
        text = assistant.week_plan_reply(db).text
        assert "Plan de la semana" in text and "🧩" not in text
