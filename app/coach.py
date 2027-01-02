"""JARVIS como entrenador del canal.

- `next_steps`: qué hay que hacer ahora en cada vídeo a medias (con un botón para hacerlo).
- `monetization_path`: cuánto falta para entrar en el Programa de Socios (suscriptores y
  horas de visualización) y qué conviene hacer para llegar antes.
- `review_project`: la nota del control de calidad de un vídeo.

Nada de esto gasta IA. Solo `monetization_path` lee el canal (con caché de 15 min).
"""

import json
import logging
import re
from datetime import UTC, datetime, timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app import jobs
from app.models import JOB_LABELS, Channel, Project, StageResult, Video
from app.pipeline.monetization import project_review, summary_text, video_seconds
from app.settings_store import get_setting, set_setting

log = logging.getLogger(__name__)

GOAL_SUBS = 1000
GOAL_HOURS = 4000
ELEVEN_WARN_PCT = 70  # % de suscriptores a partir del que avisa de pagar ElevenLabs
DEFAULT_RETENTION = 35  # % medio visto si no lo has copiado de YouTube Studio
RECENT_PROJECTS = 12
MAX_STEPS = 3

# Qué etapa toca y cómo se dice, en el orden del programa.
STEP_LABELS = {
    "research": "Investigar el tema",
    "strategy": "Proponer enfoques",
    "script": "Escribir el guion",
    "storyboard": "Preparar las escenas",
    "voice": "Grabar la voz",
    "visuals": "Buscar las imágenes",
    "edit": "Montar el vídeo",
    "publish": "Preparar los textos para YouTube",
    "thumbnail": "Hacer las miniaturas",
    "shorts": "Sacar los Shorts",
}


def _published_ids(db: Session) -> set[int]:
    return {v.project_id for v in db.scalars(select(Video)) if v.project_id}


def project_step(db: Session, project: Project) -> dict | None:
    """El siguiente paso de un proyecto: {stage, text, button}. `stage` es la etapa que
    lanza el botón, «choose» (elegir enfoque), «pick_thumb» (elegir miniatura),
    «review» (revisar antes de subir) o None (trabajando, no hace falta nada)."""
    latest = jobs.latest_jobs(db, project.id)
    active = [j for j in latest.values() if j.active]
    if active:
        job = active[0]
        return {
            "stage": None,
            "text": f"trabajando en {JOB_LABELS[job.stage].lower()} ({job.progress} %)",
        }
    results = {s: jobs.get_result(db, project.id, s) for s in STEP_LABELS}
    strategy = results["strategy"]
    for stage in STEP_LABELS:
        if stage == "shorts" and project.duration == "Short":
            continue
        if stage == "script" and strategy and not strategy.get("selected"):
            return {"stage": "choose", "text": "elegir uno de los 3 enfoques"}
        if results[stage] is None:
            failed = latest.get(stage)
            if failed is not None and failed.status == "failed":
                return {"stage": stage, "text": f"{STEP_LABELS[stage].lower()} (falló, reintentar)"}
            return {"stage": stage, "text": STEP_LABELS[stage].lower()}
        if stage == "thumbnail" and results[stage].get("selected") is None:
            return {"stage": "pick_thumb", "text": "elegir la miniatura"}
    qc = project_review(db, project)
    if qc["counts"]["fail"] or qc["score"] < 85:
        return {"stage": "review", "text": f"revisar antes de subir (nota {qc['score']}/100)"}
    return {"stage": "upload", "text": f"subirlo a YouTube (nota {qc['score']}/100) 🚀"}


def next_steps(db: Session) -> list[tuple[Project, dict]]:
    """Los vídeos a medias (aún no publicados) con lo que toca hacer en cada uno."""
    published = _published_ids(db)
    steps = []
    for project in db.scalars(select(Project).order_by(Project.id.desc()).limit(RECENT_PROJECTS)):
        if project.id in published or project.status == "Publicado":
            continue
        step = project_step(db, project)
        if step:
            steps.append((project, step))
        if len(steps) >= MAX_STEPS:
            break
    return steps


def first_step_text(db: Session) -> str:
    """Una línea para el resumen del día."""
    steps = [(p, s) for p, s in next_steps(db) if s["stage"]]
    if not steps:
        return ""
    project, step = steps[0]
    return f"👉 Lo siguiente: «{project.title}» — {step['text']}."


# ---------------------------------------------------------------- camino a monetizar


def _video_seconds(db: Session, project_id: int | None) -> float | None:
    if not project_id:
        return None
    results = {s: jobs.get_result(db, project_id, s) for s in ("edit", "voice")}
    return video_seconds(results)


def watch_hours(db: Session, now: datetime | None = None) -> dict:
    """Horas vistas estimadas en los últimos 12 meses: visitas × duración × % visto.

    YouTube solo cuenta los vídeos largos públicos (no los Shorts). Si no copiaste el %
    visto de YouTube Studio, se supone un 35 %."""
    from app import analytics

    now = now or datetime.now()
    hours, counted, unknown, assumed = 0.0, 0, 0, 0
    for row in analytics.video_rows(db, now):
        if row["days"] > 365:
            continue
        seconds = _video_seconds(db, row["project_id"])
        if not seconds or seconds < 60:
            unknown += 0 if seconds else 1
            continue
        retention = row["retention"]
        if retention is None:
            retention, assumed = DEFAULT_RETENTION, assumed + 1
        hours += row["views"] * seconds * retention / 100 / 3600
        counted += 1
    return {
        "hours": round(hours, 1),
        "pct": min(100, round(hours / GOAL_HOURS * 100)),
        "videos": counted,
        "unknown": unknown,
        "assumed": assumed,
    }


def subs_growth(db: Session, now: datetime | None = None) -> float | None:
    """Suscriptores nuevos por día en el último mes (según las fotos de Rendimiento)."""
    now = now or datetime.now()
    try:
        history = json.loads(get_setting(db, "subs_history") or "[]")
    except ValueError:
        return None
    since = (now - timedelta(days=30)).strftime("%Y-%m-%d")
    recent = [(d, n) for d, n in history if d >= since]
    if len(recent) < 2:
        return None
    first, last = recent[0], recent[-1]
    days = (datetime.fromisoformat(last[0]) - datetime.fromisoformat(first[0])).days
    return (last[1] - first[1]) / days if days else None


def _subscribers(db: Session) -> int | None:
    from app import info

    try:
        data = info.youtube(db)
    except Exception:  # noqa: BLE001 — sin internet seguimos con lo guardado
        log.info("No se pudo leer el canal", exc_info=True)
        data = None
    if data and data.get("subscribers") is not None:
        return int(data["subscribers"])
    history = json.loads(get_setting(db, "subs_history") or "[]")
    return int(history[-1][1]) if history else None


def monetization_path(db: Session, now: datetime | None = None) -> dict:
    now = now or datetime.now()
    subs = _subscribers(db)
    growth = subs_growth(db, now)
    hours = watch_hours(db, now)
    eta = None
    if subs is not None and subs < GOAL_SUBS and growth and growth > 0:
        eta = now + timedelta(days=(GOAL_SUBS - subs) / growth)
    tips = []
    subs_pct = min(100, round(subs / GOAL_SUBS * 100)) if subs is not None else None
    if hours["pct"] < (subs_pct or 0):
        tips.append(
            "Las horas van por detrás: haz vídeos de 10–15 minutos y cuida el gancho "
            "(cada minuto visto cuenta)."
        )
    if subs_pct is not None and subs_pct < 100 and subs_pct <= hours["pct"]:
        tips.append(
            "Los suscriptores van por detrás: sube Shorts de cada vídeo y pide la "
            "suscripción justo después de un momento fuerte, no al final."
        )
    if hours["assumed"]:
        tips.append(
            "Copia el «% visto» de YouTube Studio en Rendimiento para que el cálculo de horas "
            "sea exacto."
        )
    if subs_pct is not None and subs_pct >= ELEVEN_WARN_PCT and _uses_free_eleven(db):
        tips.insert(
            0,
            "Ya estás cerca: antes de solicitar la monetización pasa ElevenLabs al plan de "
            "pago (el gratis no lo permite).",
        )
    tips.append("Publica con regularidad (mismo día y hora cada semana): el algoritmo lo premia.")
    return {
        "subs": subs,
        "subs_pct": subs_pct,
        "growth": round(growth, 1) if growth is not None else None,
        "eta": eta,
        "hours": hours,
        "done": subs is not None and subs >= GOAL_SUBS and hours["hours"] >= GOAL_HOURS,
        "tips": tips[:3],
    }


def _uses_free_eleven(db: Session) -> bool:
    """¿El último vídeo con voz se grabó con ElevenLabs en el plan gratis?"""
    for project in db.scalars(select(Project).order_by(Project.id.desc()).limit(10)):
        voice = jobs.get_result(db, project.id, "voice")
        if voice:
            return voice.get("provider") == "elevenlabs" and voice.get("eleven_tier") == "free"
    return False


# ---------------------------------------------------------------- revisión


def find_project(db: Session, words: str) -> Project | None:
    """El proyecto que encaja con lo dicho («el de Nokia»), o el último con guion."""
    from app.assistant import normalize

    wanted = [w for w in normalize(words).split() if len(w) > 3]
    candidates = db.scalars(select(Project).order_by(Project.id.desc()).limit(40)).all()
    if wanted:
        for project in candidates:
            title = normalize(f"{project.title} {project.topic}")
            if all(w in title for w in wanted):
                return project
        return None
    for project in candidates:
        if jobs.get_result(db, project.id, "script"):
            return project
    return None


def review_project(db: Session, project: Project) -> str:
    return f"«{project.title}»\n" + summary_text(project_review(db, project))


# ---------------------------------------------------------------- plan de la semana

DEFAULT_PUBLISH_DAY = 3  # jueves
DEFAULT_PUBLISH_HOUR = 18
SHORTS_DAYS = (0, 2, 4, 5)  # lunes, miércoles, viernes y sábado (como estreno.SHORT_DAYS)
# 30 minutos al día para aprender (ver docs/aprender-de-los-mejores.md).
LEARNING = {
    0: "una lección del curso gratis de storytelling de Edutin",
    1: "estudiar un canal de referencia (MagnatesMedia o Company Man): su primer minuto",
    2: "leer el boletín de Paddy Galloway o de Creator Hooks",
    3: "revisar en Rendimiento tu último vídeo y pulsar «Analizar ahora»",
    4: "retocar a mano 2–3 párrafos del guion de la semana",
    5: "mirar las miniaturas de los vídeos más vistos de un canal de referencia",
    6: "descansar: el canal también necesita que tú estés bien",
}


def publish_slot(db: Session) -> tuple[int, int]:
    """Día de la semana (0 = lunes) y hora a la que se publica el vídeo largo."""
    try:
        day = int(get_setting(db, "publish_day") or DEFAULT_PUBLISH_DAY)
        hour = int(get_setting(db, "publish_hour") or DEFAULT_PUBLISH_HOUR)
    except ValueError:
        return DEFAULT_PUBLISH_DAY, DEFAULT_PUBLISH_HOUR
    return day % 7, min(max(hour, 0), 23)


