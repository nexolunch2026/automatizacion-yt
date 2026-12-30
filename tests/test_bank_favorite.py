"""Ideas del banco con tu mejor formato: la primera idea es del formato (estructura) que
más visitas le da al canal, marcada con ⭐."""

from app import assistant, best_day, ideas_bank, niche
from app.db import SessionLocal
from tests.test_projects import create_channel


def test_the_favorite_format_goes_first_and_the_rest_still_vary():
    ideas = ideas_bank.fresh_ideas([], limit=5, favorite="rivalidad")
    assert ideas[0]["format"] == "rivalidad"
    assert len({i["format"] for i in ideas}) == 5  # el resto sigue variando
    assert ideas_bank.fresh_ideas([], limit=5, favorite="") == ideas_bank.fresh_ideas([])
    assert ideas_bank.fresh_ideas([], limit=0, favorite="rivalidad") == []


def test_the_bank_marks_the_idea_with_the_best_format(logged_in, monkeypatch):
    create_channel(logged_in)
    monkeypatch.setattr(niche, "is_brands", lambda name: True)  # el banco fijo de marcas
    found = {"status": "best", "format": "Rivalidad", "text": "…"}
    monkeypatch.setattr(best_day, "format_advice", lambda db, channel_id=None: found)
    with SessionLocal() as db:
        text = assistant.bank_replies(db)[0].text
    first = text.split("\n\n")[1]
    assert first.startswith("1. ") and "(Rivalidad," in first and "⭐" in first
    assert text.count("⭐") == 2  # la idea y la explicación de abajo
    assert (
        "⭐ La 1 es de «Rivalidad», el formato que más visitas te da. El programa elige la "
        "estructura solo: si su guion sale con otra, pulsa «Volver a escribir» en Guion con "
        "«Rivalidad» en «Estructura»."
    ) in text


def test_no_clear_favorite_or_an_error_shows_the_bank_as_before(logged_in, monkeypatch):
    create_channel(logged_in)
    monkeypatch.setattr(niche, "is_brands", lambda name: True)  # el banco fijo de marcas
    monkeypatch.setattr(best_day, "format_advice", lambda db, channel_id=None: None)
    with SessionLocal() as db:
        plain = assistant.bank_replies(db)[0].text
    assert "⭐" not in plain

    def broken(db, channel_id=None):
        raise RuntimeError("fallo")

    monkeypatch.setattr(best_day, "format_advice", broken)
    with SessionLocal() as db:
        assert assistant.bank_replies(db)[0].text == plain


def test_a_structure_that_is_not_a_bank_format_is_ignored(logged_in, monkeypatch):
    create_channel(logged_in)
    monkeypatch.setattr(niche, "is_brands", lambda name: True)  # el banco fijo de marcas
    found = {"status": "best", "format": "Antes y después", "text": "…"}
    monkeypatch.setattr(best_day, "format_advice", lambda db, channel_id=None: found)
    with SessionLocal() as db:
        assert "⭐" not in assistant.bank_replies(db)[0].text


def test_format_advice_keeps_each_channel_apart(logged_in, monkeypatch):
    """Sin trucos en `format_advice`: con dos canales, pedirlo para uno no mira el otro, y
    sin canal mira todos (el último guion de otro canal no lo cambia)."""
    from app import analytics, jobs
    from app.models import Project
    from tests.test_best_length import row
    from tests.test_projects import project_data

    create_channel(logged_in)
    create_channel(logged_in, "Segundo")
    names = ["Cronológica"] * 3 + ["Investigación"] * 3
    for i in range(6):
        logged_in.post("/proyectos/nuevo", data=project_data(topic=f"Marca {i}"))
    logged_in.post("/proyectos/nuevo", data=project_data(topic="Otra", channel_id=2))
    with SessionLocal() as db:
        for pid, name in enumerate([*names, "Investigación"], 1):
            jobs._save_result(db, db.get(Project, pid), "script",
                              {"params": {"structure_info": {"name": name}}})  # fmt: skip
        db.commit()
    views = [900, 1000, 1100, 400, 500, 600]
    rows = [{**row(pid, v), "channel_id": 1} for pid, v in enumerate(views, 1)]
    monkeypatch.setattr(analytics, "video_rows", lambda db, now=None: rows)
    with SessionLocal() as db:
        everywhere = best_day.format_advice(db)
        first = best_day.format_advice(db, 1)
        second = best_day.format_advice(db, 2)
    assert everywhere["status"] == "best" and everywhere["format"] == "Cronológica"
    assert first["status"] == "best" and first["repeat"] is False  # el último del canal 1
    assert second["status"] == "few"


def test_no_star_right_after_using_that_structure(logged_in, monkeypatch):
    create_channel(logged_in)
    monkeypatch.setattr(niche, "is_brands", lambda name: True)
    found = {"status": "best", "format": "Rivalidad", "repeat": True, "text": "…"}
    monkeypatch.setattr(best_day, "format_advice", lambda db, channel_id=None: found)
    with SessionLocal() as db:
        assert "⭐" not in assistant.bank_replies(db)[0].text  # no dos seguidos


def test_the_sequel_never_takes_the_star(logged_in, monkeypatch):
    create_channel(logged_in)
    monkeypatch.setattr(niche, "is_brands", lambda name: True)
    sequel = {"topic": "Kodak: la segunda parte", "hook": "…", "brand": "kodak"}
    monkeypatch.setattr(assistant, "_sequel_idea", lambda db, channel, done: sequel)
    found = {"status": "best", "format": "Cronológica", "text": "…"}
    monkeypatch.setattr(best_day, "format_advice", lambda db, channel_id=None: found)
    with SessionLocal() as db:
        text = assistant.bank_replies(db)[0].text
    first = text.split("\n\n")[1]
    assert first.startswith("1. <b>Kodak: la segunda parte") and "⭐" not in first
    assert "⭐ La 1 " not in text
