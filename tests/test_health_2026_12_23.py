"""Revisión de salud del 23 de diciembre de 2026."""

from datetime import UTC, datetime, timedelta

from app import assistant, coach
from app.db import SessionLocal
from app.models import Project
from tests.test_projects import create_channel, project_data


def test_a_stalled_video_is_not_named_twice_in_the_week_plan(logged_in):
    create_channel(logged_in)
    logged_in.post("/proyectos/nuevo", data=project_data(topic="Kodak", title="Kodak: el error"))
    with SessionLocal() as db:
        db.get(Project, 1).created_at = datetime.now(UTC).replace(tzinfo=None) - timedelta(days=10)
        db.commit()
        text = assistant.week_plan_reply(db).text
    assert text.count("«Kodak: el error»") == 1  # ya sale en «Termina…»: no se repite


def test_the_most_watched_video_says_it_is_among_those_of_its_length(logged_in):
    """Se compara solo con los de su duración: un vídeo más corto puede verse más entero,
    así que el texto no puede decir «el que más se ve» a secas."""
    from app.models import Video, VideoStat

    create_channel(logged_in)
    for i in range(6):
        logged_in.post("/proyectos/nuevo", data=project_data(topic=f"Marca {i}"))
    now = datetime.now()
    with SessionLocal() as db:
        watched = [60, 45, 45, 76, 75, 74]  # los 3 últimos, cortos y más vistos
        for i, value in enumerate(watched):
            db.get(Project, i + 1).duration = "10–15 min" if i < 3 else "3–5 min"
            vid = f"video{i:06d}"
            db.add(
                Video(
                    video_id=vid,
                    title=f"V{i}",
                    published="2026-12-01",
                    retention=value,
                    project_id=i + 1,
                )
            )
            db.add(VideoStat(video_id=vid, taken_at=now, views=500))
        db.commit()
        found = coach.best_watched(db)
        text = coach.best_watched_text(found)
    assert found["title"] == "V0"
    assert text.startswith("🎬 Entre tus vídeos de 10–15 min, el que más se ve entero: «V0»")


def test_video_figures_are_read_in_one_query(logged_in):
    """El plan de la semana pide las cifras de los vídeos varias veces: no puede hacer una
    consulta por vídeo (con meses de cifras tardaba varios segundos)."""
    from sqlalchemy import event

    from app import analytics
    from app.db import engine
    from app.models import Video, VideoStat

    now = datetime.now()
    with SessionLocal() as db:
        for i in range(5):
            vid = f"video{i:06d}"
            db.add(Video(video_id=vid, title=f"V{i}", published="2026-12-01"))
            db.add(VideoStat(video_id=vid, taken_at=now - timedelta(days=1), views=10))
            db.add(VideoStat(video_id=vid, taken_at=now, views=20 + i))
        db.commit()
        queries = []

        def count(conn, cursor, statement, *args):
            if "FROM video_stats" in statement:
                queries.append(statement)

        event.listen(engine, "before_cursor_execute", count)
        try:
            rows = analytics.video_rows(db, now)
        finally:
            event.remove(engine, "before_cursor_execute", count)
    assert len(rows) == 5 and {r["views"] for r in rows} == {20, 21, 22, 23, 24}
    assert len(queries) == 1
