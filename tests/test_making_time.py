"""Cuánto tardas en hacer un vídeo: el plan de la semana dice los días que sueles tardar
de crear el proyecto a publicarlo."""

from datetime import datetime, timedelta

from app import assistant, coach
from app.db import SessionLocal
from app.models import Project, Video
from tests.test_projects import create_channel, project_data

CREATED = datetime(2026, 11, 2, 12, 0)  # mediodía (UTC): el mismo día en cualquier huso


def projects(client, n):
    create_channel(client)
    for i in range(n):
        client.post("/proyectos/nuevo", data=project_data(topic=f"Marca {i}"))


def publish(db, pid, days_later, published=None, title=None):
    db.get(Project, pid).created_at = CREATED
    day = published or (CREATED + timedelta(days=days_later)).strftime("%Y-%m-%d")
    db.add(Video(video_id=f"video{pid:06d}", title=title or f"V{pid}", published=day,
                 project_id=pid))  # fmt: skip
    db.commit()


NOW = CREATED + timedelta(days=40)


def test_the_usual_time_is_the_median_of_the_last_videos(logged_in):
    projects(logged_in, 3)
    with SessionLocal() as db:
        publish(db, 1, 4)
        publish(db, 2, 6)
        publish(db, 3, 30)  # uno que se quedó parado no tuerce la media
        found = coach.making_time(db, NOW)
    assert found == {"days": 6, "count": 3}
    assert coach.making_time_text(found) == (
        "⏱️ De crear el proyecto a publicarlo sueles tardar 6 días (en tus últimos 3 vídeos "
        "largos). Para publicar el día que quieres, empieza cada vídeo al menos 6 días antes."
    )


def test_same_day_and_exact_times(logged_in):
    projects(logged_in, 3)
    with SessionLocal() as db:
        publish(db, 1, 0)
        publish(db, 2, 0, published=(CREATED + timedelta(hours=3)).strftime("%Y-%m-%dT%H:%M"))
        publish(db, 3, 1)
        found = coach.making_time(db, NOW)
    assert found["days"] == 0
    assert coach.making_time_text(found) == (
        "⏱️ Sueles publicar el vídeo largo el mismo día que creas el proyecto (en tus últimos 3)."
    )


def test_one_project_with_several_videos_counts_once_with_the_first(logged_in):
    projects(logged_in, 3)
    with SessionLocal() as db:
        publish(db, 1, 3)
        db.add(Video(video_id="resubida001", title="Otra", project_id=1,
                     published=(CREATED + timedelta(days=20)).strftime("%Y-%m-%d")))  # fmt: skip
        db.add(Video(video_id="resubida002", title="Otra 2", project_id=1,
                     published=(CREATED + timedelta(days=25)).strftime("%Y-%m-%d")))  # fmt: skip
        db.commit()
        assert coach.making_time(db, NOW) is None  # un solo proyecto no basta
        publish(db, 2, 5)
        publish(db, 3, 7)
        assert coach.making_time(db, NOW) == {"days": 5, "count": 3}


def test_old_videos_do_not_count(logged_in):
    projects(logged_in, 3)
    with SessionLocal() as db:
        for pid in (1, 2, 3):
            publish(db, pid, 5)
        assert coach.making_time(db, CREATED + timedelta(days=300)) is None


def test_too_few_shorts_and_impossible_dates_do_not_count(logged_in):
    projects(logged_in, 5)
    with SessionLocal() as db:
        publish(db, 1, 4)
        publish(db, 2, 5)
        publish(db, 3, 2, title="La caída #shorts")  # un Short
        publish(db, 4, -40)  # un vídeo viejo enlazado a un proyecto nuevo
        publish(db, 5, 3, published="pronto")  # sin fecha clara
        assert coach.making_time(db, NOW) is None  # solo quedan 2


def test_it_is_in_the_week_plan_and_errors_do_not_break_it(logged_in, monkeypatch):
    projects(logged_in, 3)
    with SessionLocal() as db:
        for pid in (1, 2, 3):
            publish(db, pid, 5)
        monkeypatch.setattr(coach, "MAKING_RECENT", timedelta(days=100000))  # fechas fijas
        assert "sueles tardar 5 días" in assistant.week_plan_reply(db).text

        def broken(db):
            raise RuntimeError("fallo")

        monkeypatch.setattr(coach, "making_time", broken)
        text = assistant.week_plan_reply(db).text
    assert "⏱️" not in text and "plan" in text.lower()
