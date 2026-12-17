"""Meta de Shorts: el plan de la semana dice cuántos Shorts salieron esta semana y la
anterior frente a la meta (3 por semana)."""

from datetime import datetime, timedelta

from app import assistant, coach
from app.db import SessionLocal
from app.models import Video
from tests.test_projects import create_channel, project_data

NOW = datetime(2026, 12, 17, 10, 0)  # jueves


def add(db, vid, days_ago, title, project_id=None):
    day = (NOW - timedelta(days=days_ago)).strftime("%Y-%m-%d")
    db.add(Video(video_id=vid, title=title, published=day, project_id=project_id))
    db.commit()


def test_counts_this_and_last_week(logged_in):
    with SessionLocal() as db:
        assert coach.shorts_per_week(db, NOW) is None  # sin vídeos, nada
        add(db, "corto1aaaaa", 1, "Kodak cae #shorts")  # esta semana
        add(db, "corto2aaaaa", 8, "Nokia cae #shorts")  # la anterior
        add(db, "corto3aaaaa", 9, "BlackBerry cae #Shorts")  # la anterior
        add(db, "largo1aaaaa", 2, "Kodak: el documental")  # largo: no cuenta
        add(db, "corto4aaaaa", 20, "Viejo #shorts")  # hace tres semanas: no cuenta
        counts = coach.shorts_per_week(db, NOW)
    assert (counts["this_week"], counts["last_week"], counts["goal"]) == (1, 2, 3)
    counts["fresh"] = True
    text = coach.shorts_goal_text(counts)
    assert text.startswith("🎯 Shorts: 1 esta semana y 2 la anterior (meta: 3 por semana).")
    assert "Te faltan 2" in text


def test_a_short_project_counts_even_without_hashtag(logged_in):
    create_channel(logged_in)
    data = project_data(topic="Kodak", title="Kodak en 60 s")
    data["duration"] = "Short"
    logged_in.post("/proyectos/nuevo", data=data)
    with SessionLocal() as db:
        add(db, "corto1aaaaa", 1, "Kodak en 60 s", project_id=1)
        assert coach.shorts_per_week(db, NOW)["this_week"] == 1


def test_stale_numbers_and_two_channels():
    base = {"this_week": 1, "last_week": 2, "goal": 3}
    stale = coach.shorts_goal_text({**base, "fresh": False})
    assert "al menos 1 esta semana" in stale and "no están al día" in stale
    assert "Te faltan" not in stale
    both = coach.shorts_goal_text({**base, "fresh": True, "all_channels": True})
    assert both.startswith("🎯 Shorts entre tus canales: 1 esta semana")


def test_new_year_week(logged_in):
    from datetime import datetime as dt

    with SessionLocal() as db:
        db.add(Video(video_id="corto1aaaaa", title="A #shorts", published="2026-12-30"))
        db.add(Video(video_id="corto2aaaaa", title="B #shorts", published="2026-12-24"))
        db.commit()
        counts = coach.shorts_per_week(db, dt(2027, 1, 1, 9, 0))
    assert (counts["this_week"], counts["last_week"]) == (1, 1)


def test_goal_reached_and_singular():
    assert "¡Cumplida!" in coach.shorts_goal_text({"this_week": 3, "last_week": 0, "goal": 3})
    assert "Te falta 1:" in coach.shorts_goal_text({"this_week": 2, "last_week": 0, "goal": 3})


def test_it_is_in_the_week_plan_and_errors_do_not_break_it(logged_in, monkeypatch):
    with SessionLocal() as db:
        add(db, "corto1aaaaa", 1, "Kodak cae #shorts")
        assert "🎯 Shorts:" in assistant.week_plan_reply(db).text

        def broken(db, now=None):
            raise RuntimeError("fallo")

        monkeypatch.setattr(coach, "shorts_per_week", broken)
        text = assistant.week_plan_reply(db).text
        assert "Plan de la semana" in text and "🎯 Shorts:" not in text
