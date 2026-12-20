"""Vídeo que da que hablar: si un vídeo largo reciente tiene el doble de comentarios por
visita que lo normal, JARVIS propone fijar un comentario con una pregunta (una vez)."""

from datetime import datetime, timedelta

from app import agenda, analytics, coach
from app.db import SessionLocal
from app.models import Video, VideoStat
from tests.test_projects import create_channel, project_data

NOW = datetime(2026, 12, 20, 12, 0)


def add(db, vid, days_ago, views, comments, project_id=None, title=None):
    day = (NOW - timedelta(days=days_ago)).strftime("%Y-%m-%d")
    db.add(Video(video_id=vid, title=title or vid, published=day, project_id=project_id))
    db.add(VideoStat(video_id=vid, taken_at=NOW, views=views, comments=comments))
    db.commit()


def setup(client, comments=12):
    create_channel(client)
    client.post("/proyectos/nuevo", data=project_data(topic="Kodak", title="Kodak: el error"))
    with SessionLocal() as db:
        for n in range(5):  # lo normal: 4 comentarios por cada 1.000 visitas
            add(db, f"viejoaaaaa{n}", 40 + n, 1000, 4)
        add(db, "kodaklargo1", 5, 1000, comments, project_id=1, title="Kodak: el error")


def test_a_talked_about_video_gets_the_tip_once(logged_in):
    setup(logged_in)
    with SessionLocal() as db:
        assert coach.check_talked_video(db, NOW) is True
        alert = agenda.unsent_alerts(db, NOW)[0]
        assert alert["kind"] == "reminder"
        assert alert["text"] == (
            "💬 «Kodak: el error» da que hablar: 12 comentarios por cada 1.000 visitas "
            "(lo normal: 4). Fija un comentario con una pregunta para seguir la charla"
        )
        assert coach.check_talked_video(db, NOW + timedelta(hours=2)) is False  # una vez


def test_normal_or_unknown_comments_say_nothing(logged_in):
    setup(logged_in, comments=6)  # 6 por mil: no llega al doble
    with SessionLocal() as db:
        assert coach.check_talked_video(db, NOW) is False
        stat = db.query(VideoStat).filter_by(video_id="kodaklargo1").one()
        stat.comments = None  # comentarios desactivados u ocultos
        db.commit()
        assert coach.check_talked_video(db, NOW) is False


def test_few_views_say_nothing(logged_in):
    create_channel(logged_in)
    logged_in.post("/proyectos/nuevo", data=project_data(topic="Kodak", title="Kodak"))
    with SessionLocal() as db:
        for n in range(5):
            add(db, f"viejoaaaaa{n}", 40 + n, 300, 1)
        add(db, "kodaklargo1", 5, 300, 3, project_id=1)  # pocas visitas: no se juzga
        assert coach.check_talked_video(db, NOW) is False


def test_a_handful_of_comments_is_not_a_conversation(logged_in):
    create_channel(logged_in)
    logged_in.post("/proyectos/nuevo", data=project_data(topic="Kodak", title="Kodak"))
    with SessionLocal() as db:
        for n in range(5):
            add(db, f"viejoaaaaa{n}", 40 + n, 2000, 2)  # 1 por mil
        add(db, "kodaklargo1", 5, 600, 4, project_id=1)  # 6,7 por mil, pero solo 4
        assert coach.check_talked_video(db, NOW) is False


def test_text_fits_and_decimals():
    text = coach.talked_text("T" * 150, 12.345, 3.21)
    assert len(text) <= 200 and "12,3 comentarios" in text and "(lo normal: 3,2)" in text


def test_it_runs_after_reading_stats(logged_in, monkeypatch):
    calls = []
    monkeypatch.setattr(analytics, "fetch_videos", lambda db, handle=None: {"latest": []})
    monkeypatch.setattr(coach, "check_talked_video", lambda db, now: calls.append(now))
    with SessionLocal() as db:
        analytics.refresh(db, NOW)
    assert calls == [NOW]
