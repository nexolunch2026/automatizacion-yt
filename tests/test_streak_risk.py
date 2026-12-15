"""Racha en peligro: el fin de semana, si aún no ha salido el vídeo largo de la semana,
JARVIS avisa una vez de que la racha se corta."""

from datetime import datetime, timedelta

from app import agenda, analytics, coach
from app.db import SessionLocal
from app.models import Video
from tests.test_bank_by_channel import two_channels
from tests.test_projects import project_data

SATURDAY = datetime(2026, 12, 19, 12, 0)


def add(db, vid, days_ago, project_id=None, title=None):
    day = (SATURDAY - timedelta(days=days_ago)).strftime("%Y-%m-%d")
    db.add(Video(video_id=vid, title=title or vid, published=day, project_id=project_id))
    db.commit()


def test_saturday_without_this_weeks_video_warns_once(logged_in):
    with SessionLocal() as db:
        add(db, "semana1aaaa", 7)
        add(db, "semana2aaaa", 14)
        assert coach.check_streak_risk(db, SATURDAY) is True
        text = agenda.unsent_alerts(db, SATURDAY)[0]["text"]
        assert text.startswith("🔥 Tu racha de 2 semanas se corta mañana")
        assert "aún no ha salido el vídeo largo de esta semana" in text
        assert coach.check_streak_risk(db, SATURDAY + timedelta(days=1)) is False  # una vez


def test_no_warning_when_published_on_weekdays_or_without_streak(logged_in):
    with SessionLocal() as db:
        assert coach.check_streak_risk(db, SATURDAY) is False  # sin vídeos, sin racha
        add(db, "semana1aaaa", 7)
        assert coach.check_streak_risk(db, SATURDAY - timedelta(days=2)) is False  # jueves
        assert coach.check_streak_risk(db, SATURDAY.replace(hour=8)) is False  # muy temprano
        add(db, "estasemana1", 2)  # ya salió esta semana
        assert coach.check_streak_risk(db, SATURDAY) is False


def test_sunday_says_today(logged_in):
    with SessionLocal() as db:
        add(db, "semana1aaaa", 7)
        sunday = SATURDAY + timedelta(days=1)
        assert coach.check_streak_risk(db, sunday) is True
        assert "se corta hoy a medianoche" in agenda.unsent_alerts(db, sunday)[0]["text"]


def test_a_ready_video_is_mentioned(logged_in, monkeypatch):
    from types import SimpleNamespace

    ready = SimpleNamespace(status="Montaje", channel_id=1)
    monkeypatch.setattr(coach, "ready_to_upload", lambda db: [ready])
    with SessionLocal() as db:
        add(db, "semana1aaaa", 7)
        assert coach.check_streak_risk(db, SATURDAY) is True
        assert "tienes 1 vídeo listo, súbelo" in agenda.unsent_alerts(db, SATURDAY)[0]["text"]


def test_two_channels_name_the_one_at_risk(logged_in):
    two_channels(logged_in)
    logged_in.post("/proyectos/nuevo", data=project_data(channel_id=1, topic="Kodak"))  # 1
    logged_in.post("/proyectos/nuevo", data=project_data(channel_id=2, topic="Bale"))  # 2
    with SessionLocal() as db:
        add(db, "marcaaaaaa1", 2, 1)  # el de marcas ya publicó esta semana
        add(db, "marcaaaaaa2", 9, 1)
        add(db, "futbolaaaa1", 8, 2)  # el de fútbol, no
        assert coach.check_streak_risk(db, SATURDAY) is True
        text = agenda.unsent_alerts(db, SATURDAY)[0]["text"]
        assert text.startswith("🔥 Tu racha de «ModoOffside» de 1 semana se corta mañana")


def test_a_scheduled_video_means_no_risk(logged_in):
    from tests.test_projects import create_channel

    create_channel(logged_in)
    logged_in.post("/proyectos/nuevo", data=project_data(topic="Kodak"))
    with SessionLocal() as db:
        from app.models import Project

        add(db, "semana1aaaa", 7)
        db.get(Project, 1).status = "Programado"  # ya está programado para el domingo
        db.commit()
        assert coach.check_streak_risk(db, SATURDAY) is False


def test_if_the_alert_fails_it_is_tried_again(logged_in, monkeypatch):
    import pytest

    real = agenda.add_auto
    with SessionLocal() as db:
        add(db, "semana1aaaa", 7)

        def broken(*args, **kwargs):
            raise RuntimeError("fallo")

        monkeypatch.setattr(agenda, "add_auto", broken)
        with pytest.raises(RuntimeError):
            coach.check_streak_risk(db, SATURDAY)
        monkeypatch.setattr(agenda, "add_auto", real)
        assert coach.check_streak_risk(db, SATURDAY) is True


def test_it_runs_after_reading_stats(logged_in, monkeypatch):
    calls = []
    monkeypatch.setattr(analytics, "fetch_videos", lambda db, handle=None: {"latest": []})
    monkeypatch.setattr(coach, "check_streak_risk", lambda db, now: calls.append(now))
    with SessionLocal() as db:
        analytics.refresh(db, SATURDAY)
    assert calls == [SATURDAY]
