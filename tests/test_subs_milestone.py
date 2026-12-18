"""Hito de suscriptores cerca: el resumen del domingo dice cuántos faltan para el siguiente
número redondo, si queda poco."""

import json

from app import assistant, weekly_summary
from app.db import SessionLocal
from app.settings_store import set_setting
from tests.test_assistant import ai  # noqa: F401
from tests.test_weekly_summary import SUNDAY, linked, two_weeks


def test_near_and_far():
    near = weekly_summary.near_milestone(988, 5)
    assert near == {"goal": 1000, "missing": 12, "weeks": 3, "approx": False}
    assert weekly_summary.milestone_text(near) == (
        "🎯 Te faltan 12 para 1.000 suscriptores (a este ritmo, unas 3 semanas)."
    )
    assert weekly_summary.near_milestone(600, 2) is None  # faltan 400: lejos
    assert weekly_summary.near_milestone(600, 200)["weeks"] == 2  # lejos, pero va rápido
    assert weekly_summary.near_milestone(None, 5) is None


def test_texts_without_pace_and_singular():
    near = weekly_summary.near_milestone(99, 0)
    assert near == {"goal": 100, "missing": 1, "weeks": None, "approx": False}
    assert weekly_summary.milestone_text(near) == (
        "🎯 Te falta 1 para 100 suscriptores. Pide en tus vídeos que se suscriban."
    )
    soon = weekly_summary.milestone_text({"goal": 500, "missing": 3, "weeks": 1})
    assert soon.endswith("(a este ritmo, la semana que viene).")
    assert weekly_summary.near_milestone(200_000, 10) is None  # por encima del último


def test_rounded_counts_above_a_thousand_say_about():
    near = weekly_summary.near_milestone(2400, 100)
    assert near["approx"] is True
    assert weekly_summary.milestone_text(near) == (
        "🎯 Estás cerca de 2.500 suscriptores (faltan unos 100)."
    )


def test_sunday_summary_shows_it(logged_in, ai):  # noqa: F811
    with SessionLocal() as db:
        two_weeks(db)
        set_setting(db, "subs_history", json.dumps([["2026-10-04", 230], ["2026-10-11", 240]]))
        linked(db)
        text = assistant.sunday_summary(db, SUNDAY)[0].text
    assert "🎯 Te faltan 10 para 250 suscriptores (a este ritmo, la semana que viene)." in text


def test_a_failure_leaves_the_summary(logged_in, ai, monkeypatch):  # noqa: F811
    def boom(subs, gain):
        raise RuntimeError("fallo")

    monkeypatch.setattr(weekly_summary, "near_milestone", boom)
    with SessionLocal() as db:
        two_weeks(db)
        linked(db)
        text = assistant.sunday_summary(db, SUNDAY)[0].text
    assert "Resumen de la semana" in text and "🎯" not in text
