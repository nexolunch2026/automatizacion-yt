"""Vídeo listo que se queda sin publicar: si un vídeo lleva más de 2 semanas terminado y
sin subir, el plan de la semana lo recuerda."""

from datetime import datetime, timedelta

from app import assistant, coach
from app.db import SessionLocal
from app.models import Project, StageResult, Video
from tests.test_projects import create_channel, project_data

NOW = datetime(2026, 12, 3, 9, 0)


def finished(db, project_id, days_ago):
    db.add(StageResult(project_id=project_id, stage="edit", data={"renders": {"final": {}}},
                       updated_at=NOW - timedelta(days=days_ago)))  # fmt: skip
    db.commit()


def test_old_ready_videos_are_remembered(logged_in):
    create_channel(logged_in)
    for topic in ("Kodak", "Nokia", "Polaroid"):
        logged_in.post("/proyectos/nuevo", data=project_data(topic=topic, title=topic))
    with SessionLocal() as db:
        finished(db, 1, 20)
        finished(db, 2, 30)
        finished(db, 3, 3)  # recién terminado: aún no
        stale = coach.stale_ready(db, NOW)
        assert [(p.title, d) for p, d in stale] == [("Nokia", 30), ("Kodak", 20)]
        lines = assistant._stale_ready_lines(db, NOW)
        assert lines == [
            "📦 «Nokia» lleva 30 días terminado y no consta en YouTube (y 1 vídeo más): "
            "súbelo esta semana (si ya está subido, enlázalo en Rendimiento)."
        ]
        db.add(Video(video_id="nokialargoo", title="Nokia", published="2026-12-01",
                     project_id=2))  # fmt: skip
        db.commit()
        assert [p.title for p, _ in coach.stale_ready(db, NOW)] == ["Kodak"]  # ya publicado
        db.get(Project, 1).status = "Programado"  # ya programado en YouTube Studio
        db.commit()
        assert coach.stale_ready(db, NOW) == []


def test_plan_shows_it_and_survives_errors(logged_in, monkeypatch):
    create_channel(logged_in)
    real = assistant._stale_ready_lines
    monkeypatch.setattr(assistant, "_stale_ready_lines", lambda db, now=None: ["📦 X"])
    with SessionLocal() as db:
        assert "📦 X" in assistant.week_plan_reply(db).text
    monkeypatch.setattr(assistant, "_stale_ready_lines", real)

    def boom(db, now=None):
        raise RuntimeError("fallo")

    monkeypatch.setattr(coach, "stale_ready", boom)
    with SessionLocal() as db:
        assert assistant._stale_ready_lines(db, NOW) == []