def set_publish_slot(db: Session, day: int, hour: int | None = None) -> None:
    from app.settings_store import set_setting

    set_setting(db, "publish_day", str(day % 7))
    if hour is not None:
        set_setting(db, "publish_hour", str(min(max(hour, 0), 23)))


def ready_to_upload(db: Session) -> list[Project]:
    """Vídeos con la versión final montada que aún no están publicados."""
    published = _published_ids(db)
    ready = []
    for project in db.scalars(select(Project).order_by(Project.id).limit(200)):
        if project.id in published or project.status == "Publicado":
            continue
        edit = jobs.get_result(db, project.id, "edit") or {}
        if "final" in edit.get("renders", {}):
            ready.append(project)
    return ready


def has_ai_images(db: Session, project: Project) -> bool:
    """Si el vídeo lleva imágenes hechas con IA (para recordar la etiqueta de YouTube)."""
    items = (jobs.get_result(db, project.id, "visuals") or {}).get("items") or {}
    if not isinstance(items, dict):
        return False
    return any(isinstance(item, dict) and item.get("ai") for item in items.values())


def ai_label_text(title: str) -> str:
    short = title if len(title) <= 60 else title[:59] + "…"
    return (
        f"🏷️ «{short}» tiene imágenes de IA. Al subirlo, en YouTube Studio → Detalles → "
        "«Contenido alterado o sintético», marca «Sí» si alguna parece una foto o un hecho "
        "real (las ilustraciones no hace falta). Así proteges la monetización."
    )


STALE_READY = timedelta(days=14)  # terminado hace más de esto y sin subir: se recuerda


def stale_ready(db: Session, now: datetime | None = None) -> list[tuple[Project, int]]:
    """Vídeos con la versión final montada hace más de 2 semanas que aún no están en
    YouTube: el trabajo hecho no da visitas en el cajón. (Proyecto, días), el más viejo
    primero. `now` en UTC, como la hora que guarda la base de datos en `updated_at`."""
    from datetime import UTC

    now = now or datetime.now(UTC).replace(tzinfo=None)
    found = []
    for project in ready_to_upload(db):
        if project.status == "Programado":
            continue  # ya está programado en YouTube Studio: no está «en el cajón»
        row = db.scalar(
            select(StageResult).where(
                StageResult.project_id == project.id, StageResult.stage == "edit"
            )
        )
        finished = row.updated_at if row is not None else None
        if finished is not None and now - finished >= STALE_READY:
            found.append((project, (now - finished).days))
    return sorted(found, key=lambda item: -item[1])


MAKING_MIN = 3  # vídeos publicados con su proyecto para sacar una media fiable
MAKING_LAST = 5  # los últimos (cómo trabajas ahora, no hace un año)
MAKING_RECENT = timedelta(days=180)  # lo publicado antes ya no dice cómo trabajas ahora


def making_time(db: Session, now: datetime | None = None) -> dict | None:
    """Cuántos días pasan de crear el proyecto a publicar su vídeo largo (la mediana de
    los últimos MAKING_LAST proyectos de los últimos 6 meses). {"days", "count"} o None.
    Cuenta también lo que el vídeo espera listo: sirve para saber con cuánto margen
    empezar, no lo rápido que trabajas."""
    from app.analytics import published_local
    from app.pipeline.end_screen import _is_short_title, _short_titles

    now = now or datetime.now()
    short_titles = _short_titles(db)
    rows = db.execute(
        select(Project.id, Project.created_at, Video.published, Video.title)
        .join(Project, Project.id == Video.project_id)
        .where(Project.duration != "Short", Video.published != "")
    ).all()
    first: dict[int, tuple] = {}  # por proyecto, su primera publicación (la del vídeo largo)
    for pid, created, published, title in rows:
        if not created or "#short" in (title or "").lower() or _is_short_title(title, short_titles):
            continue
        out = published_local(published)  # avisa en el registro si la fecha no se entiende
        if out is None:
            continue
        if pid not in first or out < first[pid][0]:
            first[pid] = (out, created)
    days = []
    for out, created in sorted(first.values(), reverse=True):
        if now - out > MAKING_RECENT:
            break  # el resto es aún más viejo
        # created_at se guarda en UTC: se pasa a la hora local antes de quedarse con el día.
        made = created.replace(tzinfo=UTC).astimezone().date()
        if out.date() < made:
            continue  # un vídeo viejo enlazado a un proyecto nuevo: no es lo que tardaste
        days.append((out.date() - made).days)
        if len(days) == MAKING_LAST:
            break
    if len(days) < MAKING_MIN:
        return None
    days.sort()
    middle = len(days) // 2
    median = days[middle] if len(days) % 2 else (days[middle - 1] + days[middle]) / 2
    return {"days": round(median), "count": len(days)}


def making_time_text(found: dict) -> str:
    days, count = found["days"], found["count"]
    if days == 0:
        return (
            "⏱️ Sueles publicar el vídeo largo el mismo día que creas el proyecto (en tus "
            f"últimos {count})."
        )
    how = "1 día" if days == 1 else f"{days} días"
    return (
        f"⏱️ De crear el proyecto a publicarlo sueles tardar {how} (en tus últimos {count} "
        f"vídeos largos). Para publicar el día que quieres, empieza cada vídeo al menos {how} "
        "antes."
    )


STALLED = timedelta(days=7)  # un vídeo a medias sin tocar una semana se queda olvidado
STALLED_GIVEN_UP = timedelta(days=60)  # sin tocar dos meses: se da por aparcado (no se insiste)


def stalled_projects(db: Session, now: datetime | None = None) -> list[tuple[Project, str, int]]:
    """Vídeos a medias (sin terminar) que nadie ha tocado en una semana o más, con el paso
    que les falta: (Proyecto, paso, días), el más olvidado primero. Los terminados sin
    subir van aparte (`stale_ready`). `now` en UTC, como las fechas de la base de datos."""
    from datetime import UTC

    from app.models import Job

    now = now or datetime.now(UTC).replace(tzinfo=None)
    published = _published_ids(db)
    finished = {p.id for p in ready_to_upload(db)}  # terminados: los recuerda `stale_ready`
    found = []
    query = select(Project).order_by(Project.id.desc()).limit(RECENT_PROJECTS)
    for project in db.scalars(query):
        if project.id in published or project.id in finished:
            continue
        if project.status in ("Publicado", "Programado"):
            continue
        times = [project.created_at]
        times.append(
            db.scalar(
                select(func.max(StageResult.updated_at)).where(StageResult.project_id == project.id)
            )
        )
        times.append(
            db.scalar(select(func.max(Job.created_at)).where(Job.project_id == project.id))
        )
        last = max((t for t in times if t is not None), default=None)
        if last is None or not STALLED <= now - last < STALLED_GIVEN_UP:
            continue
        step = project_step(db, project)
        if not step or step["stage"] in (None, "upload"):
            continue  # trabajando ahora, o ya terminado (eso lo recuerda `stale_ready`)
        found.append((project, step["text"], (now - last).days))
    return sorted(found, key=lambda item: -item[2])


UPLOADED_KEY = "shorts_uploaded"  # Shorts que ya subiste («proyecto:número»)


def uploaded_shorts(db: Session) -> set[str]:
    try:
        data = json.loads(get_setting(db, UPLOADED_KEY) or "[]")
    except ValueError:
        log.warning("Lista de Shorts subidos dañada: se empieza de cero")
        return set()
    return (
        {k for k in data if isinstance(k, str) and k.count(":") == 1}
        if isinstance(data, list)
        else set()
    )


def forget_uploaded_shorts(db: Session, project_id: int) -> None:
    """Al hacer los Shorts de nuevo son otros: se borran sus marcas de «ya subido»."""
    keys = {k for k in uploaded_shorts(db) if not k.startswith(f"{project_id}:")}
    set_setting(db, UPLOADED_KEY, json.dumps(sorted(keys)))


UPLOADED_DAY_KEY = "shorts_uploaded_day"  # día en que apuntaste el último Short subido


def mark_short_uploaded(
    db: Session, project_id: int, number: int, done: bool = True, now: datetime | None = None
) -> None:
    """Apunta (o desapunta) que ya subiste ese Short: el calendario pasa al siguiente, y
    ese día ya no pide otro."""
    keys = uploaded_shorts(db)
    key = f"{project_id}:{number}"
    keys = keys | {key} if done else keys - {key}
    set_setting(db, UPLOADED_KEY, json.dumps(sorted(keys)))
    day = (now or datetime.now()).strftime("%Y-%m-%d") if done else ""
    set_setting(db, UPLOADED_DAY_KEY, day)


FORGOTTEN_AFTER = timedelta(days=7)  # el vídeo largo lleva una semana publicado
FORGOTTEN_UNTIL = timedelta(days=45)  # después ya no se insiste (el vídeo es viejo)
FORGOTTEN_REPEAT = timedelta(days=7)  # como mucho un recordatorio por semana y vídeo
FORGOTTEN_KEY = "forgotten_shorts_alerted"  # proyecto → cuándo se recordó


def forgotten_shorts(db: Session, now: datetime | None = None) -> list[dict]:
    """Vídeos largos publicados hace más de una semana cuyos Shorts preparados no están
    en YouTube (ni apuntados como subidos): son visitas gratis que se quedan sin usar."""
    from app.analytics import _published
    from app.pipeline.end_screen import _is_short_title, _plain
    from app.pipeline.monetization import _without_hashtags

    now = now or datetime.now()
    done = uploaded_shorts(db)
    videos = db.scalars(select(Video)).all()
    by_project: dict[int, list[Video]] = {}
    for video in videos:
        if video.project_id:
            by_project.setdefault(video.project_id, []).append(video)
    found = []
    for project_id, own in by_project.items():
        project = db.get(Project, project_id)
        result = jobs.get_result(db, project_id, "shorts")
        prepared = result.get("shorts") if isinstance(result, dict) else None
        prepared = prepared if isinstance(prepared, list) else []
        titles = {
            n: _plain(_without_hashtags(str(short["title"])))
            for n, short in enumerate(prepared, 1)
            if isinstance(short, dict) and short.get("title")
        }
        if project is None or not titles:
            continue
        # El largo: el primero publicado de los suyos que no se llama como un Short.
        dated = sorted(
            (d, v)
            for v in own
            if not _is_short_title(_without_hashtags(v.title), set(titles.values()))
            and (d := _published(v)) is not None
        )
        if not dated or not FORGOTTEN_AFTER <= now - dated[0][0] <= FORGOTTEN_UNTIL:
            continue
        long_video = dated[0][1]
        on_youtube = [  # solo los sueltos o los de este vídeo (no los de otro proyecto)
            _without_hashtags(v.title)
            for v in videos
            if v.video_id != long_video.video_id and v.project_id in (None, project_id)
        ]
        pending = [
            n
            for n, title in titles.items()
            if f"{project_id}:{n}" not in done
            and not any(_is_short_title(t, {title}) for t in on_youtube)
        ]
        # Otros vídeos ya enlazados a este proyecto que no se llaman como ningún Short son
        # Shorts subidos con otro título: cuentan como subidos (no se sabe cuál es cuál).
        renamed = sum(
            1
            for v in own
            if v.video_id != long_video.video_id
            and not _is_short_title(_without_hashtags(v.title), set(titles.values()))
        )
        pending = pending[renamed:]
        if pending:
            days = (now - dated[0][0]).days
            found.append({"project": project, "pending": pending, "days": days})
    return found


