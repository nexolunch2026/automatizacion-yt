"""Vídeo que gusta mucho: si un vídeo largo reciente tiene el doble de «me gusta» por
visita que lo normal en el canal, JARVIS propone una segunda parte (una vez)."""

from datetime import datetime, timedelta

from app import agenda, analytics, coach
from app.db import SessionLocal
from app.models import Video, VideoStat
from app.settings_store import set_setting
from tests.test_projects import create_channel, project_data

NOW = datetime(2026, 12, 19, 12, 0)


def add(db, vid, days_ago, views, likes, project_id=None, title=None):
    day = (NOW - timedelta(days=days_ago)).strftime("%Y-%m-%d")
    db.add(Video(video_id=vid, title=title or vid, published=day, project_id=project_id))
    db.add(VideoStat(video_id=vid, taken_at=NOW, views=views, likes=likes))
    db.commit()


def setup(client, likes=60, days=5):
    create_channel(client)
    client.post("/proyectos/nuevo", data=project_data(topic="Kodak", title="Kodak: el error"))
    with SessionLocal() as db:
        for n in range(5):  # lo normal: 2 % de «me gusta»
            add(db, f"viejoaaaaa{n}", 40 + n, 1000, 20)
        add(db, "kodaklargo1", days, 1000, likes, project_id=1, title="Kodak: el error")


def test_a_loved_video_is_celebrated_once(logged_in):
    setup(logged_in)
    with SessionLocal() as db:
        assert coach.check_loved_video(db, NOW) is True
        alert = agenda.unsent_alerts(db, NOW)[0]
        assert alert["kind"] == "milestone"
        assert alert["text"] == (
            "❤️ «Kodak: el error» gusta mucho: 6,0 % de «me gusta» (lo normal en tu canal: "
            "2,0 %). Haz una segunda parte o un vídeo parecido"
        )
        assert coach.check_loved_video(db, NOW + timedelta(hours=3)) is False  # una vez


def test_a_normal_video_says_nothing(logged_in):
    setup(logged_in, likes=30)  # 3 %: no llega al doble
    with SessionLocal() as db:
        assert coach.check_loved_video(db, NOW) is False


def test_too_new_or_too_old_says_nothing(logged_in):
    setup(logged_in, days=1)
    with SessionLocal() as db:
        assert coach.check_loved_video(db, NOW) is False
        db.get(Video, "kodaklargo1").published = (NOW - timedelta(days=60)).strftime("%Y-%m-%d")
        db.commit()
        assert coach.check_loved_video(db, NOW) is False


def test_few_videos_unknown_likes_or_shorts_say_nothing(logged_in):
    setup(logged_in)
    with SessionLocal() as db:
        for n in range(1, 5):
            db.delete(db.get(Video, f"viejoaaaaa{n}"))
        db.commit()
        assert coach.check_loved_video(db, NOW) is False  # solo 1 con que comparar


def test_old_numbers_or_hidden_likes_say_nothing(logged_in):
    setup(logged_in)
    with SessionLocal() as db:
        assert coach.check_loved_video(db, NOW + timedelta(days=2)) is False  # cifra vieja
        stat = db.query(VideoStat).filter_by(video_id="kodaklargo1").one()
        stat.likes = None  # el vídeo oculta los «me gusta»
        db.commit()
        assert coach.check_loved_video(db, NOW) is False


def test_two_channels_compare_within_the_channel(logged_in):
    from tests.test_bank_by_channel import two_channels

    two_channels(logged_in)
    for n in range(6):  # 5 viejos del canal 1 y el nuevo, del canal 1 también
        logged_in.post("/proyectos/nuevo", data=project_data(channel_id=1, topic=f"T{n}"))
    with SessionLocal() as db:
        for n in range(5):  # en el canal 1, lo normal es 5 %
            add(db, f"viejoaaaaa{n}", 40 + n, 1000, 50, project_id=n + 1)
        for n in range(5):  # sueltos (pueden ser del otro canal): no cuentan con dos canales
            add(db, f"sueltoaaaa{n}", 40 + n, 1000, 10)
        add(db, "nuevoaaaaa1", 5, 1000, 60, project_id=6)  # 6 %: normal en su canal
        assert coach.check_loved_video(db, NOW) is False


def test_a_short_is_not_counted(logged_in):
    setup(logged_in)
    with SessionLocal() as db:
        db.get(Video, "kodaklargo1").title = "Kodak cae #shorts"
        db.commit()
        assert coach.check_loved_video(db, NOW) is False


def test_long_title_fits_bad_setting_and_failure(logged_in, monkeypatch):
    import pytest

    assert len(coach.loved_text("T" * 150, 12.34, 3.21)) <= 200
    setup(logged_in)
    real = agenda.add_auto
    with SessionLocal() as db:
        set_setting(db, coach.LOVED_KEY, '{"no": "lista"}')

        def broken(*args, **kwargs):
            raise RuntimeError("fallo")

        monkeypatch.setattr(agenda, "add_auto", broken)
        with pytest.raises(RuntimeError):
            coach.check_loved_video(db, NOW)
        monkeypatch.setattr(agenda, "add_auto", real)
        assert coach.check_loved_video(db, NOW) is True  # no se perdió


def test_it_runs_after_reading_stats(logged_in, monkeypatch):
    calls = []
    monkeypatch.setattr(analytics, "fetch_videos", lambda db, handle=None: {"latest": []})
    monkeypatch.setattr(coach, "check_loved_video", lambda db, now: calls.append(now))
    with SessionLocal() as db:
        analytics.refresh(db, NOW)
    assert calls == [NOW]
