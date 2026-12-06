"""Canal con vídeos sin enlazar: si hay vídeos en YouTube sin proyecto y un canal con
algún vídeo publicado no tiene ninguno enlazado, el plan de la semana explica cómo hacerlo."""

from datetime import datetime, timedelta

from app import assistant, coach
from app.db import SessionLocal
from app.models import Project, Video
from tests.test_bank_by_channel import two_channels
from tests.test_projects import create_channel, project_data

NOW = datetime(2026, 11, 30, 9, 0)


def add(db, vid, days_ago, project_id=None, title=None):
    day = (NOW - timedelta(days=days_ago)).strftime("%Y-%m-%d")
    db.add(Video(video_id=vid, title=title or vid, published=day, project_id=project_id))
    db.commit()


def publish(db, project_id):
    db.get(Project, project_id).status = "Publicado"
    db.commit()


def test_one_channel_with_only_loose_videos_gets_the_hint(logged_in):
    create_channel(logged_in)
    logged_in.post("/proyectos/nuevo", data=project_data(topic="Kodak"))
    with SessionLocal() as db:
        publish(db, 1)
        add(db, "sueltoaaaa1", 3)
        add(db, "sueltoaaaa2", 10)
        add(db, "cortoaaaaa1", 1, title="Kodak cae #shorts")  # un Short no cuenta
        assert coach.unlinked_hints(db, NOW) == {"Misterios": 2}
        lines = assistant._unlinked_lines(db, NOW)
        assert lines and "Hay 2 vídeos tuyos en YouTube sin enlazar" in lines[0]
        assert "pulsa «Guardar»" in lines[0]
        assert lines[0].endswith("no salen los avisos de los Shorts.")  # la racha sí sale
        # Al enlazar uno, el aviso se va.
        db.get(Video, "sueltoaaaa1").project_id = 1
        db.commit()
        assert coach.unlinked_hints(db, NOW) == {}
        assert assistant._unlinked_lines(db, NOW) == []


def test_nothing_is_said_without_loose_videos_or_published_projects(logged_in):
    create_channel(logged_in)
    logged_in.post("/proyectos/nuevo", data=project_data(topic="Kodak"))
    with SessionLocal() as db:
        assert coach.unlinked_hints(db, NOW) == {}  # sin vídeos
        add(db, "sueltoaaaa1", 3)
        assert coach.unlinked_hints(db, NOW) == {}  # el proyecto aún no está publicado
        publish(db, 1)
        add(db, "futuroaaaa1", -2)  # programado: aún no cuenta
        assert list(coach.unlinked_hints(db, NOW).values()) == [1]


def test_two_channels_only_the_one_without_links(logged_in):
    two_channels(logged_in)
    logged_in.post("/proyectos/nuevo", data=project_data(channel_id=1, topic="Kodak"))  # 1
    logged_in.post("/proyectos/nuevo", data=project_data(channel_id=2, topic="Bale"))  # 2
    with SessionLocal() as db:
        publish(db, 1)
        publish(db, 2)
        add(db, "marcaaaaaa1", 3, 1)
        add(db, "sueltoaaaa1", 5)
        assert coach.unlinked_hints(db, NOW) == {"ModoOffside": 1}
        line = assistant._unlinked_lines(db, NOW)[0]
        assert "Hay 1 vídeo tuyo en YouTube sin enlazar a su proyecto («ModoOffside» no " in line
        assert "no salen su racha ni sus avisos de Shorts." in line


def test_a_linked_short_is_enough(logged_in):
    create_channel(logged_in)
    logged_in.post("/proyectos/nuevo", data=project_data(topic="Kodak"))
    with SessionLocal() as db:
        publish(db, 1)
        add(db, "sueltoaaaa1", 3)
        add(db, "cortoaaaaa1", 1, 1, title="Kodak cae #shorts")
        assert coach.unlinked_hints(db, NOW) == {}


def test_the_hint_is_in_the_week_plan_and_errors_do_not_break_it(logged_in, monkeypatch):
    create_channel(logged_in)
    logged_in.post("/proyectos/nuevo", data=project_data(topic="Kodak"))
    with SessionLocal() as db:
        publish(db, 1)
        add(db, "sueltoaaaa1", 3)
        monkeypatch.setattr(
            coach, "unlinked_hints", lambda db, now=None: {"Anatomía De Una Marca": 1}
        )
        assert "sin enlazar a su proyecto" in assistant.week_plan_reply(db).text

        def broken(db, now=None):
            raise RuntimeError("fallo")

        monkeypatch.setattr(coach, "unlinked_hints", broken)
        text = assistant.week_plan_reply(db).text
        assert "Plan de la semana" in text and "sin enlazar a su proyecto" not in text
