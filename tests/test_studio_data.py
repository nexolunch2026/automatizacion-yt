"""Datos de YouTube Studio: a los 2 días de publicar, si al vídeo le faltan el CTR o el
% visto en Rendimiento, JARVIS recuerda copiarlos (una vez)."""

from datetime import datetime, timedelta

from app import agenda, analytics, coach
from app.db import SessionLocal
from app.models import Video
from app.settings_store import set_setting
from tests.test_projects import create_channel, project_data

NOW = datetime(2026, 12, 10, 10, 0)


def setup(client):
    create_channel(client)
    client.post("/proyectos/nuevo", data=project_data(topic="Kodak", title="Kodak: el error"))
    client.post("/proyectos/nuevo", data=project_data(topic="Nokia", title="Nokia cae"))


def video(db, vid, days_ago, project_id=1, title="Kodak: el error", ctr=None, retention=None):
    day = (NOW - timedelta(days=days_ago)).strftime("%Y-%m-%d")
    db.add(
        Video(
            video_id=vid,
            title=title,
            published=day,
            project_id=project_id,
            ctr=ctr,
            retention=retention,
        )
    )
    db.commit()


def test_two_days_later_it_asks_for_the_numbers_once(logged_in):
    setup(logged_in)
    with SessionLocal() as db:
        video(db, "kodaklargo1", 2)
        assert coach.check_studio_data(db, NOW) is True
        text = agenda.unsent_alerts(db, NOW)[0]["text"]
        assert text.startswith(
            "📝 Copia de YouTube Studio el CTR y el % visto de «Kodak: el error»"
        )
        assert text.endswith("no sé si falla la miniatura o el gancho") and len(text) <= 200
        assert coach.check_studio_data(db, NOW + timedelta(days=1)) is False  # una vez


def test_with_the_numbers_too_early_too_late_or_a_short_says_nothing(logged_in):
    setup(logged_in)
    with SessionLocal() as db:
        video(db, "concifras01", 2, ctr=5.1, retention=40)  # ya los tiene
        video(db, "ayeraaaaaa1", 1, project_id=2, title="Nokia cae")  # aún pronto
        video(db, "viejoaaaaa1", 9, project_id=2, title="Nokia cae 2")  # ya tarde
        video(db, "cortoaaaaa1", 2, title="Kodak cae #shorts")  # un Short
        video(db, "sueltoaaaa1", 2, project_id=None, title="Otro")  # sin proyecto
        assert coach.check_studio_data(db, NOW) is False


def test_only_one_number_missing_is_enough(logged_in):
    setup(logged_in)
    with SessionLocal() as db:
        video(db, "kodaklargo1", 3, ctr=4.0)  # le falta el % visto
        assert coach.check_studio_data(db, NOW) is True


def test_ctr_and_any_retention_number_is_enough(logged_in):
    setup(logged_in)
    with SessionLocal() as db:
        video(db, "kodaklargo1", 3, ctr=4.0)
        db.get(Video, "kodaklargo1").retention_30s = 55
        db.commit()
        assert coach.check_studio_data(db, NOW) is False


def test_several_videos_go_in_one_message(logged_in):
    setup(logged_in)
    with SessionLocal() as db:
        video(db, "kodaklargo1", 4)
        video(db, "nokialargo1", 2, project_id=2, title="Nokia cae")
        assert coach.check_studio_data(db, NOW) is True
        text = agenda.unsent_alerts(db, NOW)[0]["text"]
        assert "«Nokia cae» (y 1 más)" in text  # el más nuevo primero
        assert coach.check_studio_data(db, NOW + timedelta(hours=1)) is False


def test_bad_setting_and_failed_reminder(logged_in, monkeypatch):
    import pytest

    setup(logged_in)
    real = agenda.add_reminder
    with SessionLocal() as db:
        set_setting(db, coach.STUDIO_KEY, '{"no": "lista"}')
        video(db, "kodaklargo1", 2, title="K" * 150)

        def broken(*args, **kwargs):
            raise RuntimeError("fallo")

        monkeypatch.setattr(agenda, "add_reminder", broken)
        with pytest.raises(RuntimeError):
            coach.check_studio_data(db, NOW)
        monkeypatch.setattr(agenda, "add_reminder", real)
        assert coach.check_studio_data(db, NOW) is True  # no se perdió
        assert len(agenda.unsent_alerts(db, NOW)[0]["text"]) <= 200


def test_it_runs_after_reading_stats(logged_in, monkeypatch):
    calls = []
    monkeypatch.setattr(analytics, "fetch_videos", lambda db, handle=None: {"latest": []})
    monkeypatch.setattr(coach, "check_studio_data", lambda db, now: calls.append(now))
    with SessionLocal() as db:
        analytics.refresh(db, NOW)
    assert calls == [NOW]
