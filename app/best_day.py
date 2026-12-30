"""MEJOR DÍA PARA PUBLICAR: con tus propias cifras, qué día salen mejor tus vídeos.

Sin IA ni internet: mira las visitas de cada vídeo largo en sus primeras 48 horas (las que
guarda Rendimiento) y las agrupa por el día de la semana en que se publicó. De cada día
coge el valor del medio (la mediana) para que un solo vídeo con suerte no decida, y lo
compara con los demás días. Solo da un consejo cuando
hay datos suficientes y la diferencia es clara.
"""

import logging
import re
from statistics import median

from sqlalchemy.orm import Session

log = logging.getLogger(__name__)

MIN_VIDEOS = 6  # con menos vídeos, cualquier diferencia es casualidad
MIN_PER_DAY = 3  # un día cuenta si se publicaron al menos 3 vídeos en él
RATIO = 1.3  # el mejor día tiene que sacar al menos un 30 % más que los demás días


def _usable(rows: list[dict]) -> list[dict]:
    """Vídeos largos hechos con el programa, con hora exacta y cifras de las 48 h."""
    return [
        r
        for r in rows
        if r.get("project_id")  # hecho con el programa: se sabe que no es un Short
        and not r.get("is_short")
        and r.get("exact_time")  # con la hora exacta, las 48 h se cuentan bien
        and r.get("views_48h") is not None
        and r.get("weekday") is not None
        and r.get("days", 0) >= 2
    ]


def best_day(rows: list[dict], current_day: int) -> dict:
    """{"status": "few" | "one_day" | "same" | "best", "text", "day", "ratio", ...}.
    `current_day` es el día en que publicas ahora (0 = lunes)."""
    from app.agenda import WEEKDAYS

    usable = _usable(rows)
    if len(usable) < MIN_VIDEOS:
        missing = MIN_VIDEOS - len(usable)
        return {
            "status": "few",
            "day": None,
            "text": f"Aún faltan {missing} vídeos largos con sus cifras de las primeras 48 h "
            "para saber qué día te va mejor.",
        }
    by_day: dict[int, list[int]] = {}
    for r in usable:
        by_day.setdefault(r["weekday"], []).append(r["views_48h"])
    counted = {d: median(v) for d, v in by_day.items() if len(v) >= MIN_PER_DAY}
    if len(counted) < 2:
        return {
            "status": "one_day",
            "day": None,
            "text": "Casi siempre publicas el mismo día, así que no hay con qué comparar. "
            "Si quieres saberlo, prueba otro día durante dos semanas.",
        }
    day, value = max(counted.items(), key=lambda item: item[1])
    normal = median(r["views_48h"] for r in usable if r["weekday"] != day)  # los demás días
    ratio = value / normal if normal else 0
    if ratio < RATIO:
        return {
            "status": "same",
            "day": None,
            "text": "Tus vídeos van parecido salgan el día que salgan: sigue con tu día de "
            "siempre (lo que más cuenta es ser constante).",
        }
    name = WEEKDAYS[day]
    text = (
        f"Tus vídeos que salen en {name} consiguen unas {round(value)} visitas en 48 h (de "
        f"{len(by_day[day])} vídeos), un {round((ratio - 1) * 100)} % más que los de otros días."
    )
    if day != current_day:
        text += (
            f" Ahora publicas los {WEEKDAYS[current_day]}: prueba a cambiar al {name} unas "
            "semanas y mira si se nota (el tema y la miniatura también cuentan)."
        )
    else:
        text += " Ya publicas ese día: sigue así."
    return {"status": "best", "day": day, "ratio": round(ratio, 1), "text": text}


SHORT_MIN_VIDEOS = 8  # los Shorts bailan más: hacen falta algunos más para fiarse


def _short_rows(rows: list[dict], short_titles: set[str]) -> list[dict]:
    """Los Shorts ya subidos con hora exacta y cifras de sus primeras 48 h. Un Short se
    reconoce por su proyecto, por «#shorts» en el título o por el título que le dio el
    programa (los Shorts no se enlazan con su proyecto)."""
    from app.pipeline.end_screen import _is_short_title

    return [
        r
        for r in rows
        # Con proyecto se sabe seguro si es Short (por su duración); sin él, por el título.
        if (
            r.get("is_short")
            if r.get("project_id")
            else (
                re.search(r"#shorts?\b", (r.get("title") or "").lower())
                or _is_short_title(r.get("title") or "", short_titles)
            )
        )
        and r.get("exact_time")
        and r.get("views_48h") is not None
        and r.get("weekday") is not None
        and r.get("days", 0) >= 2
    ]


