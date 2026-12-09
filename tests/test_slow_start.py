"""Vídeo que arranca flojo: si un vídeo largo nuevo va a menos de la mitad de lo normal a
su edad, JARVIS propone probar otra miniatura (una vez)."""

from datetime import UTC, datetime, timedelta

from app import agenda, analytics, coach
from app.db import SessionLocal
from app.models import Project, Video, VideoStat
from app.settings_store import set_setting
from tests.test_projects import create_channel, project_data

NOW = datetime(2026, 12, 8, 20, 0)


def utc(local: datetime) -> str:
    """Fecha de YouTube (UTC, con «T») para una hora local."""
    return local.astimezone(UTC).strftime("%Y-%m-%dT%H:%M")


def add_video(db, vid, start, points, project_id=None, title=None):
    db.add(Video(video_id=vid, title=title or vid, published=utc(start), project_id=project_id))
    for hours, views in points:
        db.add(VideoStat(video_id=vid, taken_at=start + timedelta(hours=hours), views=views))
    db.commit()


def setup(client, new_views=100, hours=60):
    create_channel(client)
    client.post("/proyectos/nuevo", data=project_data(topic="Kodak", title="Kodak: el error"))
    with SessionLocal() as db:
        for n, days in enumerate((10, 20, 30)):  # lo normal: 500 visitas a las 60 h
            start = NOW - timedelta(days=days)
            add_video(db, f"viejoaaaaa{n}", start, [(0, 0), (48, 400), (72, 600), (100, 900)])
        start = NOW - timedelta(hours=hours)
        add_video(db, "nuevoaaaaa1", start, [(0, 0), (hours, new_views)], 1, "Kodak: el error")


def test_a_slow_new_video_gets_the_thumbnail_tip_once(logged_in):
    setup(logged_in)
    with SessionLocal() as db:
        assert coach.check_slow_start(db, NOW) is True
        text = agenda.unsent_alerts(db, NOW)[0]["text"]
        assert text.startswith("🐢 «Kodak: el error» arranca flojo: 100 visitas a las 60 h")
        assert "(lo normal en tu canal: 500)" in text
        assert text.endswith("hay más en la pestaña Miniaturas del proyecto")
        assert coach.check_slow_start(db, NOW + timedelta(hours=2)) is False  # una vez


def test_a_video_in_its_average_says_nothing(logged_in):
    setup(logged_in, new_views=400)
    with SessionLocal() as db:
        assert coach.check_slow_start(db, NOW) is False


def test_too_early_says_nothing(logged_in):
    setup(logged_in, hours=10)  # aún muy pronto
    with SessionLocal() as db:
        assert coach.check_slow_start(db, NOW) is False


def test_a_short_says_nothing(logged_in, monkeypatch):
    setup(logged_in)
    slow = {"ratio": 0.1, "normal": 500, "hours": 60, "count": 3}
    monkeypatch.setattr(analytics, "same_age", lambda db, rows, row, peers=None: slow)
    with SessionLocal() as db:
        db.get(Project, 1).duration = "Short"
        db.commit()
        assert coach.check_slow_start(db, NOW) is False
        db.get(Project, 1).duration = "10–15 min"
        db.commit()
        assert coach.check_slow_start(db, NOW) is True  # el mismo vídeo, largo, sí


def test_old_numbers_say_nothing(logged_in):
    setup(logged_in)
    with SessionLocal() as db:  # la última cifra del vídeo es de hace 2 días
        assert coach.check_slow_start(db, NOW + timedelta(days=2)) is False


def test_if_the_reminder_fails_it_is_tried_again(logged_in, monkeypatch):
    import pytest

    setup(logged_in)
    real = agenda.add_reminder
    with SessionLocal() as db:

        def broken(*args, **kwargs):
            raise RuntimeError("fallo")

        monkeypatch.setattr(agenda, "add_reminder", broken)
        with pytest.raises(RuntimeError):
            coach.check_slow_start(db, NOW)
        monkeypatch.setattr(agenda, "add_reminder", real)
        assert coach.check_slow_start(db, NOW) is True


def test_too_late(logged_in):
    setup(logged_in, hours=120)
    with SessionLocal() as db:
        assert coach.check_slow_start(db, NOW) is False


def test_without_a_project_or_enough_videos_says_nothing(logged_in):
    setup(logged_in)
    with SessionLocal() as db:
        db.get(Video, "nuevoaaaaa1").project_id = None
        db.commit()
        assert coach.check_slow_start(db, NOW) is False
        db.get(Video, "nuevoaaaaa1").project_id = 1
        for n in (1, 2):  # solo queda 1 vídeo viejo: no se sabe qué es lo normal
            db.delete(db.get(Video, f"viejoaaaaa{n}"))
        db.commit()
        assert coach.check_slow_start(db, NOW) is False


def test_long_text_fits_and_bad_setting_does_not_break(logged_in):
    text = coach.slow_text("T" * 120, 99999, {"hours": 96, "normal": 999999})
    assert len(text) <= 200 and text.endswith("Miniaturas del proyecto")
    setup(logged_in)
    with SessionLocal() as db:
        set_setting(db, coach.SLOW_KEY, '{"no": "lista"}')
        assert coach.check_slow_start(db, NOW) is True


def test_it_runs_after_reading_stats(logged_in, monkeypatch):
    calls = []
    monkeypatch.setattr(analytics, "fetch_videos", lambda db, handle=None: {"latest": []})
    monkeypatch.setattr(coach, "check_slow_start", lambda db, now: calls.append(now))
    with SessionLocal() as db:
        analytics.refresh(db, NOW)
    assert calls == [NOW]