def check_forgotten_shorts(db: Session, now: datetime | None = None) -> int:
    """Recuerda (Telegram y pantalla de JARVIS) los Shorts preparados que no se subieron,
    como mucho una vez por semana y vídeo. Devuelve cuántos recordatorios dejó."""
    from app import agenda

    now = now or datetime.now()
    try:
        alerted = json.loads(get_setting(db, FORGOTTEN_KEY) or "{}")
    except ValueError:
        log.warning("Lista de Shorts ya recordados dañada: se empieza de cero")
        alerted = {}
    if not isinstance(alerted, dict):
        log.warning("Lista de Shorts ya recordados con otro formato: se empieza de cero")
        alerted = {}
    alerted = {
        key: when
        for key, when in alerted.items()
        if isinstance(when, str) and _recent(when, now, FORGOTTEN_REPEAT)
    }
    made = 0
    for item in forgotten_shorts(db, now):
        project, n = item["project"], len(item["pending"])
        key = str(project.id)
        if key in alerted:
            continue
        tail = (
            f" lleva {item['days']} días publicado y tiene {n} Short{'' if n == 1 else 's'} "
            "sin subir (visitas gratis). Si ya lo subiste, márcalo en la pestaña Shorts"
        )
        title = (
            project.title
            if len(project.title) <= 190 - len(tail)
            else project.title[: 185 - len(tail)] + "…"
        )
        # Primero se apunta: si algo falla después, se pierde un aviso en vez de repetirlo.
        alerted[key] = now.isoformat(timespec="seconds")
        set_setting(db, FORGOTTEN_KEY, json.dumps(alerted))
        agenda.add_auto(db, f"«{title}»{tail}", now)
        made += 1
    return made


MISSED_AFTER_HOURS = 3  # horas después de la hora de publicar para dar el aviso
MISSED_KEY = "missed_publish_day"  # el día en que ya se avisó


def check_missed_publish(db: Session, now: datetime | None = None) -> bool:
    """El día de publicar, unas horas después de la hora elegida, si hay un vídeo listo y
    YouTube aún no lo tiene (no está enlazado a ningún vídeo), JARVIS lo recuerda una vez.
    Se llama justo después de leer las cifras de YouTube: así se sabe que están al día."""
    from app import agenda
    from app.agenda import WEEKDAYS

    now = now or datetime.now()
    day, hour = publish_slot(db)
    today = now.strftime("%Y-%m-%d")
    # Con una hora tardía (21:00 o más) el aviso llega a las 23, no al día siguiente.
    if now.weekday() != day or now.hour < min(hour + MISSED_AFTER_HOURS, 23):
        return False
    if get_setting(db, MISSED_KEY) == today:
        return False
    ready = ready_to_upload(db)
    if not ready:
        return False
    from app.analytics import _published
    from app.pipeline.end_screen import _is_short_title, _short_titles

    # Si hoy ya se subió un vídeo largo de este canal (o uno aún sin enlazar porque en
    # YouTube lleva otro título), no se molesta. Los Shorts y el otro canal no cuentan.
    short_titles = _short_titles(db)
    channel_of = {p.id: p.channel_id for p in db.scalars(select(Project))}
    short_projects = {p.id for p in db.scalars(select(Project).where(Project.duration == "Short"))}
    for video in db.scalars(select(Video)):
        if video.project_id is not None and (
            video.project_id in short_projects
            or channel_of.get(video.project_id) != ready[-1].channel_id
        ):
            continue  # un Short, o un vídeo del otro canal
        title = video.title or ""
        if "#short" in title.lower() or _is_short_title(title, short_titles):
            continue
        if (d := _published(video)) and d.date() == now.date():
            return False
    # Primero se apunta: si algo falla después, se pierde un aviso en vez de repetirlo.
    set_setting(db, MISSED_KEY, today)
    latest = ready[-1]  # el último terminado: el que suele tocar hoy
    title = latest.title if len(latest.title) <= 60 else latest.title[:59] + "…"
    more = f" (y {len(ready) - 1} más listos)" if len(ready) > 1 else ""
    agenda.add_auto(
        db,
        f"Hoy {WEEKDAYS[day]} tocaba publicar «{title}»{more} a las {hour:02d}:00 y aún no "
        "lo veo en YouTube. Si ya lo subiste, enlázalo en Rendimiento",
        now,
    )
    return True


POLL_KEY = "community_poll_alerted"  # vídeos largos para los que ya se propuso encuesta
POLL_DAYS = range(1, 4)  # del día siguiente a publicar hasta 3 días después
POLL_OTHER = "Otra (en comentarios)"


def poll_for(db: Session, project: Project) -> tuple[str, list[str]]:
    """Una encuesta corta para la pestaña Comunidad tras publicar `project`: la pregunta y
    3 o 4 opciones. En canales de marcas pregunta qué historia toca después (con marcas
    del banco que aún no se hicieron: así el público elige el próximo vídeo); en otros
    nichos, qué le pareció el vídeo."""
    from app import ideas_bank, niche

    channel = db.get(Channel, project.channel_id) if project.channel_id else None
    if niche.is_brands(niche.kit_for(db, channel).niche):
        done = [
            p.topic
            for p in db.scalars(select(Project).where(Project.channel_id == project.channel_id))
        ]
        brands = []
        for idea in ideas_bank.fresh_ideas(done, limit=6):
            brand = idea["topic"].split(":")[0].strip()
            if brand and len(brand) <= 20 and brand not in brands:
                brands.append(brand)
        if len(brands) >= 2:
            return "¿Qué historia cuento en el próximo vídeo?", [*brands[:3], POLL_OTHER]
    return "¿Qué te pareció este vídeo?", [
        "🔥 Quiero una segunda parte",
        "👍 Me gustó",
        "🤔 Prefiero otro tema",
    ]


def check_community_poll(db: Session, now: datetime | None = None) -> bool:
    """El día después de publicar un vídeo largo, JARVIS propone una encuesta para la
    pestaña Comunidad (con las opciones listas para copiar): hace que la gente vuelva al
    canal entre vídeo y vídeo. Hasta 3 días después (por si el programa estuvo cerrado),
    una vez por vídeo; si hay varios, el más nuevo."""
    from app import agenda
    from app.analytics import _published
    from app.pipeline.end_screen import _is_short_title, _short_titles

    now = now or datetime.now()
    try:
        alerted = json.loads(get_setting(db, POLL_KEY) or "[]")
    except ValueError:
        alerted = None
    if not isinstance(alerted, list):
        log.warning("Lista de encuestas ya propuestas dañada: se empieza de cero")
        alerted = []
    done = [x for x in alerted if isinstance(x, str)]
    short_titles = _short_titles(db)
    best = None
    window: list[str] = []  # todos los que tocaba: con una encuesta basta para todos
    for video in db.scalars(select(Video).where(Video.project_id.is_not(None))):
        project = db.get(Project, video.project_id)
        title = video.title or ""
        if project is None or project.duration == "Short" or video.video_id in done:
            continue
        if "#short" in title.lower() or _is_short_title(title, short_titles):
            continue
        published = _published(video)
        if published is None or (now.date() - published.date()).days not in POLL_DAYS:
            continue
        window.append(video.video_id)
        if best is None or published > best[0]:
            best = (published, video, project)
    if best is None:
        return False
    _, video, project = best
    question, options = poll_for(db, project)  # si falla aquí, se intenta en la próxima
    text = poll_text(project.title, question, options)
    # Se apunta antes de dejar el aviso: si algo falla después, se pierde en vez de repetirse.
    set_setting(db, POLL_KEY, json.dumps([*done, *window][-50:]))
    log.info("Propuesta de encuesta para Comunidad: %s", video.video_id)
    agenda.add_auto(db, text, now)
    return True


def poll_text(title: str, question: str, options: list[str]) -> str:
    """El aviso entero (cabe en los 200 caracteres de un recordatorio, opciones incluidas)."""
    return f"📊 Encuesta para Comunidad («{_clip(title, 20)}»): {question} " + " / ".join(options)


RISK_KEY = "streak_risk_week"  # la semana (ISO) en que ya se avisó de la racha en peligro
RISK_FROM_HOUR = 10  # el sábado, desde esta hora (con tiempo para subir el vídeo)


def check_streak_risk(db: Session, now: datetime | None = None) -> bool:
    """El fin de semana, si llevas al menos una semana de racha y esta semana aún no ha
    salido el vídeo largo, JARVIS avisa una vez de que la racha se corta el domingo (con
    cuántos vídeos tienes listos para subir). Se llama justo después de leer las cifras
    de YouTube; con un vídeo suelto más nuevo que puede ser de ese canal, no dice nada."""
    from app import agenda

    now = now or datetime.now()
    if now.weekday() not in (5, 6) or (now.weekday() == 5 and now.hour < RISK_FROM_HOUR):
        return False
    year, week, _ = now.isocalendar()
    this_week = f"{year}-W{week:02}"
    if get_setting(db, RISK_KEY) == this_week:
        return False
    channels = list(db.scalars(select(Channel).order_by(Channel.id)))
    several = len(channels) > 1
    scheduled = set(
        db.scalars(select(Project.channel_id).where(Project.status == "Programado"))
    )  # con un vídeo ya programado en YouTube Studio, la racha no corre peligro
    at_risk = []
    for channel in channels if several else [None]:
        streak = publishing_streak(db, now, channel.id if channel else None)
        if not streak or streak["weeks"] < 1 or streak["this_week"] or streak.get("uncertain"):
            continue
        if (channel.id in scheduled) if channel else scheduled:
            continue
        at_risk.append((channel, streak["weeks"]))
    if not at_risk:
        return False
    when = "mañana" if now.weekday() == 5 else "hoy a medianoche"
    ids = {channel.id for channel, _ in at_risk if channel}
    ready = [
        p
        for p in ready_to_upload(db)
        if p.status != "Programado" and (not several or p.channel_id in ids)
    ]
    if len(at_risk) == 1:
        channel, weeks = at_risk[0]
        whose = f" de «{_clip(channel.name, 25)}»" if channel else ""
        plural = "" if weeks == 1 else "s"
        head = f"🔥 Tu racha{whose} de {weeks} semana{plural} se corta {when}"
    else:
        names = ", ".join(f"«{_clip(channel.name, 20)}»" for channel, _ in at_risk)
        head = f"🔥 Las rachas de {names} se cortan {when}"
    n = len(ready)
    tail = (
        f": tienes {n} vídeo{'' if n == 1 else 's'} listo{'' if n == 1 else 's'}, "
        f"{'súbelo' if n == 1 else 'sube uno'} y mantén la racha"
        if n
        else ": aún no ha salido el vídeo largo de esta semana. Si te da tiempo, publica uno"
    )
    before = get_setting(db, RISK_KEY) or ""
    # Se apunta antes de dejar el aviso, para no repetirlo.
    set_setting(db, RISK_KEY, this_week)
    log.info("Aviso de racha en peligro (%s)", this_week)
    try:
        agenda.add_auto(db, head + tail, now)
    except Exception:
        # El aviso no se guardó: se desapunta para intentarlo en la próxima lectura.
        log.exception("No se pudo dejar el aviso de racha en peligro")
        db.rollback()
        set_setting(db, RISK_KEY, before)
        raise
    return True


