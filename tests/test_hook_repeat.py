"""Gancho repetido: el control de calidad avisa si la primera frase del guion se parece
mucho al principio de otro vídeo del canal."""

from app import jobs
from app.db import SessionLocal
from app.models import Project
from app.pipeline.monetization import WARN, project_review, review
from tests.test_monetization import project, script
from tests.test_projects import create_channel, project_data

KODAK = "En 1998, Kodak valía 30.000 millones de dólares y diez años después estaba en la ruina."
NOKIA = "En 2007, Nokia valía 150.000 millones de dólares y cinco años después estaba en la ruina."
OTHER = "Blockbuster rechazó comprar Netflix por 50 millones de dólares en el año 2000."


def check(qc):
    return next((c for c in qc["checks"] if c["key"] == "hook_repeat"), None)


def test_a_hook_with_the_same_template_warns():
    qc = review(project(), {"script": script(NOKIA + " Nadie lo vio venir.")}, [],
                other_hooks=[("Blockbuster", OTHER), ("Kodak: el error", KODAK)])  # fmt: skip
    found = check(qc)
    assert found["status"] == WARN
    assert found["detail"].startswith(
        f"La primera frase se parece mucho a la de «Kodak: el error»: «{KODAK}»."
    )
    assert found["fix"].startswith("Cambia la primera frase")


def test_different_or_very_short_hooks_add_nothing():
    assert (
        check(review(project(), {"script": script(OTHER)}, [], other_hooks=[("K", KODAK)])) is None
    )
    short = script("¿Qué pasó con Nokia?")
    assert (
        check(review(project(), {"script": short}, [], other_hooks=[("N", "¿Qué pasó con Kodak?")]))
        is None
    )
    assert check(review(project(), {}, [], other_hooks=[("K", KODAK)])) is None  # sin guion


def test_the_check_reads_the_other_videos_of_the_channel(logged_in):
    create_channel(logged_in)
    logged_in.post("/proyectos/nuevo", data=project_data(topic="Kodak", title="Kodak: el error"))
    logged_in.post("/proyectos/nuevo", data=project_data(topic="Nokia", title="Nokia: la caída"))
    with SessionLocal() as db:
        jobs._save_result(db, db.get(Project, 1), "script", script(KODAK))
        jobs._save_result(db, db.get(Project, 2), "script", script(NOKIA))
        db.commit()
        found = check(project_review(db, db.get(Project, 2)))
        older = check(project_review(db, db.get(Project, 1)))
    assert found and "«Kodak: el error»" in found["detail"]
    assert older is None  # el vídeo anterior no se toca por un borrador nuevo


def test_a_redo_of_the_same_topic_does_not_count(logged_in):
    create_channel(logged_in)
    logged_in.post("/proyectos/nuevo", data=project_data(topic="Kodak", title="Kodak: el error"))
    logged_in.post("/proyectos/nuevo", data=project_data(topic="Kodak", title="Kodak (otra vez)"))
    with SessionLocal() as db:
        jobs._save_result(db, db.get(Project, 1), "script", script(KODAK))
        jobs._save_result(db, db.get(Project, 2), "script", script(NOKIA))
        db.commit()
        assert check(project_review(db, db.get(Project, 2))) is None