def best_short_day(rows: list[dict], short_titles: set[str], short_days: tuple[int, ...]) -> dict:
    """Como `best_day`, pero con los Shorts: qué día de la semana consiguen más visitas en
    sus primeras 48 h. `short_days`: los días en que el plan pone Shorts (0 = lunes)."""
    from app.agenda import WEEKDAYS

    usable = _short_rows(rows, short_titles)
    if len(usable) < SHORT_MIN_VIDEOS:
        return {"status": "few", "day": None, "text": ""}
    by_day: dict[int, list[int]] = {}
    for r in usable:
        by_day.setdefault(r["weekday"], []).append(r["views_48h"])
    counted = {d: median(v) for d, v in by_day.items() if len(v) >= MIN_PER_DAY}
    if len(counted) < 2:
        return {"status": "one_day", "day": None, "text": ""}
    day, value = max(counted.items(), key=lambda item: item[1])
    normal = median(r["views_48h"] for r in usable if r["weekday"] != day)
    ratio = value / normal if normal else 0
    if ratio < RATIO:
        return {"status": "same", "day": None, "text": ""}
    name = WEEKDAYS[day]
    text = (
        f"Tus Shorts que salen en {name} consiguen unas {round(value)} visitas en 48 h (de "
        f"{len(by_day[day])}), un {round((ratio - 1) * 100)} % más que los de otros días."
    )
    if day in short_days:
        text += " Tu plan ya pone Shorts ese día: sigue así."
    else:
        text += f" Prueba a subir uno de tus Shorts de la semana en {name} y mira si se nota."
    return {"status": "best", "day": day, "ratio": round(ratio, 1), "text": text}


def short_advice(db: Session) -> dict | None:
    """El consejo del mejor día para los Shorts (para el plan de la semana). Si falla, se
    apunta en el registro y el plan sale igual, sin él."""
    try:
        from app.analytics import video_rows
        from app.coach import SHORTS_DAYS
        from app.pipeline.end_screen import _short_titles

        return best_short_day(video_rows(db), _short_titles(db), SHORTS_DAYS)
    except Exception:
        log.warning("No se pudo calcular el mejor día para los Shorts", exc_info=True)
        db.rollback()  # solo lee: deja la sesión lista para el resto del plan
        return None


def short_advices(db: Session) -> tuple[dict | None, dict | None]:
    """El mejor día y la mejor hora para los Shorts, leyendo las cifras una sola vez. Si uno
    falla, se apunta en el registro y sale el otro (el plan de la semana sale igual).
    Solo los de estado «best» traen texto."""
    from app.coach import SHORTS_DAYS

    try:
        from app.analytics import video_rows
        from app.pipeline.end_screen import _short_titles

        rows, titles = video_rows(db), _short_titles(db)
    except Exception:
        log.exception("No se pudieron leer las cifras de los Shorts para el plan")
        db.rollback()  # solo lee: deja la sesión lista para el resto del plan
        return None, None
    day = hour = None
    try:
        day = best_short_day(rows, titles, SHORTS_DAYS)
    except Exception:
        log.exception("No se pudo calcular el mejor día para los Shorts")
    try:
        hour = best_short_hour(rows, titles)
    except Exception:
        log.exception("No se pudo calcular la mejor hora para los Shorts")
    return day, hour


def short_hour_advice(db: Session) -> dict | None:
    """El consejo de la mejor hora para los Shorts (plan de la semana). Si falla, se apunta
    en el registro y el plan sale igual, sin él."""
    try:
        from app.analytics import video_rows
        from app.pipeline.end_screen import _short_titles

        return best_short_hour(video_rows(db), _short_titles(db))
    except Exception:
        log.warning("No se pudo calcular la mejor hora para los Shorts", exc_info=True)
        db.rollback()  # solo lee: deja la sesión lista para el resto del plan
        return None


def advice(db: Session, current_day: int) -> dict | None:
    """El consejo para la página Semana y JARVIS. Si las cifras fallan, se apunta en el
    registro y no se enseña nada: el plan de la semana tiene que salir igual."""
    from app.analytics import video_rows

    try:
        return best_day(video_rows(db), current_day)
    except Exception:
        log.warning("No se pudo calcular el mejor día para publicar", exc_info=True)
        return None


