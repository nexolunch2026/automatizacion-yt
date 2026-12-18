"""RESUMEN DEL DOMINGO: cómo fue la semana del canal, en un mensaje.

Sin IA ni internet: usa las fotos de visitas que el programa ya guarda de cada vídeo
(Rendimiento) y el historial de suscriptores. Compara los últimos 7 días con los 7
anteriores, dice qué vídeo tiró más y da un consejo sencillo para la semana siguiente.
"""

import json
import logging
import re
from datetime import datetime, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Channel, Project, Video, VideoStat
from app.settings_store import get_setting

log = logging.getLogger(__name__)
WEEK = timedelta(days=7)


def _snapshots(
    db: Session, now: datetime, since: datetime | None = None
) -> dict[str, list[tuple[datetime, int]]]:
    """Las fotos de visitas de cada vídeo desde `since` (si no, las de las últimas 5
    semanas), de la más vieja a la más nueva."""
    since = since if since is not None else now - 5 * WEEK
    found: dict[str, list[tuple[datetime, int]]] = {}
    rows = db.execute(  # solo las columnas que hacen falta (un año son muchas fotos)
        select(VideoStat.video_id, VideoStat.taken_at, VideoStat.views)
        .where(VideoStat.taken_at <= now, VideoStat.taken_at >= since)
        .order_by(VideoStat.taken_at)
    )
    for video_id, taken_at, views in rows:
        found.setdefault(video_id, []).append((taken_at, views or 0))
    return found


def _at(shots: list[tuple[datetime, int]], moment: datetime) -> int | None:
    before = [views for taken, views in shots if taken <= moment]
    return before[-1] if before else None


def _gain(shots, start: datetime, end: datetime, published: str) -> int:
    """Visitas ganadas entre dos momentos. Si el vídeo empezó a seguirse después de
    `start`, cuenta desde su primera foto (salvo que se publicara en ese tramo); un vídeo
    borrado o sin foto nueva no resta."""
    last = _at(shots, end)
    if last is None:
        return 0
    base = _at(shots, start)
    if base is None:
        base = 0 if published and published >= start.strftime("%Y-%m-%d") else shots[0][1]
    return max(0, last - base)


def _subs_at(db: Session, moment: datetime) -> int | None:
    """Suscriptores apuntados ese día o hasta 3 días antes (si no, no se sabe)."""
    day, oldest = moment.strftime("%Y-%m-%d"), (moment - timedelta(days=3)).strftime("%Y-%m-%d")
    try:
        history = json.loads(get_setting(db, "subs_history") or "[]")
        before = [int(subs) for date, subs in history if oldest <= str(date) <= day]
    except (ValueError, TypeError):
        return None
    return before[-1] if before else None


def by_channel(db: Session, gains: dict[str, int]) -> list[dict]:
    """Con más de un canal: las visitas de la semana de cada uno y su vídeo que más tiró.
    Solo cuentan los vídeos enlazados a un proyecto (los demás no se sabe de qué canal son)."""
    channels = list(db.scalars(select(Channel).order_by(Channel.id)))
    if len(channels) < 2:
        return []
    channel_of = {p.id: p.channel_id for p in db.scalars(select(Project))}
    videos = {v.video_id: v for v in db.scalars(select(Video))}
    rows = []
    for channel in channels:
        mine = {
            vid: gain
            for vid, gain in gains.items()
            if vid in videos and channel_of.get(videos[vid].project_id) == channel.id
        }
        best = max(mine, key=mine.get) if mine else None
        rows.append(
            {
                "name": channel.name,
                "views": sum(mine.values()),
                "best": videos[best].title if best and mine[best] > 0 else None,
            }
        )
    unknown = sum(gains.values()) - sum(r["views"] for r in rows)
    if unknown > 0:  # vídeos sin proyecto: no se sabe su canal, pero sus visitas cuentan
        rows.append({"name": "Sin saber el canal", "views": unknown, "best": None})
    return rows


def _by_channel_safe(db: Session, gains: dict[str, int]) -> list[dict]:
    """El reparto por canal es un extra: si falla, el resumen sale igual (sin él)."""
    try:
        return by_channel(db, gains)
    except Exception:  # noqa: BLE001
        log.exception("No se pudo repartir el resumen de la semana por canal")
        return []


