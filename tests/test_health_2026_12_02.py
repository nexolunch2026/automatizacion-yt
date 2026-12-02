"""Revisión de salud del 2/12/2026.

1. Un Short ya avisado «sin enlace» se volvía a avisar si una lectura intermedia no traía
   su descripción (se olvidaba que ya se había avisado).
2. Si enlazar los vídeos con sus proyectos fallaba, los avisos que dependen de eso (vídeo
   sin publicar, Shorts sin enlace o sin subir) podían salir aunque fueran falsos."""

import json
from datetime import datetime, timedelta

from app import agenda, analytics, coach
from app.db import SessionLocal
from app.models import Video
from tests.test_unlinked_shorts import NOW, setup, short


def test_an_unknown_read_does_not_repeat_the_short_warning(logged_in, monkeypatch):
    setup(logged_in)
    with SessionLocal() as db:
        short(db, "shortsinenl", "Kodak y su error", [])
        assert coach.check_unlinked_shorts(db, NOW) == 1
        db.get(Video, "shortsinenl").links = None  # esta vez no se leyó la descripción
        db.commit()
        assert coach.check_unlinked_shorts(db, NOW + timedelta(hours=2)) == 0
        db.get(Video, "shortsinenl").links = json.dumps([])
        db.commit()
        assert coach.check_unlinked_shorts(db, NOW + timedelta(hours=4)) == 0  # no se repite
        assert len(agenda.unsent_alerts(db, NOW + timedelta(hours=4))) == 1


def test_if_linking_fails_the_dependent_warnings_wait(logged_in, monkeypatch):
    calls = []

    def boom(db):
        raise RuntimeError("base de datos bloqueada")

    monkeypatch.setattr(analytics, "fetch_videos", lambda db, handle=None: {"latest": []})
    monkeypatch.setattr(analytics, "link_projects", boom)
    for name in ("check_missed_publish", "check_unlinked_shorts", "check_forgotten_shorts"):
        monkeypatch.setattr(coach, name, lambda db, now, n=name: calls.append(n))
    with SessionLocal() as db:
        failed = analytics.run_extras(db, datetime(2026, 12, 3, 21, 0))
    assert calls == []  # sin enlazar no se sabe qué está publicado: no se avisa
    assert "enlazar los vídeos con sus proyectos" in failed
    assert "el aviso de vídeo sin publicar" in failed
