"""Mejor gancho: el plan de la semana dice qué vídeo retuvo a más gente a los 30 s
(dato que se copia de YouTube Studio), si destaca sobre los demás."""

from datetime import datetime, timedelta

from app import assistant, coach
from app.db import SessionLocal
from app.models import Video, VideoStat
from tests.test_projects import create_channel, project_data

NOW = datetime.now()


def add(db, vid, days_ago, hook, title=None, project_id=1):
    day = (NOW - timedelta(days=days_ago)).strftime("%Y-%m-%d")
    db.add(
        Video(
            video_id=vid,
            title=title or vid,
            published=day,
            retention_30s=hook,
            project_id=project_id,
        )
    )
    db.add(VideoStat(video_id=vid, taken_at=NOW - timedelta(hours=1), views=500))
    db.commit()


def one_project(client):
    create_channel(client)
    client.post("/proyectos/nuevo", data=project_data(topic="Kodak"))


def test_the_best_hook_is_named_when_it_stands_out(logged_in):
    one_project(logged_in)
    with SessionLocal() as db:
        add(db, "kodakaaaaa1", 5, 78, "Kodak: el error")
        add(db, "nokiaaaaaa1", 12, 60)
        add(db, "blackberry1", 19, 62)
        found = coach.best_hook(db)
    assert found["title"] == "Kodak: el error" and found["value"] == 78
    assert found["average"] == 61 and found["count"] == 3 and found["channel"] is None
    assert coach.best_hook_text(found).startswith(
        "🪝 Tu mejor gancho: «Kodak: el error» (78 % sigue a los 30 s; la media de tus otros "
        "vídeos, 61 %)."
    )


def test_nothing_when_few_then_it_appears(logged_in):
    one_project(logged_in)
    with SessionLocal() as db:
        add(db, "kodakaaaaa1", 5, 78)
        add(db, "nokiaaaaaa1", 12, 60)
        assert coach.best_hook(db) is None  # solo 2 con el dato
        add(db, "blackberry1", 19, 76)
        assert coach.best_hook(db)["average"] == 68  # 78 frente a 68 de media: destaca


def test_close_values_do_not_stand_out(logged_in):
    one_project(logged_in)
    with SessionLocal() as db:
        add(db, "kodakaaaaa1", 5, 64)
        add(db, "nokiaaaaaa1", 12, 60)
        add(db, "blackberry1", 19, 62)
        assert coach.best_hook(db) is None  # 64 frente a 61: no basta


def test_two_channels_compare_within_each(logged_in):
    from tests.test_bank_by_channel import two_channels

    two_channels(logged_in)
    for n in range(6):
        channel = 1 if n < 3 else 2
        logged_in.post("/proyectos/nuevo", data=project_data(channel_id=channel, topic=f"T{n}"))
    with SessionLocal() as db:
        for n, hook in enumerate((70, 69, 71)):  # canal 1: todos parecidos
            add(db, f"marcaaaaaa{n}", 5 + n * 7, hook, project_id=n + 1)
        for n, hook in enumerate((66, 50, 52)):  # canal 2: uno destaca
            add(db, f"futbolaaaa{n}", 6 + n * 7, hook, title=f"Fútbol {n}", project_id=n + 4)
        db.commit()
        found = coach.best_hook(db)
    assert found["title"] == "Fútbol 0" and found["channel"] == "ModoOffside"
    assert coach.best_hook_text(found).startswith("🪝 Tu mejor gancho en «ModoOffside»:")


def test_badly_typed_values_and_unlinked_videos_do_not_count(logged_in):
    one_project(logged_in)
    with SessionLocal() as db:
        add(db, "kodakaaaaa1", 5, 64)
        add(db, "nokiaaaaaa1", 12, 60)
        add(db, "blackberry1", 19, 62)
        add(db, "malescrito1", 26, 0.78)  # «0,78» en vez de 78: no cuenta
        add(db, "sueltoaaaa1", 3, 95, project_id=None)  # sin proyecto: no cuenta
        assert coach.best_hook(db) is None


def test_shorts_do_not_count(logged_in):
    one_project(logged_in)
    with SessionLocal() as db:
        add(db, "cortoaaaaa1", 2, 95, "Kodak cae #shorts")
        add(db, "nokiaaaaaa1", 12, 60)
        add(db, "blackberry1", 19, 62)
        add(db, "motorolaaa1", 26, 61)
        assert coach.best_hook(db) is None


def test_it_is_in_the_week_plan_and_errors_do_not_break_it(logged_in, monkeypatch):
    one_project(logged_in)
    with SessionLocal() as db:
        add(db, "kodakaaaaa1", 5, 78, "Kodak: el error")
        add(db, "nokiaaaaaa1", 12, 60)
        add(db, "blackberry1", 19, 62)
        assert "🪝 Tu mejor gancho: «Kodak: el error»" in assistant.week_plan_reply(db).text

        def broken(db):
            raise RuntimeError("fallo")

        monkeypatch.setattr(coach, "best_hook", broken)
        text = assistant.week_plan_reply(db).text
        assert "Plan de la semana" in text and "🪝" not in text