REPLY_KEY = "reply_comments_alerted"  # vídeos para los que ya se recordó contestar
REPLY_HOURS = (3, 24)  # de unas horas después de publicar hasta el día siguiente
REPLY_UNKNOWN_AFTER = 18  # sin la cifra de comentarios, se avisa igual al final del plazo


def check_reply_comments(db: Session, now: datetime | None = None) -> bool:
    """Unas horas después de publicar un vídeo largo, si ya tiene comentarios (o no se
    sabe), JARVIS recuerda contestar a los primeros: YouTube premia la conversación al
    principio. Solo con la hora exacta de publicación; una vez por vídeo; si hay varios,
    un solo aviso con el más nuevo."""
    from app import agenda
    from app.analytics import _published
    from app.models import VideoStat
    from app.pipeline.end_screen import _is_short_title, _short_titles

    now = now or datetime.now()
    try:
        alerted = json.loads(get_setting(db, REPLY_KEY) or "[]")
    except ValueError:
        alerted = None
    if not isinstance(alerted, list):
        log.warning("Lista de recordatorios de comentarios dañada: se empieza de cero")
        alerted = []
    done = [x for x in alerted if isinstance(x, str)]
    short_titles = _short_titles(db)
    pending: list[tuple[datetime, Video, int | None]] = []
    for video in db.scalars(select(Video).where(Video.project_id.is_not(None))):
        title = video.title or ""
        if video.video_id in done or "T" not in (video.published or ""):
            continue  # ya avisado, o sin la hora exacta (no se sabe si pasaron unas horas)
        published = _published(video)
        if published is None:
            continue
        hours = (now - published).total_seconds() / 3600
        if not REPLY_HOURS[0] <= hours <= REPLY_HOURS[1]:
            continue
        if "#short" in title.lower() or _is_short_title(title, short_titles):
            continue
        project = db.get(Project, video.project_id)
        if project is None or project.duration == "Short":
            continue
        last = db.scalars(
            select(VideoStat)
            .where(VideoStat.video_id == video.video_id)
            .order_by(VideoStat.taken_at.desc())
            .limit(1)
        ).first()
        fresh = last is not None and now - last.taken_at <= SLOW_FRESH
        comments = last.comments if fresh else None
        if comments == 0:
            continue  # aún nadie ha comentado: se mira en la próxima lectura
        if comments is None and hours < REPLY_UNKNOWN_AFTER:
            continue  # no se sabe cuántos hay: se espera a una lectura con la cifra
        pending.append((published, video, comments))
    if not pending:
        return False
    pending.sort(key=lambda item: item[0], reverse=True)
    _, newest, comments = pending[0]
    more = f" (y {len(pending) - 1} más)" if len(pending) > 1 else ""
    if comments:
        plural = "" if comments == 1 else "s"
        what = f"ya tiene {comments} comentario{plural}: contesta a los primeros ahora"
    else:
        what = "lleva unas horas publicado: mira si hay comentarios y contesta a los primeros"
    text = (
        f"💬 «{_clip(newest.title, 30)}»{more} {what} (YouTube premia la conversación al "
        "principio). Ideas en Rendimiento → «Lo que pide tu audiencia»"
    )
    # Se apunta antes de dejar el aviso, para no repetirlo.
    set_setting(db, REPLY_KEY, json.dumps([*done, *(v.video_id for _, v, _c in pending)][-50:]))
    log.info("Recordatorio de contestar comentarios: %s vídeo(s)", len(pending))
    try:
        agenda.add_auto(db, text, now)
    except Exception:
        # El aviso no se guardó: se desapunta para intentarlo en la próxima lectura.
        log.exception("No se pudo dejar el recordatorio de contestar comentarios")
        db.rollback()
        set_setting(db, REPLY_KEY, json.dumps(done[-50:]))
        raise
    return True


STUDIO_KEY = "studio_data_alerted"  # vídeos a los que ya se pidió copiar CTR y retención
STUDIO_DAYS = range(2, 6)  # a los 2 días YouTube Studio ya tiene cifras fiables


def check_studio_data(db: Session, now: datetime | None = None) -> bool:
    """A los 2 días de publicar un vídeo largo, si en Rendimiento le faltan el CTR o el %
    visto (se copian a mano de YouTube Studio), JARVIS recuerda apuntarlos: sin ellos el
    análisis no sabe si falla la miniatura o el gancho. Una vez por vídeo (hasta el 5.º
    día, por si el programa estuvo cerrado); si hay varios, un solo aviso."""
    from app import agenda
    from app.analytics import _published
    from app.pipeline.end_screen import _is_short_title, _short_titles

    now = now or datetime.now()
    try:
        alerted = json.loads(get_setting(db, STUDIO_KEY) or "[]")
    except ValueError:
        alerted = None
    if not isinstance(alerted, list):
        log.warning("Lista de vídeos sin datos de Studio ya avisados dañada: se empieza de cero")
        alerted = []
    done = [x for x in alerted if isinstance(x, str)]
    short_titles = _short_titles(db)
    pending: list[tuple[datetime, Video]] = []
    for video in db.scalars(select(Video).where(Video.project_id.is_not(None))):
        project = db.get(Project, video.project_id)
        title = video.title or ""
        if project is None or project.duration == "Short" or video.video_id in done:
            continue
        if "#short" in title.lower() or _is_short_title(title, short_titles):
            continue
        kept = (video.retention, video.retention_30s, video.retention_mid)
        if video.ctr is not None and any(x is not None for x in kept):
            continue  # ya tiene lo importante (el CTR y algún dato de cuánto ven)
        published = _published(video)
        if published is None or (now.date() - published.date()).days not in STUDIO_DAYS:
            continue
        pending.append((published, video))
    if not pending:
        return False
    pending.sort(key=lambda item: item[0], reverse=True)
    newest = pending[0][1]
    more = f" (y {len(pending) - 1} más)" if len(pending) > 1 else ""
    text = (
        f"📝 Copia de YouTube Studio el CTR y el % visto de «{_clip(newest.title, 35)}»{more} "
        "en Rendimiento (las casillas vacías): sin ellos no sé si falla la miniatura o el gancho"
    )
    # Se apunta antes de dejar el aviso, para no repetirlo.
    set_setting(db, STUDIO_KEY, json.dumps([*done, *(v.video_id for _, v in pending)][-50:]))
    log.info("Aviso de datos de YouTube Studio: %s vídeo(s)", len(pending))
    try:
        agenda.add_auto(db, text, now)
    except Exception:
        # El aviso no se guardó: se desapunta para intentarlo en la próxima lectura.
        log.exception("No se pudo dejar el aviso de datos de YouTube Studio")
        db.rollback()
        set_setting(db, STUDIO_KEY, json.dumps(done[-50:]))
        raise
    return True


LOVED_KEY = "loved_video_alerted"  # vídeos que ya se avisó que gustan mucho
LOVED_RATIO = 2  # el doble (o más) de «me gusta» por visita que lo normal en el canal
LOVED_MIN_VIEWS = 100  # con menos visitas, el porcentaje baila demasiado
LOVED_MIN_OTHERS = 5  # vídeos largos con que comparar
LOVED_DAYS = (3, 30)  # ni recién salido ni muy viejo (para que la segunda parte llegue a tiempo)


def _check_standout(
    db: Session,
    now: datetime,
    key: str,
    rate_of,
    make_text,
    kind: str,
    what: str,
    min_views: int = LOVED_MIN_VIEWS,
    worth=None,
) -> bool:
    """Busca el vídeo largo reciente (3–30 días, con cifras recientes y 100+ visitas) cuyo
    `rate_of(fila)` sea el doble (o más) que lo normal en su canal, y deja un aviso con
    `make_text(título, valor, normal)`. Una vez por vídeo (apuntado en `key`)."""
    from statistics import median

    from app import agenda, analytics
    from app.pipeline.end_screen import _short_titles

    try:
        alerted = json.loads(get_setting(db, key) or "[]")
    except ValueError:
        alerted = None
    if not isinstance(alerted, list):
        log.warning("Lista dañada de avisos ya dados (%s): se empieza de cero", what)
        alerted = []
    done = [x for x in alerted if isinstance(x, str)]
    short_titles = _short_titles(db)
    rated = []
    for r in analytics.video_rows(db, now):
        if _is_short_row(r, short_titles) or r["views"] < min_views:
            continue
        rate = rate_of(r)
        if rate is not None:
            rated.append((r, rate))
    several = (db.scalar(select(func.count()).select_from(Channel)) or 0) > 1
    # Lo normal sale de vídeos con al menos unos días (los recién salidos aún bailan).
    settled = [(r, rate) for r, rate in rated if r["days"] >= LOVED_DAYS[0]]
    for row, rate in rated:  # del más nuevo al más viejo
        if not row["project_id"] or row["video_id"] in done:
            continue
        if not LOVED_DAYS[0] <= row["days"] <= LOVED_DAYS[1]:
            continue
        if not row.get("updated") or now - row["updated"] > SLOW_FRESH:
            continue  # su última cifra es vieja (no salió en la última lectura): no se juzga
        if worth is not None and not worth(row):
            continue  # pocos casos para fiarse (p. ej. dos comentarios)
        # Con varios canales, lo normal es el de su canal (los sueltos no se sabe de cuál son).
        others = [
            other_rate
            for r, other_rate in settled
            if r["video_id"] != row["video_id"]
            and (r["channel_id"] == row["channel_id"] or (not several and r["channel_id"] is None))
        ]
        if len(others) < LOVED_MIN_OTHERS:
            continue
        normal = median(others)
        if normal <= 0 or rate < normal * LOVED_RATIO:
            continue
        text = make_text(row["title"], rate, normal)
        # Se apunta antes de dejar el aviso, para no repetirlo.
        set_setting(db, key, json.dumps([*done, row["video_id"]][-50:]))
        log.info("Aviso de %s: %s", what, row["video_id"])
        try:
            agenda.add_auto(db, text, now, kind)
        except Exception:
            # El aviso no se guardó: se desapunta para intentarlo en la próxima lectura.
            log.exception("No se pudo dejar el aviso (%s)", what)
            db.rollback()
            set_setting(db, key, json.dumps(done[-50:]))
            raise
        return True
    return False


def check_loved_video(db: Session, now: datetime | None = None) -> bool:
    """Si un vídeo largo reciente tiene el doble (o más) de «me gusta» por visita que lo
    normal en tu canal, JARVIS lo celebra y propone una segunda parte o un vídeo parecido:
    a tu público le encanta ese tema. Una vez por vídeo; si hay varios, el más nuevo."""
    return _check_standout(
        db,
        now or datetime.now(),
        LOVED_KEY,
        lambda r: r["like_rate"],
        loved_text,
        "milestone",
        "vídeo que gusta mucho",
    )


