"""Recordar la etiqueta de IA al subir: si el vídeo listo para subir lleva imágenes de IA,
«¿Qué hago ahora?» recuerda marcar «Contenido alterado o sintético» en YouTube Studio."""

from app import assistant, coach, jobs
from app.db import SessionLocal
from app.models import Project
from tests.test_projects import create_channel, project_data

UPLOAD = {"stage": "upload", "text": "subirlo a YouTube (nota 90/100) 🚀"}


def two_projects(client):
    create_channel(client)
    client.post("/proyectos/nuevo", data=project_data(topic="Kodak", title="Kodak: el error"))
    client.post("/proyectos/nuevo", data=project_data(topic="Nokia", title="Nokia: la caída"))


def visuals(db, pid, *ai, final=True):
    items = {str(i): {"kind": "image", "ai": flag} for i, flag in enumerate(ai)}
    jobs._save_result(db, db.get(Project, pid), "visuals", {"items": items})
    if final:  # montado en su versión final: listo para subir
        renders = {"final": {"file": "video.mp4", "seconds": 600}}
        jobs._save_result(db, db.get(Project, pid), "edit", {"renders": renders, "last": "final"})
    db.commit()


def test_a_ready_video_with_ai_images_gets_the_reminder(logged_in, monkeypatch):
    two_projects(logged_in)
    monkeypatch.setattr(coach, "project_step", lambda db, project: UPLOAD)
    with SessionLocal() as db:
        visuals(db, 1, False, True)
        visuals(db, 2, True)
        text = assistant.next_step_replies(db)[0].text
    assert text.count("🏷️") == 1  # uno basta (el del primero de la lista)
    assert "🏷️ «Nokia: la caída» tiene imágenes de IA." in text
    assert "«Contenido alterado o sintético», marca «Sí» si alguna parece" in text


def test_no_reminder_without_ai_images_or_before_it_is_mounted(logged_in, monkeypatch):
    two_projects(logged_in)
    monkeypatch.setattr(coach, "project_step", lambda db, project: UPLOAD)
    with SessionLocal() as db:
        visuals(db, 1, False)
        visuals(db, 2, True, final=False)  # con IA, pero aún sin montar
        assert coach.has_ai_images(db, db.get(Project, 1)) is False
        assert coach.has_ai_images(db, db.get(Project, 2)) is True
        assert "🏷️" not in assistant.next_step_replies(db)[0].text


def test_it_shows_even_if_the_step_is_another_one(logged_in, monkeypatch):
    """Montado pero con la nota baja (o sin Shorts): también se puede subir ya."""
    two_projects(logged_in)
    review = {"stage": "review", "text": "revisar antes de subir (nota 80/100)"}
    monkeypatch.setattr(coach, "project_step", lambda db, project: review)
    with SessionLocal() as db:
        visuals(db, 1, True)
        assert "🏷️ «Kodak: el error» tiene imágenes de IA." in (
            assistant.next_step_replies(db)[0].text
        )


def test_flow_images_are_marked_as_ai():
    from app.stages_web import _flow_entry

    assert _flow_entry("escena.jpg")["ai"] is True


def test_a_scheduled_video_is_already_uploaded(logged_in, monkeypatch):
    two_projects(logged_in)
    monkeypatch.setattr(coach, "project_step", lambda db, project: UPLOAD)
    with SessionLocal() as db:
        visuals(db, 1, True)
        visuals(db, 2, True)
        for pid in (1, 2):
            db.get(Project, pid).status = "Programado"
        db.commit()
        assert "🏷️" not in assistant.next_step_replies(db)[0].text


def test_an_error_does_not_break_the_list(logged_in, monkeypatch):
    two_projects(logged_in)
    monkeypatch.setattr(coach, "project_step", lambda db, project: UPLOAD)

    def broken(db, project):
        raise RuntimeError("fallo")

    monkeypatch.setattr(coach, "has_ai_images", broken)
    with SessionLocal() as db:
        text = assistant.next_step_replies(db)[0].text
    assert "Qué hacer ahora" in text and "🏷️" not in text


def test_long_titles_are_cut():
    text = coach.ai_label_text("Kodak " * 30)
    assert "…» tiene imágenes de IA" in text
