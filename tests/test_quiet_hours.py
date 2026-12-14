"""Avisos a horas razonables: lo que JARVIS avisa por su cuenta de madrugada espera a las
8:00 (los recordatorios que pide Simón suenan a su hora)."""

from datetime import datetime, timedelta

from app import agenda, coach
from app.db import SessionLocal
from tests.test_slow_start import setup as slow_setup


def test_polite_moves_only_night_hours():
    assert agenda.polite(datetime(2026, 12, 14, 3, 17)) == datetime(2026, 12, 14, 8, 0)
    assert agenda.polite(datetime(2026, 12, 14, 0, 0)) == datetime(2026, 12, 14, 8, 0)
    day = datetime(2026, 12, 14, 8, 0)
    assert agenda.polite(day) == day
    late = datetime(2026, 12, 14, 23, 30)
    assert agenda.polite(late) == late


def test_an_automatic_alert_made_at_night_sounds_at_eight(logged_in):
    slow_setup(logged_in)  # un vídeo que arranca flojo
    night = datetime(2026, 12, 8, 20, 0) + timedelta(hours=7)  # 3:00 del día siguiente
    with SessionLocal() as db:
        from app.models import VideoStat

        db.add(VideoStat(video_id="nuevoaaaaa1", taken_at=night, views=110))
        db.commit()
        assert coach.check_slow_start(db, night) is True
        assert agenda.unsent_alerts(db, night) == []  # de madrugada no suena
        assert agenda.pending_reminders(db, night) == []  # ni sale en tus recordatorios
        at_eight = night.replace(hour=8)
        alerts = agenda.unsent_alerts(db, at_eight)
        assert len(alerts) == 1 and alerts[0]["text"].startswith("🐢")


def test_reminders_asked_by_simon_keep_their_time(logged_in):
    with SessionLocal() as db:
        at = datetime(2026, 12, 15, 5, 30)
        item = agenda.add_reminder(db, "Sacar el pan del horno", at)
        assert item["at"] == "2026-12-15T05:30:00"
        assert [r["text"] for r in agenda.pending_reminders(db, at.replace(hour=1))] == [
            "Sacar el pan del horno"
        ]
