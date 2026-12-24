"""Duración real distinta de la elegida: el control de calidad avisa si el vídeo montado
dura mucho más o menos que la duración elegida al crear el proyecto."""

from app.pipeline.monetization import POINTS, WARN, fitting_duration, length_range, review
from tests.test_monetization import project


def montage(seconds):
    return {"edit": {"renders": {"final": {"seconds": seconds}}, "last": "final"}}


def check(qc):
    return next((c for c in qc["checks"] if c["key"] == "length_match"), None)


def test_ranges_and_the_duration_a_video_fits_in():
    assert length_range("10–15 min") == (600, 900)
    assert length_range("3-5 min") == (180, 300)
    assert length_range("Short") is None and length_range("") is None
    assert fitting_duration(400) == "5–10 min"
    assert fitting_duration(1000) == "15–30 min"
    assert fitting_duration(60) is None  # menos de 3 minutos: en ninguna


def test_a_video_within_the_chosen_length_adds_nothing():
    # Ni dentro del rango ni un poco por debajo o por encima (±20 %): no cambia la nota.
    for minutes in (13, 8.5, 17):
        assert check(review(project("10–15 min"), montage(minutes * 60), [])) is None


def test_a_much_shorter_video_warns_and_says_to_lengthen_the_script():
    qc = review(project("10–15 min"), montage(6 * 60 + 40), [])
    found = check(qc)
    assert found["status"] == WARN
    assert found["title"] == "Es mucho más corto de lo elegido"
    assert found["detail"].startswith(
        "El vídeo montado dura 6:40 (es más bien de «5–10 min») y elegiste «10–15 min»."
    )
    assert found["fix"].startswith("Alarga el guion")
    # No contradice al aviso de los anuncios a mitad del vídeo (que pide 10–15 min).
    midroll = next(c for c in qc["checks"] if c["key"] == "midroll")
    assert "«10–15 min»" in midroll["fix"] and "«5–10 min»" not in found["fix"]


def test_a_much_longer_video_warns_and_says_to_trim():
    found = check(review(project("5–10 min"), montage(16 * 60), []))
    assert found["status"] == WARN and found["title"] == "Es mucho más largo de lo elegido"
    assert "(es más bien de «15–30 min»)" in found["detail"]
    assert found["fix"].startswith("Recorta el guion")


def test_a_video_shorter_than_any_length_still_warns():
    found = check(review(project("10–15 min"), montage(90), []))
    assert found["status"] == WARN
    assert found["detail"].startswith("El vídeo montado dura 1:30 y elegiste")


def test_nothing_is_said_before_the_montage_or_for_a_short():
    # Sin montar: la duración es una estimación (voz o guion), no se compara.
    results = {"voice": {"seconds": 200}}
    assert check(review(project("10–15 min"), results, [])) is None
    assert check(review(project("Short"), montage(50), [])) is None


def test_the_warning_does_not_lower_the_score():
    """Es informativo: un vídeo terminado sigue «listo para subir» aunque dure distinto."""
    qc = review(project("10–15 min"), montage(6 * 60 + 40), [])
    assert check(qc)["info"] is True
    scored = [c for c in qc["checks"] if c["key"] != "length_match"]
    assert qc["score"] == round(100 * sum(POINTS[c["status"]] for c in scored) / len(scored))
