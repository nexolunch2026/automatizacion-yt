"""Los Shorts que mejor van: el resumen del domingo dice qué Short sumó más visitas."""

from app import assistant, weekly_summary
from app.db import SessionLocal
from app.models import StageResult, Video
from tests.test_assistant import ai  # noqa: F401
from tests.test_projects import create_channel, project_data
from tests.test_weekly_summary import SUNDAY, linked, stat, two_weeks


def shorts(db):
    db.add(Video(video_id="s1", title="Kodak en 60 segundos #shorts", published="2026-10-07"))
    db.add(Video(video_id="s2", title="El día que Kodak lo perdió todo", published="2026-10-08"))
    stat(db, "s1", 4, 0)
    stat(db, "s1", 0, 300)  # +300
    stat(db, "s2", 3, 0)
    stat(db, "s2", 0, 500)  # +500: Short del programa (por su título)
    db.commit()


def test_best_short_of_the_week(logged_in):
    create_channel(logged_in)
    logged_in.post("/proyectos/nuevo", data=project_data(topic="Kodak", title="Kodak"))
    with SessionLocal() as db:
        prepared = {"shorts": [{"title": "El día que Kodak lo perdió todo"}]}
        db.add(StageResult(project_id=1, stage="shorts", data=prepared))
        two_weeks(db)
        assert weekly_summary.summary(db, SUNDAY)["best_short"] is None  # aún no hay Shorts
        shorts(db)
        data = weekly_summary.summary(db, SUNDAY)
    assert data["best_short"] == {"title": "El día que Kodak lo perdió todo", "views": 500}


def test_sunday_message_shows_it(logged_in, ai):  # noqa: F811
    create_channel(logged_in)
    with SessionLocal() as db:
        two_weeks(db)
        shorts(db)
        linked(db)
        text = assistant.sunday_summary(db, SUNDAY)[0].text
    assert "📱 El Short de la semana: «Kodak en 60 segundos #shorts» (+300)." in text
    assert "Haz más Shorts como ese." in text


def test_a_failure_leaves_the_summary(logged_in, monkeypatch):
    def boom(db, gains):
        raise RuntimeError("fallo")

    monkeypatch.setattr(weekly_summary, "best_short", boom)
    with SessionLocal() as db:
        two_weeks(db)
        data = weekly_summary.summary(db, SUNDAY)
    assert data["views"] == 800 and data["best_short"] is None


def test_a_long_video_with_shorts_tag_linked_to_a_project_is_not_a_short(logged_in):
    create_channel(logged_in)
    logged_in.post("/proyectos/nuevo", data=project_data(topic="Kodak", title="Kodak"))
    with SessionLocal() as db:
        db.add(Video(video_id="largo", title="Kodak & Co <la historia> #shorts", project_id=1,
                     published="2026-10-07"))  # fmt: skip
        stat(db, "largo", 4, 0)
        stat(db, "largo", 0, 900)
        db.commit()
        assert weekly_summary.best_short(db, {"largo": 900}) is None