# Franjas del día: (nombre, desde, hasta, hora que se propone). De madrugada no se propone.
BANDS = [
    ("por la mañana", 6, 12, 10),
    ("al mediodía", 12, 15, 13),
    ("por la tarde", 15, 19, 17),
    ("por la noche", 19, 24, 20),
]


def _band(hour: int) -> int | None:
    return next((i for i, (_, start, end, _h) in enumerate(BANDS) if start <= hour < end), None)


def _in_bands(rows: list[dict]) -> list[dict]:
    """Los que tienen hora y no son de madrugada (de madrugada no se propone publicar)."""
    return [r for r in rows if isinstance(r.get("hour"), int) and _band(r["hour"]) is not None]


def _compare_bands(usable: list[dict]) -> dict:
    """La franja con más visitas en 48 h frente a las demás. {"status": "one_band" | "few" |
    "same" | "best", "band", "value", "ratio", "count"}."""
    by_band: dict[int, list[int]] = {}
    for r in usable:
        by_band.setdefault(_band(r["hour"]), []).append(r["views_48h"])
    counted = {b: median(v) for b, v in by_band.items() if len(v) >= MIN_PER_DAY}
    if len(by_band) == 1:
        return {"status": "one_band"}
    if len(counted) < 2:
        return {"status": "few"}
    band, value = max(counted.items(), key=lambda item: item[1])
    others = [
        r["views_48h"] for r in usable if _band(r["hour"]) in counted and _band(r["hour"]) != band
    ]
    normal = median(others) if others else 0
    ratio = value / normal if normal else 0
    if ratio < RATIO:
        return {"status": "same"}
    return {"status": "best", "band": band, "value": value, "ratio": ratio,
            "count": len(by_band[band])}  # fmt: skip


def best_hour(rows: list[dict], current_hour: int) -> dict:
    """Igual que el mejor día, pero por franjas del día (mañana, mediodía, tarde, noche).
    {"status": "few" | "one_band" | "same" | "best", "text", "hour"}."""
    usable = _in_bands(_usable(rows))
    if len(usable) < MIN_VIDEOS:
        return {"status": "few", "hour": None, "text": ""}  # ya lo explica el mejor día
    found = _compare_bands(usable)
    if found["status"] == "one_band":
        return {
            "status": "one_band",
            "hour": None,
            "text": "Casi siempre publicas a la misma hora, así que no hay con qué comparar.",
        }
    if found["status"] == "few":
        return {
            "status": "few",
            "hour": None,
            "text": "Aún hay pocos vídeos en cada franja horaria para saber cuál te va mejor.",
        }
    if found["status"] == "same":
        return {
            "status": "same",
            "hour": None,
            "text": "La hora no cambia mucho tus visitas: sigue con tu hora de siempre.",
        }
    band, value, ratio = found["band"], found["value"], found["ratio"]
    name, _start, _end, hour = BANDS[band]
    text = (
        f"Tus vídeos que salen {name} consiguen unas {round(value)} visitas en 48 h (de "
        f"{found['count']} vídeos), un {round((ratio - 1) * 100)} % más que a otras horas."
    )
    if _band(current_hour) != band:
        text += f" Ahora publicas a las {current_hour}:00: prueba a las {hour}:00 unas semanas."
    else:
        text += " Ya publicas en esa franja: sigue así."
    return {"status": "best", "hour": hour, "ratio": round(ratio, 1), "text": text,
            "change": _band(current_hour) != band}  # fmt: skip


def best_short_hour(rows: list[dict], short_titles: set[str]) -> dict:
    """Como `best_hour`, pero con los Shorts: en qué franja del día consiguen más visitas en
    sus primeras 48 h. Solo da texto cuando una franja destaca claramente."""
    usable = _in_bands(_short_rows(rows, short_titles))
    if len(usable) < SHORT_MIN_VIDEOS:
        return {"status": "few", "hour": None, "text": ""}
    found = _compare_bands(usable)
    if found["status"] != "best":
        return {"status": found["status"], "hour": None, "text": ""}
    name, _start, _end, hour = BANDS[found["band"]]
    text = (
        f"Tus Shorts que salen {name} consiguen unas {round(found['value'])} visitas en 48 h "
        f"(de {found['count']}), un {round((found['ratio'] - 1) * 100)} % más que a otras "
        f"horas: súbelos sobre las {hour}:00."
    )
    return {"status": "best", "hour": hour, "ratio": round(found["ratio"], 1), "text": text}


