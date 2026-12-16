"""Resumen del año: el 1 de enero, JARVIS cuenta cómo le fue al canal el año anterior."""

import json
from datetime import datetime

from app import assistant, weekly_summary
from app.db import SessionLocal
from app.models import Video, VideoStat
from app.settings_store import set_setting
from tests.test_weekly_summary import linked

NEW_YEAR = datetime(2027, 1, 1, 10, 0)


def stat(db, vid, when, views):
    db.add(VideoStat(video_id=vid, taken_at=when, views=views))


def autumn(db):
    """El programa empezó a medir el 5 de octubre de 2026."""
    db.add(Video(video_id="viejo", title="Kodak", published="2026-03-01"))
    db.add(Video(video_id="nuevo", title="Nokia: la caída", published="2026-11-10T18:00"))
    db.add(Video(video_id="corto", title="Nokia cae #shorts", published="2026-11-12"))
    db.add(Video(video_id="antes", title="Del año pasado", published="2025-12-20"))
    stat(db, "viejo", datetime(2026, 10, 5), 1000)
    stat(db, "viejo", datetime(2027, 1, 1, 0, 0), 2500)  # +1500
    stat(db, "nuevo", datetime(2026, 11, 11), 100)
    stat(db, "nuevo", datetime(2027, 1, 1, 0, 0), 4000)  # +4000 (nuevo de este periodo)
    stat(db, "corto", datetime(2026, 11, 13), 50)
    stat(db, "corto", datetime(2026, 12, 31, 23, 0), 650)  # +650
    history = [["2026-10-04", 200], ["2026-12-31", 1030]]
    set_setting(db, "subs_history", json.dumps(history))
    db.commit()


def test_year_numbers_from_when_measuring_started(logged_in):
    with SessionLocal() as db:
        assert weekly_summary.year_summary(db, NEW_YEAR) is None  # sin datos
        autumn(db)
        data = weekly_summary.year_summary(db, NEW_YEAR)
    assert data["year"] == 2026 and data["since"] == datetime(2026, 10, 5)
    assert data["views"] == 6150
    assert data["best"] == {"title": "Nokia: la caída", "views": 4000}
    assert data["longs"] == 2 and data["shorts"] == 1  # el de 2025 no cuenta
    assert data["subs"] == 1030 and data["new_subs"] == 830
    assert "52 al año (este año salieron 2)" in weekly_summary.year_tip(data)


def test_a_whole_year_of_numbers_has_no_since(logged_in):
    with SessionLocal() as db:
        db.add(Video(video_id="viejo", title="Kodak", published="2025-06-01"))
        stat(db, "viejo", datetime(2025, 12, 30), 100)
        stat(db, "viejo", datetime(2027, 1, 1, 0, 0), 900)  # +800 en el año
        db.commit()
        data = weekly_summary.year_summary(db, NEW_YEAR)
        assert data["since"] is None and data["views"] == 800
        linked(db)
        text = assistant.year_summary(db, NEW_YEAR)[0].text
        assert "👀 Visitas: <b>800</b>\n" in text  # sin «desde…»


def test_too_few_numbers_say_nothing(logged_in):
    with SessionLocal() as db:
        db.add(Video(video_id="nuevo", title="Nokia", published="2026-12-10"))
        stat(db, "nuevo", datetime(2026, 12, 11), 10)  # solo tres semanas de cifras
        stat(db, "nuevo", datetime(2027, 1, 1), 500)
        db.commit()
        assert weekly_summary.year_summary(db, NEW_YEAR) is None


def test_jarvis_sends_it_once_on_new_years_day(logged_in):
    with SessionLocal() as db:
        autumn(db)
        linked(db)
        assert assistant.year_summary(db, datetime(2027, 1, 1, 5, 0)) == []  # aún temprano
        replies = assistant.year_summary(db, NEW_YEAR)
        assert len(replies) == 1
        text = replies[0].text
        assert "🎆 <b>Tu 2026 en el canal</b>" in text
        assert "🎬 Publicaste 2 vídeos largos y 1 Short." in text
        assert "👀 Visitas: <b>6.150</b> (desde el 5 de octubre, cuando empecé a medir)" in text
        assert "⭐ El vídeo del año: «Nokia: la caída» (+4.000)" in text
        assert "👥 Suscriptores: 1.030 (+830)" in text
        assert assistant.year_summary(db, NEW_YEAR.replace(hour=20)) == []  # una vez


def test_only_in_early_january(logged_in):
    with SessionLocal() as db:
        autumn(db)
        linked(db)
        assert assistant.year_summary(db, datetime(2026, 12, 31, 12)) == []
        assert assistant.year_summary(db, datetime(2027, 1, 5, 12)) == []
        assert len(assistant.year_summary(db, datetime(2027, 1, 2, 9))) == 1


def test_a_failure_does_not_break_jarvis(logged_in, monkeypatch):
    def boom(db, now):
        raise RuntimeError("fallo")

    monkeypatch.setattr(weekly_summary, "year_summary", boom)
    with SessionLocal() as db:
        linked(db)
        assert assistant.year_summary(db, NEW_YEAR) == []


def test_big_year_tip():
    assert "¡45 vídeos largos" in weekly_summary.year_tip({"year": 2026, "longs": 45})


def test_retries_without_numbers_wait_an_hour(logged_in):
    from datetime import timedelta

    with SessionLocal() as db:
        linked(db)
        assert assistant.year_summary(db, NEW_YEAR) == []  # aún sin cifras
        autumn(db)
        assert assistant.year_summary(db, NEW_YEAR + timedelta(minutes=30)) == []  # espera
        assert len(assistant.year_summary(db, NEW_YEAR + timedelta(minutes=61))) == 1