TALKED_KEY = "talked_video_alerted"  # vídeos que ya se avisó que dan que hablar
TALKED_MIN_VIEWS = 500  # los comentarios son pocos: con menos visitas, uno solo lo dispara
TALKED_MIN_COMMENTS = 10  # y hacen falta unos cuantos para hablar de «charla»


def _comment_rate(row: dict) -> float | None:
    """Comentarios por cada 1.000 visitas (None si YouTube no da los comentarios)."""
    if row.get("comments") is None or not row["views"]:
        return None
    return row["comments"] / row["views"] * 1000


def check_talked_video(db: Session, now: datetime | None = None) -> bool:
    """Si un vídeo largo reciente tiene el doble (o más) de comentarios por visita que lo
    normal en tu canal, JARVIS propone fijar un comentario con una pregunta para que siga
    la conversación (YouTube premia los vídeos con charla). Una vez por vídeo."""
    return _check_standout(
        db,
        now or datetime.now(),
        TALKED_KEY,
        _comment_rate,
        talked_text,
        "reminder",
        "vídeo que da que hablar",
        min_views=TALKED_MIN_VIEWS,
        worth=lambda r: (r.get("comments") or 0) >= TALKED_MIN_COMMENTS,
    )


def talked_text(title: str, rate: float, normal: float) -> str:
    """El aviso (cabe en los 200 caracteres de un recordatorio)."""

    def num(value: float) -> str:
        return f"{value:.1f}".replace(".", ",").removesuffix(",0")

    return (
        f"💬 «{_clip(title, 35)}» da que hablar: {num(rate)} comentarios por cada 1.000 visitas "
        f"(lo normal: {num(normal)}). Fija un comentario con una pregunta para seguir la charla"
    )


def loved_text(title: str, rate: float, normal: float) -> str:
    """El aviso (cabe en los 200 caracteres de un recordatorio)."""

    def pct(value: float) -> str:
        return f"{value:.1f}".replace(".", ",")

    return (
        f"❤️ «{_clip(title, 35)}» gusta mucho: {pct(rate)} % de «me gusta» (lo normal en tu "
        f"canal: {pct(normal)} %). Haz una segunda parte o un vídeo parecido"
    )


SLOW_KEY = "slow_start_alerted"  # vídeos a los que ya se propuso cambiar la miniatura
SLOW_RATIO = 0.5  # va a menos de la mitad de lo normal a su edad
SLOW_HOURS = (24, 96)  # del primer día al cuarto: a tiempo de que otra miniatura ayude
SLOW_FRESH = timedelta(hours=12)  # solo con una cifra reciente del vídeo


def check_slow_start(db: Session, now: datetime | None = None) -> bool:
    """Si un vídeo largo recién publicado va a menos de la mitad de lo que suelen llevar
    tus vídeos a su misma edad, JARVIS propone probar otra de sus miniaturas (el programa
    hace 3): es lo que más rápido cambia los clics. Una vez por vídeo; si hay varios, el
    más nuevo. Sin al menos 3 vídeos con que comparar, no dice nada."""
    from app import agenda, analytics

    now = now or datetime.now()
    try:
        alerted = json.loads(get_setting(db, SLOW_KEY) or "[]")
    except ValueError:
        alerted = None
    if not isinstance(alerted, list):
        log.warning("Lista de vídeos flojos ya avisados dañada: se empieza de cero")
        alerted = []
    done = [x for x in alerted if isinstance(x, str)]
    from app.pipeline.end_screen import _short_titles

    rows = analytics.video_rows(db, now)
    short_titles = _short_titles(db)
    longs = [r for r in rows if not _is_short_row(r, short_titles)]  # sin Shorts sueltos
    for row in longs:  # del más nuevo al más viejo
        if not row["project_id"] or row["video_id"] in done:
            continue
        if not row.get("updated"):
            continue
        if now - row["updated"] > SLOW_FRESH:
            continue  # su última cifra es vieja (no salió en la última lectura): no se juzga
        hours = (row["updated"] - row["published_at"]).total_seconds() / 3600
        if not SLOW_HOURS[0] <= hours <= SLOW_HOURS[1]:
            continue
        compared = analytics.same_age(db, rows, row, peers=longs)
        if not compared or compared["ratio"] >= SLOW_RATIO:
            continue
        text = slow_text(row["title"], row["views"], compared)
        # Se apunta antes de dejar el aviso, para no repetirlo.
        set_setting(db, SLOW_KEY, json.dumps([*done, row["video_id"]][-50:]))
        log.info("Aviso de vídeo que arranca flojo: %s", row["video_id"])
        try:
            agenda.add_auto(db, text, now)
        except Exception:
            # El aviso no se guardó: se desapunta para intentarlo en la próxima lectura.
            log.exception("No se pudo dejar el aviso de vídeo que arranca flojo")
            db.rollback()
            set_setting(db, SLOW_KEY, json.dumps(done[-50:]))
            raise
        return True
    return False


def slow_text(title: str, views: int, compared: dict) -> str:
    """El aviso (cabe en los 200 caracteres de un recordatorio)."""
    from app.skills import number

    return (
        f"🐢 «{_clip(title, 30)}» arranca flojo: {number(views)} visitas a las "
        f"{compared['hours']} h (lo normal en tu canal: {number(compared['normal'])}). Prueba "
        "otra miniatura en YouTube Studio: hay más en la pestaña Miniaturas del proyecto"
    )


BREAKOUT_KEY = "breakout_short_alerted"  # Shorts que ya se avisó que despegan
BREAKOUT_RATIO = 3  # el triple (o más) de lo que suelen llevar tus Shorts a su edad
BREAKOUT_HOURS = (24, 14 * 24)  # del primer día a las dos semanas
BREAKOUT_MIN_VIEWS = 300  # con menos, «×3» puede ser 30 visitas: no hay nada que celebrar


def _is_short_row(row: dict, short_titles: set[str]) -> bool:
    """¿Esta fila de Rendimiento es un Short? (por su proyecto, «#shorts» o por ser uno de
    los títulos que preparó el programa: en YouTube suelen ir sin enlazar)."""
    from app.pipeline.end_screen import _is_short_title

    title = row.get("title") or ""
    return (
        bool(row.get("is_short"))
        or "#short" in title.lower()
        or (_is_short_title(title, short_titles))
    )


def check_breakout_short(db: Session, now: datetime | None = None) -> bool:
    """Si un Short reciente lleva el triple (o más) de visitas que tus otros Shorts a su
    misma edad, JARVIS propone hacer un vídeo largo de ese tema: la gente ya ha dicho que
    le interesa. Una vez por Short; si hay varios, el más nuevo. Sin al menos 3 Shorts con
    que comparar, no dice nada."""
    from app import agenda, analytics
    from app.pipeline.end_screen import _short_titles

    now = now or datetime.now()
    try:
        alerted = json.loads(get_setting(db, BREAKOUT_KEY) or "[]")
    except ValueError:
        alerted = None
    if not isinstance(alerted, list):
        log.warning("Lista de Shorts que despegan ya avisados dañada: se empieza de cero")
        alerted = []
    done = [x for x in alerted if isinstance(x, str)]
    rows = analytics.video_rows(db, now)
    short_titles = _short_titles(db)
    shorts = [r for r in rows if _is_short_row(r, short_titles)]
    for row in shorts:  # del más nuevo al más viejo
        if row["video_id"] in done or not row.get("updated"):
            continue
        if now - row["updated"] > SLOW_FRESH:
            continue  # su última cifra es vieja: no se juzga
        hours = (row["updated"] - row["published_at"]).total_seconds() / 3600
        if not BREAKOUT_HOURS[0] <= hours <= BREAKOUT_HOURS[1]:
            continue
        compared = analytics.same_age(db, rows, row, peers=shorts)
        if not compared or compared["ratio"] < BREAKOUT_RATIO:
            continue
        if row["views"] < BREAKOUT_MIN_VIEWS:
            continue
        text = breakout_text(row["title"], row["views"], compared)
        # Se apunta antes de dejar el aviso, para no repetirlo.
        set_setting(db, BREAKOUT_KEY, json.dumps([*done, row["video_id"]][-50:]))
        log.info("Aviso de Short que despega: %s", row["video_id"])
        try:
            agenda.add_auto(db, text, now, "milestone")
        except Exception:
            # El aviso no se guardó: se desapunta para intentarlo en la próxima lectura.
            log.exception("No se pudo dejar el aviso de Short que despega")
            db.rollback()
            set_setting(db, BREAKOUT_KEY, json.dumps(done[-50:]))
            raise
        return True
    return False


def breakout_text(title: str, views: int, compared: dict) -> str:
    """El aviso (cabe en los 200 caracteres de un recordatorio)."""
    from app.skills import number

    title = re.sub(r"\s*#shorts?\b", "", title, flags=re.IGNORECASE).strip() or title
    times = f"{compared['ratio']:.0f}"
    return (
        f"🚀 Tu Short «{_clip(title, 30)}» va a ×{times} de lo normal ({number(views)} visitas "
        f"a las {compared['hours']} h). Ese tema engancha: haz un vídeo largo sobre él o una "
        "segunda parte"
    )


UNLINKED_KEY = "unlinked_shorts_alerted"  # Shorts ya avisados por no llevar al largo
UNLINKED_RECENT = timedelta(days=14)  # solo Shorts subidos hace poco (los viejos, no)


