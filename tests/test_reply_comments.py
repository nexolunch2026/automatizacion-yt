"""Contestar comentarios: unas horas después de publicar un vídeo largo, JARVIS recuerda
contestar a los primeros comentarios (una vez)."""

from datetime import timedelta

import pytest

from app import agenda, analytics, coach
from app.db import SessionLocal
from app.models import Video, VideoStat
from app.settings_store import set_setting
from tests.test_projects import create_channel, project_data
from tests.test_slow_start import NOW, add_video


def setup(client):
    create_channel(client)
    client.post("/proyectos/nuevo", data=project_data(topic="Kodak", title="Kodak: el error"))
    client.post("/proyectos/nuevo", data=project_data(topic="Nokia", title="Nokia cae"))


def published(db, vid, hours_ago, comments=None, project_id=1, title="Kodak: el error"):
    start = NOW - timedelta(hours=hours_ago)
    add_video(db, vid, start, [], project_id, title)
    db.add(VideoStat(video_id=vid, taken_at=NOW, views=50, comments=comments))
    db.commit()


def test_a_few_hours_later_it_reminds_to_reply_once(logged_in):
    setup(logged_in)
    with SessionLocal() as db:
        published(db, "kodaklargo1", 5, comments=4)
        assert coach.check_reply_comments(db, NOW) is True
        text = agenda.unsent_alerts(db, NOW)[0]["text"]
        assert text.startswith("💬 «Kodak: el error» ya tiene 4 comentarios: contesta a los")
        assert text.endswith("«Lo que pide tu audiencia»") and len(text) <= 200
        assert coach.check_reply_comments(db, NOW + timedelta(hours=2)) is False  # una vez


def test_unknown_comments_wait_until_late(logged_in):
    setup(logged_in)
    with SessionLocal() as db:
        published(db, "kodaklargo1", 5)  # sin la cifra de comentarios
        assert coach.check_reply_comments(db, NOW) is False  # se espera a saberla
        later = NOW + timedelta(hours=15)  # 20 h: ya casi se acaba el plazo, se avisa
        assert coach.check_reply_comments(db, later) is True
        text = agenda.unsent_alerts(db, later)[0]["text"]
        assert "lleva unas horas publicado: mira si hay comentarios" in text


def test_old_comment_numbers_count_as_unknown(logged_in):
    setup(logged_in)
    with SessionLocal() as db:
        published(db, "kodaklargo1", 5, comments=0)
        later = NOW + timedelta(hours=14)  # la cifra «0» es de hace 14 h: ya no vale
        assert coach.check_reply_comments(db, later) is True


def test_no_comments_yet_waits_for_the_next_read(logged_in):
    setup(logged_in)
    with SessionLocal() as db:
        published(db, "kodaklargo1", 5, comments=0)
        assert coach.check_reply_comments(db, NOW) is False
        stat = VideoStat(video_id="kodaklargo1", taken_at=NOW + timedelta(hours=1), views=80)
        stat.comments = 1
        db.add(stat)
        db.commit()
        assert coach.check_reply_comments(db, NOW + timedelta(hours=1)) is True
        assert (
            "ya tiene 1 comentario:"
            in agenda.unsent_alerts(db, NOW + timedelta(hours=1))[0]["text"]
        )


def test_too_early_too_late_shorts_and_no_exact_time_say_nothing(logged_in):
    setup(logged_in)
    with SessionLocal() as db:
        published(db, "prontoaaaa1", 1, comments=3)  # aún muy pronto
        published(db, "tardeaaaaa1", 40, comments=3, project_id=2, title="Nokia cae")  # tarde
        published(db, "cortoaaaaa1", 5, comments=3, title="Kodak cae #shorts")  # un Short
        published(db, "sueltoaaaa1", 5, comments=3, project_id=None, title="Otro")  # suelto
        assert coach.check_reply_comments(db, NOW) is False
        db.get(Video, "prontoaaaa1").published = (NOW - timedelta(hours=5)).strftime("%Y-%m-%d")
        db.commit()  # solo la fecha, sin hora: no se sabe cuántas horas lleva
        assert coach.check_reply_comments(db, NOW) is False


def test_several_videos_one_message_and_failures(logged_in, monkeypatch):
    setup(logged_in)
    real = agenda.add_reminder
    with SessionLocal() as db:
        set_setting(db, coach.REPLY_KEY, '{"no": "lista"}')
        published(db, "kodaklargo1", 10, comments=2)
        published(db, "nokialargo1", 4, comments=999, project_id=2, title="N" * 150)

        def broken(*args, **kwargs):
            raise RuntimeError("fallo")

        monkeypatch.setattr(agenda, "add_reminder", broken)
        with pytest.raises(RuntimeError):
            coach.check_reply_comments(db, NOW)
        monkeypatch.setattr(agenda, "add_reminder", real)
        assert coach.check_reply_comments(db, NOW) is True  # no se perdió
        alerts = agenda.unsent_alerts(db, NOW)
        assert len(alerts) == 1 and "…» (y 1 más) ya tiene 999 comentarios" in alerts[0]["text"]
        assert len(alerts[0]["text"]) <= 200 and alerts[0]["text"].endswith("audiencia»")
        assert coach.check_reply_comments(db, NOW + timedelta(hours=1)) is False


def test_it_runs_after_reading_stats(logged_in, monkeypatch):
    calls = []
    monkeypatch.setattr(analytics, "fetch_videos", lambda db, handle=None: {"latest": []})
    monkeypatch.setattr(coach, "check_reply_comments", lambda db, now: calls.append(now))
    with SessionLocal() as db:
        analytics.refresh(db, NOW)
    assert calls == [NOW]