def best_short(db: Session, gains: dict[str, int]) -> dict | None:
    """El Short que más visitas sumó en la semana (para saber qué tipo de Short repetir).
    Si el vídeo está enlazado a un proyecto, su proyecto dice si es un Short (duración
    «Short»); si no, se reconoce por «#shorts» en el título o por el título que le puso el
    programa (como en el mejor día de los Shorts)."""
    from app.models import Project
    from app.pipeline.end_screen import _is_short_title, _short_titles

    titles = _short_titles(db)
    short_projects = {p.id for p in db.scalars(select(Project).where(Project.duration == "Short"))}
    best = None
    for video in db.scalars(select(Video)):
        views = gains.get(video.video_id, 0)
        title = video.title or ""
        if views <= 0 or not title:
            continue
        if video.project_id is not None:
            is_short = video.project_id in short_projects
        else:
            is_short = bool(
                re.search(r"#shorts?\b", title.lower()) or _is_short_title(title, titles)
            )
        if is_short and (best is None or views > best["views"]):
            best = {"title": title, "views": views}
    return best


def _best_short_safe(db: Session, gains: dict[str, int]) -> dict | None:
    try:
        return best_short(db, gains)
    except Exception:  # noqa: BLE001 — un extra del resumen: sin él, sale igual
        log.exception("No se pudo saber qué Short fue mejor esta semana")
        return None


def summary(db: Session, now: datetime) -> dict | None:
    """Las cifras de la semana. None si aún no hay dos semanas de datos para comparar."""
    oldest = db.scalar(select(VideoStat.taken_at).order_by(VideoStat.taken_at).limit(1))
    newest = db.scalar(select(VideoStat.taken_at).order_by(VideoStat.taken_at.desc()).limit(1))
    if oldest is None or oldest > now - 2 * WEEK + timedelta(days=1):
        return None
    if newest < now - timedelta(days=2):  # las cifras no se actualizan: no hay qué contar
        return None
    shots = _snapshots(db, now)
    published = {v.video_id: v.published or "" for v in db.scalars(select(Video))}
    gains = {vid: _gain(seq, now - WEEK, now, published.get(vid, "")) for vid, seq in shots.items()}
    this_week = sum(gains.values())
    last_week = sum(
        _gain(seq, now - 2 * WEEK, now - WEEK, published.get(vid, "")) for vid, seq in shots.items()
    )
    best_id = max(gains, key=gains.get) if gains else None
    best = db.get(Video, best_id) if best_id and gains[best_id] > 0 else None
    subs_now = _subs_at(db, now)
    subs_before = _subs_at(db, now - WEEK)
    return {
        "channels": _by_channel_safe(db, gains),
        "views": this_week,
        "previous": last_week,
        "best": {"title": best.title, "views": gains[best_id]} if best else None,
        "best_short": _best_short_safe(db, gains),
        "subs": subs_now,
        "new_subs": subs_now - subs_before
        if subs_now is not None and subs_before is not None
        else None,
    }


def tip(data: dict) -> str:
    if data["views"] < data["previous"]:
        return (
            "La semana bajó: sube un Short con el momento más fuerte de tu mejor vídeo y "
            "que invite a verlo entero."
        )
    if data["best"]:
        return f"Lo que más tiró fue «{data['best']['title']}»: el próximo, de ese estilo."
    return "Publica tu vídeo de la semana el día de siempre: la constancia también cuenta."


DROP_SHARE = 0.4  # avisa si la semana lleva un 40 % menos de visitas que la anterior
DROP_MIN = 100  # y la anterior tuvo al menos estas (con menos, cualquier cosa es «bajón»)
DROP_KEY = "views_drop_week"  # la semana (ISO) en que ya se avisó


def _drop_numbers(db: Session, now: datetime) -> tuple[int, int] | None:
    """Visitas de los últimos 7 días y de los 7 anteriores. Solo cuentan los vídeos
    publicados hace más de 2 semanas (uno nuevo baja solo tras su primera semana: eso no
    es un bajón) y que tienen fotos justo en las tres fechas que se comparan: hoy (de
    hace menos de 12 h), hace 7 y hace 14 días (de ese día). Así un PC apagado, un canal
    que no se pudo leer o un vídeo que ya no sale en la lista no parecen un bajón.
    None si no queda ningún vídeo con el que comparar."""
    from app.analytics import published_local

    old = set()
    for video in db.scalars(select(Video)):
        published = published_local(video.published or "")
        if published is not None and published <= now - 2 * WEEK:
            old.add(video.video_id)
    windows = (
        (now - timedelta(hours=12), now),
        (now - WEEK - timedelta(days=1), now - WEEK),
        (now - 2 * WEEK - timedelta(days=1), now - 2 * WEEK),
    )
    views = previous = 0
    counted = 0
    for vid, seq in _snapshots(db, now).items():
        if vid not in old:
            continue
        if not all(any(start <= taken <= end for taken, _ in seq) for start, end in windows):
            continue  # le faltan fotos en alguna de las fechas: no se puede comparar bien
        counted += 1
        views += _gain(seq, now - WEEK, now, "")
        previous += _gain(seq, now - 2 * WEEK, now - WEEK, "")
    return (views, previous) if counted else None