def check_unlinked_shorts(db: Session, now: datetime | None = None) -> int:
    """Si un Short recién subido no tiene en la descripción el enlace a su vídeo largo,
    JARVIS lo dice una vez (Telegram y pantalla), en un solo mensaje si son varios: así no
    se pierde la gente que llega por el Short. Devuelve cuántos Shorts avisó. Si falla con
    un vídeo, sigue con los demás y al final lo dice (Rendimiento lo enseña)."""
    from app import agenda
    from app.analytics import published_local
    from app.pipeline import monetization

    now = now or datetime.now()
    try:
        alerted = json.loads(get_setting(db, UNLINKED_KEY) or "[]")
    except ValueError:
        alerted = None
    if not isinstance(alerted, list):
        log.warning("Lista de Shorts sin enlace ya avisados dañada: se pueden repetir avisos")
        alerted = []
    done = {x for x in alerted if isinstance(x, str)}
    recent: set[str] = set()  # los Shorts aún dentro de los 14 días (lo demás se olvida)
    pending: list[tuple[str, str]] = []  # (Short, vídeo largo) que hay que avisar esta vez
    pending_ids: list[str] = []
    failed: list[int] = []
    for project in db.scalars(select(Project).where(Project.status == "Publicado")):
        prepared = jobs.get_result(db, project.id, "shorts") or {}
        if not prepared.get("shorts"):
            continue
        try:
            found = monetization.uploaded_shorts(db, project, {"shorts": prepared}) or {}
        except Exception:  # noqa: BLE001 — se sigue con los demás y se dice al final
            log.exception("No se pudieron revisar los Shorts del proyecto %s", project.id)
            db.rollback()
            failed.append(project.id)
            continue
        for short in found.get("shorts") or []:
            published = published_local(short.get("published") or "")
            if published is None or not timedelta(0) <= now - published <= UNLINKED_RECENT:
                continue
            # Se recuerda mientras esté dentro de los 14 días, aunque esta vez no se sepa si
            # enlaza: si no, una lectura sin descripción haría repetir el aviso.
            recent.add(short["video_id"])
            if short.get("linked") is not False or short["video_id"] in done:
                continue  # enlaza, no se sabe (sin descripción leída) o ya se avisó
            done.add(short["video_id"])
            pending_ids.append(short["video_id"])
            pending.append((short.get("title") or "sin título", project.title))
    if pending:
        # Primero se apunta: si algo falla después, se pierde un aviso en vez de repetirlo.
        set_setting(db, UNLINKED_KEY, json.dumps(sorted(done)))
        log.info("Aviso de %s Short(s) sin enlace", len(pending))
        try:
            agenda.add_auto(db, _unlinked_text(pending), now)
        except Exception:
            # El mensaje no se guardó: se desapuntan para que se avisen en la próxima lectura.
            log.exception("No se pudo dejar el aviso de Shorts sin enlace")
            db.rollback()
            set_setting(db, UNLINKED_KEY, json.dumps(sorted(done - set(pending_ids))))
            raise
    if not failed and done - recent:  # olvida los que ya salieron de los 14 días
        set_setting(db, UNLINKED_KEY, json.dumps(sorted(done & recent)))
    if failed:
        raise RuntimeError(f"No se pudieron revisar los Shorts de los proyectos {failed}")
    return len(pending)


def _clip(text: str, size: int) -> str:
    return text if len(text) <= size else text[: size - 1] + "…"


def _unlinked_text(pending: list[tuple[str, str]]) -> str:
    """Un solo aviso para todos los Shorts sin enlace de esta lectura (la primera vez que se
    leen las cifras puede haber varios y no conviene mandar un mensaje por cada uno)."""
    tip = "Ponlo en «Vídeo relacionado» en YouTube Studio (si ya lo hiciste, ignora esto)"
    if len(pending) == 1:
        title, long_title = pending[0]
        return f"Tu Short «{_clip(title, 45)}» no enlaza a «{_clip(long_title, 35)}». {tip}"
    longs = list(dict.fromkeys(long_title for _, long_title in pending))
    where = f"a «{_clip(longs[0], 35)}»" if len(longs) == 1 else "a su vídeo largo"
    return (
        f"{len(pending)} Shorts tuyos no enlazan {where}. Mira cuáles en el control de calidad "
        "del vídeo y ponles «Vídeo relacionado» en YouTube Studio (si ya lo hiciste, ignora esto)"
    )


def _recent(raw: str, now: datetime, span: timedelta) -> bool:
    """¿`raw` (fecha guardada) es de hace menos de `span`? Una fecha del futuro (reloj
    cambiado) o rara no cuenta, para no callar el aviso para siempre."""
    try:
        return timedelta(0) <= now - datetime.fromisoformat(raw) < span
    except (ValueError, TypeError):
        return False


def _shorts_queue(db: Session, channel_id: int | None = None) -> list[dict]:
    """Shorts preparados que aún no has subido, empezando por los del vídeo más reciente
    (de todos los canales, o solo de `channel_id`)."""
    done = uploaded_shorts(db)
    queue = []
    query = select(Project).order_by(Project.id.desc())
    if channel_id is not None:
        query = query.where(Project.channel_id == channel_id)
    for project in db.scalars(query.limit(10)):
        for n, short in enumerate(
            (jobs.get_result(db, project.id, "shorts") or {}).get("shorts", []), 1
        ):
            key = f"{project.id}:{n}"
            if key not in done:
                queue.append(
                    {
                        "key": key,
                        "title": short.get("title") or project.title,
                        "channel_id": project.channel_id,
                    }
                )
    return queue


def bank_suggestion(db: Session, channel=None, avoid: tuple[str, ...] = ()) -> str | None:
    """Una historia concreta del banco de ideas (ya entre «») que aún no se hizo, para
    cuando no hay nada en marcha. Se salta las de todos los canales (tema y título: que
    los dos amigos no hagan la misma) y las de `avoid` (ya propuestas a otro canal).
    Solo en canales de marcas (los demás nichos tienen su propio banco, que hace Gemini).
    Si falla, None: el plan sale igual."""
    from app import ideas_bank, niche

    try:
        channel = channel if channel is not None else niche.main_channel(db)
        if not niche.is_brands(niche.kit_for(db, channel).niche):
            return None
        done = [t for row in db.execute(select(Project.topic, Project.title)) for t in row if t]
        ideas = ideas_bank.fresh_ideas([*done, *avoid], limit=1)
    except Exception:  # noqa: BLE001 — es un extra del plan
        log.exception("No se pudo buscar una idea del banco para el plan")
        db.rollback()
        return None
    if not ideas:
        return None
    topic = ideas[0]["topic"]
    # Entre comillas, salvo si ya las lleva dentro («Toys «R» Us…» quedaría «…««»»).
    return topic if "«" in topic else f"«{topic}»"


def weekly_plan(db: Session, now: datetime | None = None) -> dict:
    from app.agenda import WEEKDAYS

    now = now or datetime.now()
    day, hour = publish_slot(db)
    when = f"el {WEEKDAYS[day]} a las {hour}:00"
    ready = ready_to_upload(db)
    named = None  # el proyecto que nombra la línea del vídeo largo (para no repetirlo)
    if ready:
        named = ready[0].id
        qc = project_review(db, ready[0])
        long_text = f"Sube «{ready[0].title}» {when} (nota {qc['score']}/100)."
        if qc["counts"]["fail"] or qc["score"] < 85:
            long_text += " Antes, mejora lo que marca el Control de calidad."
    else:
        pending = next_steps(db)
        steps = [(p, s) for p, s in pending if s["stage"]]
        if steps:
            project, step = steps[0]
            named = project.id
            long_text = f"Termina «{project.title}» antes del {WEEKDAYS[day]}: {step['text']}."
        elif pending:  # uno se está haciendo solo: no es momento de empezar otro
            project = pending[0][0]
            named = project.id
            long_text = f"«{project.title}» se está haciendo solo: cuando termine, revísalo."
        elif idea := bank_suggestion(db):
            long_text = (
                f"No hay ningún vídeo en marcha. Empieza hoy uno: {idea} (o di «banco de "
                "ideas» para ver más)."
            )
        else:
            long_text = "No hay ningún vídeo en marcha: empieza uno hoy («banco de ideas»)."
    shorts = _shorts_queue(db)
    upcoming = [(now.weekday() + i) % 7 for i in range(7)]
    if get_setting(db, UPLOADED_DAY_KEY) == now.strftime("%Y-%m-%d"):
        upcoming = upcoming[1:]  # el Short de hoy ya está subido: el siguiente, otro día
    short_days = [d for d in upcoming if d in SHORTS_DAYS]
    schedule = [(d, s["title"], s["key"]) for d, s in zip(short_days, shorts, strict=False)]
    return {
        "publish_day": day,
        "publish_hour": hour,
        "long": long_text,
        "long_project_id": named,
        "shorts": [
            (WEEKDAYS[d] + (" (hoy)" if d == now.weekday() else ""), title)
            for d, title, _ in schedule
        ],
        "learning": LEARNING[now.weekday()],
        "today_publish": now.weekday() == day and bool(ready),
        "today_short": next((t for d, t, _ in schedule if d == now.weekday()), None),
        "today_short_key": next((k for d, _, k in schedule if d == now.weekday()), None),
        "ready": ready[0].title if ready else None,
    }


ANNIVERSARY_KEY = "anniversary_alerted"  # vídeos a los que ya se les recordó su aniversario
ANNIVERSARY_DAY_KEY = "anniversary_alerted_day"  # el último día con aviso (uno al día)
ANNIVERSARY_DAYS = (365, 395)  # del día que cumple un año a un mes después (por si el PC
# estuvo apagado esos días; cada vídeo se avisa una sola vez)
ANNIVERSARY_MIN_VIEWS = 300  # «fue bien»: al menos esto…
ANNIVERSARY_MIN_OTHERS = 2  # …y no menos que la mitad de tus vídeos largos (hacen falta otros)


ANNIVERSARY_START = "🎂 Hace un año de «"
ANNIVERSARY_END = (
    "», uno de los vídeos que mejor te fueron. Sácale un Short nuevo con su mejor momento: "
    "quien llegó este año no lo ha visto."
)


def anniversary_text(title: str) -> str:
    # Sin la cifra de visitas: de un vídeo de hace un año ya no se leen las cifras (solo
    # los últimos), así que sería vieja. El título se corta para que quepa entero (200).
    room = 200 - len(ANNIVERSARY_START) - len(ANNIVERSARY_END)
    return f"{ANNIVERSARY_START}{_clip(title, room)}{ANNIVERSARY_END}"


def check_anniversary(db: Session, now: datetime | None = None) -> bool:
    """Un año después de publicar un vídeo largo que fue bien (tantas visitas o más que la
    mitad de tus vídeos largos de su canal), JARVIS propone sacarle un Short nuevo. Una vez
    por vídeo y, como mucho, uno al día (si hay varios, el resto, los días siguientes).
    Las visitas pueden ser de hace meses (solo se releen los últimos vídeos): sirven para
    saber si fue bien, no se dicen."""
    from statistics import median

    from app import agenda, analytics
    from app.pipeline.end_screen import _short_titles

    now = now or datetime.now()
    try:
        alerted = json.loads(get_setting(db, ANNIVERSARY_KEY) or "[]")
    except ValueError:
        alerted = None
    if not isinstance(alerted, list):
        log.warning("Lista dañada de aniversarios ya avisados: se empieza de cero")
        alerted = []
    done = [x for x in alerted if isinstance(x, str)]
    today = now.date().isoformat()
    if get_setting(db, ANNIVERSARY_DAY_KEY) == today:
        return False  # ya hubo uno hoy
    short_titles = _short_titles(db)
    longs = [r for r in analytics.video_rows(db, now) if not _is_short_row(r, short_titles)]
    several = (db.scalar(select(func.count()).select_from(Channel)) or 0) > 1
    for row in longs:
        if row["video_id"] in done or not row["project_id"]:
            continue  # solo los hechos con el programa (uno suelto puede ser un Short)
        if row["weekday"] is None:
            continue  # sin fecha de publicación (la fila usa la de la primera cifra)
        age = (now.date() - row["published_at"].date()).days
        if not ANNIVERSARY_DAYS[0] <= age <= ANNIVERSARY_DAYS[1]:
            continue
        others = [
            r["views"]
            for r in longs
            if r["video_id"] != row["video_id"]
            and r["project_id"]
            and (r["channel_id"] == row["channel_id"] or not several)
        ]
        if len(others) < ANNIVERSARY_MIN_OTHERS:
            continue
        if row["views"] < max(ANNIVERSARY_MIN_VIEWS, median(others)):
            continue
        # Se apunta antes de dejar el aviso, para no repetirlo.
        before_day = get_setting(db, ANNIVERSARY_DAY_KEY) or ""
        set_setting(db, ANNIVERSARY_KEY, json.dumps([*done, row["video_id"]][-50:]))
        set_setting(db, ANNIVERSARY_DAY_KEY, today)
        log.info("Aviso de aniversario: %s", row["video_id"])
        try:
            agenda.add_auto(db, anniversary_text(row["title"]), now, "reminder")
        except Exception:
            # El aviso no se guardó: se desapunta para intentarlo en la próxima lectura.
            log.exception("No se pudo dejar el aviso de aniversario")
            db.rollback()
            set_setting(db, ANNIVERSARY_KEY, json.dumps(done[-50:]))
            set_setting(db, ANNIVERSARY_DAY_KEY, before_day)
            raise
        return True
    return False


