"""Resumen del mes: el día 1, JARVIS cuenta cómo le fue al canal el mes anterior."""

import json
from datetime import datetime

from app import assistant, weekly_summary
from app.db import SessionLocal
from app.models import Video, VideoStat
from app.settings_store import set_setting
from tests.test_weekly_summary import linked

FIRST = datetime(2026, 12, 1, 10, 0)  # martes 1 de diciembre: resumen de noviembre


def stat(db, vid, when, views):
    db.add(VideoStat(video_id=vid, taken_at=when, views=views))


def november(db):
    db.add(Video(video_id="viejo", title="Kodak", published="2026-09-01"))
    db.add(Video(video_id="nuevo", title="Nokia: la caída", published="2026-11-10T18:00"))
    db.add(Video(video_id="corto", title="Nokia cae #shorts", published="2026-11-12"))
    db.add(Video(video_id="dicie", title="Ya de diciembre", published="2026-12-01"))
    stat(db, "viejo", datetime(2026, 10, 30), 1000)
    stat(db, "viejo", datetime(2026, 12, 1, 0, 0), 1500)  # +500
    stat(db, "nuevo", datetime(2026, 11, 11), 100)
    stat(db, "nuevo", datetime(2026, 12, 1, 0, 0), 3000)  # +3000 (nuevo del mes)
    stat(db, "corto", datetime(2026, 11, 13), 50)
    stat(db, "corto", datetime(2026, 11, 30, 23, 0), 450)  # +450
    stat(db, "viejo", datetime(2026, 12, 1, 9, 0), 1600)  # ya de diciembre: no cuenta
    history = [["2026-10-31", 900], ["2026-11-30", 1030], ["2026-12-01", 1100]]
    set_setting(db, "subs_history", json.dumps(history))
    db.commit()


def test_month_numbers(logged_in):
    with SessionLocal() as db:
        assert weekly_summary.month_summary(db, FIRST) is None  # sin datos
        november(db)
        data = weekly_summary.month_summary(db, FIRST)
    assert data["key"] == "2026-11" and data["month"] == 11
    assert data["views"] == 3950
    assert data["best"] == {"title": "Nokia: la caída", "views": 3000}
    assert data["longs"] == 1 and data["shorts"] == 1  # el de diciembre no cuenta
    assert data["subs"] == 1030 and data["new_subs"] == 130
    assert "uno por semana" in weekly_summary.month_tip(data)


def test_without_numbers_for_the_whole_month_nothing(logged_in):
    with SessionLocal() as db:
        db.add(Video(video_id="nuevo", title="Nokia", published="2026-11-20"))
        stat(db, "nuevo", datetime(2026, 11, 21), 10)  # empezó a mirarse a mitad de mes
        stat(db, "nuevo", datetime(2026, 12, 1), 500)
        db.commit()
        assert weekly_summary.month_summary(db, FIRST) is None


def test_jarvis_sends_it_once_on_day_one(logged_in):
    with SessionLocal() as db:
        november(db)
        linked(db)
        assert assistant.month_summary(db, datetime(2026, 12, 1, 5, 0)) == []  # aún temprano
        replies = assistant.month_summary(db, FIRST)
        assert len(replies) == 1
        text = replies[0].text
        assert "🗓️ <b>Resumen de noviembre</b>" in text
        assert "🎬 Publicaste 1 vídeo largo y 1 Short." in text
        assert "👀 Visitas del mes: <b>3.950</b>" in text
        assert "⭐ El vídeo del mes: «Nokia: la caída» (+3.000)" in text
        assert "👥 Suscriptores: 1.030 (+130 este mes)" in text
        assert assistant.month_summary(db, FIRST.replace(hour=20)) == []  # una vez


def test_late_days_and_no_telegram(logged_in):
    with SessionLocal() as db:
        november(db)
        assert assistant.month_summary(db, FIRST) == []  # sin Telegram enlazado
        linked(db)
        assert assistant.month_summary(db, datetime(2026, 12, 5, 10)) == []  # demasiado tarde
        assert len(assistant.month_summary(db, datetime(2026, 12, 2, 8))) == 1  # el día 2 sí


def test_without_numbers_on_day_one_it_tries_again_on_day_two(logged_in):
    with SessionLocal() as db:
        linked(db)
        assert assistant.month_summary(db, FIRST) == []  # aún sin cifras
        november(db)
        assert len(assistant.month_summary(db, datetime(2026, 12, 2, 9))) == 1


def test_on_day_three_old_base_photos_still_count(logged_in):
    with SessionLocal() as db:
        db.add(Video(video_id="viejo", title="Kodak", published="2026-01-01"))
        stat(db, "viejo", datetime(2026, 10, 26), 1000)  # la foto de partida: 36 días antes
        stat(db, "viejo", datetime(2026, 11, 15), 1200)
        stat(db, "viejo", datetime(2026, 12, 1, 0, 0), 1500)
        db.commit()
        data = weekly_summary.month_summary(db, datetime(2026, 12, 3, 23, 0))
    assert data["views"] == 500  # desde la foto de antes del día 1, no desde la del 15


def test_a_failure_does_not_break_jarvis(logged_in, monkeypatch):
    def boom(db, now):
        raise RuntimeError("fallo")

    monkeypatch.setattr(weekly_summary, "month_summary", boom)
    with SessionLocal() as db:
        linked(db)
        assert assistant.month_summary(db, FIRST) == []


def test_tips():
    base = {"longs": 0, "shorts": 0, "views": 0, "best": None}
    assert "ningún vídeo largo" in weekly_summary.month_tip(base)
    assert "Un vídeo largo por semana" in weekly_summary.month_tip({**base, "longs": 4})
    assert "Salió 1 vídeo largo:" in weekly_summary.month_tip({**base, "longs": 1})
    assert "Salieron 2 largos:" in weekly_summary.month_tip({**base, "longs": 2})