def check_drop(db: Session, now: datetime | None = None) -> bool:
    """Si las visitas de los últimos 7 días caen mucho frente a los 7 anteriores (en los
    vídeos que ya tenían más de 2 semanas), JARVIS lo dice una vez esa semana (Telegram y
    pantalla), con qué mirar. El domingo no: ya lo cuenta el resumen de la semana. Se llama
    tras leer las cifras de YouTube."""
    from app import agenda
    from app.settings_store import get_setting, set_setting
    from app.skills import number

    now = now or datetime.now()
    if now.weekday() == 6:
        return False
    year, week, _ = now.isocalendar()
    this_week = f"{year}-W{week:02}"
    if get_setting(db, DROP_KEY) == this_week:
        return False
    numbers = _drop_numbers(db, now)
    if numbers is None:
        return False
    views, previous = numbers
    if previous < DROP_MIN or views > previous * (1 - DROP_SHARE):
        return False
    pct = round((1 - views / previous) * 100)
    # Primero se apunta: si algo falla después, se pierde un aviso en vez de repetirlo.
    set_setting(db, DROP_KEY, this_week)
    agenda.add_auto(
        db,
        f"Tus visitas bajan: {number(views)} en los últimos 7 días, un {pct} % menos "
        f"que los 7 anteriores ({number(previous)}). Mira en Rendimiento qué vídeo "
        "cayó y prueba otra miniatura",
        now,
    )
    return True


# ---------------------------------------------------------------- resumen del mes


def _month_start(moment: datetime) -> datetime:
    return moment.replace(day=1, hour=0, minute=0, second=0, microsecond=0)


def _is_short_video(video: Video, short_projects: set[int], titles: set[str]) -> bool:
    """Como en el Short de la semana: el proyecto manda; sin él, el título."""
    from app.pipeline.end_screen import _is_short_title

    if video.project_id is not None:
        return video.project_id in short_projects
    title = video.title or ""
    return bool(re.search(r"#shorts?\b", title.lower()) or _is_short_title(title, titles))


def _period_numbers(db: Session, start: datetime, end: datetime, now: datetime, since: datetime):
    """Las cifras de un periodo: visitas ganadas desde `since` (el inicio del periodo o,
    si se empezó a medir después, ese día), el vídeo que más sumó, los vídeos largos y
    Shorts publicados entre `start` y `end`, y los suscriptores."""
    from app.analytics import published_local
    from app.pipeline.end_screen import _short_titles

    # Desde unos días antes, para tener la foto de partida de cada vídeo.
    shots = _snapshots(db, now, since=since - timedelta(days=7))
    videos = list(db.scalars(select(Video)))
    published = {v.video_id: v.published or "" for v in videos}
    gains = {vid: _gain(seq, since, end, published.get(vid, "")) for vid, seq in shots.items()}
    best_id = max(gains, key=gains.get) if gains else None
    best = db.get(Video, best_id) if best_id and gains[best_id] > 0 else None
    titles = _short_titles(db)
    short_projects = {p.id for p in db.scalars(select(Project).where(Project.duration == "Short"))}
    longs = shorts = 0
    for video in videos:
        day = published_local(video.published or "")
        if day is None or not start <= day < end:
            continue
        if _is_short_video(video, short_projects, titles):
            shorts += 1
        else:
            longs += 1
    # El último día del periodo (no el siguiente) y el día antes de empezar a contar.
    subs_end = _subs_at(db, end - timedelta(minutes=1))
    subs_start = _subs_at(db, since - timedelta(minutes=1))
    return {
        "views": sum(gains.values()),
        "best": {"title": best.title, "views": gains[best_id]} if best else None,
        "longs": longs,
        "shorts": shorts,
        "subs": subs_end,
        "new_subs": subs_end - subs_start
        if subs_end is not None and subs_start is not None
        else None,
    }


def _stat_range(db: Session) -> tuple[datetime | None, datetime | None]:
    oldest = db.scalar(select(VideoStat.taken_at).order_by(VideoStat.taken_at).limit(1))
    newest = db.scalar(select(VideoStat.taken_at).order_by(VideoStat.taken_at.desc()).limit(1))
    return oldest, newest