BEST_HOOK_MIN = 3  # vídeos con el «% a los 30 s» apuntado para comparar
BEST_HOOK_MARGIN = 5  # puntos por encima de la media de los demás para destacarlo
WATCHED_MAX = 85  # un vídeo largo casi nunca pasa de aquí de «% visto»
BEST_HOOK_LAST = 10  # entre los últimos vídeos (lo de hace un año ya no dice tanto)


def best_hook(db: Session) -> dict | None:
    """El vídeo largo cuyo gancho retuvo a más gente (el «% que sigue a los 30 s» que se
    copia de YouTube Studio), si destaca sobre la media de los demás de su canal.
    {"title", "value", "average", "count", "channel"} o None. Solo vídeos enlazados a
    su proyecto; con varios canales, cada uno se compara con los suyos."""
    return _best_by(db, "retention_30s")


def best_watched(db: Session) -> dict | None:
    """Como `best_hook`, con el «% visto» medio: el vídeo que la gente ve más entero. Solo
    se compara con los de la misma duración elegida (un vídeo corto siempre se ve más
    entero que uno largo)."""
    return _best_by(db, "retention", same_length=True)


CTR_LOW = 3.0  # menos del 3 % de clics: la miniatura (o el título) no convence
CTR_MAX = 30  # más que esto en un vídeo largo es un dato mal copiado (p. ej. el «% visto»)
CTR_SETTLED = 7  # días: antes, el CTR aún baila mucho (lo ven sobre todo los suscriptores)
CTR_RATIO = 1.3  # el % de clics es pequeño (2–10 %): destaca si es un 30 % más que la media…
CTR_MARGIN = 1  # …y al menos 1 punto más (de 2 % a 2,6 % no dice nada)


def best_clicked(db: Session) -> dict | None:
    """Como `best_hook`, con el % de clics en la miniatura (CTR): el vídeo cuyo título y
    miniatura atraen más. Destaca si saca un 30 % y al menos 1 punto a la media, y si
    no es bajo (un 2,5 % no es para copiarlo). Solo vídeos con una semana o más."""
    return _best_by(
        db,
        "ctr",
        min_value=0,
        max_value=CTR_MAX,
        min_days=CTR_SETTLED,
        stands_out=lambda best, average: (
            best >= CTR_LOW and best >= average * CTR_RATIO and best - average >= CTR_MARGIN
        ),
    )


def _best_by(
    db: Session,
    field: str,
    same_length: bool = False,
    min_value: float = 1,
    stands_out=None,
    max_value: float | None = None,
    min_days: float = 0,
) -> dict | None:
    """El vídeo largo con el mayor `field` (un % de YouTube Studio) si saca al menos
    BEST_HOOK_MARGIN puntos a la media de los demás de su canal (ver `best_hook`), o si
    `stands_out(mejor, media)` lo dice. No cuentan los valores de `min_value` o menos, los
    de más de `max_value` (datos mal copiados) ni los vídeos de menos de `min_days`."""
    from app.analytics import video_rows
    from app.pipeline.end_screen import _short_titles

    channels = {c.id: c.name for c in db.scalars(select(Channel))}
    lengths = (
        {pid: length for pid, length in db.execute(select(Project.id, Project.duration))}
        if same_length
        else {}
    )
    several = len(channels) > 1
    short_titles = _short_titles(db)
    groups: dict[tuple, list[dict]] = {}
    for r in video_rows(db):
        value = r.get(field)
        # Un «0,78» de «% visto» es un 78 mal escrito: no se tiene en cuenta (falsearía la
        # media). Un 0 % de clics es un dato que falta.
        if value is None or value <= min_value or _is_short_row(r, short_titles):
            continue
        if not r["project_id"]:
            continue  # solo los hechos con el programa (un Short suelto no se reconoce)
        if field == "retention" and value > WATCHED_MAX:
            continue  # tanto % visto en un vídeo largo suele ser un Short mal enlazado
        if max_value is not None and value > max_value:
            continue
        if r["days"] < min_days:
            continue  # aún demasiado nuevo para compararlo
        key = (r["channel_id"] if several else None, lengths.get(r["project_id"]))
        if not same_length:
            key = (key[0], None)
        groups.setdefault(key, []).append(r)
    found = None
    for key, rows in groups.items():
        rows = rows[:BEST_HOOK_LAST]
        if len(rows) < BEST_HOOK_MIN:
            continue
        best = max(rows, key=lambda r: r[field])
        others = [r[field] for r in rows if r is not best]
        average = sum(others) / len(others)
        lead = best[field] - average
        good = stands_out(best[field], average) if stands_out else lead >= BEST_HOOK_MARGIN
        if not good or (found and lead <= found["lead"]):
            continue
        found = {
            "title": best["title"],
            "video_id": best["video_id"],
            "value": best[field],
            "average": average,
            "count": len(rows),
            "channel": channels.get(key[0]) if several else None,
            "lead": lead,
            "length": key[1],  # la duración elegida (solo si se compara por duración)
        }
    return found


def best_hook_text(found: dict) -> str:
    def pct(value: float) -> str:
        return f"{value:.0f}"

    where = f" en «{found['channel']}»" if found.get("channel") else ""
    return (
        f"🪝 Tu mejor gancho{where}: «{found['title']}» ({pct(found['value'])} % sigue a los "
        f"30 s; la media de tus otros vídeos, {pct(found['average'])} %). Vuelve a verlo y "
        "empieza el próximo guion con un gancho parecido."
    )


def best_clicked_text(found: dict) -> str:
    def pct(value: float) -> str:
        return f"{value:.1f}".replace(".", ",").removesuffix(",0")

    where = f" en «{found['channel']}»" if found.get("channel") else ""
    return (
        f"🖱️ Tu título y miniatura con más clics{where}: «{found['title']}» "
        f"({pct(found['value'])} % de clics; la media de tus otros vídeos, "
        f"{pct(found['average'])} %). Haz el próximo título y su miniatura de la misma forma."
    )


def best_watched_text(found: dict) -> str:
    where = f" en «{found['channel']}»" if found.get("channel") else ""
    # Se compara solo con los de su duración: hay que decirlo (otro más corto puede verse más).
    among = f" de {found['length']}" if found.get("length") else ""
    return (
        f"🎬 Entre tus vídeos{among}{where}, el que más se ve entero: «{found['title']}» "
        f"({found['value']:.0f} % visto de media; los demás, {found['average']:.0f} %). "
        "Repite cómo ordena la historia y cada cuánto pasa algo nuevo."
    )


SHORTS_GOAL = 3  # Shorts por semana: lo justo para que el canal no se pare entre vídeos


def shorts_per_week(db: Session, now: datetime | None = None) -> dict | None:
    """Cuántos Shorts salieron esta semana (lunes a hoy) y la anterior. Un Short se
    reconoce como en el resumen del domingo: por su proyecto o, si no tiene, por
    «#shorts» o por ser un título que preparó el programa. None si aún no hay vídeos."""
    from app.analytics import published_local
    from app.pipeline.end_screen import _short_titles
    from app.weekly_summary import _is_short_video

    now = now or datetime.now()
    videos = list(db.scalars(select(Video)))
    if not videos:
        return None
    titles = _short_titles(db)
    short_projects = {p.id for p in db.scalars(select(Project).where(Project.duration == "Short"))}
    this_week, last_week = _week(now), _week(now - timedelta(days=7))
    counts = {
        "this_week": 0,
        "last_week": 0,
        "goal": SHORTS_GOAL,
        # Video no guarda el canal: con dos o más se cuentan todos juntos (y se dice).
        "all_channels": (db.scalar(select(func.count()).select_from(Channel)) or 0) > 1,
        "fresh": stats_are_fresh(db, now),
    }
    for video in videos:
        day = published_local(video.published or "")
        if day is None or day > now or not _is_short_video(video, short_projects, titles):
            continue
        if _week(day) == this_week:
            counts["this_week"] += 1
        elif _week(day) == last_week:
            counts["last_week"] += 1
    return counts


def shorts_goal_text(counts: dict) -> str:
    goal, now, before = counts["goal"], counts["this_week"], counts["last_week"]
    where = " entre tus canales" if counts.get("all_channels") else ""
    if not counts.get("fresh", True):  # sin cifras recientes puede faltar alguno ya subido
        return (
            f"🎯 Shorts{where}: al menos {now} esta semana y {before} la anterior (meta: {goal} "
            "por semana; las cifras de YouTube no están al día)."
        )
    if now >= goal:
        return f"🎯 Shorts{where}: ya llevas {now} esta semana (meta: {goal}). ¡Cumplida!"
    missing = goal - now
    return (
        f"🎯 Shorts{where}: {now} esta semana y {before} la anterior (meta: {goal} por semana). "
        f"Te falta{'' if missing == 1 else 'n'} {missing}: sácalos de tu último vídeo largo."
    )


def _week(day: datetime) -> tuple[int, int]:
    year, week, _ = day.isocalendar()
    return year, week


def publishing_streak(
    db: Session, now: datetime | None = None, channel_id: int | None = None
) -> dict | None:
    """Cuántas semanas seguidas (lunes a domingo) se ha publicado al menos un vídeo largo.
    Si esta semana aún no hay, la racha sigue viva hasta el domingo. None si no hay
    ningún vídeo largo publicado todavía. {"weeks", "this_week", "weeks_without"}.
    Con `channel_id`, solo los de ese canal: los enlazados a uno de sus proyectos (los
    sueltos solo cuentan si hay un único canal). Si hay vídeos sueltos más nuevos que el
    último del canal, puede que sean suyos: se marca "uncertain"."""
    now = now or datetime.now()
    single = (db.scalar(select(func.count()).select_from(Channel)) or 0) <= 1
    weeks: set[tuple[int, int]] = set()
    loose: set[tuple[int, int]] = set()  # semanas con vídeos sin canal conocido
    for published, owner in _long_videos(db, now):
        if channel_id is None or owner == channel_id or (owner is None and single):
            weeks.add(_week(published))
        elif owner is None:
            loose.add(_week(published))
    if not weeks:
        return None
    this_week = _week(now) in weeks
    day = now if this_week else now - timedelta(days=7)
    streak = 0
    while _week(day) in weeks:
        streak += 1
        day -= timedelta(days=7)
    last = max(weeks)
    weeks_without = 0  # semanas enteras sin vídeo (la de ahora aún no ha acabado)
    day = now - timedelta(days=7)
    while _week(day) > last:
        weeks_without += 1
        day -= timedelta(days=7)
    found = {"weeks": streak, "this_week": this_week, "weeks_without": weeks_without}
    if loose and max(loose) > last:
        found["uncertain"] = True
    return found


