"""Short que despega: si un Short reciente lleva el triple (o más) de lo normal en tus
Shorts a su edad, JARVIS propone hacer un vídeo largo de ese tema (una vez)."""

from datetime import timedelta

from app import agenda, analytics, coach
from app.db import SessionLocal
from app.models import Video
from app.settings_store import set_setting
from tests.test_slow_start import NOW, add_video


def setup(new_views=1200, hours=60, title="Kodak cae #shorts"):
    with SessionLocal() as db:
        for n, days in enumerate((10, 20, 30)):  # lo normal: 300 visitas a las 60 h
            start = NOW - timedelta(days=days)
            add_video(
                db,
                f"cortoviej{n}",
                start,
                [(0, 0), (48, 200), (72, 400)],
                title=f"Viejo {n} #shorts",
            )
        start = NOW - timedelta(hours=hours)
        add_video(db, "cortonuevo1", start, [(0, 0), (hours, new_views)], title=title)


def test_a_short_that_takes_off_is_said_once(logged_in):
    setup()
    with SessionLocal() as db:
        assert coach.check_breakout_short(db, NOW) is True
        alert = agenda.unsent_alerts(db, NOW)[0]
        assert alert["text"].startswith(
            "🚀 Tu Short «Kodak cae» va a ×4 de lo normal (1.200 visitas"
        )
        assert alert["text"].endswith("haz un vídeo largo sobre él o una segunda parte")
        assert coach.check_breakout_short(db, NOW + timedelta(hours=2)) is False  # una vez


def test_a_normal_short_or_a_long_video_says_nothing(logged_in):
    setup(new_views=400)
    with SessionLocal() as db:
        assert coach.check_breakout_short(db, NOW) is False
        video = db.get(Video, "cortonuevo1")
        video.title = "Kodak: el documental"  # un vídeo largo no cuenta como Short
        db.commit()
        assert coach.check_breakout_short(db, NOW) is False


def test_a_long_video_that_takes_off_is_not_a_short(logged_in):
    setup(title="Kodak: el documental")
    with SessionLocal() as db:
        assert coach.check_breakout_short(db, NOW) is False


def test_too_early_old_numbers_or_few_shorts_say_nothing(logged_in):
    setup(hours=10)
    with SessionLocal() as db:
        assert coach.check_breakout_short(db, NOW) is False
        assert coach.check_breakout_short(db, NOW + timedelta(days=2)) is False  # cifra vieja


def test_with_few_shorts_it_says_nothing(logged_in):
    setup()
    with SessionLocal() as db:
        for n in (1, 2):
            db.delete(db.get(Video, f"cortoviej{n}"))
        db.commit()
        assert coach.check_breakout_short(db, NOW) is False


def test_long_text_fits_and_bad_setting_does_not_break(logged_in):
    text = coach.breakout_text("T" * 120, 999999, {"ratio": 12.4, "hours": 300})
    assert len(text) <= 200 and text.endswith("segunda parte")
    setup()
    with SessionLocal() as db:
        set_setting(db, coach.BREAKOUT_KEY, '{"no": "lista"}')
        assert coach.check_breakout_short(db, NOW) is True


def test_if_the_reminder_fails_it_is_tried_again(logged_in, monkeypatch):
    import pytest

    setup()
    real = agenda.add_reminder
    with SessionLocal() as db:

        def broken(*args, **kwargs):
            raise RuntimeError("fallo")

        monkeypatch.setattr(agenda, "add_reminder", broken)
        with pytest.raises(RuntimeError):
            coach.check_breakout_short(db, NOW)
        monkeypatch.setattr(agenda, "add_reminder", real)
        assert coach.check_breakout_short(db, NOW) is True


def test_it_runs_after_reading_stats(logged_in, monkeypatch):
    calls = []
    monkeypatch.setattr(analytics, "fetch_videos", lambda db, handle=None: {"latest": []})
    monkeypatch.setattr(coach, "check_breakout_short", lambda db, now: calls.append(now))
    with SessionLocal() as db:
        analytics.refresh(db, NOW)
    assert calls == [NOW]


def test_a_tiny_short_is_not_celebrated(logged_in):
    setup(new_views=200)  # ×3 en un canal diminuto: muy pocas visitas para celebrar
    with SessionLocal() as db:
        for n in range(3):
            for stat in db.query(analytics.VideoStat).filter_by(video_id=f"cortoviej{n}"):
                stat.views = stat.views // 10
        db.commit()
        assert coach.check_breakout_short(db, NOW) is False


def test_link_dependent_extras_wait_if_linking_fails(logged_in, monkeypatch):
    def broken(db):
        raise RuntimeError("fallo")

    monkeypatch.setattr(analytics, "link_projects", broken)
    with SessionLocal() as db:
        failed = analytics.run_extras(db, NOW)
    assert "el aviso de Short que despega" in failed
    assert "el aviso de vídeo que arranca flojo" in failed
