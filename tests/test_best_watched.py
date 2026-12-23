"""El vídeo que más se ve entero: el plan de la semana dice qué vídeo tiene el mayor
«% visto» (dato de YouTube Studio), si destaca sobre los demás."""

from datetime import datetime, timedelta

from app import assistant, coach
from app.db import SessionLocal
from app.models import Video, VideoStat
from tests.test_projects import create_channel, project_data

NOW = datetime.now()


def add(db, vid, days_ago, watched, title=None, project_id=1):
    day = (NOW - timedelta(days=days_ago)).strftime("%Y-%m-%d")
    db.add(
        Video(
            video_id=vid,
            title=title or vid,
            published=day,
            retention=watched,
            project_id=project_id,
        )
    )
    db.add(VideoStat(video_id=vid, taken_at=NOW - timedelta(hours=1), views=500))
    db.commit()


def one_project(client):
    create_channel(client)
    client.post("/proyectos/nuevo", data=project_data(topic="Kodak"))


def test_the_most_watched_video_is_named(logged_in):
    one_project(logged_in)
    with SessionLocal() as db:
        add(db, "kodakaaaaa1", 5, 52, "Kodak: el error")
        add(db, "nokiaaaaaa1", 12, 37)
        add(db, "blackberry1", 19, 39)
        found = coach.best_watched(db)
    assert found["title"] == "Kodak: el error" and found["value"] == 52
    assert coach.best_watched_text(found).startswith(
        "🎬 Entre tus vídeos de 5–10 min, el que más se ve entero: «Kodak: el error» (52 % "
        "visto de media; los demás, 38 %)."
    )


def test_similar_values_or_hook_only_say_nothing(logged_in):
    one_project(logged_in)
    with SessionLocal() as db:
        add(db, "kodakaaaaa1", 5, 41)
        add(db, "nokiaaaaaa1", 12, 38)
        add(db, "blackberry1", 19, 39)
        assert coach.best_watched(db) is None  # 41 frente a 38,5: no destaca
        assert coach.best_hook(db) is None  # el gancho usa otro dato (aquí, vacío)


def test_only_videos_of_the_same_length_are_compared(logged_in):
    from app.models import Project

    one_project(logged_in)
    logged_in.post("/proyectos/nuevo", data=project_data(topic="Nokia"))  # proyecto 2
    with SessionLocal() as db:
        db.get(Project, 2).duration = "3–5 min"  # uno corto: se ve más entero, es normal
        db.commit()
        add(db, "cortoaaaaa1", 5, 70, "Corto", project_id=2)
        add(db, "nokiaaaaaa1", 12, 37)
        add(db, "blackberry1", 19, 39)
        assert coach.best_watched(db) is None  # el corto no se compara con los largos
        add(db, "motorolaaa1", 26, 0.5)  # «0,5» mal escrito: no cuenta
        assert coach.best_watched(db) is None


def test_same_video_as_best_hook_is_one_mention(logged_in):
    one_project(logged_in)
    with SessionLocal() as db:
        add(db, "kodakaaaaa1", 5, 52, "Kodak: el error")
        add(db, "nokiaaaaaa1", 12, 37)
        add(db, "blackberry1", 19, 39)
        for vid, hook in (("kodakaaaaa1", 80), ("nokiaaaaaa1", 60), ("blackberry1", 61)):
            db.get(Video, vid).retention_30s = hook
        db.commit()
        text = assistant.week_plan_reply(db).text
    assert text.count("«Kodak: el error»") == 1
    assert "🎬 Y además es el que más se ve entero de los de 5–10 min (52 % visto)." in text


def test_an_impossible_watched_value_is_ignored(logged_in):
    one_project(logged_in)
    with SessionLocal() as db:
        add(db, "raroaaaaaa1", 5, 95)  # un Short enlazado por error
        add(db, "nokiaaaaaa1", 12, 37)
        add(db, "blackberry1", 19, 39)
        assert coach.best_watched(db) is None  # solo quedan 2 con que comparar


def test_it_is_in_the_week_plan_and_errors_do_not_break_it(logged_in, monkeypatch):
    one_project(logged_in)
    with SessionLocal() as db:
        add(db, "kodakaaaaa1", 5, 52, "Kodak: el error")
        add(db, "nokiaaaaaa1", 12, 37)
        add(db, "blackberry1", 19, 39)
        assert "el que más se ve entero: «Kodak: el error»" in (assistant.week_plan_reply(db).text)

        def broken(db):
            raise RuntimeError("fallo")

        monkeypatch.setattr(coach, "best_watched", broken)
        text = assistant.week_plan_reply(db).text
        assert "Plan de la semana" in text and "🎬 El vídeo que más" not in text
