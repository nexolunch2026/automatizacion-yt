"""Revisión de salud del 16 de diciembre de 2026."""

from datetime import datetime

from app import agenda, best_day
from app.db import SessionLocal
from tests.test_best_length import DURATIONS, row


def test_a_length_wins_even_if_the_others_got_zero_views():
    rows = [row(1, 100), row(2, 100), row(3, 100), row(4, 0), row(5, 0), row(6, 0)]
    found = best_day.best_length(rows, DURATIONS)
    assert found["status"] == "best" and found["length"] == "10–15 min"
    assert "y los de otras duraciones casi ninguna." in found["text"]


def test_add_auto_saves_once(logged_in, monkeypatch):
    saves = []
    real = agenda._save_reminders
    monkeypatch.setattr(
        agenda, "_save_reminders", lambda db, items: (saves.append(1), real(db, items))
    )
    with SessionLocal() as db:
        item = agenda.add_auto(db, "Aviso", datetime(2026, 12, 16, 12))
    assert len(saves) == 1 and item["auto"] is True
