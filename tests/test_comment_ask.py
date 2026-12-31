"""Pregunta final para comentarios: el control de calidad avisa (sin bajar la nota) si el
final del guion no hace ninguna pregunta al público."""

from app.pipeline.monetization import POINTS, WARN, review, summary_text
from tests.test_monetization import TEXT, project


def script_with_ending(*ending, kind="conclusion"):
    return {
        "title": "La caída de Kodak",
        "sections": [
            {"kind": "development", "title": "A",
             "paragraphs": [{"id": "0", "text": TEXT + " ¿Por qué?", "sources": [1]}]},
            {"kind": kind, "title": "Final",
             "paragraphs": [{"id": str(i + 1), "text": t, "sources": [1]}
                            for i, t in enumerate(ending)]},
        ],
    }  # fmt: skip


def check(qc):
    return next((c for c in qc["checks"] if c["key"] == "comment_ask"), None)


def test_an_ending_without_a_question_gets_a_tip_that_does_not_lower_the_score():
    qc = review(project(), {"script": script_with_ending("Kodak cerró su fábrica en 2012.")}, [])
    found = check(qc)
    assert found["status"] == WARN and found["info"] is True
    assert found["title"] == "El final no hace ninguna pregunta" and found["link"] == "guion"
    assert "«Guardar cambios»" in found["fix"] and "Rehacer escenas" not in found["fix"]
    scored = [c for c in qc["checks"] if c["key"] != "comment_ask"]
    assert qc["score"] == round(100 * sum(POINTS[c["status"]] for c in scored) / len(scored))


def test_a_question_at_the_end_is_enough():
    ending = script_with_ending("Kodak cerró en 2012.", "¿Y tú qué habrías hecho?", kind="cta")
    assert check(review(project(), {"script": ending}, [])) is None


def test_a_question_earlier_in_the_video_does_not_count():
    # La del desarrollo («¿Por qué?») no es la del final.
    qc = review(project(), {"script": script_with_ending("Fin de la historia.")}, [])
    assert check(qc) is not None


def test_without_ending_sections_the_last_one_is_read():
    ending = script_with_ending("¿Qué opinas?", kind="development")
    assert check(review(project(), {"script": ending}, [])) is None


def test_nothing_for_shorts_or_without_a_script():
    assert check(review(project("Short"), {"script": script_with_ending("Fin.")}, [])) is None
    assert check(review(project(), {}, [])) is None


def test_a_request_without_question_mark_or_a_rhetorical_conclusion():
    asked = script_with_ending("Cuéntame en los comentarios qué habrías hecho tú.", kind="cta")
    assert check(review(project(), {"script": asked}, [])) is None
    rhetorical = script_with_ending("¿Por qué cayó Kodak? Por miedo.")
    rhetorical["sections"].append(
        {"kind": "cta", "title": "Cierre",
         "paragraphs": [{"id": "9", "text": "Mira también el vídeo de Nokia.", "sources": []}]}
    )  # fmt: skip
    assert check(review(project(), {"script": rhetorical}, [])) is not None  # mira el cierre


def test_with_voice_it_says_to_redo_the_video():
    results = {"script": script_with_ending("Fin."), "voice": {"seconds": 600}}
    assert "«Rehacer escenas»" in check(review(project(), results, []))["fix"]


def test_it_goes_after_the_real_warnings_in_the_jarvis_summary():
    from app.pipeline.monetization import PENDING

    tip = {"status": WARN, "title": "Consejo", "fix": "", "info": True}
    real = {"status": PENDING, "title": "Falta la voz", "fix": ""}
    lines = summary_text({"score": 70, "verdict": "…", "checks": [tip, real]}).splitlines()
    assert lines[1:] == ["⏳ Falta la voz", "⚠️ Consejo"]