def month_summary(db: Session, now: datetime) -> dict | None:
    """Las cifras del mes anterior (del día 1 al último). None si las fotos de visitas no
    cubren el mes entero (el programa es nuevo o estuvo apagado) o están viejas."""
    end = _month_start(now)
    start = _month_start(end - timedelta(days=1))
    oldest, newest = _stat_range(db)
    if oldest is None or oldest > start + timedelta(days=2):
        log.info("Sin resumen del mes: las cifras empiezan después del día 1 (%s)", oldest)
        return None
    if newest < end - timedelta(days=2):
        log.info("Sin resumen del mes: las últimas cifras son viejas (%s)", newest)
        return None
    return {
        "month": start.month,
        "key": start.strftime("%Y-%m"),
        **_period_numbers(db, start, end, now, start),
    }


YEAR_MIN_DAYS = 60  # con menos de dos meses de cifras, un «resumen del año» no dice nada


def year_summary(db: Session, now: datetime) -> dict | None:
    """Las cifras del año anterior. Si el programa empezó a medir a mitad de año, las
    visitas cuentan desde ese día ("since" lo dice); los vídeos publicados, del año entero.
    None con menos de dos meses de cifras o si las últimas están viejas."""
    end = now.replace(month=1, day=1, hour=0, minute=0, second=0, microsecond=0)
    start = end.replace(year=end.year - 1)
    oldest, newest = _stat_range(db)
    if oldest is None or oldest > end - timedelta(days=YEAR_MIN_DAYS):
        log.info("Sin resumen del año: hay muy pocas cifras (desde %s)", oldest)
        return None
    if newest < end - timedelta(days=2):
        log.info("Sin resumen del año: las últimas cifras son viejas (%s)", newest)
        return None
    since = start if oldest <= start + timedelta(days=2) else oldest
    return {
        "year": start.year,
        "since": None if since == start else since,
        **_period_numbers(db, start, end, now, since),
    }


def year_tip(data: dict) -> str:
    longs = data["longs"]
    if longs >= 40:
        return f"¡{longs} vídeos largos en un año! Repite el estilo de tu vídeo del año."
    return (
        f"Para {data['year'] + 1}: un vídeo largo por semana son 52 al año (este año salieron "
        f"{longs}). Cada uno suma horas para monetizar."
    )


def month_tip(data: dict) -> str:
    if not data["longs"]:
        return (
            "Este mes no salió ningún vídeo largo: elige uno del banco de ideas y publícalo "
            "esta semana (los largos son los que dan horas para monetizar)."
        )
    if data["longs"] < 4:
        made = "Salió 1 vídeo largo" if data["longs"] == 1 else f"Salieron {data['longs']} largos"
        return (
            f"{made}: intenta llegar a uno por semana (4 al mes), es lo que más ayuda al principio."
        )
    return "¡Un vídeo largo por semana! Sigue así y repite el estilo de tu vídeo del mes."


# ---------------------------------------------------------------- hito de suscriptores

NEAR_SHARE = 0.1  # «cerca» = falta un 10 % o menos del número redondo
NEAR_WEEKS = 4  # o se llega en 4 semanas o menos a este ritmo


def near_milestone(subs: int | None, weekly_gain: int | None) -> dict | None:
    """El siguiente número redondo de suscriptores, si está cerca: {"goal", "missing",
    "weeks"} ("weeks" a este ritmo, o None si esta semana no se ganaron). None si queda
    lejos o no se sabe cuántos hay."""
    from app.analytics import SUB_MILESTONES

    if subs is None:
        return None
    goal = next((m for m in SUB_MILESTONES if m > subs), None)
    if goal is None:
        return None
    missing = goal - subs
    weeks = -(-missing // weekly_gain) if weekly_gain and weekly_gain > 0 else None
    if missing > goal * NEAR_SHARE and (weeks is None or weeks > NEAR_WEEKS):
        return None
    # Por encima de 1.000, YouTube redondea la cifra (1,2 K): solo se puede decir «unos».
    return {"goal": goal, "missing": missing, "weeks": weeks, "approx": subs >= 1000}


def milestone_text(near: dict) -> str:
    from app.skills import number

    missing, goal, weeks = near["missing"], near["goal"], near["weeks"]
    if near.get("approx"):  # cifra redondeada por YouTube: ni exacta ni con ritmo fiable
        return f"🎯 Estás cerca de {number(goal)} suscriptores (faltan unos {number(missing)})."
    verb = "Te falta" if missing == 1 else "Te faltan"
    text = f"🎯 {verb} {number(missing)} para {number(goal)} suscriptores"
    if weeks == 1:
        return text + " (a este ritmo, la semana que viene)."
    if weeks:
        return text + f" (a este ritmo, unas {weeks} semanas)."
    return text + ". Pide en tus vídeos que se suscriban."
