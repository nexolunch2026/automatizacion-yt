"""Aniversario de un vídeo: un año después de publicar un vídeo largo que fue bien, JARVIS
propone sacarle un Short nuevo."""

from datetime import datetime, timedelta

import pytest

from app import agenda, analytics, coach
from app.db import SessionLocal
from app.models import Video, VideoStat
from app.settings_store import get_setting, set_setting
from tests.test_projects import create_channel, project_data

NOW = datetime(2026, 12, 26, 12, 0)


def projects(client, n):
    create_channel(client)
    for i in range(n):
        client.post("/proyectos/nuevo", data=project_data(topic=f"Marca {i}"))


def add(db, vid, days_ago, views, pid, title=None):
    day = (NOW - timedelta(days=days_ago)).strftime("%Y-%m-%d")
    db.add(Video(video_id=vid, title=title or vid, published=day, project_id=pid))
    db.add(VideoStat(video_id=vid, taken_at=NOW - timedelta(hours=1), views=views))
    db.commit()


def reminders(db):
    return [r["text"] for r in agenda._load_reminders(db)]


def test_a_good_video_gets_its_anniversary_once(logged_in):
    projects(logged_in, 3)
    with SessionLocal() as db:
        add(db, "kodakaaaaa1", 365, 4000, 1, "Kodak: el error")
        add(db, "nokiaaaaaa1", 200, 900, 2)
        add(db, "blackberry1", 100, 1500, 3)
        assert coach.check_anniversary(db, NOW) is True
        assert reminders(db) == [
            "🎂 Hace un año de «Kodak: el error», uno de los vídeos que mejor te fueron. Sácale "
            "un Short nuevo con su mejor momento: quien llegó este año no lo ha visto."
        ]
        assert coach.check_anniversary(db, NOW + timedelta(days=2)) is False  # una vez
        assert "kodakaaaaa1" in get_setting(db, coach.ANNIVERSARY_KEY)


def test_a_few_days_late_still_counts_but_not_later(logged_in):
    projects(logged_in, 3)
    with SessionLocal() as db:
        add(db, "kodakaaaaa1", 390, 4000, 1)
        add(db, "nokiaaaaaa1", 200, 900, 2)
        add(db, "blackberry1", 100, 1500, 3)
        assert coach.check_anniversary(db, NOW) is True
    with SessionLocal() as db:
        agenda._save_reminders(db, [])
        db.get(Video, "kodakaaaaa1").published = (NOW - timedelta(days=400)).strftime("%Y-%m-%d")
        db.commit()
        set_setting(db, coach.ANNIVERSARY_KEY, "")
        set_setting(db, coach.ANNIVERSARY_DAY_KEY, "")
        assert coach.check_anniversary(db, NOW) is False  # ya pasó: no se avisa tarde


def test_a_weak_video_or_too_few_to_compare_say_nothing(logged_in):
    projects(logged_in, 3)
    with SessionLocal() as db:
        add(db, "kodakaaaaa1", 365, 400, 1)  # por debajo de la mitad de los demás
        add(db, "nokiaaaaaa1", 200, 900, 2)
        assert coach.check_anniversary(db, NOW) is False  # solo 1 con que comparar
        add(db, "blackberry1", 100, 1500, 3)
        assert coach.check_anniversary(db, NOW) is False  # 400 < 1.200 de mediana


def test_shorts_and_unlinked_videos_are_ignored(logged_in):
    projects(logged_in, 3)
    with SessionLocal() as db:
        add(db, "shortaaaaa1", 365, 9000, None, "La caída #shorts")
        add(db, "sueltoaaaa1", 366, 9000, None, "Un vídeo suelto")
        add(db, "nokiaaaaaa1", 200, 900, 2)
        add(db, "blackberry1", 100, 1500, 3)
        assert coach.check_anniversary(db, NOW) is False


def test_long_titles_fit_and_a_failed_alert_is_retried(logged_in, monkeypatch):
    projects(logged_in, 3)
    with SessionLocal() as db:
        add(db, "kodakaaaaa1", 365, 4000, 1, "Kodak " * 40)
        add(db, "nokiaaaaaa1", 200, 900, 2)
        add(db, "blackberry1", 100, 1500, 3)
        original = agenda.add_auto

        def broken(*args, **kwargs):
            raise RuntimeError("fallo")

        monkeypatch.setattr(agenda, "add_auto", broken)
        with pytest.raises(RuntimeError):
            coach.check_anniversary(db, NOW)
        assert "kodakaaaaa1" not in (get_setting(db, coach.ANNIVERSARY_KEY) or "")
        monkeypatch.setattr(agenda, "add_auto", original)
        assert coach.check_anniversary(db, NOW) is True
        (text,) = reminders(db)
    assert len(text) <= 200 and "…», uno de los" in text and text.endswith("no lo ha visto.")
    long_title = "Kodak: cómo la empresa que inventó la cámara digital se hundió sola"
    assert coach.anniversary_text(long_title) == coach.anniversary_text(long_title)[:200]
    assert coach.anniversary_text(long_title).endswith("no lo ha visto.")


def test_only_one_anniversary_a_day(logged_in):
    projects(logged_in, 4)
    with SessionLocal() as db:
        add(db, "kodakaaaaa1", 365, 4000, 1)
        add(db, "nokiaaaaaa1", 366, 5000, 2)
        add(db, "blackberry1", 100, 900, 3)
        add(db, "polaroidaa1", 90, 1500, 4)
        assert coach.check_anniversary(db, NOW) is True
        assert coach.check_anniversary(db, NOW + timedelta(hours=3)) is False  # mismo día
        assert coach.check_anniversary(db, NOW + timedelta(days=1)) is True  # el otro, mañana
        assert len(reminders(db)) == 2


def test_it_runs_after_reading_the_figures(logged_in, monkeypatch):
    called = []
    monkeypatch.setattr(coach, "check_anniversary", lambda db, now: called.append(now))
    with SessionLocal() as db:
        failed = analytics.run_extras(db, NOW)
    assert called == [NOW] and "el aviso de aniversario de un vídeo" not in failed
