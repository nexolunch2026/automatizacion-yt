"""Aviso de bajón: si las visitas de los últimos 7 días caen mucho frente a los 7
anteriores, JARVIS lo dice una vez esa semana."""

from datetime import datetime, timedelta

from app import agenda, analytics, weekly_summary
from app.db import SessionLocal
from app.models import Video, VideoStat

WEDNESDAY = datetime(2026, 12, 2, 10, 0)


def stats(db, before, now_views, vid="k", published="2026-09-01", days=(14, 7, 0)):
    db.add(Video(video_id=vid, title=vid, published=published))
    for day, views in zip(days, (0, before, now_views), strict=True):
        db.add(VideoStat(video_id=vid, taken_at=WEDNESDAY - timedelta(days=day), views=views))
    db.commit()


def test_a_big_drop_is_said_once_a_week(logged_in):
    with SessionLocal() as db:
        stats(db, 1000, 1300)  # semana anterior +1000, esta +300 (un 70 % menos)
        assert weekly_summary.check_drop(db, WEDNESDAY)
        text = agenda.unsent_alerts(db, WEDNESDAY)[0]["text"]
        assert text.startswith("Tus visitas bajan: 300 en los últimos 7 días, un 70 % menos")
        assert len(text) <= 200 and text.endswith("prueba otra miniatura")
        assert not weekly_summary.check_drop(db, WEDNESDAY + timedelta(days=1))  # ya avisado


def test_small_drops_small_channels_and_sundays_say_nothing(logged_in):
    with SessionLocal() as db:
        stats(db, 1000, 1800)  # +800: solo un 20 % menos
        assert not weekly_summary.check_drop(db, WEDNESDAY)
        assert not weekly_summary.check_drop(db, WEDNESDAY + timedelta(days=4))  # domingo
    with SessionLocal() as db:
        db.query(VideoStat).delete()
        db.query(Video).delete()
        db.commit()
        stats(db, 50, 60)  # la semana anterior apenas tuvo visitas
        assert not weekly_summary.check_drop(db, WEDNESDAY)


def test_gaps_and_new_videos_are_not_a_drop(logged_in):
    with SessionLocal() as db:
        stats(db, 1000, 1300, days=(14, 10, 0))  # PC apagado: ninguna foto cerca de hace 7 días
        assert not weekly_summary.check_drop(db, WEDNESDAY)
    with SessionLocal() as db:
        db.query(VideoStat).delete()
        db.query(Video).delete()
        db.commit()
        # un vídeo de hace 10 días: su primera semana fuerte y luego baja (es lo normal)
        stats(db, 1000, 1300, vid="nuevo", published="2026-11-22")
        stats(db, 200, 400, vid="viejo")  # el resto, estable
        assert not weekly_summary.check_drop(db, WEDNESDAY)
    with SessionLocal() as db:
        db.query(VideoStat).delete()
        db.query(Video).delete()
        db.commit()
        # otro canal que no se pudo leer (o un vídeo que salió de la lista): sin foto de hoy
        stats(db, 1000, 1300, vid="otro", days=(14, 7, 8))
        stats(db, 200, 400, vid="viejo")
        assert not weekly_summary.check_drop(db, WEDNESDAY)
        assert weekly_summary.get_setting(db, weekly_summary.DROP_KEY) in (None, "")


def test_it_runs_after_reading_stats(logged_in, monkeypatch):
    calls = []
    monkeypatch.setattr(analytics, "fetch_videos", lambda db, handle=None: {"latest": []})
    monkeypatch.setattr(weekly_summary, "check_drop", lambda db, now: calls.append(now))
    with SessionLocal() as db:
        analytics.refresh(db, WEDNESDAY)
    assert calls == [WEDNESDAY]