def advice_both(
    db: Session, current_day: int, current_hour: int
) -> tuple[dict | None, dict | None]:
    """El consejo de día y el de hora, leyendo las cifras una sola vez. Si uno falla, se
    apunta en el registro y se enseña el otro: el plan de la semana sale igual."""
    from app.analytics import video_rows

    try:
        rows = video_rows(db)
    except Exception:
        log.warning("No se pudieron leer las cifras para el mejor día y hora", exc_info=True)
        return None, None
    day = hour = None
    try:
        day = best_day(rows, current_day)
    except Exception:
        log.warning("No se pudo calcular el mejor día para publicar", exc_info=True)
    try:
        hour = best_hour(rows, current_hour)
    except Exception:
        log.warning("No se pudo calcular la mejor hora para publicar", exc_info=True)
    return day, hour


# ---------------------------------------------------------------- mejor duración

MIN_PER_LENGTH = 3  # una duración cuenta si tiene al menos 3 vídeos


def _best_group(rows: list[dict], group_of) -> dict:
    """Qué grupo de vídeos largos (`group_of(fila)`, None = no cuenta) consigue más visitas
    en sus primeras 48 h. {"status": "few" | "same" | "best", "group", "value", "count",
    "ratio", "normal"}. Hacen falta 2 grupos de 3 vídeos y una diferencia clara."""
    by_group: dict[str, list[int]] = {}
    for r in _usable(rows):
        group = group_of(r)
        if group is not None:
            by_group.setdefault(group, []).append(r["views_48h"])
    counted = {k: median(v) for k, v in by_group.items() if len(v) >= MIN_PER_LENGTH}
    if len(counted) < 2:
        return {"status": "few"}
    group, value = max(counted.items(), key=lambda item: item[1])
    # Solo los otros grupos con muestra suficiente (los de 1 o 2 vídeos no deciden).
    others = [v for k, views in by_group.items() if k != group and k in counted for v in views]
    normal = median(others)
    if normal:
        ratio = value / normal
    else:  # los demás no tuvieron visitas: si este sí, gana claramente
        ratio = float("inf") if value > 0 else 0
    if ratio < RATIO:
        return {"status": "same"}
    return {
        "status": "best",
        "group": group,
        "value": value,
        "count": len(by_group[group]),
        "ratio": ratio,
        "normal": normal,
    }


def _more(found: dict, others: str) -> str:
    return (
        f"un {round((found['ratio'] - 1) * 100)} % más que los {others}"
        if found["normal"]
        else f"y los {others} casi ninguna"
    )


def best_length(rows: list[dict], durations: dict[int, str]) -> dict:
    """Qué duración de vídeo largo consigue más visitas en sus primeras 48 h (por la
    duración elegida en su proyecto). {"status": "few" | "same" | "best", "text", ...}.
    Solo da consejo con al menos 2 duraciones de 3 vídeos y una diferencia clara."""
    from app.models import DURATIONS
    from app.skills import number

    def length_of(r: dict) -> str | None:
        length = durations.get(r["project_id"])
        # Solo duraciones de la lista actual.
        return length if length in DURATIONS and length != "Short" else None

    found = _best_group(rows, length_of)
    if found["status"] != "best":
        return {"status": found["status"], "length": None, "text": ""}
    length = found["group"]
    return {
        "status": "best",
        "length": length,
        "ratio": found["ratio"],
        "text": f"Tus vídeos de {length} consiguen unas {number(round(found['value']))} visitas "
        f"en 48 h (de {found['count']} vídeos), {_more(found, 'de otras duraciones')}. Prueba "
        "a hacer más de esa duración (se elige al crear el proyecto; el tema y la miniatura "
        "también cuentan).",
    }


