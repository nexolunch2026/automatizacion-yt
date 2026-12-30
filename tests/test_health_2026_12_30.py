"""Revisión de salud del 30 de diciembre de 2026."""

import pytest

from app import ideas_bank
from app.pipeline.script import guess_format


def test_no_bank_story_is_mistaken_for_a_top_list():
    """«Tip-Top», «los 1.900 millones» o «las 239 pizzerías» no piden un vídeo de lista:
    antes salían como «Top / lista» (con cuenta atrás) aunque el banco dice otro formato."""
    wrong = [i["topic"] for i in ideas_bank.IDEAS if guess_format(i["topic"]) != "auto"]
    assert wrong == []


@pytest.mark.parametrize(
    "topic",
    ["las 10 marcas que más dinero perdieron", "top 5 quiebras", "Los 20 fracasos de Google"],
)
def test_real_lists_are_still_lists(topic):
    assert guess_format(topic) == "lista"


def test_the_length_fix_says_to_redo_the_scenes():
    """Sin «Rehacer escenas», el vídeo nuevo saldría con los subtítulos del texto viejo."""
    from app.pipeline.monetization import review
    from tests.test_length_match import check, montage
    from tests.test_monetization import project

    for seconds in (6 * 60 + 40, 25 * 60):
        found = check(review(project("10–15 min"), montage(seconds), []))
        assert "«Rehacer escenas»" in found["fix"]


def test_a_top_video_after_the_winner_does_not_count_as_repeating_it(logged_in, monkeypatch):
    """Si el último guion fue un Top (formato elegido al crear el proyecto), el anterior ya
    no es «el último»: no se puede decir «tu último guion ya la usó»."""
    from app import analytics, best_day, jobs
    from app.db import SessionLocal
    from app.models import Project
    from tests.test_best_length import row
    from tests.test_projects import create_channel, project_data

    create_channel(logged_in)
    for i in range(7):
        logged_in.post("/proyectos/nuevo", data=project_data(topic=f"Marca {i}"))
    names = ["Cronológica"] * 2 + ["Investigación"] * 3 + ["Cronológica"]
    with SessionLocal() as db:
        for pid, name in enumerate(names, 1):
            jobs._save_result(db, db.get(Project, pid), "script",
                              {"params": {"structure_info": {"name": name}}})  # fmt: skip
        top = {"structure": "formato_lista", "structure_info": {"name": "Top / lista"}}
        jobs._save_result(db, db.get(Project, 7), "script", {"params": top})
        db.commit()
    views = [900, 1000, 400, 500, 600, 1100]
    rows = [{**row(pid, v), "channel_id": 1} for pid, v in enumerate(views, 1)]
    monkeypatch.setattr(analytics, "video_rows", lambda db, now=None: rows)
    with SessionLocal() as db:
        found = best_day.format_advice(db)
    assert found["status"] == "best" and found["format"] == "Cronológica"
    assert found["repeat"] is False


def test_an_informative_warning_does_not_push_out_a_real_one():
    """El resumen de JARVIS enseña 5 avisos: el de la duración (que no baja la nota) no
    puede quitarle el sitio a uno que sí la baja."""
    from app.pipeline.monetization import WARN, summary_text

    def warn(title, info=False):
        found = {"status": WARN, "title": title, "fix": ""}
        return found | {"info": True} if info else found

    checks = [warn("a"), warn("Duración", info=True), warn("b"), warn("c"), warn("d")]
    qc = {"score": 80, "verdict": "…", "checks": [*checks, warn("El que cuenta")]}
    text = summary_text(qc)
    assert "El que cuenta" in text and "Duración" not in text
