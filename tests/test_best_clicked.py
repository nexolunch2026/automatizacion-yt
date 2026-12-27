"""El título que más clics trae: el plan de la semana dice qué vídeo tiene el mayor % de
clics en la miniatura (CTR de YouTube Studio), si destaca sobre los demás."""

from datetime import datetime, timedelta

from app import assistant, coach
from app.db import SessionLocal
from app.models import Video, VideoStat
from tests.test_projects import create_channel, project_data

NOW = datetime.now()


def add(db, vid, days_ago, ctr, title=None, project_id=1):
    day = (NOW - timedelta(days=days_ago)).strftime("%Y-%m-%d")
    db.add(Video(video_id=vid, title=title or vid, published=day, ctr=ctr,
                 project_id=project_id))  # fmt: skip
    db.add(VideoStat(video_id=vid, taken_at=NOW - timedelta(hours=1), views=500))
    db.commit()


def one_project(client):
    create_channel(client)
    client.post("/proyectos/nuevo", data=project_data(topic="Kodak"))


def test_the_most_clicked_video_is_named(logged_in):
    one_project(logged_in)
    with SessionLocal() as db:
        add(db, "kodakaaaaa1", 8, 7.2, "Kodak: el error")
        add(db, "nokiaaaaaa1", 12, 4.1)
        add(db, "blackberry1", 19, 3.9)
        found = coach.best_clicked(db)
    assert found["title"] == "Kodak: el error" and found["value"] == 7.2
    assert coach.best_clicked_text(found) == (
        "🖱️ Tu título y miniatura con más clics: «Kodak: el error» (7,2 % de clics; la media "
        "de tus otros vídeos, 4 %). Haz el próximo título y su miniatura de la misma forma."
    )


def test_small_differences_say_nothing(logged_in):
    one_project(logged_in)
    with SessionLocal() as db:
        add(db, "kodakaaaaa1", 8, 5.0)  # +25 %: no llega al 30 %
        add(db, "nokiaaaaaa1", 12, 4.0)
        add(db, "blackberry1", 19, 4.0)
        assert coach.best_clicked(db) is None
    with SessionLocal() as db:
        for vid, ctr in (("kodakaaaaa1", 2.8), ("nokiaaaaaa1", 2.0), ("blackberry1", 2.0)):
            db.get(Video, vid).ctr = ctr  # +40 %, pero menos de 1 punto
        db.commit()
        assert coach.best_clicked(db) is None


def test_low_real_ctrs_count_and_zero_is_missing(logged_in):
    one_project(logged_in)
    with SessionLocal() as db:
        add(db, "kodakaaaaa1", 8, 3.0)
        add(db, "nokiaaaaaa1", 12, 0.9)  # un CTR bajo de verdad (no es un error)
        add(db, "blackberry1", 19, 1.0)
        add(db, "polaroidaa1", 26, 0)  # 0 %: no se apuntó
        found = coach.best_clicked(db)
    assert found["value"] == 3.0 and found["count"] == 3


def test_a_typo_a_low_ctr_or_a_new_video_is_not_praised(logged_in):
    one_project(logged_in)
    with SessionLocal() as db:
        add(db, "kodakaaaaa1", 8, 72)  # «7,2» mal escrito: no cuenta
        add(db, "nokiaaaaaa1", 12, 4.1)
        add(db, "blackberry1", 19, 3.9)
        add(db, "polaroidaa1", 26, 4.0)
        assert coach.best_clicked(db) is None
        db.get(Video, "kodakaaaaa1").ctr = 9.0
        db.get(Video, "kodakaaaaa1").published = (NOW - timedelta(days=2)).strftime("%Y-%m-%d")
        db.commit()
        assert coach.best_clicked(db) is None  # de hace 2 días: el CTR aún baila
    with SessionLocal() as db:
        for vid, ctr in (("nokiaaaaaa1", 2.5), ("blackberry1", 1.0), ("polaroidaa1", 1.2)):
            db.get(Video, vid).ctr = ctr
        db.commit()
        assert coach.best_clicked(db) is None  # 2,5 % destaca, pero es bajo: no se copia


def test_too_few_videos_say_nothing(logged_in):
    one_project(logged_in)
    with SessionLocal() as db:
        add(db, "kodakaaaaa1", 8, 9.0)
        add(db, "nokiaaaaaa1", 12, 3.0)
        assert coach.best_clicked(db) is None


def test_it_is_in_the_week_plan_and_errors_do_not_break_it(logged_in, monkeypatch):
    one_project(logged_in)
    with SessionLocal() as db:
        add(db, "kodakaaaaa1", 8, 7.2, "Kodak: el error")
        add(db, "nokiaaaaaa1", 12, 4.1)
        add(db, "blackberry1", 19, 3.9)
        assert "🖱️ Tu título y miniatura con más clics" in assistant.week_plan_reply(db).text

        def broken(db):
            raise RuntimeError("fallo")

        monkeypatch.setattr(coach, "best_clicked", broken)
        text = assistant.week_plan_reply(db).text
    assert "🖱️" not in text and "plan" in text.lower()


def test_the_same_video_as_the_best_hook_is_not_named_again(logged_in):
    one_project(logged_in)
    with SessionLocal() as db:
        add(db, "kodakaaaaa1", 8, 7.2, "Kodak: el error")
        add(db, "nokiaaaaaa1", 12, 4.1)
        add(db, "blackberry1", 19, 3.9)
        for vid, hook in (("kodakaaaaa1", 80), ("nokiaaaaaa1", 60), ("blackberry1", 61)):
            db.get(Video, vid).retention_30s = hook
        db.commit()
        text = assistant.week_plan_reply(db).text
    assert text.count("«Kodak: el error»") == 1
    assert "🖱️ Y el del mejor gancho es también el que más clics trae (7,2 %)" in text
