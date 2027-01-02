"""Una idea del banco cuando no hay nada en marcha: el plan de la semana propone una historia
concreta del banco en vez de solo «empieza uno»."""

from datetime import datetime

from app import coach, ideas_bank, niche
from app.db import SessionLocal
from tests.test_projects import create_channel, project_data

MONDAY = datetime(2027, 1, 4, 9, 0)


def test_the_plan_names_the_first_story_not_done_yet(logged_in, monkeypatch):
    create_channel(logged_in)
    monkeypatch.setattr(niche, "is_brands", lambda name: True)
    first = ideas_bank.fresh_ideas([], limit=1)[0]["topic"]
    with SessionLocal() as db:
        plan = coach.weekly_plan(db, MONDAY)
    assert plan["long"] == (
        f"No hay ningún vídeo en marcha. Empieza hoy uno: «{first}» (o di «banco de ideas» "
        "para ver más)."
    )


def test_a_story_already_made_is_not_suggested(logged_in, monkeypatch):
    create_channel(logged_in)
    monkeypatch.setattr(niche, "is_brands", lambda name: True)
    first = ideas_bank.fresh_ideas([], limit=1)[0]["topic"]
    with SessionLocal() as db:
        assert coach.bank_suggestion(db) == f"«{first}»"
    # Publicado (no está a medias), pero ya hecho: el banco da otra.
    logged_in.post("/proyectos/nuevo", data=project_data(topic=first))
    with SessionLocal() as db:
        from app.models import Project

        db.get(Project, 1).status = "Publicado"
        db.commit()
        assert coach.bank_suggestion(db) not in (None, f"«{first}»")


def test_other_niches_or_an_error_keep_the_old_text(logged_in, monkeypatch):
    create_channel(logged_in)
    monkeypatch.setattr(niche, "is_brands", lambda name: False)
    with SessionLocal() as db:
        assert coach.bank_suggestion(db) is None
        assert "empieza uno hoy («banco de ideas»)" in coach.weekly_plan(db, MONDAY)["long"]

    def broken(done, region="", limit=5, favorite=""):
        raise RuntimeError("fallo")

    monkeypatch.setattr(niche, "is_brands", lambda name: True)
    monkeypatch.setattr(ideas_bank, "fresh_ideas", broken)
    with SessionLocal() as db:
        assert coach.bank_suggestion(db) is None
        assert "empieza uno hoy («banco de ideas»)" in coach.weekly_plan(db, MONDAY)["long"]


def test_two_empty_channels_get_different_stories(logged_in, monkeypatch):
    """Que los dos amigos no hagan el mismo documental: cada canal, una historia distinta,
    y ninguna que ya esté hecha en el otro canal."""
    create_channel(logged_in)
    create_channel(logged_in, "Segundo")
    monkeypatch.setattr(niche, "is_brands", lambda name: True)
    first = ideas_bank.fresh_ideas([], limit=1)[0]["topic"]
    with SessionLocal() as db:
        plans = [p["long"] for p in coach.channel_plans(db)]
    assert plans[0] == f"No hay ningún vídeo en marcha: empieza «{first}»"
    assert plans[1].startswith("No hay ningún vídeo en marcha: empieza «")
    assert first not in plans[1]  # otra distinta
    logged_in.post("/proyectos/nuevo", data=project_data(topic=first, channel_id=2))
    with SessionLocal() as db:
        from app.models import Project

        db.get(Project, 1).status = "Publicado"
        db.commit()
        plans = {p["channel"]: p["long"] for p in coach.channel_plans(db)}
    assert first not in plans["Misterios"]  # ya la hizo el otro canal


def test_a_video_making_itself_is_not_nothing(logged_in, monkeypatch):
    create_channel(logged_in)
    monkeypatch.setattr(niche, "is_brands", lambda name: True)
    logged_in.post("/proyectos/nuevo", data=project_data(topic="Kodak", title="Kodak: el error"))
    monkeypatch.setattr(coach, "project_step", lambda db, p: {"stage": None, "text": "…"})
    with SessionLocal() as db:
        text = coach.weekly_plan(db, MONDAY)["long"]
    assert text == "«Kodak: el error» se está haciendo solo: cuando termine, revísalo."


def test_a_story_with_quotes_inside_is_not_double_quoted(logged_in, monkeypatch):
    create_channel(logged_in)
    monkeypatch.setattr(niche, "is_brands", lambda name: True)
    quoted = {"topic": "Toys «R» Us: la juguetería", "format": "errores", "region": "Mundo"}
    monkeypatch.setattr(ideas_bank, "fresh_ideas", lambda done, limit=5: [quoted])
    with SessionLocal() as db:
        assert coach.bank_suggestion(db) == "Toys «R» Us: la juguetería"
