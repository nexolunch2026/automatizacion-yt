"""Aviso de Shorts sin enlace: si un Short recién subido no lleva en la descripción el
enlace a su vídeo largo, JARVIS lo dice una vez."""

import json
from datetime import datetime, timedelta

from app import agenda, analytics, coach
from app.db import SessionLocal
from app.models import Project, StageResult, Video
from tests.test_projects import create_channel, project_data

NOW = datetime(2026, 11, 29, 9, 0)
SHORTS = {"shorts": [{"title": "Kodak y su error"}, {"title": "El día que Kodak lo perdió todo"}]}


def setup(client):
    create_channel(client)
    client.post("/proyectos/nuevo", data=project_data(topic="Kodak", title="Kodak"))
    with SessionLocal() as db:
        db.add(StageResult(project_id=1, stage="shorts", data=SHORTS))
        db.add(Video(video_id="largokodak1", title="Kodak: el error", published="2026-11-20",
                     project_id=1))  # fmt: skip
        db.get(Project, 1).status = "Publicado"
        db.commit()


def short(db, vid, title, links, days_ago=1):
    day = (NOW - timedelta(days=days_ago)).strftime("%Y-%m-%d")
    db.add(Video(video_id=vid, title=title, published=day, links=json.dumps(links)))
    db.commit()


def test_new_short_without_the_link_is_said_once(logged_in):
    setup(logged_in)
    with SessionLocal() as db:
        short(db, "shortsinenl", "Kodak y su error #shorts", ["otro"])
        short(db, "shortconenl", "El día que Kodak lo perdió todo", ["largokodak1"])
        assert coach.check_unlinked_shorts(db, NOW) == 1
        text = agenda.unsent_alerts(db, NOW)[0]["text"]
        assert text.startswith("Tu Short «Kodak y su error #shorts» no enlaza a «Kodak»")
        assert text.endswith("(si ya lo hiciste, ignora esto)")
        assert coach.check_unlinked_shorts(db, NOW + timedelta(hours=5)) == 0  # ya avisado


def test_old_unknown_or_not_published_project_say_nothing(logged_in):
    setup(logged_in)
    with SessionLocal() as db:
        short(db, "shortviejoo", "Kodak y su error", [], days_ago=40)  # viejo
        db.add(
            Video(
                video_id="sindescripc",
                title="El día que Kodak lo perdió todo",
                published="2026-11-28",
            )
        )  # fmt: skip  (sin descripción leída)
        db.commit()
        assert coach.check_unlinked_shorts(db, NOW) == 0
        db.get(Project, 1).status = "Montaje"
        db.commit()
        assert coach.check_unlinked_shorts(db, NOW) == 0


def test_it_runs_after_reading_stats(logged_in, monkeypatch):
    calls = []
    monkeypatch.setattr(analytics, "fetch_videos", lambda db, handle=None: {"latest": []})
    monkeypatch.setattr(coach, "check_unlinked_shorts", lambda db, now: calls.append(now))
    with SessionLocal() as db:
        analytics.refresh(db, NOW)
    assert calls == [NOW]


def test_published_local_reads_both_formats():
    assert analytics.published_local("2026-11-20") == datetime(2026, 11, 20)
    assert analytics.published_local("") is None
    assert analytics.published_local("ayer") is None
    assert analytics.published_local("2026-11-20T10:00") is not None


def test_long_titles_fit(logged_in):
    setup(logged_in)
    with SessionLocal() as db:
        db.get(Project, 1).title = "K" * 120
        db.commit()
        short(db, "shortlargoo", "Kodak y su error " + "x" * 100, [])
        row = db.query(StageResult).filter_by(project_id=1, stage="shorts").one()
        row.data = {"shorts": [{"title": "Kodak y su error " + "x" * 100}]}
        db.commit()
        assert coach.check_unlinked_shorts(db, NOW) >= 1
        text = agenda.unsent_alerts(db, NOW)[0]["text"]
        assert len(text) <= 200 and text.endswith("ignora esto)")


