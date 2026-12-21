"""Proyecto parado: si un vídeo a medias lleva una semana sin tocarse, el plan de la
semana lo recuerda con el paso que le falta."""

from datetime import datetime, timedelta

from sqlalchemy import select

from app import assistant, coach
from app.db import SessionLocal
from app.models import Project, StageResult
from tests.test_projects import create_channel, project_data

NOW = datetime(2026, 12, 21, 9, 0)  # en UTC, como la base de datos


def new_project(client, db, title, days_ago):
    client.post("/proyectos/nuevo", data=project_data(topic=title, title=title))
    project = db.scalars(select(Project).order_by(Project.id.desc())).first()
    project.created_at = NOW - timedelta(days=days_ago)
    db.commit()
    return project


def test_an_old_untouched_project_is_listed(logged_in):
    create_channel(logged_in)
    with SessionLocal() as db:
        old = new_project(logged_in, db, "Kodak", 10)
        new_project(logged_in, db, "Nokia", 2)  # reciente: no está parado
        found = coach.stalled_projects(db, NOW)
        assert [(p.id, days) for p, _step, days in found] == [(old.id, 10)]
        assert found[0][1]  # el paso que le falta


def test_recent_work_on_a_stage_counts_as_touched(logged_in):
    create_channel(logged_in)
    with SessionLocal() as db:
        project = new_project(logged_in, db, "Kodak", 30)
        result = StageResult(project_id=project.id, stage="research", data={"ok": True})
        db.add(result)
        db.commit()
        result.updated_at = NOW - timedelta(days=1)
        db.commit()
        assert coach.stalled_projects(db, NOW) == []


def test_very_old_or_finished_projects_are_left_alone(logged_in, monkeypatch):
    create_channel(logged_in)
    with SessionLocal() as db:
        new_project(logged_in, db, "Kodak", 90)  # dos meses largos: aparcado a propósito
        assert coach.stalled_projects(db, NOW) == []
        project = new_project(logged_in, db, "Nokia", 10)
        monkeypatch.setattr(coach, "ready_to_upload", lambda db: [project])
        assert coach.stalled_projects(db, NOW) == []  # terminado: lo avisa «📦»


def test_published_or_scheduled_are_not_stalled(logged_in):
    create_channel(logged_in)
    with SessionLocal() as db:
        project = new_project(logged_in, db, "Kodak", 30)
        project.status = "Programado"
        db.commit()
        assert coach.stalled_projects(db, NOW) == []
        project.status = "Publicado"
        db.commit()
        assert coach.stalled_projects(db, NOW) == []


def test_it_is_in_the_week_plan_and_errors_do_not_break_it(logged_in, monkeypatch):
    create_channel(logged_in)
    with SessionLocal() as db:
        new_project(logged_in, db, "Kodak", 10)
        new_project(logged_in, db, "Nokia", 12)
        lines = assistant._stalled_lines(db, NOW)
        assert lines[0].startswith("⏸️ «Nokia» lleva 12 días sin avanzar (y 1 vídeo más).")
        assert "Le falta:" in lines[0]

        def broken(db, now=None):
            raise RuntimeError("fallo")

        monkeypatch.setattr(coach, "stalled_projects", broken)
        text = assistant.week_plan_reply(db).text
        assert "Plan de la semana" in text and "⏸️" not in text