def _long_videos(db: Session, now: datetime) -> list[tuple[datetime, int | None]]:
    """Los vídeos largos ya publicados: (fecha, canal de su proyecto o None si está suelto,
    sin proyecto o con el proyecto borrado). Los Shorts no cuentan."""
    from app.analytics import _published
    from app.pipeline.end_screen import _is_short_title, _short_titles

    short_titles = _short_titles(db)
    projects = list(db.scalars(select(Project)))
    short_projects = {p.id for p in projects if p.duration == "Short"}
    channel_of = {p.id: p.channel_id for p in projects}
    found = []
    for video in db.scalars(select(Video)):
        title = video.title or ""
        if "#short" in title.lower() or video.project_id in short_projects:
            continue
        if _is_short_title(title, short_titles):
            continue
        published = _published(video)
        if published is None or published > now:
            continue
        found.append((published, channel_of.get(video.project_id)))
    return found


def unlinked_hints(db: Session, now: datetime | None = None) -> dict[str, int]:
    """Canales con algún proyecto publicado pero ningún vídeo enlazado, con cuántos vídeos
    largos sueltos (sin proyecto) hay en YouTube: {nombre del canal: sueltos}. Sin
    enlazarlos no salen los avisos de los Shorts (ni, con dos canales, la racha de cada
    uno)."""
    now = now or datetime.now()
    loose = sum(1 for _, owner in _long_videos(db, now) if owner is None)
    if not loose:
        return {}
    linked = set(  # cualquier vídeo enlazado (también un Short) ya cuenta
        db.scalars(
            select(Project.channel_id).join(Video, Video.project_id == Project.id).distinct()
        )
    )
    published = select(Project.channel_id).where(Project.status == "Publicado").distinct()
    with_projects = set(db.scalars(published))
    return {
        channel.name: loose
        for channel in db.scalars(select(Channel).order_by(Channel.id))
        if channel.id in with_projects and channel.id not in linked
    }


def unlinked_text(hints: dict[str, int], channels: int) -> str:
    """La línea del plan de la semana para `unlinked_hints` (con `channels` canales en el
    programa: con uno solo la racha sí sale, así que no se nombra)."""
    loose = max(hints.values())
    plural = "" if loose == 1 else "s"
    text = f"🔗 Hay {loose} vídeo{plural} tuyo{plural} en YouTube sin enlazar a su proyecto"
    if channels > 1:
        names = " ni ".join(f"«{name}»" for name in hints)
        text += f" ({names} no tiene{'n' if len(hints) > 1 else ''} ninguno enlazado)"
    missing = "los avisos de los Shorts" if channels <= 1 else "su racha ni sus avisos de Shorts"
    return (
        f"{text}. En Rendimiento, elige el proyecto en la lista de al lado de cada vídeo y pulsa "
        f"«Guardar»: sin eso no salen {missing}."
    )


def channel_streaks(db: Session, now: datetime | None = None) -> list[tuple[str, dict]]:
    """Con dos canales o más: la racha de cada uno (None si aún no tiene ningún vídeo
    largo enlazado)."""
    channels = db.scalars(select(Channel).order_by(Channel.id)).all()
    if len(channels) < 2:
        return []
    return [(channel.name, publishing_streak(db, now, channel.id)) for channel in channels]


def streak_text(streak: dict | None, fresh: bool = True) -> str:
    """Una línea para JARVIS sobre la constancia (lo que más premia YouTube al empezar).
    Con `fresh` falso (las cifras de YouTube llevan días sin actualizarse) no se dice que
    falte un vídeo: puede estar subido y el programa aún no saberlo."""
    if not streak:
        return ""
    n = streak["weeks"]
    if not fresh:
        if not n:
            return ""
        plural = "" if n == 1 else "s"
        return f"🔥 Racha: al menos {n} semana{plural} seguida{plural} con vídeo largo."
    if n:
        plural = "" if n == 1 else "s"
        text = f"🔥 Racha: {n} semana{plural} seguida{plural} con vídeo largo."
        if not streak["this_week"]:
            text += " Esta semana aún no has publicado: ¡que no se corte!"
        return text
    gap = streak["weeks_without"]
    return (
        f"⚠️ Llevas {gap} semana{'' if gap == 1 else 's'} sin publicar vídeo largo. Publicar "
        "cada semana es lo que más ayuda a crecer al principio."
    )


STREAK_FRESH = timedelta(days=2)  # cifras de YouTube de hace menos de esto: al día


def stats_are_fresh(db: Session, now: datetime | None = None) -> bool:
    """¿Las cifras de YouTube se leyeron hace poco? (Si no, falta información reciente.)"""
    from app.analytics import _when

    last = _when(get_setting(db, "analytics_last"))
    return last is not None and (now or datetime.now()) - last < STREAK_FRESH


def channel_plans(db: Session) -> list[dict]:
    """Con dos canales o más: qué vídeo largo toca en cada uno y cuántos Shorts suyos
    quedan por subir. Con uno solo, nada (el plan de siempre ya lo dice)."""
    channels = db.scalars(select(Channel).order_by(Channel.id)).all()
    if len(channels) < 2:
        return []
    ready = ready_to_upload(db)
    published = _published_ids(db)
    plans = []
    suggested: list[str] = []  # lo propuesto a un canal no se propone también al otro
    for channel in channels:
        mine = [p for p in ready if p.channel_id == channel.id]
        if mine:
            long_text = f"Sube «{mine[0].title}»"
        else:
            long_text = None
            for project in db.scalars(
                select(Project)
                .where(Project.channel_id == channel.id)
                .order_by(Project.id.desc())
                .limit(200)  # todos los de este canal: uno viejo a medias también cuenta
            ):
                if project.id in published or project.status == "Publicado":
                    continue
                step = project_step(db, project)
                if step["stage"] == "upload":
                    long_text = f"Sube «{project.title}»"
                elif step["stage"]:
                    long_text = f"Termina «{project.title}»: {step['text']}"
                else:  # trabajando solo: no hace falta nada ahora
                    long_text = f"«{project.title}» se está haciendo solo"
                break
            if long_text is None:  # nada a medias: una historia concreta del banco
                idea = bank_suggestion(db, channel, tuple(suggested))
                if idea:
                    suggested.append(idea)
                long_text = (
                    f"No hay ningún vídeo en marcha: empieza {idea}"
                    if idea
                    else "No hay ningún vídeo en marcha: empieza uno"
                )
        own_shorts = _shorts_queue(db, channel.id)
        plans.append(
            {
                "channel": channel.name,
                "long": long_text,
                "shorts": len(own_shorts),
                "next_short": own_shorts[0]["title"] if own_shorts else None,
            }
        )
    return plans


def today_text(db: Session, now: datetime | None = None) -> str:
    """Lo que toca publicar hoy (para el resumen de la mañana)."""
    now = now or datetime.now()
    plan = weekly_plan(db, now)
    lines = []
    if plan["today_publish"]:
        lines.append(f"🚀 Hoy toca publicar «{plan['ready']}» a las {plan['publish_hour']}:00.")
    if plan["today_short"]:
        lines.append(f"📱 Hoy toca un Short: «{plan['today_short']}».")
    return "\n".join(lines)


def week_days(db: Session, now: datetime | None = None) -> list[dict]:
    """Los próximos 7 días, cada uno con lo que toca: vídeo largo, Short y aprendizaje."""
    from app.agenda import WEEKDAYS

    now = now or datetime.now()
    plan = weekly_plan(db, now)
    shorts = dict(plan["shorts"])  # «miércoles (hoy)» → título
    days = []
    for offset in range(7):
        date = now + timedelta(days=offset)
        weekday = date.weekday()
        name = WEEKDAYS[weekday] + (" (hoy)" if offset == 0 else "")
        items = []
        if weekday == plan["publish_day"]:
            if plan["ready"]:
                items.append(
                    {
                        "kind": "long",
                        "text": f"Subir «{plan['ready']}» a las {plan['publish_hour']}:00",
                    }
                )
            else:
                items.append({"kind": "long", "text": plan["long"]})
        if name in shorts:
            items.append({"kind": "short", "text": f"Short: «{shorts[name]}»"})
        elif weekday in SHORTS_DAYS:
            items.append({"kind": "short", "text": "Short (aún no hay ninguno preparado)"})
        items.append({"kind": "learn", "text": LEARNING[weekday]})
        days.append(
            {"name": name, "date": date.strftime("%d/%m"), "today": offset == 0, "items": items}
        )
    return days


# Palabras con mayúscula que no son un protagonista (salen en muchos nombres o al principio
# de una frase): no cuentan para decir que dos vídeos tratan de lo mismo.
GENERIC_NAMES = {
    "real", "banco", "grupo", "club", "casa", "compania", "empresa", "imperio", "marca",
    "quiero", "habla", "video", "historia", "caida", "auge", "como", "por",
}  # fmt: skip


def subject_words(text: str) -> set[str]:
    """Los nombres propios del protagonista: los de antes de «:» (si hay) o los de todo el
    texto. «La historia de Gareth Bale: del Southampton al Madrid» → {gareth, bale}.
    «Coca-Cola» cuenta como un solo nombre y las siglas cortas (LG, HP) también cuentan."""
    from app.pipeline.monetization import _plain, title_brands

    head = (text or "").split(":", 1)[0]
    head = re.sub(r"(?<=\w)-(?=[A-ZÁÉÍÓÚÑ])", "", head)  # Coca-Cola → CocaCola
    words = set(title_brands(head))
    words |= {_plain(a) for a in re.findall(r"\b[A-Z]{2}\b", head)}  # LG, HP, VW…
    return words - GENERIC_NAMES


def similar_projects(db: Session, project: Project, limit: int = 3) -> list[Project]:
    """Otros vídeos del mismo canal sobre el mismo protagonista (para no repetir sin
    querer). Coinciden si los nombres de uno están todos en los del otro."""

    def words(p: Project) -> set[str]:  # el título manda; el tema, solo si no hay nombres
        return subject_words(p.title) or subject_words(p.topic)

    mine = words(project)
    if not mine:
        return []
    found = []
    others = select(Project).where(
        Project.channel_id == project.channel_id, Project.id != project.id
    )
    for other in db.scalars(others.order_by(Project.id.desc())):
        theirs = words(other)
        # El mismo protagonista: uno dentro del otro y, como mucho, un nombre de diferencia
        # («Pepsi» y «Coca-Cola contra Pepsi» sí; «Nike» y «Nike, Adidas y Puma» no).
        if theirs and (theirs <= mine or mine <= theirs) and len(theirs ^ mine) <= 1:
            found.append(other)
            if len(found) >= limit:
                break
    return found
