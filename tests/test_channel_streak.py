"""Racha por canal: con dos canales, la racha de semanas publicando de cada uno."""

from datetime import datetime, timedelta

from app import assistant, coach
from app.db import SessionLocal
from app.models import Video
from app.settings_store import set_setting
from tests.test_bank_by_channel import two_channels
from tests.test_projects import project_data

NOW = datetime(2026, 11, 30, 9, 0)  # lunes


def add(db, vid, days_ago, project_id=None):
    day = (NOW - timedelta(days=days_ago)).strftime("%Y-%m-%d")
    db.add(Video(video_id=vid, title=vid, published=day, project_id=project_id))
    db.commit()


def test_each_channel_has_its_own_streak(logged_in):
    two_channels(logged_in)
    logged_in.post("/proyectos/nuevo", data=project_data(channel_id=1, topic="Kodak"))  # 1
    logged_in.post("/proyectos/nuevo", data=project_data(channel_id=1, topic="Nokia"))  # 2
    logged_in.post("/proyectos/nuevo", data=project_data(channel_id=2, topic="Bale"))  # 3
    with SessionLocal() as db:
        add(db, "marca0aaaaa", 0, 1)
        add(db, "marca1aaaaa", 7, 2)
        add(db, "futbol3aaaa", 21, 3)
        streaks = dict(coach.channel_streaks(db, NOW))
        assert streaks["Anatomía De Una Marca"]["weeks"] == 2
        assert streaks["ModoOffside"] == {"weeks": 0, "this_week": False, "weeks_without": 2}
        set_setting(db, "analytics_last", NOW.isoformat(timespec="seconds"))
        text = "\n".join(assistant._streak_line(db, NOW))
        assert "<b>Anatomía De Una Marca</b>: 🔥 Racha: 2 semanas seguidas" in text
        assert "<b>ModoOffside</b>: ⚠️ Llevas" in text
        # Un vídeo suelto más nuevo puede ser de ModoOffside: entonces no se le riñe.
        add(db, "sueltoaaaaa", 14)
        assert dict(coach.channel_streaks(db, NOW))["ModoOffside"]["uncertain"]
        assert "<b>ModoOffside</b>: ⚠️" not in "\n".join(assistant._streak_line(db, NOW))


def test_a_channel_without_linked_videos_is_said(logged_in):
    two_channels(logged_in)
    logged_in.post("/proyectos/nuevo", data=project_data(channel_id=1, topic="Kodak"))
    with SessionLocal() as db:
        add(db, "marca0aaaaa", 0, 1)
        text = "\n".join(assistant._streak_line(db, NOW))
    assert "<b>ModoOffside</b>: aún no tiene vídeos largos enlazados" in text


def test_one_channel_keeps_one_line(logged_in):
    from tests.test_projects import create_channel

    create_channel(logged_in)
    with SessionLocal() as db:
        add(db, "sueltoaaaaa", 0)  # un solo canal: el vídeo suelto cuenta
        assert coach.channel_streaks(db, NOW) == []
        assert coach.publishing_streak(db, NOW, channel_id=1)["weeks"] == 1