def best_format(
    rows: list[dict],
    formats: dict[int, str],
    channels: dict[int, str] | None = None,
    allowed: dict[int, set[str]] | None = None,
    last: dict[int, str] | None = None,
) -> dict:
    """Como `best_length`, con el formato de la historia (la estructura del guion: ascenso
    y caída, rivalidad…): cuál consigue más visitas en sus primeras 48 h. `formats` va de
    proyecto a nombre de la estructura. Cada canal se compara con lo suyo (sus estructuras
    son las de su nicho y un canal grande no debe dar la razón a una estructura).
    `channels` (id → nombre): con más de uno se dice de qué canal es. `allowed` (canal →
    nombres que ofrece hoy su ficha): las que ya no existen no se aconsejan. `last` (canal →
    estructura de su último guion): no se pide repetirla dos vídeos seguidos."""
    from app.skills import number

    several = len(channels or {}) > 1
    found, where = {"status": "few"}, None
    for channel_id in {r.get("channel_id") for r in rows}:
        mine = [r for r in rows if r.get("channel_id") == channel_id]
        result = _best_group(mine, lambda r: formats.get(r["project_id"]))
        if result["status"] == "best" and allowed is not None:
            if result["group"] not in allowed.get(channel_id, set()):
                result = {"status": "same"}  # ya no está en la lista de su canal
        if result["status"] == "best":
            if found["status"] != "best" or result["ratio"] > found["ratio"]:
                found, where = result, channel_id
        elif result["status"] == "same" and found["status"] == "few":
            found = result
    if found["status"] != "best":
        return {"status": found["status"], "format": None, "text": ""}
    name = found["group"]
    channel = f" en «{channels[where]}»" if several and where in (channels or {}) else ""
    repeat = (last or {}).get(where) == name
    if repeat:
        # Repetirla seguida hace que los vídeos parezcan en serie (y el control de calidad
        # lo avisa): esta vez, otra.
        advice = (
            "Tu último guion ya la usó: en el próximo deja «Automática» y vuelve a ella en "
            "el siguiente."
        )
    else:
        advice = (
            "Úsala en el próximo guion (en Guion, «Estructura»), pero no en dos vídeos seguidos."
        )
    return {
        "status": "best",
        "format": name,
        "ratio": found["ratio"],
        "repeat": repeat,  # el último guion ya la usó: esta vez, otra
        "text": f"Tus vídeos{channel} con la estructura «{name}» consiguen unas "
        f"{number(round(found['value']))} visitas en 48 h (de {found['count']} vídeos), "
        f"{_more(found, 'de otras estructuras')}. {advice} El tema y la miniatura también "
        "cuentan.",
    }


def length_advice(db: Session) -> dict | None:
    """El consejo de duración para el plan de la semana. Si las cifras fallan, se apunta en
    el registro y no se enseña nada: el plan tiene que salir igual."""
    from sqlalchemy import select

    from app.analytics import video_rows
    from app.models import Project

    try:
        durations = {
            pid: length for pid, length in db.execute(select(Project.id, Project.duration))
        }
        return best_length(video_rows(db), durations)
    except Exception:
        log.warning("No se pudo calcular la mejor duración de vídeo", exc_info=True)
        db.rollback()
        return None


def format_advice(db: Session, channel_id: int | None = None) -> dict | None:
    """El consejo de formato para el plan de la semana (como `length_advice`). El formato
    es la estructura con la que se escribió el guion. Con `channel_id`, solo ese canal."""
    from sqlalchemy import select

    from app import niche
    from app.analytics import video_rows
    from app.models import Channel, Project, StageResult
    from app.pipeline.script import STRUCTURES

    try:
        formats: dict[int, str] = {}
        last: dict[int, str] = {}
        rows = db.execute(
            select(StageResult.project_id, Project.channel_id, StageResult.data)
            .join(Project, Project.id == StageResult.project_id)
            .where(StageResult.stage == "script")
            .order_by(Project.id)
        )
        for pid, cid, data in rows:
            params = (data or {}).get("params") or {}
            if str(params.get("structure") or "").startswith("formato_"):
                # Top/lista, explicación o relato: se eligen al crear el proyecto. No cuentan,
                # pero sí son «el último guion» (el de antes ya no va seguido).
                last.pop(cid, None)
                continue
            # El nombre que se guardó con el guion (las estructuras son de cada nicho).
            name = (params.get("structure_info") or {}).get("name")
            if not name and params.get("structure") in STRUCTURES:
                name = STRUCTURES[params["structure"]][0]
            if isinstance(name, str) and name.strip():
                formats[pid] = name.strip()
                last[cid] = name.strip()  # por orden: queda el del último proyecto
        found = {c.id: c for c in db.scalars(select(Channel))}
        channels = {cid: c.name for cid, c in found.items()}
        allowed = {
            cid: {st.name for st in niche.kit_for(db, c).structures} for cid, c in found.items()
        }
        stats = video_rows(db)
        if channel_id is not None:
            stats = [r for r in stats if r.get("channel_id") == channel_id]
        return best_format(stats, formats, channels, allowed, last)
    except Exception:
        log.warning("No se pudo calcular el mejor formato de vídeo", exc_info=True)
        db.rollback()
        return None