def test_one_bad_project_does_not_stop_the_others_and_is_reported(logged_in, monkeypatch):
    import pytest

    from app.pipeline import monetization

    setup(logged_in)
    real = monetization.uploaded_shorts
    logged_in.post("/proyectos/nuevo", data=project_data(topic="Nokia", title="Nokia"))
    with SessionLocal() as db:
        db.get(Project, 2).status = "Publicado"
        db.add(StageResult(project_id=2, stage="shorts", data=SHORTS))
        db.commit()
        short(db, "shortsinenl", "Kodak y su error", [])

        def flaky(db, project, results):
            if project.id == 2:
                raise RuntimeError("fallo")
            return real(db, project, results)

        monkeypatch.setattr(monetization, "uploaded_shorts", flaky)
        with pytest.raises(RuntimeError):
            coach.check_unlinked_shorts(db, NOW)  # se dice (run_extras lo apunta)
        assert len(agenda.unsent_alerts(db, NOW)) == 1  # pero el de Kodak sí se avisó


def test_bad_setting_and_dates(logged_in):
    from app.settings_store import set_setting

    setup(logged_in)
    with SessionLocal() as db:
        set_setting(db, coach.UNLINKED_KEY, '{"no": "lista"}')
        short(db, "shortsinenl", "Kodak y su error", [])
        assert coach.check_unlinked_shorts(db, NOW) == 1
        analytics.published_local("0001-01-01T00:00")  # una fecha extrema no revienta


def test_several_unlinked_shorts_go_in_one_message(logged_in):
    setup(logged_in)
    with SessionLocal() as db:
        short(db, "shortsinen1", "Kodak y su error", [])
        short(db, "shortsinen2", "El día que Kodak lo perdió todo", ["otro"])
        assert coach.check_unlinked_shorts(db, NOW) == 2
        alerts = agenda.unsent_alerts(db, NOW)
        assert len(alerts) == 1  # un solo mensaje, no uno por Short
        text = alerts[0]["text"]
        assert text.startswith("2 Shorts tuyos no enlazan a «Kodak»")
        assert len(text) <= 200 and text.endswith("ignora esto)")
        assert coach.check_unlinked_shorts(db, NOW + timedelta(hours=5)) == 0  # ya avisados


def test_shorts_of_different_videos_are_grouped_too(logged_in):
    setup(logged_in)
    logged_in.post("/proyectos/nuevo", data=project_data(topic="Nokia", title="Nokia"))
    with SessionLocal() as db:
        db.get(Project, 2).status = "Publicado"
        db.add(StageResult(project_id=2, stage="shorts", data={"shorts": [{"title": "Nokia cae"}]}))
        db.add(Video(video_id="largonokia1", title="Nokia: la caída", published="2026-11-20",
                     project_id=2))  # fmt: skip
        db.commit()
        short(db, "shortsinen1", "Kodak y su error", [])
        short(db, "shortnokia1", "Nokia cae", [])
        assert coach.check_unlinked_shorts(db, NOW) == 2
        alerts = agenda.unsent_alerts(db, NOW)
        assert len(alerts) == 1
        assert alerts[0]["text"].startswith("2 Shorts tuyos no enlazan a su vídeo largo")


def test_grouped_text_with_long_titles_fits():
    pending = [("x" * 150, "K" * 150)] * 12
    text = coach._unlinked_text(pending)
    assert text.startswith("12 Shorts") and len(text) <= 200


def test_if_the_message_fails_the_shorts_are_said_next_time(logged_in, monkeypatch):
    import pytest

    setup(logged_in)
    real = agenda.add_reminder
    with SessionLocal() as db:
        short(db, "shortsinen1", "Kodak y su error", [])
        short(db, "shortsinen2", "El día que Kodak lo perdió todo", [])

        def broken(*args, **kwargs):
            raise RuntimeError("fallo")

        monkeypatch.setattr(agenda, "add_reminder", broken)
        with pytest.raises(RuntimeError):
            coach.check_unlinked_shorts(db, NOW)
        monkeypatch.setattr(agenda, "add_reminder", real)
        assert coach.check_unlinked_shorts(db, NOW) == 2  # no se perdieron
        assert "Mira cuáles en el control de calidad" in agenda.unsent_alerts(db, NOW)[0]["text"]
