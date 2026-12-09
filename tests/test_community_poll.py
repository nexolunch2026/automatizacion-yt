"""Encuesta en Comunidad: el día después de publicar un vídeo largo, JARVIS propone una
encuesta corta con las opciones listas para copiar."""

from datetime import datetime, timedelta

from app import agenda, analytics, coach
from app.db import SessionLocal
from app.models import Project, Video
from app.settings_store import set_setting
from tests.test_projects import create_channel, project_data

NOW = datetime(2026, 12, 8, 10, 0)


def setup(client, title="Kodak: el error"):
    create_channel(client)
    client.post("/proyectos/nuevo", data=project_data(topic="Kodak", title=title))


def video(db, vid, days_ago, project_id=1, title="Kodak: el error"):
    day = (NOW - timedelta(days=days_ago)).strftime("%Y-%m-%d")
    db.add(Video(video_id=vid, title=title, published=day, project_id=project_id))
    db.commit()


def test_the_day_after_publishing_it_proposes_a_poll_once(logged_in):
    setup(logged_in)
    with SessionLocal() as db:
        video(db, "kodaklargo1", 1)
        assert coach.check_community_poll(db, NOW) is True
        text = agenda.unsent_alerts(db, NOW)[0]["text"]
        assert text.startswith("📊 Encuesta para Comunidad («Kodak: el error»): ")
        assert len(text) <= 200
        question, options = coach.poll_for(db, db.get(Project, 1))
        assert text.endswith(" / ".join(options))
        assert 3 <= len(options) <= 4 and all(len(o) <= 65 for o in options)
        assert coach.check_community_poll(db, NOW + timedelta(hours=3)) is False  # una vez


def test_brand_channels_ask_which_story_comes_next(logged_in, monkeypatch):
    from app import niche

    setup(logged_in)
    monkeypatch.setattr(niche, "is_brands", lambda text: True)
    with SessionLocal() as db:
        question, options = coach.poll_for(db, db.get(Project, 1))
        assert question == "¿Qué historia cuento en el próximo vídeo?"
        assert len(options) == 4 and options[-1] == coach.POLL_OTHER
        assert "Kodak" not in options  # ya hecha
        assert all(len(o) <= 20 for o in options[:-1])
        video(db, "kodaklargo1", 1)
        coach.check_community_poll(db, NOW)
        text = agenda.unsent_alerts(db, NOW)[0]["text"]
        assert len(text) <= 200 and text.endswith(coach.POLL_OTHER)


def test_the_longest_poll_still_fits():
    options = ["B" * 20, "C" * 20, "D" * 20, coach.POLL_OTHER]
    text = coach.poll_text("T" * 120, "¿Qué historia cuento en el próximo vídeo?", options)
    assert len(text) <= 200 and text.endswith(coach.POLL_OTHER)


def test_if_the_poll_cannot_be_made_it_is_tried_again(logged_in, monkeypatch):
    import pytest

    setup(logged_in)
    real = coach.poll_for
    with SessionLocal() as db:
        video(db, "kodaklargo1", 1)

        def broken(db, project):
            raise RuntimeError("fallo")

        monkeypatch.setattr(coach, "poll_for", broken)
        with pytest.raises(RuntimeError):
            coach.check_community_poll(db, NOW)
        monkeypatch.setattr(coach, "poll_for", real)
        assert coach.check_community_poll(db, NOW) is True  # no se perdió


def test_other_niches_ask_what_they_thought(logged_in, monkeypatch):
    from app import niche

    setup(logged_in)
    monkeypatch.setattr(niche, "is_brands", lambda text: False)
    with SessionLocal() as db:
        question, options = coach.poll_for(db, db.get(Project, 1))
        assert question == "¿Qué te pareció este vídeo?"
        assert options[0] == "🔥 Quiero una segunda parte"


def test_same_day_old_shorts_and_unlinked_videos_say_nothing(logged_in):
    setup(logged_in)
    with SessionLocal() as db:
        video(db, "kodakhoy001", 0)  # hoy: aún es pronto
        video(db, "kodakviejo1", 6)  # hace casi una semana: ya tarde
        video(db, "kodakcorto1", 1, title="Kodak cae #shorts")  # un Short
        video(db, "sueltoaaaa1", 1, project_id=None)  # sin proyecto
        assert coach.check_community_poll(db, NOW) is False
        assert agenda.unsent_alerts(db, NOW) == []


def test_the_newest_video_wins_and_bad_setting_does_not_break(logged_in):
    setup(logged_in)
    logged_in.post("/proyectos/nuevo", data=project_data(topic="Nokia", title="Nokia cae"))
    with SessionLocal() as db:
        set_setting(db, coach.POLL_KEY, '{"no": "lista"}')
        video(db, "kodaklargo1", 3)
        video(db, "nokialargo1", 1, project_id=2, title="Nokia cae")
        assert coach.check_community_poll(db, NOW) is True
        assert "«Nokia cae»" in agenda.unsent_alerts(db, NOW)[0]["text"]
        # Una sola encuesta: el de Kodak (también reciente) no trae otra una hora después.
        assert coach.check_community_poll(db, NOW + timedelta(hours=1)) is False


def test_it_runs_after_reading_stats(logged_in, monkeypatch):
    calls = []
    monkeypatch.setattr(analytics, "fetch_videos", lambda db, handle=None: {"latest": []})
    monkeypatch.setattr(coach, "check_community_poll", lambda db, now: calls.append(now))
    with SessionLocal() as db:
        analytics.refresh(db, NOW)
    assert calls == [NOW]
