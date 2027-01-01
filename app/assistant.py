"""JARVIS: el asistente que maneja el estudio por mensajes (Telegram).

Aquí está el «cerebro»: entiende lo que le escribes, crea proyectos, te avisa cuando
termina cada paso y lleva el piloto automático. No sabe nada de Telegram: devuelve
respuestas (`Reply`) y `app/telegram.py` se encarga de enviarlas.
"""

import json
import logging
import random
import re
import unicodedata
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from html import escape
from pathlib import Path
from typing import Literal

import httpx
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app import (
    agenda,
    claude_code,
    coach,
    daily,
    demand,
    ideas_bank,
    jobs,
    learning,
    niche,
    profile,
    skills,
    yt_research,
)
from app.media import project_dir
from app.models import DURATIONS, JOB_LABELS, Channel, Job, Project, StageResult, User
from app.pipeline.monetization import project_review, summary_text
from app.pipeline.render import run_ffmpeg
from app.pipeline.script import STRUCTURES, guess_format
from app.providers.ai import GroundedText, ProviderError
from app.settings_store import api_key_hint, get_setting, set_setting

log = logging.getLogger(__name__)

MAX_CHATS = 4
TELEGRAM_TEXT_LIMIT = 4000
TEASER_SECONDS = 60

Buttons = list[list[tuple[str, str]]]  # filas de botones (texto, dato)


@dataclass
class Reply:
    text: str = ""
    buttons: Buttons | None = None
    video: Path | None = None
    photos: list[Path] = field(default_factory=list)  # p. ej. las 3 miniaturas
    chat_id: int | None = None  # None: a todos los chats vinculados
    action: str = ""  # para la pantalla JARVIS: «sleep» = volver a dormir


@dataclass
class Incoming:
    chat_id: int
    name: str = ""
    text: str = ""
    button: str = ""  # dato del botón pulsado
    audio: bytes | None = None
    audio_type: str = "audio/ogg"
    extra: dict = field(default_factory=dict)


# ---------------------------------------------------------------- utilidades


def normalize(text: str) -> str:
    """Minúsculas y sin tildes, letra a letra (mantiene las posiciones del texto)."""
    return "".join(unicodedata.normalize("NFD", ch)[0] for ch in text.lower())


def _json_setting(db: Session, key: str, default):
    raw = get_setting(db, key)
    try:
        return json.loads(raw) if raw else default
    except ValueError:
        return default


def _save_json(db: Session, key: str, value) -> None:
    set_setting(db, key, json.dumps(value, ensure_ascii=False))


def split_text(text: str, limit: int = TELEGRAM_TEXT_LIMIT) -> list[str]:
    """Corta un texto largo en trozos que quepan en un mensaje, por párrafos."""
    parts, current = [], ""
    for block in text.split("\n"):
        while len(block) > limit:
            if current:
                parts.append(current)
                current = ""
            parts.append(block[:limit])
            block = block[limit:]
        candidate = f"{current}\n{block}" if current else block
        if len(candidate) > limit:
            parts.append(current)
            current = block
        else:
            current = candidate
    if current:
        parts.append(current)
    return parts or [""]


def _minutes(seconds: float) -> str:
    seconds = int(seconds)
    return f"{seconds // 60}:{seconds % 60:02}"


# ---------------------------------------------------------------- vincular chats


def linked_chats(db: Session) -> list[dict]:
    return _json_setting(db, "telegram_chats", [])


# Tras 5 códigos equivocados se cambia el código, para que nadie pueda adivinarlo probando
# números (el de verdad siempre se ve en la página JARVIS).
MAX_LINK_MISSES = 5


def link_code(db: Session) -> str:
    """Código de 6 cifras que hay que enviar al bot para vincular el chat."""
    code = get_setting(db, "telegram_code")
    if not code:
        code = f"{random.SystemRandom().randint(0, 999999):06}"
        set_setting(db, "telegram_code", code)
    return code


def unlink_chat(db: Session, chat_id: int) -> None:
    _save_json(db, "telegram_chats", [c for c in linked_chats(db) if c["id"] != chat_id])


def _try_link(db: Session, msg: Incoming) -> list[Reply]:
    digits = re.sub(r"\D", "", msg.text)
    if digits and digits != link_code(db):
        misses = int(get_setting(db, "telegram_code_misses") or 0) + 1
        if misses >= MAX_LINK_MISSES:
            set_setting(db, "telegram_code", "")  # el próximo link_code() crea otro
            misses = 0
        set_setting(db, "telegram_code_misses", str(misses))
    elif digits:
        chats = linked_chats(db)
        if len(chats) >= MAX_CHATS:
            return [Reply("Ya hay demasiados chats vinculados. Quita uno en la página JARVIS.")]
        chats.append({"id": msg.chat_id, "name": msg.name})
        _save_json(db, "telegram_chats", chats)
        set_setting(db, "telegram_code", "")  # el código no se puede reutilizar
        set_setting(db, "telegram_code_misses", "0")
        _mark_old_jobs_notified(db)
        return [
            Reply(
                f"🤖 <b>Sistemas en línea.</b> Hola, {escape(msg.name or 'jefe')}. "
                "Desde ahora te aviso de todo lo que pase en el estudio."
            ),
            *help_replies(),
        ]
    return [
        Reply(
            "🔒 Hola. Todavía no te conozco. Escríbeme el <b>código de 6 cifras</b> que "
            "aparece en el programa, en la página <b>JARVIS</b>."
        )
    ]


def _mark_old_jobs_notified(db: Session) -> None:
    """Al vincular, lo que ya terminó antes no se avisa (solo lo nuevo)."""
    for job in db.scalars(
        select(Job).where(Job.status.in_(("done", "failed")), Job.notified.is_(None))
    ):
        job.notified = True
    db.commit()


# ---------------------------------------------------------------- entender mensajes


class Intent(BaseModel):
    action: Literal[
        "new_video",
        "status",
        "ideas",
        "queue_add",
        "queue_show",
        "autopilot",
        "task_add",
        "task_list",
        "task_done",
        "briefing",
        "time",
        "sleep",
        "help",
        "chat",
        "reminder",
        "timer",
        "reminder_list",
        "news",
        "radar",
        "channel",
        "dollar",
        "forecast",
        "fact",
        "open",
        "stats",
        "performance",
        "analyze",
        "next_step",
        "monetize",
        "review",
        "idea_bank",
        "pc",
        "flow_status",
        "shopping",
        "calc",
        "week_plan",
        "publish_day",
        "learn_video",
        "yt_research",
        "demand",
        "references",
        "audience",
        "system_check",
        "question",
        "remember",
        "memory",
    ]
    topic: str = Field(default="", description="Tema del vídeo, si pide uno")
    topics: list[str] = Field(default_factory=list, description="Temas para la cola")
    duration: str = Field(default="", description="Duración pedida, p. ej. «10 minutos»")
    on: bool | None = Field(default=None, description="Encender/apagar el piloto automático")
    task: str = Field(default="", description="Texto de la tarea o del recordatorio")
    when: str = Field(default="", description="Cuándo, tal cual lo dijo: «a las 5», «en 10 min»")
    target: str = Field(default="", description="Qué abrir o qué buscar")
    reply: str = Field(default="", description="Respuesta corta si es una conversación")


VIDEO_REQUEST = re.compile(
    r"(?:^|\b)(?:/video|/nuevo|haz(?:me)?(?: un)?|crea(?:me)?(?: un)?|quiero(?: un)?|"
    r"prepara(?:me)?(?: un)?|nuevo|otro)\s+(?:video|documental|short)s?\b"
    r"(?:\s+(?:corto|largo))?(?:\s+de\s+\d+\s*min\w*)?\s*(?:sobre|de|acerca de|del|:)?\s*"
)
SLASH_VIDEO = re.compile(r"^/(?:video|nuevo)\s+")


def parse_duration(text: str) -> str:
    norm = normalize(text)
    if re.search(r"\b(short|corto|vertical)\b", norm):
        return "Short"
    match = re.search(r"(\d+)\s*min", norm)
    if not match:
        return ""
    minutes = int(match.group(1))
    if minutes <= 1:
        return "Short"
    if minutes <= 5:
        return "3–5 min"
    if minutes <= 10:
        return "5–10 min"
    if minutes <= 15:
        return "10–15 min"
    return "15–30 min"


def _clean_topic(topic: str) -> str:
    topic = re.sub(r"\s+de\s+\d+\s*min\w*\s*$", "", topic.strip(), flags=re.I)
    return topic.strip(" .,:;¡!¿?\"'«»").strip()


WAKE_WORD = re.compile(r"^\W*(?:oye\s+|hola\s+|ok\s+)?(?:jarvis|yarvis|harvey|jarbis)\b[\s,.:!]*")
TASK_ADD = re.compile(
    r"^(?:anota(?:me)?|apunta(?:me)?|recuerdame|agrega (?:la )?tarea|anade (?:la )?tarea|"
    r"nueva tarea|tarea nueva|crea (?:una )?tarea)\s*:?\s+(?:que\s+)?"
)
TASK_DONE = re.compile(
    r"^(?:ya (?:hice|termine|complete)|termine|complete|completa(?:r)?|marca(?:r)? como hecha|"
    r"tache|tacha|borra (?:la )?tarea|quita (?:la )?tarea|lista la tarea|hecha la tarea)"
    r"\s*:?\s*(?:la tarea\s+|la\s+)?"
)


# Preguntas claras de cualquier tema (lo demás lo clasifica la IA). Van al final de
# quick_intent: las órdenes del estudio («¿cómo va el canal?», «¿qué hago ahora?») ganan.
QUESTION = re.compile(
    r"^[¿\s]*(?:y\s+)?(?:que|cual|cuales|donde|cuando|como|quien|quienes|cuanto|cuanta|cuantos|"
    r"cuantas|por que|para que|recomiendame|recomienda|sabes|hay|dime|explicame|"
    r"busca(?:me)?|en que|a que hora|de que)\b"
)
# Pedidos de datos en cualquier parte de la frase («Exactamente, necesito que me digas…»).
INFO_REQUEST = re.compile(
    r"\b(?:dime|digas|decirme|quiero saber|necesito saber|averigua|averiguame|investiga|"
    r"recomiendame|recomiendas|recomendarme|recomiendeme|cartelera|horarios?|"
    r"cuanto cuesta|cuanto vale|precio de|que peliculas|que pelicula)\b"
)
# Temas que ya tienen su propia habilidad (más rápida que buscar en Google): esas
# preguntas las clasifica la IA.
STUDIO_WORDS = re.compile(
    r"\b(?:clima|tiempo|llueve|lluvia|temperatura|dolar|noticias?|radar|canal|videos?|"
    r"shorts?|tareas?|recordatorios?|temporizador|proyectos?|suscriptores|visitas|estado|"
    r"monetiz\w*|plan|ideas?|cola|piloto|guion|miniaturas?)\b"
)
# Respuestas de charla que en realidad dicen «no puedo saberlo»: entonces se busca.
REFUSAL = re.compile(
    r"no (?:puedo|tengo acceso|dispongo)|mis sistemas|en tiempo real|le sugiero consultar|"
    r"revise (?:la|su)|consultar directamente|no tengo (?:informacion|datos)"
)
REMEMBER = re.compile(r"^(?:recuerda|acuerdate de|no olvides|ten en cuenta)\s+que\s+")
MEMORY_WORDS = ("que sabes de mi", "que recuerdas", "que recuerdas de mi", "tu memoria")
MEMORY_KEY = "jarvis_memory"
MAX_MEMORY = 40
WEEK_PLAN_WORDS = (
    "plan de la semana",
    "plan semanal",
    "calendario",
    "que publico",
    "que publico esta semana",
    "que subo esta semana",
    "/semana",
)
DAY_NAMES = ("lunes", "martes", "miercoles", "jueves", "viernes", "sabado", "domingo")
PUBLISH_DAY = re.compile(
    r"^(?:publico|publicare|quiero publicar|publicar|dia de publicacion:?)\s+"
    r"(?:los |el |cada )?(lunes|martes|miercoles|jueves|viernes|sabado|domingo)s?"
    r"(?:\s+a las\s+(\d{1,2}))?"
)
IDEA_BANK_WORDS = {  # frase → región ("" = todas)
    "banco de ideas": "",
    "ideas clasicas": "",
    "ideas del banco": "",
    "/banco": "",
    "ideas de espana": "España",
    "ideas espana": "España",
    "ideas de latinoamerica": "Latinoamérica",
    "ideas latinoamerica": "Latinoamérica",
    "ideas latinas": "Latinoamérica",
}
BANK_FOR_CHANNEL = re.compile(r"^(?:banco de ideas|ideas del banco)(?:\s+(?:de|del|para))?\s+(.+)$")
BANK_REGIONS = {"espana": "España", "latinoamerica": "Latinoamérica", "latam": "Latinoamérica"}
NEXT_STEP_WORDS = (
    "que hago",
    "que hago ahora",
    "que sigue",
    "que me toca",
    "y ahora que",
    "siguiente paso",
    "proximo paso",
    "que falta",
    "/siguiente",
)
MONETIZE_WORDS = (
    "cuanto falta para monetizar",
    "cuanto me falta para monetizar",
    "cuanto me falta",
    "cuando monetizo",
    "cuando voy a monetizar",
    "como voy para monetizar",
    "como va la monetizacion",
    "monetizacion",
    "meta de monetizacion",
    "camino a monetizar",
    "/monetizar",
)
REVIEW_WORDS = (
    "se puede monetizar",
    "se podra monetizar",
    "es monetizable",
    "revisa el video",
    "revisalo",
    "control de calidad",
    "esta listo para subir",
    "puedo subirlo",
    "/revisar",
)
REVIEW_PROJECT = re.compile(
    r"^(?:(?:revisa|revisar|/revisar)(?: el| del)? video|control de calidad)"
    r"(?: de la| de| del| sobre)?\s+(.+)"
)


def _original(text: str, bare: str, span: tuple[int, int]) -> str:
    """El trozo de lo que dijo (con sus tildes) que corresponde a `span` dentro de `bare`."""
    offset = normalize(text).find(bare)
    if offset < 0:
        return bare[span[0] : span[1]]
    return text[offset + span[0] : offset + span[1]].strip()


def daily_intent(text: str, norm: str, bare: str) -> Intent | None:
    """Lista de la compra y cuentas: al instante, sin IA."""
    match = daily.ADD.match(bare)
    if match:
        return Intent(action="shopping", target="add", task=_original(text, bare, match.span(1)))
    match = daily.BOUGHT.match(bare)
    if match:
        group = 1 if match.group(1) else 2
        return Intent(
            action="shopping", target="remove", task=_original(text, bare, match.span(group))
        )
    if bare in daily.SHOW:
        return Intent(action="shopping", target="show")
    if bare in daily.CLEAR:
        return Intent(action="shopping", target="clear")
    match = daily.CALC.match(bare)
    expression = match.group(1) if match else (bare if daily.PERCENT.match(bare) else "")
    if expression and daily.calculate(expression) is not None:
        return Intent(action="calc", task=expression)
    return None


# «investiga…» siempre es investigar; «busca/mira…» solo si habla de vídeos sobre un tema
# (así «busca en YouTube música lofi» sigue abriendo YouTube).
STUDY = r"(?:investiga|investigame|averigua|aprende)(?: y (?:ve|mira|aprende))?"
LOOK = rf"(?:{STUDY}|busca|buscame|mira|ve)"
SOME = r"(?:(?:unos|algunos|los mejores|un par de|varios) )?"
RESEARCH = [
    re.compile(rf"^{STUDY} {SOME}(?:videos? )?(?:de |en )?youtube (?:sobre |de |acerca de )?(.+)$"),
    re.compile(rf"^{LOOK} {SOME}videos? (?:de |en )youtube (?:sobre|de|acerca de) (.+)$"),
    re.compile(rf"^{LOOK} {SOME}videos? (?:sobre|acerca de) (.+)$"),
    re.compile(rf"^{STUDY} (?:sobre )?(.+?) en youtube$"),
]


REFERENCE_WORDS = (
    "referencias",
    "mis referencias",
    "canales de referencia",
    "que funciona en mis referencias",
    "que funciona en la competencia",
    "competencia",
    "que hace la competencia",
    "que les funciona a otros canales",
)


def references_reply(db: Session) -> Reply:
    from app import references

    if not references.handles(db):
        return Reply(
            "🔭 Aún no tienes canales de referencia. Añádelos en Rendimiento → «Canales de "
            "referencia» (su @) y te diré qué temas les están funcionando."
        )
    top = references.top_outliers(references.overview(db), limit=5)
    if not top:
        return Reply("🔭 Ahora mismo ningún vídeo de tus referencias destaca sobre su media.")
    lines = [
        f"🔥 <b>{escape(v['title'])}</b> — {escape(v['channel'])}, ×{v['ratio']} su media"
        for v in top
    ]
    _save_ideas(db, [v["title"] for v in top], None)
    buttons = [[(f"🎬 {n}", f"idea:{n - 1}") for n in range(1, len(top) + 1)]]
    return Reply(
        "🔭 <b>Lo que más funciona en tus referencias</b>\n\n"
        + "\n".join(lines)
        + "\n\nPulsa un número para hacer tu versión (con tu investigación y tu enfoque).",
        buttons=buttons,
    )


AUDIENCE_WORDS = (
    "que pide mi audiencia",
    "que pide la audiencia",
    "que pide mi publico",
    "que dicen los comentarios",
    "que dicen en los comentarios",
    "comentarios",
    "mis comentarios",
    "lee los comentarios",
    "lee mis comentarios",
    "que me piden",
)


def audience_reply(db: Session, ai=None) -> Reply:
    """Lo que pide la audiencia: el último informe, o uno nuevo si hay clave y Gemini."""
    from app import audience

    report = audience.last_report(db)
    if ai is not None:
        try:
            report = audience.analyze(db, ai)
        except audience.NoKey:
            if not report:
                return Reply(
                    "💬 Para leer tus comentarios necesito la clave gratuita de YouTube. "
                    "Ponla en JARVIS → «Lo que JARVIS sabe de ti»."
                )
        except (ProviderError, ValueError, httpx.HTTPError) as exc:
            if not report:
                return Reply(f"💬 No pude leer los comentarios: {escape(str(exc))}")
    if not report:
        return Reply("💬 Aún no he leído tus comentarios. Ve a Rendimiento → «Leer comentarios».")
    lines = [f"💬 <b>Lo que pide tu audiencia</b> ({report['comments']} comentarios)\n"]
    lines.append(escape(report["summary"]))
    if report.get("questions"):
        lines.append("\n❓ " + "\n❓ ".join(escape(q) for q in report["questions"][:3]))
    requests = report.get("requests", [])[:5]
    if requests:
        lines.append("\n🎬 <b>Temas que te piden:</b>")
        lines += [f"{n}. {escape(t)}" for n, t in enumerate(requests, 1)]
        _save_ideas(db, requests, None)
        lines.append("\nPulsa un número para empezar ese vídeo.")
    buttons = [[(f"🎬 {n}", f"idea:{n - 1}") for n in range(1, len(requests) + 1)]]
    return Reply("\n".join(lines), buttons=buttons if requests else None)


CHECK_WORDS = (
    "revisa mi ordenador",
    "revisa el ordenador",
    "revisa mi pc",
    "revisa el pc",
    "revisa el programa",
    "comprueba el programa",
    "diagnostico",
    "funciona todo",
    "esta todo bien",
)


def _check_lines(checks: list) -> list[str]:
    icons = {"ok": "✅", "warn": "⚠️", "fail": "❌"}
    lines = []
    for c in checks:
        line = f"{icons[c.state]} <b>{escape(c.name)}</b>: {escape(c.detail)}"
        if c.fix and c.state != "ok":
            line += f"\n   👉 {escape(c.fix)}"
        lines.append(line)
    return lines


def system_check_reply(db: Session) -> Reply:
    from app import system_check

    checks = system_check.run_all(db)
    lines = [f"🩺 <b>{escape(system_check.summary(checks))}</b>\n", *_check_lines(checks)]
    return Reply("\n".join(lines))


RISING_CHECK_HOURS = 3
COMMENTS_AFTER = timedelta(hours=48)  # a los 2 días: ya hay comentarios y aún se ve el vídeo
COMMENTS_UNTIL = timedelta(hours=120)  # pasados 5 días, ya no se recuerda


def utc_to_local(moment: datetime) -> datetime:
    """Hora UTC (sin zona) a hora local, con el cambio de hora de ESE día (verano/invierno)."""
    return moment.replace(tzinfo=UTC).astimezone().replace(tzinfo=None)


def _published_at(video) -> datetime | None:
    """La hora de publicación en hora local (YouTube la da en UTC con «T»)."""
    try:
        moment = datetime.fromisoformat((video.published or "")[:16])
    except ValueError:
        return None
    if "T" in video.published:
        moment = utc_to_local(moment)
    return moment


def comment_reminders(db: Session, now: datetime | None = None) -> list[Reply]:
    """Dos días después de publicar, recuerda responder los comentarios (una vez por vídeo)."""
    from app.models import Video

    now = now or datetime.now()
    if not linked_chats(db):
        return []
    try:
        last = datetime.fromisoformat(get_setting(db, "comments_checked") or "")
    except ValueError:
        last = None
    if last and now - last < timedelta(hours=1):
        return []
    set_setting(db, "comments_checked", now.isoformat(timespec="minutes"))
    reminded = list(_json_setting(db, "comments_reminded", []))
    done = set(reminded)
    due = []
    for video in db.scalars(select(Video)):
        when = _published_at(video)
        if video.video_id in done or when is None:
            continue
        if COMMENTS_AFTER <= now - when <= COMMENTS_UNTIL:
            due.append(video)
    if not due:
        return []
    _save_json(db, "comments_reminded", [*reminded, *(v.video_id for v in due)][-200:])
    return [
        Reply(
            f"💬 Hace un par de días publicaste «{escape(v.title or 'tu vídeo')}». Buen momento "
            "para <b>responder comentarios</b>: a YouTube le gusta y la gente vuelve.\n"
            "Pulsa el botón y te preparo borradores para los que tienen más «me gusta».",
            buttons=[[("💬 Leer comentarios y borradores", f"comments:{v.video_id}")]],
        )
        for v in due
    ]


CTR_LOW = coach.CTR_LOW  # menos del 3 % de clics: la miniatura (o el título) no convence
CTR_AFTER = timedelta(days=7)  # antes, el CTR aún baila mucho
CTR_MAX_PER_RUN = 2  # la primera vez puede haber varios vídeos: no mandarlos todos de golpe


def _ctr_reply(db: Session, video) -> Reply:
    project = db.get(Project, video.project_id) if video.project_id else None
    ctr = f"{video.ctr:.1f}".replace(".", ",")
    text = (
        f"🖼️ El CTR que apuntaste de «{escape(video.title or 'tu vídeo')}» es del "
        f"<b>{ctr} %</b>: de cada 100 personas que ven la miniatura, menos de 3 hacen clic. "
        "Suele querer decir que la miniatura (o el título) no convence.\nCambiar la miniatura "
        "es lo más rápido para conseguir más clics: en YouTube Studio → Contenido → el vídeo "
        "→ Miniatura, sube otra."
    )
    if project is None:
        return Reply(text)
    thumbs = jobs.get_result(db, project.id, "thumbnail") or {}
    folder = project_dir(project.id) / "miniaturas"
    files = [
        v for v in thumbs.get("variants") or [] if v.get("file") and (folder / v["file"]).exists()
    ]
    if files:
        text += f" Aquí tienes tus {len(files)} para elegir otra:"
        buttons = [[(f"🖼️ Ver mis {len(files)} miniaturas", f"thumbs:{project.id}")]]
    else:
        text += " Si quieres, te hago 3 nuevas:"
        buttons = [[("🔄 Hacer 3 miniaturas", f"rethumb:{project.id}")]]
    return Reply(text, buttons=buttons)


def ctr_alerts(db: Session, now: datetime | None = None) -> list[Reply]:
    """Si un vídeo de 7 días o más tiene el CTR bajo (lo apuntas en Rendimiento), JARVIS
    propone cambiar la miniatura por otra de las 3. Una vez por vídeo."""
    from app.models import Video

    now = now or datetime.now()
    if not linked_chats(db):
        return []
    try:
        last = datetime.fromisoformat(get_setting(db, "ctr_checked") or "")
    except ValueError:
        last = None
    if last and now - last < timedelta(hours=1):
        return []
    set_setting(db, "ctr_checked", now.isoformat(timespec="minutes"))
    alerted = list(_json_setting(db, "ctr_alerted", []))
    done = set(alerted)
    replies, sent = [], []
    for video in db.scalars(select(Video).where(Video.ctr.is_not(None))):
        when = _published_at(video)
        if video.video_id in done or when is None or video.ctr >= CTR_LOW:
            continue
        if now - when < CTR_AFTER:
            continue
        try:  # se prepara el mensaje antes de apuntarlo: si falla, se intenta otra hora
            replies.append(_ctr_reply(db, video))
        except Exception:
            log.exception("No se pudo preparar el aviso de CTR de %s", video.video_id)
            db.rollback()
            continue
        sent.append(video.video_id)
        if len(sent) >= CTR_MAX_PER_RUN:
            break  # los demás, en la próxima vuelta (cada hora)
    if sent:
        _save_json(db, "ctr_alerted", [*alerted, *sent][-500:])
    return replies


STALE_FIX = (
    "Qué hacer: abre <b>Rendimiento</b> y pulsa «Actualizar cifras ahora». Si vuelve a "
    "fallar, revisa la clave de YouTube y el nombre del canal en <b>JARVIS → Lo que "
    "JARVIS sabe de ti</b>."
)


def _stale_text(status: dict) -> str:
    last = status["last"]
    since = f"desde el {last:%d/%m} a las {last:%H:%M}" if last else "nunca"
    return (
        f"⚠️ <b>Las cifras de tu canal están paradas</b>\n\n"
        f"Llevo {status['days']} días sin poder leerlas de YouTube: "
        f"{escape(status['reason'])}.\n"
        f"Las últimas buenas son {since}, así que no te doy consejos con cifras viejas.\n\n"
        + STALE_FIX
    )


def stale_stats_alert(db: Session, now: datetime | None = None) -> list[Reply]:
    """Si Rendimiento lleva más de 2 días sin poder actualizar las cifras, JARVIS lo dice
    por Telegram con el motivo. Una vez por racha de fallos (vuelve a avisar si se
    arregla y se estropea otra vez)."""
    from app import analytics

    now = now or datetime.now()
    if not linked_chats(db):
        return []
    try:
        last = datetime.fromisoformat(get_setting(db, "stale_checked") or "")
    except ValueError:
        last = None
    if last and now - last < timedelta(hours=1):
        return []
    set_setting(db, "stale_checked", now.isoformat(timespec="minutes"))
    status = analytics.stale_status(db, now)
    if status is None:
        return []
    episode = status["since"].isoformat(timespec="seconds")
    if get_setting(db, "stale_alerted") == episode:
        return []
    reply = Reply(_stale_text(status), buttons=[[("🔄 Probar ahora", "statsretry")]])
    set_setting(db, "stale_alerted", episode)  # después de preparar el mensaje
    return [reply]


def stats_retry(db: Session) -> list[Reply]:
    """Botón «Probar ahora»: intenta leer las cifras otra vez y dice cómo fue."""
    from app import analytics

    try:
        count = analytics.refresh(db)
    except Exception as exc:  # noqa: BLE001 — el motivo se le dice al usuario
        log.warning("No se pudieron leer las cifras al reintentar: %s", analytics.safe_error(exc))
        db.rollback()
        try:
            reason = analytics.record_failure(db, exc)
        except Exception:  # noqa: BLE001 — se dice el motivo igualmente
            db.rollback()
            reason = analytics.failure_reason(exc, has_key=True)
        return [Reply(f"❌ Sigue sin funcionar: {escape(reason)}.\n\n{STALE_FIX}")]
    if not count:
        return [Reply("📭 YouTube responde, pero no encontré vídeos públicos en tu canal.")]
    return [Reply(f"✅ Listo: ya leí las cifras de {count} vídeos. Pregúntame «rendimiento».")]


AB_AFTER = timedelta(days=14)  # «Probar y comparar» dura hasta 14 días
AB_UNTIL = timedelta(days=21)  # pasadas 3 semanas ya no se recuerda


AB_MAX_PER_RUN = 2  # no mandar muchos de golpe


def _ab_reminder(db: Session, video, when: datetime) -> tuple[Reply | None, list[dict]]:
    """El aviso de un vídeo, o None si no hay nada que preguntar: menos de 2 miniaturas, o
    se rehicieron después de publicar (YouTube probó las de antes, que ya no están)."""
    row = db.scalar(
        select(StageResult).where(
            StageResult.project_id == video.project_id, StageResult.stage == "thumbnail"
        )
    )
    variants = [v for v in ((row.data if row else None) or {}).get("variants") or []
                if isinstance(v, dict)][:3]  # fmt: skip
    if len(variants) < 2:
        return None, []
    if row.updated_at:  # SQLite guarda la hora en UTC; «when» va en hora local
        changed = utc_to_local(row.updated_at)
        if changed > when + timedelta(hours=1):
            return None, []
    folder = project_dir(video.project_id) / "miniaturas"
    files = [str(v.get("file") or "") for v in variants]
    photos = [folder / f for f in files if f and (folder / f).is_file()]
    texts = "\n".join(
        f"{n}. «{escape(str(v.get('text') or ''))}»" for n, v in enumerate(variants, 1)
    )
    reply = Reply(
        "🏆 Ya pasaron dos semanas desde que publicaste "
        f"«{escape(video.title or 'tu vídeo')}». Si usaste <b>Probar y comparar</b>, "
        "YouTube Studio ya dice qué miniatura ganó (Contenido → el vídeo → Probar y "
        "comparar). ¿Cuál fue?\n" + texts,
        photos=photos if len(photos) == len(variants) else [],
        buttons=[
            [(f"🏆 La {n}", f"abwin:{video.video_id}:{n}") for n in range(1, len(variants) + 1)],
            [("🤷 No lo probé", f"abwin:{video.video_id}:0")],
        ],
    )
    shown = [
        {"text": str(v.get("text") or ""), "layout": str(v.get("layout") or "")} for v in variants
    ]
    return reply, shown


def ab_reminders(db: Session, now: datetime | None = None) -> list[Reply]:
    """Dos semanas después de publicar, recuerda mirar qué miniatura ganó en «Probar y
    comparar» y apuntarla con un botón (una vez por vídeo)."""
    from app import thumb_wins
    from app.models import Video

    now = now or datetime.now()
    if not linked_chats(db):
        return []
    try:
        last = datetime.fromisoformat(get_setting(db, "ab_checked") or "")
    except ValueError:
        last = None
    if last and now - last < timedelta(hours=1):
        return []
    set_setting(db, "ab_checked", now.isoformat(timespec="minutes"))
    reminded = list(_json_setting(db, "ab_reminded", []))
    done = set(reminded) | set(thumb_wins.winners(db))
    pending = dict(_json_setting(db, "ab_pending", {}))  # cómo eran al preguntar
    replies, sent = [], []
    for video in db.scalars(select(Video).where(Video.project_id.is_not(None))):
        when = _published_at(video)
        if video.video_id in done or when is None or not AB_AFTER <= now - when <= AB_UNTIL:
            continue
        try:  # un vídeo con datos raros no puede frenar los avisos de los demás
            reply, shown = _ab_reminder(db, video, when)
        except Exception:
            log.exception(
                "No se pudo preparar el aviso de miniatura ganadora de %s", video.video_id
            )
            db.rollback()
            continue
        sent.append(video.video_id)  # también si no se pregunta: no se vuelve a mirar
        if reply is not None:
            replies.append(reply)
            pending[video.video_id] = shown
            if len(replies) >= AB_MAX_PER_RUN:
                break  # los demás, en la próxima vuelta (cada hora)
    if sent:
        _save_json(db, "ab_reminded", [*reminded, *sent][-500:])
        _save_json(db, "ab_pending", dict(list(pending.items())[-100:]))
    return replies


def ab_winner_reply(db: Session, rest: str) -> list[Reply]:
    """Botón «🏆 La n»: apunta la miniatura ganadora y dice qué estilo gana en el canal."""
    from app import thumb_wins
    from app.models import Video

    video_id, _, number = rest.rpartition(":")
    video = db.get(Video, video_id) if video_id else None
    if video is None or not (number.isascii() and number.isdigit()):
        return [Reply("Ese vídeo ya no está en Rendimiento.")]
    n = int(number)
    # Las miniaturas tal como eran al preguntar (si se rehicieron después, la «2» es otra).
    shown = _json_setting(db, "ab_pending", {}).get(video.video_id)
    if isinstance(shown, list) and all(isinstance(v, dict) for v in shown):
        variants = shown
    else:
        thumbs = (
            (jobs.get_result(db, video.project_id, "thumbnail") or {}) if video.project_id else {}
        )
        variants = [v for v in thumbs.get("variants") or [] if isinstance(v, dict)][:3]
    if n > len(variants):
        return [Reply("Esa miniatura ya no existe (quizá se volvieron a hacer).")]
    thumb_wins.record(db, video.video_id, n, variants[n - 1] if n else None)
    if not n:
        return [Reply("👍 Apuntado. La próxima vez prueba las 3 en «Probar y comparar».")]
    lesson = thumb_wins.lesson(db)
    return [
        Reply(
            f"🏆 Apuntado: ganó la {n} («{escape(variants[n - 1].get('text') or '')}»)."
            + (
                f"\n📈 {escape(lesson)}"
                if lesson
                else "\nCon dos o tres más ya verás qué estilo gana."
            )
        )
    ]


def comment_drafts_reply(db: Session, video_id: str = "") -> list[Reply]:
    """Lee los comentarios (si hay clave y Gemini) y manda los borradores de respuesta.
    Si no se pueden leer ahora, lo dice y avisa de la fecha de los borradores guardados."""
    from app import audience
    from app.models import Video

    problem = ""
    try:
        audience.analyze(db, jobs.get_ai_provider(db))
    except audience.NoKey:
        problem = "Falta la clave gratuita de YouTube (JARVIS → «Lo que JARVIS sabe de ti»)."
    except (ProviderError, ValueError, httpx.HTTPError) as exc:
        problem = str(exc)
    replies = [audience_reply(db)]
    report = audience.last_report(db) or {}
    answers = [a for a in report.get("answers") or [] if a.get("reply")]
    video = db.get(Video, video_id) if video_id else None
    if video is not None:
        mine = [a for a in answers if a.get("video") == video.title]
        answers = mine
    if problem:
        when = f" Lo que ves es del {report['date']}." if report.get("date") else ""
        replies.append(Reply(f"⚠️ No pude leer comentarios nuevos: {escape(problem)}{when}"))
    if not answers:
        if video is not None and not problem:
            replies.append(Reply("✍️ Ese vídeo no tiene comentarios sin responder con «me gusta»."))
        return replies
    lines = [
        f"✍️ <b>Borradores para responder</b> ({escape(report.get('date', ''))}). "
        "Revísalos y pégalos en YouTube:"
    ]
    for a in answers[:3]:
        line = f"\n💬 «{escape(a.get('text', '')[:200])}»\n👉 {escape(a['reply'])}"
        if a.get("url"):
            line += f"\n{escape(a['url'])}"
        lines.append(line)
    replies.append(Reply("\n".join(lines)))
    return replies


def rising_alerts(db: Session, now: datetime | None = None) -> list[Reply]:
    """Cada pocas horas, avisa si un vídeo tuyo recién publicado va al doble de lo normal
    (una sola vez por vídeo)."""
    from app import analytics, rising
    from app.skills import number

    now = now or datetime.now()
    if not linked_chats(db):
        return []
    try:
        last = datetime.fromisoformat(get_setting(db, "rising_checked") or "")
    except ValueError:
        last = None
    if last and now - last < timedelta(hours=RISING_CHECK_HOURS):
        return []
    set_setting(db, "rising_checked", now.isoformat(timespec="minutes"))
    seen = set(_json_setting(db, "rising_alerted", []))
    try:
        fresh = [
            v
            for v in rising.rising(analytics.video_rows(db, now), now)
            if v["video_id"] not in seen
        ]
    except Exception:  # noqa: BLE001 — unas cifras raras no deben parar a JARVIS
        log.exception("No se pudo revisar si algún vídeo despega")
        return []
    if not fresh:
        return []
    _save_json(db, "rising_alerted", [*seen, *(v["video_id"] for v in fresh)][-200:])
    return [
        Reply(
            f"🚀 <b>¡«{escape(v['title'])}» está despegando!</b>\n"
            f"{number(v['views'])} visitas en {v['hours']} h: ×{v['ratio']} de lo normal en "
            "tus vídeos.\n\nAprovecha ahora:\n"
            "1. Responde los comentarios (Rendimiento → «Comentarios por responder»).\n"
            "2. Sube un Short con su mejor momento que lleve a él.\n"
            "3. Prepara otro vídeo del mismo estilo para esta semana.",
            buttons=[[("💡 Ideas parecidas", "ideas"), ("📈 Ver rendimiento", "perf")]],
        )
        for v in fresh
    ]


def sunday_summary(db: Session, now: datetime | None = None) -> list[Reply]:
    """Cada domingo, a la hora del piloto, cómo fue la semana del canal (una vez)."""
    from app import weekly_summary
    from app.skills import number

    now = now or datetime.now()
    if not linked_chats(db) or now.weekday() != 6 or now.hour < autopilot_state(db)["hour"]:
        return []
    today = now.strftime("%Y-%m-%d")
    if get_setting(db, "sunday_summary_day") == today:
        return []
    set_setting(db, "sunday_summary_day", today)
    try:
        data = weekly_summary.summary(db, now)
    except Exception:  # noqa: BLE001 — un fallo en las cifras no debe parar a JARVIS
        log.exception("No se pudo preparar el resumen del domingo")
        return []
    if data is None:  # aún no hay dos semanas de cifras: nada que comparar
        return []
    change = ""
    if data["previous"] > 0:
        pct = round((data["views"] - data["previous"]) / data["previous"] * 100)
        change = f" ({'+' if pct >= 0 else ''}{pct} % frente a la semana anterior)"
    lines = [
        "📊 <b>Resumen de la semana</b>\n",
        f"👀 Visitas: <b>{number(data['views'])}</b>{change}",
    ]
    if data["best"]:
        lines.append(
            f"⭐ Lo que más tiró: «{escape(data['best']['title'])}» "
            f"(+{number(data['best']['views'])})"
        )
    if data.get("best_short"):
        lines.append(
            f"📱 El Short de la semana: «{escape(data['best_short']['title'])}» "
            f"(+{number(data['best_short']['views'])})"
            + (". Haz más Shorts como ese." if data["best_short"]["views"] >= 100 else ".")
        )
    if data["subs"] is not None:
        extra = (
            f" ({'+' if data['new_subs'] >= 0 else ''}{data['new_subs']} esta semana)"
            if data["new_subs"] is not None
            else ""
        )
        lines.append(f"👥 Suscriptores: {number(data['subs'])}{extra}")
        try:
            near = weekly_summary.near_milestone(data["subs"], data["new_subs"])
            if near:
                lines.append(escape(weekly_summary.milestone_text(near)))
        except Exception:  # noqa: BLE001 — un extra del resumen: sin él, sale igual
            log.exception("No se pudo calcular el próximo hito de suscriptores")
    if data.get("channels"):
        lines.append("\n<b>Por canal</b>")
        for row in data["channels"]:
            best = f" · ⭐ «{escape(row['best'])}»" if row["best"] else ""
            if row["name"] == "Sin saber el canal":
                best = " (enlázalos a su vídeo en Rendimiento)"
            lines.append(f"📺 {escape(row['name'])}: {number(row['views'])} visitas{best}")
    streak = _streak_line(db, now)
    if streak:
        lines += ["", *streak]
    lines.append(f"\n💡 {escape(weekly_summary.tip(data))}")
    return [Reply("\n".join(lines), buttons=[[("📈 Ver rendimiento", "perf")]])]


MONTH_KEY = "month_summary_month"  # el mes (AAAA-MM) cuyo resumen ya se mandó


def month_summary(db: Session, now: datetime | None = None) -> list[Reply]:
    """El día 1 (a la hora del piloto; o el 2 o el 3 si el programa estuvo cerrado), cómo
    le fue al canal el mes anterior: vídeos publicados, visitas, suscriptores y el vídeo
    del mes (una vez)."""
    from app import weekly_summary
    from app.agenda import MONTHS
    from app.skills import number

    now = now or datetime.now()
    if not linked_chats(db) or now.day > 3:
        return []
    if now.day == 1 and now.hour < autopilot_state(db)["hour"]:
        return []
    month = (now.replace(day=1) - timedelta(days=1)).strftime("%Y-%m")
    if get_setting(db, MONTH_KEY) == month or _tried_recently(db, "month_summary_tried", now):
        return []
    try:
        data = weekly_summary.month_summary(db, now)
    except Exception:  # noqa: BLE001 — un fallo en las cifras no debe parar a JARVIS
        log.exception("No se pudo preparar el resumen del mes")
        db.rollback()
        set_setting(db, MONTH_KEY, month)  # no se reintenta en bucle: se pierde este mes
        return []
    if data is None:  # aún no hay cifras del mes entero: se reintenta hasta el día 3
        if now.day >= 3:
            set_setting(db, MONTH_KEY, month)
        return []
    set_setting(db, MONTH_KEY, month)  # una vez al mes
    longs, shorts = data["longs"], data["shorts"]
    made = (
        f"🎬 Publicaste {longs} vídeo{'' if longs == 1 else 's'} largo{'' if longs == 1 else 's'}"
        f" y {shorts} Short{'' if shorts == 1 else 's'}."
    )
    lines = [
        f"🗓️ <b>Resumen de {MONTHS[data['month'] - 1]}</b>\n",
        made,
        f"👀 Visitas del mes: <b>{number(data['views'])}</b>",
    ]
    if data["best"]:
        lines.append(
            f"⭐ El vídeo del mes: «{escape(data['best']['title'])}» "
            f"(+{number(data['best']['views'])})"
        )
    if data["subs"] is not None:
        extra = (
            f" ({'+' if data['new_subs'] >= 0 else ''}{number(data['new_subs'])} este mes)"
            if data["new_subs"] is not None
            else ""
        )
        lines.append(f"👥 Suscriptores: {number(data['subs'])}{extra}")
    lines.append(f"\n💡 {escape(weekly_summary.month_tip(data))}")
    return [Reply("\n".join(lines), buttons=[[("📈 Ver rendimiento", "perf")]])]


def _tried_recently(db: Session, key: str, now: datetime) -> bool:
    """¿Se intentó hace menos de una hora? (Los resúmenes sin cifras aún se reintentan,
    pero no en cada vuelta de JARVIS, que es cada pocos segundos.) Si no, lo apunta."""
    raw = get_setting(db, key) or ""
    try:
        if raw and timedelta(0) <= now - datetime.fromisoformat(raw) < timedelta(hours=1):
            return True
    except ValueError:
        pass
    set_setting(db, key, now.isoformat(timespec="seconds"))
    return False


YEAR_KEY = "year_summary_year"  # el año cuyo resumen ya se mandó


def year_summary(db: Session, now: datetime | None = None) -> list[Reply]:
    """El 1 de enero (a la hora del piloto; o el 2 o el 3 si el programa estuvo cerrado),
    cómo le fue al canal el año anterior (una vez)."""
    from app import weekly_summary
    from app.agenda import MONTHS
    from app.skills import number

    now = now or datetime.now()
    if not linked_chats(db) or now.month != 1 or now.day > 3:
        return []
    if now.day == 1 and now.hour < autopilot_state(db)["hour"]:
        return []
    year = str(now.year - 1)
    if get_setting(db, YEAR_KEY) == year or _tried_recently(db, "year_summary_tried", now):
        return []
    try:
        data = weekly_summary.year_summary(db, now)
    except Exception:  # noqa: BLE001 — un fallo en las cifras no debe parar a JARVIS
        log.exception("No se pudo preparar el resumen del año")
        db.rollback()
        set_setting(db, YEAR_KEY, year)  # no se reintenta en bucle: se pierde este año
        return []
    if data is None:  # aún no hay cifras suficientes: se reintenta hasta el día 3
        if now.day >= 3:
            set_setting(db, YEAR_KEY, year)
        return []
    longs, shorts = data["longs"], data["shorts"]
    since = data["since"]
    from_when = (
        f" (desde el {since.day} de {MONTHS[since.month - 1]}, cuando empecé a medir)"
        if since
        else ""
    )
    lines = [
        f"🎆 <b>Tu {data['year']} en el canal</b>\n",
        f"🎬 Publicaste {longs} vídeo{'' if longs == 1 else 's'} largo"
        f"{'' if longs == 1 else 's'} y {shorts} Short{'' if shorts == 1 else 's'}.",
        f"👀 Visitas: <b>{number(data['views'])}</b>{from_when}",
    ]
    if data["best"]:
        lines.append(
            f"⭐ El vídeo del año: «{escape(data['best']['title'])}» "
            f"(+{number(data['best']['views'])})"
        )
    if data["subs"] is not None:
        extra = (
            f" ({'+' if data['new_subs'] >= 0 else ''}{number(data['new_subs'])})"
            if data["new_subs"] is not None
            else ""
        )
        lines.append(f"👥 Suscriptores: {number(data['subs'])}{extra}")
    lines.append(f"\n💡 {escape(weekly_summary.year_tip(data))}")
    set_setting(db, YEAR_KEY, year)  # una vez al año (ya con el mensaje preparado)
    return [Reply("\n".join(lines), buttons=[[("📈 Ver rendimiento", "perf")]])]


def weekly_check(db: Session, now: datetime | None = None) -> list[Reply]:
    """Cada lunes (a la hora del piloto, o el primer día que se abra el programa después)
    JARVIS revisa el ordenador y solo avisa por Telegram si algo falla."""
    from app import system_check

    now = now or datetime.now()
    if not linked_chats(db):
        return []
    if now.weekday() == 0 and now.hour < autopilot_state(db)["hour"]:
        return []
    year, week, _ = now.isocalendar()
    this_week = f"{year}-W{week:02}"
    if get_setting(db, "weekly_check_week") == this_week:
        return []
    retry = get_setting(db, "weekly_check_retry") or ""
    if retry and now < datetime.fromisoformat(retry):
        return []
    set_setting(db, "weekly_check_week", this_week)  # antes de revisar: una vez por semana
    try:
        problems = system_check.problems(system_check.run_all(db))
    except Exception:  # noqa: BLE001 — una revisión que falla no debe parar a JARVIS
        log.exception("No se pudo hacer la revisión semanal del ordenador")
        return [
            Reply(
                "🩺 No pude hacer la revisión semanal del ordenador. Pulsa el botón para "
                "probar otra vez; si vuelve a fallar, avisa a Claude.",
                buttons=[[("🩺 Revisar otra vez", "syscheck")]],
            )
        ]
    if any(c.name == "Internet" for c in problems):
        # Sin internet el aviso tampoco llegaría por Telegram: se repite dentro de 1 hora.
        set_setting(db, "weekly_check_week", "")
        set_setting(db, "weekly_check_retry", (now + timedelta(hours=1)).isoformat())
        return []
    if not problems:
        return []
    return [
        Reply(
            "🩺 <b>Revisión semanal del ordenador:</b> hay cosas que mirar antes de que den "
            "problemas.\n\n" + "\n".join(_check_lines(problems)),
            buttons=[[("🩺 Revisar otra vez", "syscheck")]],
        )
    ]


DEMAND = re.compile(
    r"^(?:que (?:busca|buscan|escribe) la gente|que se busca|que buscan|cuanta demanda tiene"
    r"|tiene demanda|se busca)(?: en youtube)? (?:sobre |de |acerca de )?(.+?)(?: en youtube)?$"
)


def demand_reply(topic: str) -> Reply:
    found = demand.check(topic)
    if not found["count"]:
        return Reply(
            f"🔎 No veo búsquedas en YouTube sobre «{escape(topic)}» (o no hay internet). "
            "Prueba con otras palabras, más cortas."
        )
    searches = "\n".join(f"• {escape(s)}" for s in demand.fetch(topic)[:8])
    return Reply(
        f"🔎 «{escape(topic)}»: demanda {found['icon']} <b>{found['level']}</b> en YouTube.\n"
        f"La gente escribe:\n{searches}\n\nUsa esas palabras en el título y las etiquetas."
    )


def research_topic(bare: str) -> str:
    """«investiga en YouTube canales faceless» → «canales faceless»."""
    for pattern in RESEARCH:
        match = pattern.match(bare)
        if match:
            topic = re.sub(r"\s+en youtube$", "", match.group(1)).strip(" .")
            if len(topic) >= 3:
                return topic
    return ""


def yt_research_reply(db: Session, topic: str) -> Reply:
    if api_key_hint(db, "gemini") is None:
        return Reply("Para ver vídeos necesito Gemini (gratis): conéctalo en Configuración.")
    waiting = yt_research.busy(db)
    item = yt_research.queue(db, topic)
    when = "Cuando termine la que tengo en marcha, " if waiting else ""
    return Reply(
        f"🔎 {when}Busco en YouTube los {item['count']} mejores vídeos sobre "
        f"«{escape(item['topic'])}», los veo y te hago un informe. Tardo unos minutos: "
        "te aviso aquí (también queda en 🎓 Aprender)."
    )


def research_notices(db: Session) -> list[Reply]:
    """Avisa de las investigaciones en YouTube que terminaron."""
    if not linked_chats(db):
        return []
    replies = []
    for item in yt_research.unnotified(db):
        text = escape(yt_research.report_text(item))
        replies.append(Reply(("🎓 " if item["status"] == "done" else "⚠️ ") + text))
    return replies


def quick_intent(text: str) -> Intent | None:
    """Órdenes habituales sin gastar IA."""
    wake = WAKE_WORD.match(normalize(text))
    if wake:  # «Jarvis, …»: se quita el nombre
        text = text[wake.end() :]
        if not text.strip():
            return Intent(action="briefing")
    norm = normalize(text).strip()
    bare = norm.strip(" .!?¡¿")
    link = learning.find_link(text)
    if link:
        return Intent(action="learn_video", target=link)
    topic = research_topic(bare)
    if topic:
        return Intent(action="yt_research", topic=topic)
    if bare in REFERENCE_WORDS:
        return Intent(action="references")
    if bare in AUDIENCE_WORDS:
        return Intent(action="audience")
    if bare in CHECK_WORDS:
        return Intent(action="system_check")
    match = DEMAND.match(bare)
    if match and len(match.group(1).strip()) >= 3:
        return Intent(action="demand", topic=match.group(1).strip())
    shopping = daily_intent(text, norm, bare)
    if shopping:
        return shopping
    skill = skills.quick(text, norm)
    if skill:
        return skill
    if bare in (
        "buenos dias",
        "buenas tardes",
        "buenas noches",
        "resumen",
        "resumen del dia",
        "informe del dia",
        "que hay para hoy",
        "despierta",
        "/resumen",
    ):
        return Intent(action="briefing")
    if bare in (
        "tareas",
        "/tareas",
        "mis tareas",
        "que tengo hoy",
        "que tengo que hacer",
        "pendientes",
        "agenda",
        "que hay pendiente",
        "lista de tareas",
    ):
        return Intent(action="task_list")
    if bare in ("que hora es", "hora", "que dia es", "que dia es hoy", "fecha"):
        return Intent(action="time")
    if bare in (
        "descansa",
        "duerme",
        "a dormir",
        "apagate",
        "gracias",
        "gracias jarvis",
        "eso es todo",
        "hasta luego",
        "adios",
        "chao",
    ):
        return Intent(action="sleep")
    match = TASK_ADD.match(norm)
    if match and text[match.end() :].strip():
        return Intent(action="task_add", task=text[match.end() :].strip(" .,:;"))
    match = TASK_DONE.match(norm)
    if match and text[match.end() :].strip():
        return Intent(action="task_done", task=text[match.end() :].strip(" .,:;"))
    if bare in ("/start", "start", "ayuda", "/ayuda", "/help", "help", "menu", "/menu", "hola"):
        return Intent(action="help")
    if bare in ("estado", "/estado", "como va", "como vamos", "que haces", "reporte", "informe"):
        return Intent(action="status")
    if bare in ("ideas", "/ideas", "dame ideas", "sugerencias"):
        return Intent(action="ideas")
    match = REMEMBER.match(norm)
    if match and text[match.end() :].strip():
        return Intent(action="remember", task=text[match.end() :].strip(" .,:;"))
    if bare in MEMORY_WORDS:
        return Intent(action="memory")
    if bare in WEEK_PLAN_WORDS:
        return Intent(action="week_plan")
    match = PUBLISH_DAY.match(bare)
    if match:
        return Intent(action="publish_day", when=match.group(1), task=match.group(2) or "")
    if bare in IDEA_BANK_WORDS:
        return Intent(action="idea_bank", topic=IDEA_BANK_WORDS[bare])
    match = BANK_FOR_CHANNEL.match(bare)
    if match:  # «banco de ideas ModoOffside»: el canal se busca al responder
        wanted = match.group(1).strip()
        if wanted in ("de", "del", "para"):  # frase a medias: el banco de siempre
            return Intent(action="idea_bank")
        if wanted in BANK_REGIONS:  # «banco de ideas de España»: es una región, no un canal
            return Intent(action="idea_bank", topic=BANK_REGIONS[wanted])
        return Intent(action="idea_bank", target=wanted)
    if bare in NEXT_STEP_WORDS:
        return Intent(action="next_step")
    if bare in MONETIZE_WORDS:
        return Intent(action="monetize")
    if bare in REVIEW_WORDS:
        return Intent(action="review")
    match = REVIEW_PROJECT.match(bare)
    if match:
        return Intent(action="review", topic=match.group(1))
    if bare in ("cola", "/cola", "ver cola", "la cola"):
        return Intent(action="queue_show")
    if bare.startswith(("/piloto", "piloto")):
        on = None
        if re.search(r"\b(on|si|enciende|encender|activa|activar)\b", bare):
            on = True
        if re.search(r"\b(off|no|apaga|apagar|desactiva|desactivar|para)\b", bare):
            on = False
        return Intent(action="autopilot", on=on)
    match = re.match(r"^(?:/cola|cola|agrega a la cola|anade a la cola)\s*:?\s+", norm)
    if match:
        topics = [t.strip() for t in re.split(r"[;,\n]", text[match.end() :]) if t.strip()]
        return Intent(action="queue_add", topics=topics)
    match = SLASH_VIDEO.match(norm) or VIDEO_REQUEST.search(norm)
    if match:
        topic = _clean_topic(text[match.end() :])
        if topic:
            return Intent(action="new_video", topic=topic, duration=text[: match.end()])
    asks = QUESTION.match(norm) or INFO_REQUEST.search(norm)
    if asks and len(bare.split()) >= 3 and not STUDIO_WORDS.search(norm):
        return Intent(action="question")  # se contesta buscando en Google, sin más pasos
    return None


# Lo último que se habló en cada chat, para que JARVIS siga el hilo de la conversación.
MEMORY_TURNS = 6
_memory: dict[int, list[tuple[str, str]]] = {}


def remember(chat_id: int, said: str, replies: list[Reply]) -> None:
    from app.jarvis_voice import spoken_text

    answer = " ".join(spoken_text(r.text) for r in replies)[:500]
    turns = _memory.setdefault(chat_id, [])
    turns.append((said[:300], answer))
    del turns[:-MEMORY_TURNS]


def _context(db: Session, chat_id: int) -> str:
    now = datetime.now()
    lines = [f"Fecha y hora: {agenda.spoken_date(now)} de {now.year}, {agenda.spoken_time(now)}."]
    channel = cached_channel_summary(db)
    if channel:
        lines.append(f"Canal de YouTube: {channel}.")
    headlines = [n["title"] for n in (info_cache_news(db))[:5]]
    if headlines:
        lines.append("Titulares de negocios de hoy: " + " | ".join(headlines))
    facts = _json_setting(db, MEMORY_KEY, [])
    if facts:
        lines.append("Lo que sabes del creador: " + " | ".join(facts))
    talk = "\n".join(f"Creador: {a}\nJARVIS: {b}" for a, b in _memory.get(chat_id, []))
    if talk:
        lines.append("CONVERSACIÓN RECIENTE:\n" + talk)
    return "\n".join(lines)


def cached_channel_summary(db: Session) -> str:
    """Resumen del canal solo si ya está descargado (para no hacer esperar a JARVIS)."""
    from app import info

    if any(key.startswith("youtube:") and hit[1] for key, hit in info._cache.items()):
        return skills.channel_summary(db)  # se sirve de la caché, sin ir a internet
    return ""


def info_cache_news(db: Session) -> list[dict]:
    """Solo las noticias ya descargadas (para no hacer esperar a la IA)."""
    from app import info

    hit = info._cache.get("news:business")
    return hit[1] if hit and hit[1] else []


def _ai_intent(db: Session, text: str, chat_id: int = 0) -> Intent:
    ai = jobs.get_ai_provider(db)
    prompt = f"""Eres JARVIS, el asistente del estudio de YouTube «Faceless Studio»:
{profile.about(db)} Clasifica el mensaje:
- new_video: quiere un vídeo nuevo (topic = el tema, duration si la dice).
- status: pregunta cómo va la producción.
- ideas: pide ideas o temas para vídeos.
- queue_add: quiere dejar varios temas en la cola del piloto automático (topics).
- queue_show: quiere ver la cola.
- autopilot: encender o apagar el piloto automático (on).
- task_add: quiere anotar una tarea o recordatorio (task = el texto).
- task_list: pregunta qué tareas o pendientes tiene.
- task_done: dice que ya hizo una tarea o quiere quitarla (task = cuál).
- briefing: pide el resumen del día o te saluda para empezar.
- time: pregunta la hora o la fecha.
- sleep: se despide o te manda a descansar.
- reminder: quiere que le recuerdes algo a una hora (task = qué, when = cuándo).
- timer: quiere un temporizador (when = «en 10 minutos»).
- reminder_list: pregunta qué recordatorios tiene.
- news: pide noticias. radar: pregunta por el radar o por noticias del nicho del canal.
- channel: pregunta por su canal de YouTube (suscriptores, visitas, vídeos).
- dollar: pregunta el precio del dólar. forecast: pregunta el clima o el pronóstico.
- fact: pide un dato curioso. stats: pide estadísticas de lo producido.
- performance: pregunta cómo van sus vídeos publicados (visitas, resultados).
- analyze: pide que analices el canal o qué aprendiste de los resultados.
- idea_bank: pide ideas del banco de historias, o de España o Latinoamérica
  (topic = «España», «Latinoamérica» o vacío).
- week_plan: pregunta qué publicar esta semana o por el plan o calendario.
- publish_day: dice qué día (y hora) quiere publicar (when = el día en minúsculas sin
  tilde, p. ej. «jueves»; task = la hora en número si la dice).
- next_step: pregunta qué hacer ahora, qué falta o cuál es el siguiente paso.
- monetize: pregunta cuánto le falta para monetizar o para el Programa de Socios.
- yt_research: pide investigar un tema VIENDO vídeos de YouTube (topic = el tema).
- demand: pregunta qué busca la gente o si un tema tiene demanda en YouTube (topic).
- references: pregunta qué funciona en sus canales de referencia o en la competencia.
- review: pregunta si un vídeo se puede monetizar o pide revisarlo antes de subirlo
  (topic = de qué vídeo, si lo dice).
- open: quiere abrir una página, app o proyecto, buscar algo o poner música
  (target = qué; «google:…» para buscar, «youtube:…» para música o vídeos).
- pc: quiere algo en su ordenador: subir/bajar volumen (target «volume_up» /
  «volume_down»), silenciar («mute»), pausar o seguir la música («play_pause»), siguiente
  o anterior canción («next» / «previous»), bloquear el ordenador («lock»).
- help: pregunta qué puedes hacer.
- question: CUALQUIER pregunta que necesite datos o saber algo, de cualquier tema
  (cultura, actualidad, deportes, precios, salud, cocina, cómo se hace algo, marcas,
  YouTube…). No respondas tú: la contestará JARVIS buscando en Google.
- remember: quiere que recuerdes algo de él para siempre (task = el dato).
- chat: solo charla, saludos, opiniones o ánimo que no necesitan datos. NUNCA digas
  que no puedes acceder a información: si pide datos de lo que sea, es «question». Responde en
  «reply» en 1–4 frases, en español, con el tono de JARVIS: educado, preciso, con un toque
  de humor británico; trátalo de «usted» y de vez en cuando llámalo «señor».

ESTADO ACTUAL DEL ESTUDIO:
{status_text(db, html=False)}
{_context(db, chat_id)}

MENSAJE: {text}"""
    # Modo rápido (sin «pensar») si el proveedor lo tiene: entender una orden no necesita más.
    intent = getattr(ai, "quick_json", ai.generate_json)(prompt, Intent)
    jobs.remember_working_model(db, ai)
    return intent


# ---------------------------------------------------------------- respuestas


def help_replies() -> list[Reply]:
    return [
        Reply(
            "Esto es lo que puedo hacer:\n\n"
            "🎬 <b>«Hazme un vídeo sobre Kodak»</b> — investigo, te propongo 3 enfoques y, "
            "cuando elijas, hago todo: guion, voz, imágenes, montaje y textos.\n"
            "💡 <b>«ideas»</b> — te propongo temas para el canal.\n"
            "📚 <b>«banco de ideas»</b>, <b>«ideas de España»</b>, <b>«ideas de "
            "Latinoamérica»</b> — historias reales ya elegidas, con formatos variados.\n"
            "📊 <b>«estado»</b> — cómo va todo.\n"
            "👉 <b>«¿qué hago ahora?»</b> — el siguiente paso de cada vídeo, con un botón.\n"
            "🗓️ <b>«plan de la semana»</b> — qué vídeo y qué Shorts publicar cada día; "
            "<b>«publico los jueves a las 18»</b> para elegir tu día.\n"
            "💰 <b>«¿cuánto me falta para monetizar?»</b> — suscriptores, horas y consejos.\n"
            "🔎 <b>«¿se puede monetizar?»</b> o <b>«revisa el vídeo de Nokia»</b> — la nota "
            "del control de calidad.\n"
            "🛫 <b>«cola: Nokia, Blockbuster, Kodak»</b> — los dejo en fila y el piloto "
            "automático hace uno al día.\n"
            "📝 <b>«anota: comprar micrófono»</b>, <b>«tareas»</b>, <b>«ya hice lo del "
            "micrófono»</b> — tu lista del día.\n"
            "☀️ <b>«resumen»</b> — el informe del día (tiempo, tareas y producción).\n"
            "⏰ <b>«recuérdame a las 5 llamar a Juan»</b>, <b>«temporizador de 10 minutos»</b>.\n"
            "📺 <b>«¿cómo va el canal?»</b> — suscriptores, visitas y últimos vídeos.\n"
            "📡 <b>«radar»</b> — noticias de tu nicho esta semana (ideas de vídeo); "
            "<b>«noticias»</b>, <b>«dólar»</b>, <b>«clima»</b>, <b>«dato curioso»</b>.\n"
            "🖥️ <b>«abre YouTube Studio»</b>, <b>«busca…»</b>, <b>«pon música lofi»</b>.\n"
            "🛒 <b>«añade leche a la lista de la compra»</b>, <b>«¿qué hay en la lista?»</b>; "
            "🧮 <b>«¿cuánto es 25 por 4?»</b>, <b>«el 15 por ciento de 80000»</b>.\n"
            "💻 En tu ordenador: <b>«abre descargas»</b>, <b>«abre la calculadora»</b>, "
            "<b>«sube el volumen»</b>, <b>«pausa»</b>, <b>«siguiente canción»</b>, "
            "<b>«bloquea el ordenador»</b>.\n"
            "🎓 <b>Mándame un enlace de YouTube</b> y lo veo: te digo lo bueno y cómo "
            "aplicarlo a tu canal. O <b>«investiga en YouTube canales faceless»</b>: "
            "busco los mejores vídeos, los veo y te hago un informe.\n"
            "🔭 <b>«¿qué funciona en mis referencias?»</b> — los vídeos que destacan en los "
            "canales de tu nicho; <b>«¿qué busca la gente sobre…?»</b>.\n"
            "❓ <b>Pregúntame lo que sea</b> (cultura, noticias, deportes, cómo hacer algo…): "
            "lo busco en Google.\n"
            "🧠 <b>«recuerda que…»</b> y lo tendré siempre en cuenta; <b>«¿qué sabes de "
            "mí?»</b>.\n"
            "💬 Recuerdo la conversación.\n"
            "🎙️ También puedes <b>mandarme notas de voz</b>.",
            buttons=[
                [("📊 Estado", "status"), ("💡 Ideas", "ideas")],
                [("👉 ¿Qué hago ahora?", "next"), ("💰 Monetización", "money")],
                [("🛫 Piloto automático", "autopilot")],
            ],
        )
    ]


def _active_projects(db: Session) -> list[Project]:
    rows = db.scalars(select(Job).where(Job.status.in_(("queued", "running")))).all()
    ids = sorted({j.project_id for j in rows})
    return [p for p in (db.get(Project, i) for i in ids) if p]


def status_text(db: Session, html: bool = True) -> str:
    def b(text: str) -> str:
        return f"<b>{escape(text)}</b>" if html else text

    lines = []
    for project in _active_projects(db):
        for stage, job in jobs.latest_jobs(db, project.id).items():
            if job.active:
                if job.status == "running":
                    state = f"{job.progress}% · {job.message}"
                elif (
                    (job.message or "").startswith(jobs.QUOTA_WAIT)
                    and job.run_after
                    and job.run_after > datetime.now()
                ):
                    state = f"esperando a Gemini ({job.run_after:%d/%m %H:%M})"
                else:
                    state = "en cola"
                lines.append(f"🎬 {b(project.title)} — {JOB_LABELS[stage]}: {escape(state)}")
    waiting = _waiting_choice(db)
    for project in waiting:
        lines.append(f"🧭 {b(project.title)} — esperando que elijas un enfoque")
    pilot = autopilot_state(db)
    if pilot["queue"]:
        lines.append(
            f"🛫 Cola del piloto automático: {len(pilot['queue'])} tema(s), "
            f"{'encendido' if pilot['on'] else 'apagado'}"
        )
    if not lines:
        return "😌 Todo tranquilo: no hay nada en producción. ¿Hacemos un vídeo?"
    return "\n".join(lines)


def _waiting_choice(db: Session) -> list[Project]:
    waiting = []
    for project in db.scalars(select(Project).order_by(Project.id.desc()).limit(10)):
        strategy = jobs.get_result(db, project.id, "strategy")
        if strategy and not strategy.get("selected") and strategy.get("concepts"):
            if not jobs.get_result(db, project.id, "script"):
                waiting.append(project)
    return waiting


def _defaults(db: Session) -> dict:
    """Las opciones del último vídeo (canal, duración, idioma, tipo). La duración nunca se
    copia de un Short de prueba: los canales son de vídeos largos y un Short solo se hace si
    se pide expresamente."""
    last = db.scalar(select(Project).order_by(Project.id.desc()).limit(1))
    if last:
        return {
            "channel_id": last.channel_id,
            "duration": last.duration if last.duration != "Short" else "10–15 min",
            "language": last.language,
            "video_type": last.video_type,
        }
    channel = db.scalar(select(Channel).order_by(Channel.id).limit(1))
    return {
        "channel_id": channel.id if channel else None,
        "duration": "10–15 min",
        "language": channel.language if channel else "Español",
        "video_type": "Documental",
    }


def start_video(
    db: Session,
    topic: str,
    duration: str = "",
    mode: str = "asistido",
    channel_id: int | None = None,
) -> Project:
    """Crea el proyecto y empieza a investigar. «asistido»: se para a que elijas enfoque.
    `channel_id`: el canal del banco de ideas de donde salió (si no, el del último vídeo)."""
    defaults = _defaults(db)
    if channel_id is not None:
        if db.get(Channel, channel_id) is None:  # no se cuela en otro canal sin decirlo
            raise ProviderError("El canal de esas ideas ya no existe: pide el banco otra vez.")
        defaults["channel_id"] = channel_id
    user = db.scalar(select(User).order_by(User.id).limit(1))
    if user is None or defaults["channel_id"] is None:
        raise ProviderError("Primero abre el programa en el ordenador, crea tu cuenta y un canal.")
    project = Project(
        channel_id=defaults["channel_id"],
        title=topic[:200],
        topic=topic,
        duration=duration if duration in DURATIONS else defaults["duration"],
        language=defaults["language"],
        video_type=defaults["video_type"],
        video_format=guess_format(topic),
        automation_mode=mode,
        created_by=user.id,
    )
    db.add(project)
    db.commit()
    jobs.enqueue(db, project.id, "research")
    return project


def _new_video(
    db: Session, topic: str, duration_hint: str, channel_id: int | None = None
) -> list[Reply]:
    try:
        project = start_video(db, topic, parse_duration(duration_hint), channel_id=channel_id)
    except ProviderError as exc:
        return [Reply(f"⚠️ {escape(str(exc))}")]
    where = f" en <b>{escape(project.channel.name)}</b>" if project.channel else ""
    return [
        Reply(
            f"🫡 Entendido. Empiezo a investigar <b>{escape(project.title)}</b>{where} "
            f"({escape(project.video_type)}, {escape(project.duration)}).\n"
            "Te escribo cuando tenga los enfoques para que elijas."
        )
    ]


# ---------------------------------------------------------------- entrenador del canal

GO_LABELS = {
    "choose": "🧭 Ver enfoques",
    "pick_thumb": "🎨 Ver miniaturas",
    "review": "🔎 Ver qué falta",
    "upload": "🔎 Revisión final",
}


def _step_button(project: Project, step: dict, n: int) -> tuple[str, str] | None:
    stage = step["stage"]
    if stage is None:
        return None
    if stage in GO_LABELS:
        data = {"choose": "concepts", "pick_thumb": "thumbs"}.get(stage, "qc")
        return (f"{n}. {GO_LABELS[stage]}", f"{data}:{project.id}")
    return (f"{n}. ▶️ {coach.STEP_LABELS[stage]}", f"go:{project.id}:{stage}")


def next_step_replies(db: Session) -> list[Reply]:
    steps = coach.next_steps(db)
    if not steps:
        return [
            Reply(
                "😌 No tienes vídeos a medias. ¿Empezamos uno? Di «ideas» o "
                "«hazme un vídeo sobre…».",
                buttons=[[("💡 Ideas", "ideas")]],
            )
        ]
    lines, buttons = ["👉 <b>Qué hacer ahora</b>"], []
    for n, (project, step) in enumerate(steps, 1):
        lines.append(f"{n}. <b>{escape(project.title)}</b> — {escape(step['text'])}")
        button = _step_button(project, step, n)
        if button:
            buttons.append([button])
    return [Reply("\n".join([*lines, *_ai_label_lines(db)]), buttons=buttons or None)]


def _ai_label_lines(db: Session) -> list[str]:
    """El recordatorio de la etiqueta de IA para el último vídeo montado y sin subir que la
    necesite (uno basta: varios iguales alargan el mensaje). Se mira lo que está montado,
    no el paso que toca: también se puede subir con la nota baja o sin los Shorts. Uno ya
    programado en YouTube Studio ya está subido. Si falla, la lista sale igual."""
    try:
        for project in reversed(coach.ready_to_upload(db)):
            if project.status != "Programado" and coach.has_ai_images(db, project):
                return ["", escape(coach.ai_label_text(project.title))]
    except Exception:  # noqa: BLE001 — es un recordatorio extra
        log.exception("No se pudo ver si los vídeos montados llevan imágenes de IA")
        db.rollback()
    return []


def shopping_reply(db: Session, intent: Intent) -> Reply:
    if intent.target == "add" and intent.task.strip():
        return Reply(escape(daily.add(db, intent.task)))
    if intent.target == "remove" and intent.task.strip():
        done = daily.remove(db, intent.task)
        return Reply(escape(done) if done else "Eso no estaba en la lista de la compra.")
    if intent.target == "clear":
        return Reply(daily.clear(db))
    return Reply(daily.show(db))


def learn_video_replies(db: Session, url: str) -> list[Reply]:
    ai = jobs.get_ai_provider(db)
    item = learning.learn(db, url, ai)
    jobs.remember_working_model(db, ai)
    return [
        Reply(
            "🎓 " + escape(learning.lesson_text(item)),
            buttons=[[("📌 Aplicar en mis guiones", f"lesson:{item['id']}")]],
        )
    ]


def _stale_ready_lines(db: Session, now: datetime | None = None) -> list[str]:
    """Vídeos terminados hace más de 2 semanas y sin subir (si falla, el plan sale igual)."""
    try:
        stale = coach.stale_ready(db, now)
    except Exception:  # noqa: BLE001 — es un extra del plan
        log.exception("No se pudieron revisar los vídeos terminados sin subir")
        db.rollback()
        return []
    if not stale:
        return []
    project, days = stale[0]
    more = (
        f" (y {len(stale) - 1} vídeo{'' if len(stale) == 2 else 's'} más)" if len(stale) > 1 else ""
    )
    return [
        f"📦 «{escape(project.title)}» lleva {days} días terminado y no consta en YouTube{more}: "
        "súbelo esta semana (si ya está subido, enlázalo en Rendimiento)."
    ]


def _stalled_lines(db: Session, now: datetime | None = None, skip: int | None = None) -> list[str]:
    """Vídeos a medias parados una semana o más (si falla, el plan sale igual). `skip`: el
    que ya nombra el plan («Termina…»), para no repetirlo."""
    try:
        stalled = [s for s in coach.stalled_projects(db, now) if s[0].id != skip]
    except Exception:  # noqa: BLE001 — es un extra del plan
        log.exception("No se pudieron revisar los vídeos a medias parados")
        db.rollback()
        return []
    if not stalled:
        return []
    project, step, days = stalled[0]
    others = len(stalled) - 1
    more = f" (y {others} vídeo{'s' if others > 1 else ''} más)" if others else ""
    return [
        f"⏸️ «{escape(project.title)}» lleva {days} días sin avanzar{more}. Le falta: "
        f"{escape(step)}. Dale un rato esta semana para que no se quede olvidado."
    ]


def _streak_line(db: Session, now: datetime | None = None) -> list[str]:
    """La racha de semanas publicando (si falla, el mensaje sale igual, sin ella)."""
    try:
        fresh = coach.stats_are_fresh(db, now)
        per_channel = coach.channel_streaks(db, now)
        if per_channel:  # con dos canales, la de cada uno (cada canal crece por su cuenta)
            lines = []
            for name, streak in per_channel:
                if streak is None:
                    text = "aún no tiene vídeos largos enlazados en Rendimiento."
                else:
                    # Con vídeos sin enlazar más nuevos, no se le riñe: pueden ser suyos.
                    text = coach.streak_text(streak, fresh and not streak.get("uncertain"))
                if text:
                    lines.append(f"<b>{escape(name)}</b>: {escape(text)}")
            return lines
        text = coach.streak_text(coach.publishing_streak(db, now), fresh)
    except Exception:  # noqa: BLE001 — es un extra del mensaje
        log.exception("No se pudo calcular la racha de publicación")
        db.rollback()
        return []
    return [escape(text)] if text else []


def _unlinked_lines(db: Session, now: datetime | None = None) -> list[str]:
    """Si hay vídeos de YouTube sin enlazar y algún canal no tiene ninguno enlazado, cómo
    enlazarlos (si falla, el mensaje sale igual, sin la línea)."""
    try:
        hints = coach.unlinked_hints(db, now)
        if not hints:
            return []
        channels = db.scalar(select(func.count()).select_from(Channel)) or 0
        return [escape(coach.unlinked_text(hints, channels))]
    except Exception:  # noqa: BLE001 — es un extra del mensaje
        log.exception("No se pudo mirar si hay vídeos sin enlazar")
        db.rollback()
        return []


def _shorts_goal_line(db: Session, now: datetime | None = None) -> list[str]:
    """La meta de Shorts de la semana (si falla, el plan sale igual, sin ella)."""
    try:
        counts = coach.shorts_per_week(db, now)
    except Exception:  # noqa: BLE001 — es un extra del plan de la semana
        log.exception("No se pudieron contar los Shorts de la semana")
        db.rollback()
        return []
    return [escape(coach.shorts_goal_text(counts))] if counts else []


def _best_hook_line(db: Session) -> list[str]:
    """El gancho que más gente retuvo (si falla, el plan sale igual, sin él)."""
    try:
        found = coach.best_hook(db)
    except Exception:  # noqa: BLE001 — es un extra del plan de la semana
        log.exception("No se pudo buscar el mejor gancho")
        db.rollback()
        return []
    return [escape(coach.best_hook_text(found))] if found else []


def _best_watched_line(db: Session) -> list[str]:
    """El vídeo que más se ve entero (si falla, el plan sale igual, sin él)."""
    try:
        found = coach.best_watched(db)
        if not found:
            return []
        hook = coach.best_hook(db)
    except Exception:  # noqa: BLE001 — es un extra del plan de la semana
        log.exception("No se pudo buscar el vídeo que más se ve entero")
        db.rollback()
        return []
    if hook and hook.get("video_id") == found.get("video_id"):  # el mismo: no se repite
        among = f" de los de {found['length']}" if found.get("length") else ""
        return [
            escape(f"🎬 Y además es el que más se ve entero{among} ({found['value']:.0f} % visto).")
        ]
    return [escape(coach.best_watched_text(found))]


def _making_time_line(db: Session) -> list[str]:
    """Cuánto sueles tardar en sacar un vídeo (si falla, el plan sale igual, sin él)."""
    try:
        found = coach.making_time(db)
    except Exception:  # noqa: BLE001 — es un extra del plan de la semana
        log.exception("No se pudo calcular cuánto tardas en sacar un vídeo")
        db.rollback()
        return []
    return [escape(coach.making_time_text(found))] if found else []


def _best_clicked_line(db: Session) -> list[str]:
    """El título y miniatura con más clics (si falla, el plan sale igual, sin él)."""
    try:
        found = coach.best_clicked(db)
        if not found:
            return []
        hook, watched = coach.best_hook(db), coach.best_watched(db)
    except Exception:  # noqa: BLE001 — es un extra del plan de la semana
        log.exception("No se pudo buscar el vídeo con más clics")
        db.rollback()
        return []
    # Si ya salió arriba, no se repite su título entero.
    same = (
        "el del mejor gancho"
        if hook and hook.get("video_id") == found["video_id"]
        else "el que más se ve entero"
        if watched and watched.get("video_id") == found["video_id"]
        else None
    )
    if same:
        pct = f"{found['value']:.1f}".replace(".", ",").removesuffix(",0")
        return [
            f"🖱️ Y {same} es también el que más clics trae ({pct} %): copia cómo están "
            "hechos su título y su miniatura."
        ]
    return [escape(coach.best_clicked_text(found))]


def _channel_plan_lines(db: Session) -> list[str]:
    """«Por canal»: con dos canales, qué toca en cada uno (si falla, el plan sale igual)."""
    try:
        plans = coach.channel_plans(db)
    except Exception:  # noqa: BLE001 — es un extra del plan de la semana
        log.exception("No se pudo hacer el plan por canal")
        db.rollback()
        return ["📺 <i>No pude preparar el plan de cada canal ahora mismo.</i>"]
    if not plans:
        return []
    lines = ["", "📺 <b>Por canal</b>"]
    for plan in plans:
        if plan["shorts"]:
            n = plan["shorts"]
            shorts = (
                f"📱 {n} Short{'' if n == 1 else 's'} por subir "
                f"(el próximo: «{escape(plan['next_short'])}»)"
            )
        else:
            shorts = "📱 sin Shorts preparados"
        lines.append(f"• <b>{escape(plan['channel'])}</b>: 🎬 {escape(plan['long'])}. {shorts}.")
    return lines


def week_plan_reply(db: Session) -> Reply:
    plan = coach.weekly_plan(db)
    lines = ["🗓️ <b>Plan de la semana</b>", f"🎬 {escape(plan['long'])}"]
    if plan["shorts"]:
        shorts = ", ".join(f"{day}: «{escape(title)}»" for day, title in plan["shorts"])
        lines.append(f"📱 Shorts — {shorts}.")
    else:
        lines.append("📱 No hay Shorts preparados: sácalos de tu último vídeo (pestaña Shorts).")
    lines.append(f"📚 Hoy, 30 minutos para aprender: {escape(plan['learning'])}.")
    lines += _streak_line(db)
    lines += _unlinked_lines(db)
    lines += _stale_ready_lines(db)
    lines += _stalled_lines(db, skip=plan.get("long_project_id"))
    lines += _channel_plan_lines(db)
    day = agenda.WEEKDAYS[plan["publish_day"]]
    lines.append(
        f"<i>Publicas los {day} a las {plan['publish_hour']}:00. Para cambiarlo di, por "
        "ejemplo: «publico los martes a las 19».</i>"
    )
    from app import best_day

    best, hour = best_day.advice_both(db, plan["publish_day"], plan["publish_hour"])
    if best and best["status"] == "best":
        lines.append(f"📈 {escape(best['text'])}")
    if hour and hour["status"] == "best":
        lines.append(f"🕒 {escape(hour['text'])}")
    length = best_day.length_advice(db)
    if length and length["status"] == "best":
        lines.append(f"📏 {escape(length['text'])}")
    story = best_day.format_advice(db)
    if story and story["status"] == "best":
        lines.append(f"🧩 {escape(story['text'])}")
    lines += _shorts_goal_line(db)
    lines += _best_hook_line(db)
    lines += _best_watched_line(db)
    lines += _best_clicked_line(db)
    lines += _making_time_line(db)
    shorts_day, shorts_hour = best_day.short_advices(db)
    if shorts_day and shorts_day["status"] == "best":
        lines.append(f"📱 {escape(shorts_day['text'])}")
    if shorts_hour and shorts_hour["status"] == "best":
        lines.append(f"🕒📱 {escape(shorts_hour['text'])}")
    buttons = [[("👉 ¿Qué hago ahora?", "next")]]
    if plan.get("today_short_key"):
        buttons.insert(0, [("📋 Textos del Short de hoy", f"shorttxt:{plan['today_short_key']}")])
    return Reply("\n".join(lines), buttons=buttons)


def monetization_text(path: dict) -> str:
    from app.skills import number

    if path["done"]:
        return (
            "🏆 <b>¡Ya cumples los requisitos!</b> Solicita el Programa de Socios en YouTube "
            "Studio → Ganar dinero."
        )
    lines = ["💰 <b>Camino a la monetización</b>"]
    if path["subs"] is not None:
        line = f"👥 {number(path['subs'])} de 1.000 suscriptores ({path['subs_pct']} %)"
        if path["growth"]:
            line += f", +{path['growth']:g} al día".replace(".", ",")
        if path["eta"]:
            line += f". A este ritmo llegas hacia el {agenda.spoken_date(path['eta'])}"
        lines.append(line + ".")
    else:
        lines.append("👥 No pude leer los suscriptores del canal ahora mismo.")
    hours = path["hours"]
    lines.append(
        f"⏱️ Unas {number(round(hours['hours']))} de 4.000 horas vistas en el último año "
        f"({hours['pct']} %), estimadas con {hours['videos']} vídeo(s)."
    )
    lines.append("📱 Otra vía: 10 millones de visitas en Shorts en 90 días.")
    lines += [f"💡 {escape(tip)}" for tip in path["tips"]]
    return "\n".join(lines)


def monetization_reply(db: Session) -> Reply:
    return Reply(
        monetization_text(coach.monetization_path(db)),
        buttons=[[("👉 ¿Qué hago ahora?", "next"), ("📈 Rendimiento", "perf")]],
    )


def _review(db: Session, topic: str = "") -> list[Reply]:
    project = coach.find_project(db, topic)
    if project is None:
        return [
            Reply(
                f"No encontré ningún vídeo sobre «{escape(topic)}»."
                if topic
                else "Todavía no hay ningún vídeo con guion para revisar."
            )
        ]
    return [Reply("🔎 " + escape(coach.review_project(db, project)))]


IDEAS_CHANNEL_KEY = "telegram_ideas_channel"  # canal del banco de las ideas de los botones


def _done_topics(db: Session, channel) -> list[str]:
    """Temas ya hechos: los del canal del banco (si no hay canal, los de todos)."""
    query = select(Project)
    if channel is not None:
        query = query.where(Project.channel_id == channel.id)
    return [p.topic for p in db.scalars(query)]


def _save_ideas(db: Session, topics: list[str], channel) -> None:
    _save_json(db, "telegram_ideas", topics)
    set_setting(db, IDEAS_CHANNEL_KEY, str(channel.id) if channel is not None else "")


def channel_by_name(db: Session, text: str):
    """El canal cuyo nombre coincide (sin mayúsculas, tildes ni espacios), o None."""
    wanted = re.sub(r"[^a-z0-9]", "", normalize(text))
    if not wanted:
        return None
    for channel in db.scalars(select(Channel).order_by(Channel.id)):
        if re.sub(r"[^a-z0-9]", "", normalize(channel.name)) == wanted:
            return channel
    return None


SEQUEL_HOOK = "Ese vídeo tuyo vuelve a tener visitas: la gente quiere más de esta historia."


def _sequel_idea(db: Session, channel, done: list[str]) -> dict | None:
    """Si un vídeo viejo de este canal ha vuelto a despertar, su segunda parte (va la
    primera en el banco de ideas: YouTube ya está enseñando ese tema)."""
    from app import analytics

    try:
        revived = analytics.recent_revivals(db)
    except Exception:  # noqa: BLE001 — es un extra del banco
        log.exception("No se pudieron leer los vídeos que despiertan")
        db.rollback()  # solo lee: deja la sesión usable para guardar las ideas después
        return None
    single = len(_channels(db)) <= 1
    made = " ".join(ideas_bank._key(t) for t in done)
    for video in revived:
        project = db.get(Project, video.project_id) if video.project_id else None
        if project is not None and channel is not None and project.channel_id != channel.id:
            continue  # de otro canal
        if project is None and not single:
            continue  # sin proyecto no se sabe de qué canal es
        raw = project.topic if project else video.title
        # Lo de antes de «:», «|» o «—» (los títulos de YouTube usan de todo), sin «¿?».
        base = re.split(r"[:|—]| - ", raw or "")[0].strip(" ¿?¡!.")[:60].strip()
        topic = f"{base}: la segunda parte (lo que pasó después)"
        key = ideas_bank._key(f"{base}: la segunda parte")
        if base and key not in made:
            return {"topic": topic, "hook": SEQUEL_HOOK, "brand": ideas_bank._key(base)}
    return None


def _favorite_format(db: Session, channel) -> str:
    """El formato del banco (clave de FORMAT_LABELS) de la estructura que más visitas le da
    al canal, o «» si no hay una clara (o si falla: las ideas salen igual, sin ⭐)."""
    from app import best_day

    try:
        found = best_day.format_advice(db, channel.id if channel is not None else None)
    except Exception:  # noqa: BLE001 — es un extra de las ideas del banco
        log.exception("No se pudo ver qué formato funciona mejor")
        db.rollback()
        return ""
    if not found or found.get("status") != "best" or found.get("repeat"):
        return ""  # sin una clara, o el último guion ya la usó (no dos seguidos)
    by_name = {name: key for key, (name, _guide) in STRUCTURES.items()}
    key = by_name.get(found["format"], "")
    return key if key in ideas_bank.FORMAT_LABELS else ""


def bank_replies(db: Session, region: str = "", channel=None) -> list[Reply]:
    """Historias reales del banco de ideas que aún no se han hecho, con formatos variados.
    En canales de marcas, el banco fijo de 80; en otros nichos, uno de 30 que crea Gemini
    una vez (niche_bank.py). `channel`: de qué canal (si no, el principal)."""
    channel = channel if channel is not None else niche.main_channel(db)
    kit = niche.kit_for(db, channel)
    if not niche.is_brands(kit.niche):
        return niche_bank_replies(db, channel)
    done = _done_topics(db, channel)
    sequel = None if region else _sequel_idea(db, channel, done)
    favorite = _favorite_format(db, channel)
    ideas = ideas_bank.fresh_ideas(done, region, limit=6 if sequel else 5, favorite=favorite)
    if sequel:  # sin repetir la misma marca justo debajo
        others = [
            i
            for i in ideas
            if not (b := ideas_bank._brand(i["topic"])) or not sequel["brand"].startswith(b)
        ]
        ideas = [{**sequel, "format": "cronologia", "region": "tu canal"}, *others[:4]]
    if not ideas:
        return [Reply("📚 Ya hiciste todas las ideas del banco. Di «ideas» y pienso nuevas.")]
    _save_ideas(db, [i["topic"] for i in ideas], channel)
    starred = next(
        (
            n
            for n, i in enumerate(ideas, 1)
            if favorite and i["format"] == favorite and not (sequel and n == 1)
        ),
        0,
    )  # la segunda parte (si la hay) va la 1.ª, pero no es del banco: no lleva ⭐
    lines = [
        f"{n}. <b>{escape(i['topic'])}</b> <i>({ideas_bank.FORMAT_LABELS[i['format']]}, "
        f"{escape(i['region'])})</i>{' ⭐' if n == starred else ''}\n   🪝 {escape(i['hook'])}"
        for n, i in enumerate(ideas, 1)
    ]
    buttons = [[(f"🎬 {n}", f"idea:{n - 1}") for n in range(1, len(ideas) + 1)]]
    buttons.append([("🛫 Todas a la cola", "idea:all"), ("💡 Ideas nuevas", "ideas")])
    title = f"📚 <b>Banco de historias{f' — {escape(region)}' if region else ''}</b>"
    if channel is not None and len(_channels(db)) > 1:
        title += f" · {escape(channel.name)}"
    made, total = ideas_bank.progress(done)
    footer = f"\n\n✅ Llevas {made} de {total} historias del banco." if made else ""
    if starred:
        footer += (
            f"\n⭐ La {starred} es de «{ideas_bank.FORMAT_LABELS[favorite]}», el formato que más "
            "visitas te da. El programa elige la estructura solo: si su guion sale con otra, "
            f"pulsa «Volver a escribir» en Guion con «{STRUCTURES[favorite][0]}» en "
            "«Estructura»."
        )
    return [Reply(title + "\n\n" + "\n\n".join(lines) + footer, buttons=buttons)]


def niche_bank_saved(db: Session) -> bool:
    """Si hay un banco del nicho guardado con temas aún sin hacer (reserva sin Gemini)."""
    from app import niche_bank

    ideas = niche_bank.stored(db, niche.main_channel(db), niche.main_kit(db).niche)
    done = [p.topic for p in db.scalars(select(Project))]
    return bool(ideas and niche_bank.fresh(ideas, done))


def _channels(db: Session) -> list:
    return list(db.scalars(select(Channel).order_by(Channel.id)))


def niche_bank_replies(db: Session, channel=None) -> list[Reply]:
    """El banco de temas del nicho del canal; la primera vez lo crea Gemini."""
    from app import niche_bank

    channel = channel if channel is not None else niche.main_channel(db)
    kit = niche.kit_for(db, channel)
    if channel is None:
        return [Reply("📚 Crea primero tu canal en la página Canales y te preparo el banco.")]
    ideas = niche_bank.stored(db, channel, kit.niche)
    if ideas is None:
        try:
            ai = jobs.get_ai_provider(db)
            ideas = niche_bank.generate(db, channel, kit, ai)
            jobs.remember_working_model(db, ai)
        except ProviderError as exc:
            return [Reply(f"📚 No pude crear el banco de historias ahora: {escape(str(exc))}")]
        if not ideas:
            return [Reply("📚 Gemini no me dio temas útiles. Prueba otra vez en un rato.")]
    done = _done_topics(db, channel)
    fresh = niche_bank.fresh(ideas, done)
    sequel = _sequel_idea(db, channel, done)
    if sequel:  # sin repetir el mismo tema justo debajo
        others = [i for i in fresh if sequel["brand"][:40] not in ideas_bank._key(i["topic"])]
        fresh = [{**sequel, "format": "Segunda parte"}, *others[:4]]
    if not fresh:
        return [Reply("📚 Ya hiciste todos los temas del banco. Di «ideas» y pienso nuevas.")]
    _save_ideas(db, [i["topic"] for i in fresh], channel)
    lines = [
        f"{n}. <b>{escape(i['topic'])}</b>"
        + (f" <i>({escape(i['format'])})</i>" if i["format"] else "")
        + (f"\n   🪝 {escape(i['hook'])}" if i["hook"] else "")
        for n, i in enumerate(fresh, 1)
    ]
    buttons = [[(f"🎬 {n}", f"idea:{n - 1}") for n in range(1, len(fresh) + 1)]]
    buttons.append([("🛫 Todas a la cola", "idea:all"), ("💡 Ideas nuevas", "ideas")])
    made, total = niche_bank.progress(ideas, done)
    footer = f"\n\n✅ Llevas {made} de {total} temas del banco." if made else ""
    title = f"📚 <b>Banco de historias — {escape(kit.niche)}</b>"
    if len(_channels(db)) > 1:
        title += f" · {escape(channel.name)}"
    return [Reply(title + "\n\n" + "\n\n".join(lines) + footer, buttons=buttons)]


class Idea(BaseModel):
    topic: str = Field(description="Tema concreto del vídeo y su ángulo")
    hook: str = Field(description="Por qué engancha, en una frase")
    format: str = Field(default="", description="Formato del vídeo, distinto en cada idea")
    keyword: str = Field(
        default="",
        description="2–4 palabras que la gente escribiría en YouTube para buscar este tema",
    )


class IdeaList(BaseModel):
    ideas: list[Idea]


def _performance_hint(db: Session) -> str:
    from app import analytics

    try:
        return analytics.performance_hint(db)
    except Exception:  # noqa: BLE001 — las ideas no deben fallar por esto
        return ""


def _references_hint(db: Session) -> str:
    """Temas que destacan en los canales de referencia (solo lo ya leído: sin esperas)."""
    from app import references

    try:
        top = references.top_outliers(references.cached_overview(db), limit=5)
    except Exception:  # noqa: BLE001 — las ideas no deben fallar por esto
        log.info("Sin referencias para las ideas", exc_info=True)
        return ""
    if not top:
        return ""
    titles = " | ".join(f"«{v['title']}» (×{v['ratio']})" for v in top)
    return (
        "Temas que están funcionando mucho mejor de lo normal en canales del nicho "
        f"(inspiración, nunca copiar): {titles}"
    )


def _audience_hint(db: Session) -> str:
    from app import audience

    try:
        return audience.ideas_hint(db)
    except Exception:  # noqa: BLE001 — las ideas no deben fallar por esto
        return ""


def _radar_hint(db: Session) -> str:
    """Noticias recientes del nicho, como inspiración para ideas con interés actual."""
    from app import info

    try:  # solo lo ya descargado (la pantalla lo pide cada 2 min): sin esperar a internet
        headlines = [n["title"] for n in info.brand_radar(db, fetch=False)[:5]]
    except Exception:  # noqa: BLE001 — las ideas no deben fallar por esto
        log.info("Sin radar para las ideas", exc_info=True)
        return ""
    if not headlines:
        return ""
    return "Noticias recientes del nicho (pueden inspirar una idea): " + " | ".join(headlines)


def _lang_code(language: str) -> str:
    return "en" if language.lower().startswith(("ingl", "engl")) else "es"


def _demand_line(found: dict) -> str:
    if not found["count"]:
        return ""
    searches = ", ".join(f"«{escape(s)}»" for s in found["searches"])
    return f"\n   {found['icon']} Demanda {found['level']} en YouTube — la gente busca: {searches}"


def _ideas(db: Session) -> list[Reply]:
    channel = db.get(Channel, _defaults(db)["channel_id"] or 0)
    done = [p.topic for p in db.scalars(select(Project).order_by(Project.id.desc()).limit(40))]
    ai = jobs.get_ai_provider(db)
    name = channel.name if channel else ""
    kit = niche.kit_for(db, channel)
    language = channel.language if channel else "Español"
    prompt = f"""Propón 5 ideas de vídeo para el canal de YouTube «{name}»
(nicho: {kit.niche}; {kit.video_format}; público: {kit.audience}), en {language}.
Busca temas reales y verificables, con conflicto, misterio o un giro. Mezcla temas muy
conocidos con alguna sorpresa. Nada de temas inventados.
Usa un FORMATO distinto en cada idea (por ejemplo: {", ".join(kit.idea_formats)})
para que el canal no parezca hecho en serie: YouTube no monetiza el contenido repetitivo.
{_performance_hint(db)}
{_radar_hint(db)}
{_references_hint(db)}
{_audience_hint(db)}
Propón temas que la gente BUSQUE (en «keyword», lo que escribiría en YouTube).
No repitas estos temas ya hechos: {"; ".join(done) or "ninguno"}"""
    try:
        ideas = ai.generate_json(prompt, IdeaList).ideas[:5]
    except ProviderError:
        log.info("Gemini no respondió; uso el banco de ideas", exc_info=True)
        if niche.is_brands(kit.niche) or niche_bank_saved(db):
            return bank_replies(db)
        return [Reply("No pude pensar ideas ahora (Gemini no respondió). Prueba en un rato.")]
    jobs.remember_working_model(db, ai)
    if not ideas:
        return [Reply("No se me ocurrió nada bueno ahora. Prueba otra vez en un rato.")]
    found = demand.check_many([i.keyword or i.topic for i in ideas], _lang_code(language))
    ranked = demand.rank([{"idea": i, "demand": d} for i, d in zip(ideas, found, strict=True)])
    ideas = [x["idea"] for x in ranked]  # primero las que más se buscan
    _save_ideas(db, [i.topic for i in ideas], None)
    lines = [
        f"{n}. <b>{escape(x['idea'].topic)}</b>"
        + (f" <i>({escape(x['idea'].format)})</i>" if x["idea"].format.strip() else "")
        + f"\n   {escape(x['idea'].hook)}"
        + _demand_line(x["demand"])
        for n, x in enumerate(ranked, 1)
    ]
    buttons = [[(f"🎬 {n}", f"idea:{n - 1}") for n in range(1, len(ideas) + 1)]]
    buttons.append([("🛫 Todas a la cola", "idea:all")])
    return [Reply("💡 <b>Ideas para el canal</b>\n\n" + "\n\n".join(lines), buttons=buttons)]


# ---------------------------------------------------------------- piloto automático


def autopilot_state(db: Session) -> dict:
    state = {"on": False, "hour": 9, "queue": [], "last_day": ""}
    state.update(_json_setting(db, "autopilot", {}))
    return state


def save_autopilot(db: Session, state: dict) -> None:
    _save_json(db, "autopilot", state)
    # Olvida el canal de los temas que ya no están en la cola (vaciada, editada en la web
    # o ya empezados): si no, un «cola: X» a mano días después iría al canal del banco.
    channels = _json_setting(db, QUEUE_CHANNELS_KEY, {})
    if isinstance(channels, dict) and channels:
        queued = set(state.get("queue") or [])
        kept = {t: c for t, c in channels.items() if t in queued}
        if kept != channels:
            _save_json(db, QUEUE_CHANNELS_KEY, kept)


def _queue_text(state: dict) -> str:
    if not state["queue"]:
        return "🛫 La cola está vacía. Escribe por ejemplo: «cola: Nokia, Kodak, Blockbuster»."
    items = "\n".join(f"{n}. {escape(t)}" for n, t in enumerate(state["queue"], 1))
    power = "🟢 encendido" if state["on"] else "⚪ apagado"
    return (
        f"🛫 <b>Piloto automático</b> ({power}, un vídeo al día desde las "
        f"{state['hour']}:00)\n\n{items}"
    )


def _autopilot_buttons(state: dict) -> Buttons:
    toggle = ("⚪ Apagar", "pilot:off") if state["on"] else ("🟢 Encender", "pilot:on")
    rows = [[toggle]]
    if state["queue"]:
        rows.append([("▶️ Empezar el siguiente ya", "pilot:now"), ("🗑️ Vaciar", "pilot:clear")])
    return rows


QUEUE_CHANNELS_KEY = "autopilot_queue_channels"  # tema de la cola → canal donde va


def _queue_add(db: Session, topics: list[str], channel_id: int | None = None) -> list[Reply]:
    state = autopilot_state(db)
    added = [t[:200] for t in topics if t.strip()]
    state["queue"].extend(added)
    save_autopilot(db, state)
    channels = _json_setting(db, QUEUE_CHANNELS_KEY, {})
    channels = channels if isinstance(channels, dict) else {}
    for t in added:
        if channel_id is not None:  # p. ej. ideas del banco de ModoOffside: van a ese canal
            channels[t] = channel_id
        else:  # añadido a mano: el canal de siempre, aunque antes viniera de un banco
            channels.pop(t, None)
    _save_json(db, QUEUE_CHANNELS_KEY, channels)
    return [Reply(_queue_text(state), buttons=_autopilot_buttons(state))]


def autopilot_tick(db: Session, now: datetime | None = None) -> list[Reply]:
    """Una vez al día, a partir de la hora elegida, empieza el siguiente tema de la cola
    (si no hay nada más en marcha). En automático: elige él el enfoque."""
    now = now or datetime.now()
    state = autopilot_state(db)
    today = now.strftime("%Y-%m-%d")
    if not state["on"] or not state["queue"] or state["last_day"] == today:
        return []
    if now.hour < state["hour"] or _active_projects(db):
        return []
    return _start_next_in_queue(db, state, today)


def _start_next_in_queue(db: Session, state: dict, today: str) -> list[Reply]:
    channels = _json_setting(db, QUEUE_CHANNELS_KEY, {})
    channel_id = channels.get(state["queue"][0]) if isinstance(channels, dict) else None
    topic = state["queue"].pop(0)
    state["last_day"] = today
    save_autopilot(db, state)  # también olvida su canal si ya no queda en la cola
    if not isinstance(channel_id, int) or db.get(Channel, channel_id) is None:
        channel_id = None  # canal borrado: el de siempre, para no perder el tema
    try:
        project = start_video(db, topic, mode="automatico", channel_id=channel_id)
    except ProviderError as exc:
        return [Reply(f"⚠️ Piloto automático: {escape(str(exc))}")]
    left = len(state["queue"])
    return [
        Reply(
            f"🛫 <b>Piloto automático:</b> empiezo «{escape(project.title)}»"
            + (f" en {escape(project.channel.name)}" if project.channel else "")
            + ". Elegiré yo el "
            f"mejor enfoque y te aviso cuando el vídeo esté listo para revisar. "
            f"Quedan {left} en la cola."
        )
    ]


# ---------------------------------------------------------------- mensajes y botones


def handle(db: Session, msg: Incoming, transcribe=None, trusted: bool = False) -> list[Reply]:
    """Punto de entrada: un mensaje o un botón de un chat. `trusted`: viene de la web
    (ya has iniciado sesión), no hace falta vincular."""
    if not trusted and msg.chat_id not in {c["id"] for c in linked_chats(db)}:
        return _try_link(db, msg)
    try:
        if msg.button:
            return _button(db, msg.button)
        if msg.audio is not None:
            if transcribe is None:
                return [Reply("No puedo escuchar audios ahora mismo. Escríbemelo, porfa.")]
            text = transcribe(db, msg.audio, msg.audio_type)
            if not text:
                return [Reply("🎧 No entendí el audio. ¿Me lo repites?")]
            return [Reply(f"🎧 Entendí: «{escape(text)}»"), *_text(db, text, msg.chat_id)]
        return _text(db, msg.text, msg.chat_id)
    except ProviderError as exc:
        log.warning("JARVIS: %s | %s", exc, exc.detail)
        return [error_reply("Algo falló", exc)]


def _text(db: Session, text: str, chat_id: int = 0) -> list[Reply]:
    text = text.strip()
    if not text:
        return help_replies()
    intent = quick_intent(text)
    notice: list[Reply] = []
    if intent is None and claude_code.find_claude():
        try:
            return _claude(db, text, chat_id)  # desde la v0.76 piensa Claude, no Gemini
        except claude_code.ClaudeUnavailable as exc:  # sin sesión: contesta Gemini y avisa
            log.warning("Claude no disponible: %s | %s", exc, exc.detail)
            notice = [error_reply("Claude no está disponible; te contesto con Gemini", exc)]
    if intent is None:
        try:
            intent = _ai_intent(db, text, chat_id)
        except ProviderError as exc:
            log.warning("JARVIS no pudo entender «%s»: %s | %s", text[:80], exc, exc.detail)
            return [*notice, error_reply("No pude pensar la respuesta", exc)]
    replies = [*notice, *_act(db, intent, text, chat_id)]
    remember(chat_id, text, replies)
    return replies


def _claude(db: Session, text: str, chat_id: int = 0) -> list[Reply]:
    """Lo que no es una orden rápida lo contesta Claude (ver app/claude_code.py), siguiendo
    la misma conversación de ese chat hasta que digan «nueva conversación»."""
    key = claude_code.SESSION_KEY.format(chat_id=chat_id)
    if text.lower().strip(" .!¡¿?") in claude_code.NEW_CHAT:
        set_setting(db, key, "")
        return [Reply("🧹 Listo: empezamos una conversación nueva.")]
    session = get_setting(db, key) or None
    try:
        try:
            answer, session = claude_code.ask(text, session)
        except claude_code.ClaudeUnavailable:
            raise
        except ProviderError:
            if not session:
                raise
            answer, session = claude_code.ask(text, None)  # la conversación vieja ya no existe
    except claude_code.ClaudeUnavailable:
        raise  # sin Claude, _text contesta con Gemini
    except ProviderError as exc:
        log.warning("Claude no pudo responder «%s»: %s | %s", text[:80], exc, exc.detail)
        return [error_reply("Claude no pudo responder", exc)]
    if session:
        set_setting(db, key, session)
    replies = [Reply(claude_code.to_html(answer) or "🤔 Claude no dijo nada. ¿Me lo repites?")]
    remember(chat_id, text, replies)
    return replies


def _act(db: Session, intent: Intent, text: str, chat_id: int = 0) -> list[Reply]:
    if intent.action == "new_video" and intent.topic.strip():
        return _new_video(db, _clean_topic(intent.topic), intent.duration or text)
    if intent.action == "status":
        return [Reply(status_text(db), buttons=[[("🔄 Actualizar", "status")]])]
    if intent.action == "ideas":
        return _ideas(db)
    if intent.action == "queue_add" and intent.topics:
        return _queue_add(db, intent.topics)
    if intent.action in ("queue_show", "autopilot"):
        state = autopilot_state(db)
        if intent.on is not None:
            state["on"] = intent.on
            save_autopilot(db, state)
        return [Reply(_queue_text(state), buttons=_autopilot_buttons(state))]
    if intent.action == "idea_bank":
        region = intent.topic if intent.topic in ("España", "Latinoamérica") else ""
        if intent.target:
            channel = channel_by_name(db, intent.target)
            if channel is not None and not (channel.niche or "").strip():
                return [Reply(f"📚 El canal «{escape(channel.name)}» no tiene nicho todavía. "
                              "Ponlo en la página Canales (p. ej. «historias de fútbol») y "
                              "te preparo sus ideas.")]  # fmt: skip
            if channel is None:
                names = ", ".join(f"«{escape(c.name)}»" for c in _channels(db)) or "ninguno"
                return [Reply(f"📚 No tengo ningún canal llamado «{escape(intent.target)}». "
                              f"Tus canales: {names}.")]  # fmt: skip
            return bank_replies(db, region, channel)
        return bank_replies(db, region)
    if intent.action == "references":
        return [references_reply(db)]
    if intent.action == "system_check":
        return [system_check_reply(db)]
    if intent.action == "audience":
        try:
            ai = jobs.get_ai_provider(db)
        except ProviderError:
            ai = None
        return [audience_reply(db, ai)]
    if intent.action == "demand" and intent.topic.strip():
        return [demand_reply(intent.topic)]
    if intent.action == "yt_research" and intent.topic.strip():
        return [yt_research_reply(db, intent.topic)]
    if intent.action == "learn_video" and learning.find_link(intent.target):
        return learn_video_replies(db, learning.find_link(intent.target))
    if intent.action == "week_plan":
        return [week_plan_reply(db)]
    if intent.action == "publish_day":
        day = normalize(intent.when).strip()
        day = day if day in DAY_NAMES else day[:-1]  # «sábados» → «sabado»
        if day in DAY_NAMES:
            hour = int(intent.task) if intent.task.strip().isdigit() else None
            coach.set_publish_slot(db, DAY_NAMES.index(day), hour)
            return [week_plan_reply(db)]
        return [Reply("¿Qué día quieres publicar? Por ejemplo: «publico los jueves a las 18».")]
    if intent.action == "shopping":
        return [shopping_reply(db, intent)]
    if intent.action == "calc":
        value = daily.calculate(normalize(intent.task))
        if value is None:
            return answer_question(db, text)
        return [Reply(f"🧮 {escape(intent.task)} = <b>{daily.say_number(value)}</b>")]
    if intent.action == "next_step":
        return next_step_replies(db)
    if intent.action == "monetize":
        return [monetization_reply(db)]
    if intent.action == "review":
        return _review(db, intent.topic)
    if intent.action in skills.SKILL_ACTIONS:
        return skills.act(db, intent)
    if intent.action.startswith("task_") or intent.action in ("briefing", "time", "sleep"):
        return _agenda_act(db, intent)
    if intent.action == "remember" and intent.task.strip():
        return [remember_fact(db, intent.task.strip())]
    if intent.action == "memory":
        return [memory_reply(db)]
    if (
        intent.action == "chat"
        and intent.reply.strip()
        and not REFUSAL.search(normalize(intent.reply))
    ):
        return [Reply(escape(intent.reply.strip()))]
    if intent.action in ("question", "chat") and text.strip():
        return answer_question(db, text, chat_id)  # cualquier pregunta: busca en Google
    return help_replies()


# ---------------------------------------------------------------- saber de todo


def error_reply(what: str, exc: ProviderError) -> Reply:
    """Un error explicado, con el detalle técnico para poder arreglarlo."""
    text = f"⚠️ {what}: {escape(str(exc))}"
    if exc.transient:
        text += " Pregúntamelo otra vez en un momento."
    if exc.detail:
        text += f"\n<i>Detalle técnico (cópialo si pides ayuda): {escape(exc.detail[:300])}</i>"
    return Reply(text)


class PlainAnswer(BaseModel):
    text: str = Field(description="La respuesta, en español")


def memory(db: Session) -> list[str]:
    return _json_setting(db, MEMORY_KEY, [])


def remember_fact(db: Session, fact: str) -> Reply:
    facts = [f for f in memory(db) if normalize(f) != normalize(fact)]
    facts.append(fact[:200])
    _save_json(db, MEMORY_KEY, facts[-MAX_MEMORY:])
    return Reply(f"🧠 Anotado para siempre: «{escape(fact)}».")


def memory_reply(db: Session) -> Reply:
    facts = memory(db)
    if not facts:
        return Reply(
            "🧠 Aún no me has pedido que recuerde nada. Dime, por ejemplo: «recuerda que "
            "trabajo de 12 a 10 de la noche»."
        )
    return Reply("🧠 <b>Lo que sé de usted</b>\n" + "\n".join(f"• {escape(f)}" for f in facts))


def answer_question(db: Session, question: str, chat_id: int = 0) -> list[Reply]:
    """Contesta cualquier pregunta buscando en Google (datos actuales y comprobables)."""
    ai = jobs.get_ai_provider(db)
    facts = "\n".join(f"- {f}" for f in memory(db)) or "(nada todavía)"
    city = (get_setting(db, "jarvis_city") or "").strip()
    name, country = profile.owner(db), profile.get(db)["country"]
    where = f"{name or 'Esta persona'} vive en {city} ({country} salvo que diga otra cosa)."
    where = where if city else ""
    who = name or "quien te habla"
    prompt = f"""Eres JARVIS, el asistente personal de {who} (como el de Iron Man): sabes de
todo. Responde a su pregunta en español sencillo y útil: 2–6 frases, o pasos numerados si
pregunta cómo hacer algo. Busca en Google lo que necesites para dar datos actuales y
correctos; si no estás seguro, dilo. Tono: educado y preciso, con un toque de humor
británico; trátalo de «usted». {where}
Si pregunta por planes (cine, restaurantes, eventos, sitios), sé CONCRETO: busca en su
ciudad opciones reales de hoy, con nombres, horarios, precios y dónde, y recomienda una
diciendo por qué. Nada de «revise la cartelera»: búscala tú (por ejemplo «cartelera
cine {city or "mi ciudad"} hoy», «horarios cine {city or "mi ciudad"}», «estrenos cine
{country} esta semana»). Nunca digas que no puedes acceder: busca. Si no aparecen los horarios de
hoy, da al menos las películas en cartelera esta semana, recomienda una y di en qué web
ver la hora exacta.

LO QUE SABES DE QUIEN TE HABLA:
{facts}

{_context(db, chat_id)}

PREGUNTA: {question}"""
    try:
        result = getattr(ai, "quick_research", ai.grounded_research)(prompt)
    except ProviderError as exc:
        if exc.transient:
            raise
        # Sin búsqueda de Google (p. ej. no disponible para esta cuenta): responde con lo
        # que ya sabe Gemini y lo avisa.
        log.warning("Búsqueda de Google no disponible: %s | %s", exc, exc.detail)
        plain = getattr(ai, "quick_json", ai.generate_json)(prompt, PlainAnswer)
        result = GroundedText(text=plain.text + " (Sin buscar en Google: puede no estar al día.)")
    jobs.remember_working_model(db, ai)
    answer = re.sub(r"\s*\[\d+\]", "", result.text or "").strip()
    if not answer:
        return [Reply("No encontré una respuesta clara. ¿Me lo preguntas de otra forma?")]
    replies = [Reply(escape(answer))]
    names = []
    for source in result.sources:
        if source.title and source.title not in names:
            names.append(source.title)
    if names:
        replies[0].text += "\n<i>🔎 Buscado en: " + escape(", ".join(names[:2])) + "</i>"
    return replies


def tasks_text(db: Session) -> str:
    studio = agenda.studio_tasks(db)
    mine = [t for t in agenda.personal_tasks(db) if not t.get("done")]
    if not studio and not mine:
        return "✅ No tienes nada pendiente. Día libre… o día de hacer un vídeo nuevo. 😉"
    lines = ["📝 <b>Tareas de hoy</b>"]
    lines += [f"🎬 {escape(t['text'])}" for t in studio]
    lines += [f"{n}. {escape(t['text'])}" for n, t in enumerate(mine, 1)]
    return "\n".join(lines)


def _agenda_act(db: Session, intent: Intent) -> list[Reply]:
    now = datetime.now()
    if intent.action == "task_add" and intent.task.strip():
        task = agenda.add_task(db, intent.task.strip())
        return [Reply(f"📝 Anotado: «{escape(task['text'])}».")]
    if intent.action == "task_done" and intent.task.strip():
        task = agenda.find_task(db, intent.task)
        if task is None:
            return [Reply("No encontré esa tarea. Di «tareas» para ver la lista.")]
        agenda.complete_task(db, task["id"])
        left = len([t for t in agenda.personal_tasks(db) if not t.get("done")])
        return [Reply(f"✅ Hecho: «{escape(task['text'])}». Te quedan {left}.")]
    if intent.action == "briefing":
        return [Reply(escape(agenda.briefing_text(db, now)))]
    if intent.action == "time":
        return [Reply(f"🕒 Son las {agenda.spoken_time(now)} del {agenda.spoken_date(now)}.")]
    if intent.action == "sleep":
        return [Reply("A sus órdenes. Aplaude dos veces si me necesitas. 👋", action="sleep")]
    return [Reply(tasks_text(db))]


def _project_or_none(db: Session, raw: str) -> Project | None:
    return db.get(Project, int(raw)) if raw.isdigit() else None


def _button(db: Session, data: str) -> list[Reply]:
    kind, _, rest = data.partition(":")
    if kind == "status":
        return _act(db, Intent(action="status"), "")
    if kind == "ideas":
        return _ideas(db)
    if kind == "autopilot":
        return _act(db, Intent(action="queue_show"), "")
    if kind == "tasks":
        return [Reply(tasks_text(db))]
    if kind == "analyze":
        return skills.act(db, Intent(action="analyze"))
    if kind == "statsretry":
        return stats_retry(db)
    if kind == "next":
        return next_step_replies(db)
    if kind == "lesson":
        on = learning.toggle_apply(db, rest)
        if on is None:
            return [Reply("Esa lección ya no existe.")]
        return [
            Reply(
                "📌 Hecho: los guiones nuevos tendrán en cuenta esa lección."
                if on
                else "Quitada: los guiones ya no la usarán."
            )
        ]
    if kind == "money":
        return [monetization_reply(db)]
    if kind == "syscheck":
        return [system_check_reply(db)]
    if kind == "abwin":
        return ab_winner_reply(db, rest)
    if kind == "comments":
        return comment_drafts_reply(db, rest)
    if kind == "shorttxt":
        return short_texts(db, rest) or [Reply("Ese Short ya no existe.")]
    if kind == "shortup":
        pid, _, number = rest.partition(":")
        if not (pid.isdigit() and number.isdigit()) or _project_or_none(db, pid) is None:
            return [Reply("Ese Short ya no existe.")]
        made = (jobs.get_result(db, int(pid), "shorts") or {}).get("shorts", [])
        if not 1 <= int(number) <= len(made):
            return [Reply("Ese Short ya no existe (quizá se volvieron a hacer).")]
        coach.mark_short_uploaded(db, int(pid), int(number))
        nxt = coach.weekly_plan(db).get("shorts") or []
        after = f" El siguiente: «{escape(nxt[0][1])}» ({nxt[0][0]})." if nxt else ""
        return [Reply(f"✅ Apuntado: Short subido.{after}")]
    if kind == "perf":
        return skills.act(db, Intent(action="performance"))
    if kind == "radar":
        headlines = _json_setting(db, "jarvis_radar", [])
        raw = get_setting(db, skills.RADAR_CHANNEL_KEY) or ""
        if rest.isdigit() and int(rest) < len(headlines):
            return _new_video(db, headlines[int(rest)], "", int(raw) if raw.isdigit() else None)
        return [Reply("Esa noticia ya caducó. Di «radar» para ver las nuevas.")]
    if kind == "unremind" and rest.isdigit():
        agenda.cancel_reminder(db, int(rest))
        return [Reply("❌ Cancelado.")]
    if kind == "idea":
        ideas = _json_setting(db, "telegram_ideas", [])
        raw = get_setting(db, IDEAS_CHANNEL_KEY) or ""
        bank_channel = int(raw) if raw.isdigit() else None
        if rest == "all":
            if not ideas:
                return [Reply("Esas ideas ya caducaron.")]
            return _queue_add(db, ideas, bank_channel)
        if rest.isdigit() and int(rest) < len(ideas):
            return _new_video(db, ideas[int(rest)], "", bank_channel)
        return [Reply("Esa idea ya caducó. Escribe «ideas» para ver nuevas.")]
    if kind == "pilot":
        return _pilot_button(db, rest)
    pid, _, arg = rest.partition(":")
    project = _project_or_none(db, pid)
    if project is None:
        return [Reply("Ese proyecto ya no existe.")]
    if kind == "pick":
        return _pick(db, project, arg)
    if kind == "thumb" and arg.isdigit():
        jobs.select_thumbnail(db, project.id, int(arg))
        return [Reply(f"✅ Miniatura {int(arg) + 1} elegida para «{escape(project.title)}».")]
    if kind == "rethumb":
        jobs.enqueue(db, project.id, "thumbnail")
        return [Reply("🎨 Preparo otras 3 miniaturas. Te las mando enseguida.")]
    if kind == "final":
        jobs.enqueue(db, project.id, "edit", {"quality": "final"})
        return [Reply(f"🎬 Monto la versión final de «{escape(project.title)}» en alta calidad.")]
    if kind == "texts":
        seo = jobs.get_result(db, project.id, "publish")
        if not seo:
            jobs.enqueue(db, project.id, "publish")
            return [Reply("📝 Preparo los textos para YouTube. Te los mando enseguida.")]
        return publish_replies(project, seo)
    if kind == "qc":
        return [Reply("🔎 " + escape(coach.review_project(db, project)))]
    if kind == "go" and arg in jobs.RUNNERS:
        jobs.enqueue(db, project.id, arg)
        return [
            Reply(
                f"🫡 En marcha: {coach.STEP_LABELS[arg].lower()} de «{escape(project.title)}». "
                "Te aviso al terminar."
            )
        ]
    if kind == "concepts":
        strategy = jobs.get_result(db, project.id, "strategy") or {}
        if strategy.get("concepts"):
            return [_concepts_reply(project, strategy)]
        return [Reply("Todavía no hay enfoques para ese proyecto.")]
    if kind == "thumbs":
        replies = thumbnail_replies(project, jobs.get_result(db, project.id, "thumbnail") or {})
        return replies or [Reply("Todavía no hay miniaturas para ese proyecto.")]
    if kind == "retry" and arg in jobs.RUNNERS:
        last = jobs.latest_jobs(db, project.id).get(arg)
        jobs.enqueue(db, project.id, arg, last.params if last else None)
        return [Reply(f"🔁 Lo intento otra vez: {JOB_LABELS[arg]} de «{escape(project.title)}».")]
    return [Reply("Ese botón ya no sirve. Escribe «ayuda».")]


def _pilot_button(db: Session, action: str) -> list[Reply]:
    state = autopilot_state(db)
    if action in ("on", "off"):
        state["on"] = action == "on"
        save_autopilot(db, state)
    elif action == "clear":
        state["queue"] = []
        save_autopilot(db, state)
    elif action == "now" and state["queue"]:
        return _start_next_in_queue(db, state, state["last_day"])
    return [Reply(_queue_text(state), buttons=_autopilot_buttons(state))]


def _pick(db: Session, project: Project, arg: str) -> list[Reply]:
    strategy = jobs.get_result(db, project.id, "strategy")
    if not strategy or not strategy.get("concepts"):
        return [Reply("Todavía no hay enfoques para ese proyecto.")]
    concepts = strategy["concepts"]
    index = random.randrange(len(concepts)) if arg == "auto" else int(arg or 0)
    if not 0 <= index < len(concepts):
        return [Reply("Ese enfoque no existe.")]
    jobs.select_concept(db, project.id, index)
    # Elegido el enfoque, el resto lo hace solo hasta el vídeo y los textos.
    project.automation_mode = "automatico"
    db.commit()
    jobs.enqueue(db, project.id, "script")
    title = concepts[index]["titles"][0]["title"] if concepts[index]["titles"] else ""
    return [
        Reply(
            f"✅ Enfoque <b>{escape(concepts[index]['angle'])}</b>"
            + (f" — «{escape(title)}»" if title else "")
            + ".\nAhora hago todo solo: guion, escenas, voz, imágenes, montaje y textos. "
            "Te aviso en cada paso. 🍳 Tú sigue con lo tuyo."
        )
    ]


# ---------------------------------------------------------------- avisos


def publish_replies(project: Project, seo: dict) -> list[Reply]:
    titles = "\n".join(f"{n}. {escape(t)}" for n, t in enumerate(seo.get("titles", []), 1))
    replies = [Reply(f"📝 <b>Textos para YouTube — {escape(project.title)}</b>\n\n{titles}")]
    for part in split_text(seo.get("description", "")):
        replies.append(Reply(f"<b>Descripción</b> (cópiala tal cual):\n\n{escape(part)}"))
    extra = []
    if seo.get("tags"):
        extra.append("<b>Etiquetas:</b>\n" + escape(", ".join(seo["tags"])))
    if seo.get("pinned_comment"):
        extra.append("<b>Comentario fijado:</b>\n" + escape(seo["pinned_comment"]))
    if extra:
        replies.append(Reply("\n\n".join(extra)))
    replies[-1].buttons = [[("🔎 ¿Se puede monetizar?", f"qc:{project.id}")]]
    return replies


def thumbnail_replies(project: Project, data: dict) -> list[Reply]:
    folder = project_dir(project.id) / "miniaturas"
    photos = [folder / v["file"] for v in data.get("variants", []) if (folder / v["file"]).exists()]
    if not photos:
        return []
    texts = "\n".join(f"{n}. «{escape(v['text'])}»" for n, v in enumerate(data["variants"], 1))
    return [
        Reply(
            f"🎨 <b>{escape(project.title)}</b>: tengo 3 miniaturas. ¿Cuál usamos?\n{texts}",
            photos=photos,
            buttons=[
                [(f"✅ {n}", f"thumb:{project.id}:{n - 1}") for n in range(1, len(photos) + 1)],
                [("🔄 Hacer otras 3", f"rethumb:{project.id}")],
            ],
        )
    ]


def shorts_replies(project: Project, data: dict) -> list[Reply]:
    shorts = data.get("shorts", [])
    if not shorts:
        return []
    folder = project_dir(project.id)
    titles = "\n".join(f"{n}. {escape(s['title'])}" for n, s in enumerate(shorts, 1))
    return [
        Reply(
            f"📱 <b>{escape(project.title)}</b>: {len(shorts)} Shorts listos. Aquí va el primero; "
            f"todos están en la pestaña Shorts del proyecto.\n{titles}",
            video=folder / shorts[0]["file"],
        ),
        *(
            [Reply("🖼️ Y sus portadas, por si las quieres usar:", photos=covers)]
            if (covers := [folder / s["cover"] for s in shorts if s.get("cover")])
            else []
        ),
    ]


def make_teaser(video: Path, out: Path, seconds: int = TEASER_SECONDS) -> Path:
    """Un trozo pequeño (≈1 min, 480p) del vídeo para verlo en el móvil."""
    run_ffmpeg(
        [
            "-y",
            "-ss",
            "0",
            "-t",
            str(seconds),
            "-i",
            str(video),
            "-vf",
            "scale='if(gt(iw,ih),-2,480)':'if(gt(iw,ih),480,-2)'",
            "-c:v",
            "libx264",
            "-preset",
            "veryfast",
            "-crf",
            "28",
            "-c:a",
            "aac",
            "-b:a",
            "96k",
            "-movflags",
            "+faststart",
            str(out),
        ]
    )
    return out


def _concepts_reply(project: Project, strategy: dict) -> Reply:
    blocks = []
    for n, c in enumerate(strategy["concepts"], 1):
        titles = "\n".join(f"   • {escape(t['title'])}" for t in c.get("titles", [])[:3])
        blocks.append(
            f"<b>{n}. {escape(c['angle'])}</b>\n{escape(c['summary'])}\n"
            f"🪝 «{escape(c['hook'])}»\n{titles}"
        )
    buttons = [
        [(f"{n}️⃣", f"pick:{project.id}:{n - 1}") for n in range(1, len(blocks) + 1)],
        [("🎲 Elige tú", f"pick:{project.id}:auto")],
    ]
    return Reply(
        f"🧭 <b>{escape(project.title)}</b>: tengo 3 enfoques. ¿Cuál hacemos?\n\n"
        + "\n\n".join(blocks),
        buttons=buttons,
    )


def _next_up(db: Session, project: Project) -> str:
    active = [s for s, j in jobs.latest_jobs(db, project.id).items() if j.active]
    return f" Sigo con: {JOB_LABELS[active[0]].lower()}." if active else ""


def _done_replies(db: Session, job: Job, project: Project) -> list[Reply]:
    data = jobs.get_result(db, project.id, job.stage) or {}
    name = f"<b>{escape(project.title)}</b>"
    if job.stage == "strategy":
        if data.get("selected"):
            concept = data["concepts"][data["selected"]["concept"]]
            angle = escape(concept["angle"])
            return [Reply(f"🧭 {name}: elegí el enfoque «{angle}».{_next_up(db, project)}")]
        return [_concepts_reply(project, data)] if data.get("concepts") else []
    if job.stage == "edit":
        return _video_replies(db, project, data)
    if job.stage == "publish":
        return publish_replies(project, data)
    if job.stage == "thumbnail":
        return thumbnail_replies(project, data)
    if job.stage == "shorts":
        return shorts_replies(project, data)
    detail = {
        "research": lambda: (
            f"🔎 {name}: investigación lista ({len(data.get('sources', []))} fuentes)."
        ),
        "script": lambda: (
            f"✍️ {name}: guion listo ({data.get('words', '?')} palabras, "
            f"unos {data.get('minutes', '?')} min)."
        ),
        "storyboard": lambda: f"🎞️ {name}: {len(data.get('scenes', []))} escenas listas.",
        "voice": lambda: f"🎙️ {name}: voz grabada ({_minutes(data.get('seconds', 0))}).",
        "visuals": lambda: f"🖼️ {name}: imágenes listas ({len(data.get('items', {}))}).",
    }.get(job.stage)
    if detail is None:
        return []
    return [Reply(detail() + _next_up(db, project))]


def _video_replies(db: Session, project: Project, data: dict) -> list[Reply]:
    quality = data.get("last", "preview")
    render = data.get("renders", {}).get(quality)
    if not render:
        return []
    folder = project_dir(project.id)
    name = escape(project.title)
    if quality == "final":
        return [
            Reply(
                f"🏁 <b>{name}</b>: ¡versión final lista! Está en tu ordenador, en la página "
                f"Vídeo del proyecto (y en la carpeta datos/proyectos/{project.id}/video)."
            ),
            Reply(
                "🔎 Antes de subirlo:\n" + escape(summary_text(project_review(db, project))),
                buttons=[[("👉 ¿Qué hago ahora?", "next")]],
            ),
        ]
    buttons = [[("🎬 Hacer versión final", f"final:{project.id}")]]
    caption = (
        f"🎥 <b>{name}</b> — borrador listo ({_minutes(render.get('seconds', 0))}). "
        f"Aquí tienes el primer minuto. Si te gusta, pide la versión final."
    )
    try:
        teaser = make_teaser(folder / render["file"], folder / "video" / "avance_telegram.mp4")
    except (RuntimeError, OSError) as exc:
        log.warning("No se pudo preparar el avance: %s", exc)
        return [Reply(caption.replace("Aquí tienes el primer minuto. ", ""), buttons=buttons)]
    return [Reply(caption, buttons=buttons, video=teaser)]


def _failed_reply(job: Job, project: Project) -> Reply:
    reason = (job.error or "Error desconocido").split("\n\n")[0]
    return Reply(
        f"⚠️ <b>{escape(project.title)}</b>: falló {JOB_LABELS[job.stage].lower()}."
        f"\n{escape(reason)}",
        buttons=[[("🔁 Reintentar", f"retry:{project.id}:{job.stage}")]],
    )


def quota_notice(db: Session, now: datetime | None = None) -> list[Reply]:
    """Una vez al día, si alguna tarea espera a que Google renueve el Gemini gratis: qué
    vídeos esperan y a qué hora siguen solos (para que no parezca que se ha parado)."""
    now = now or datetime.now()
    if not linked_chats(db):
        return []
    waiting = [
        job
        for job in db.scalars(select(Job).where(Job.status == "queued"))
        if (job.message or "").startswith(jobs.QUOTA_WAIT) and job.run_after
    ]
    if not waiting:
        return []
    when = min(job.run_after for job in waiting)
    # Un aviso por espera: si otro vídeo se pone a esperar luego, se avisa otra vez.
    key = f"{when.isoformat(timespec='minutes')}|{sorted(job.id for job in waiting)}"
    if get_setting(db, "quota_notified") == key:
        return []  # ya avisado de esta espera
    titles = []
    for job in waiting:
        project = db.get(Project, job.project_id)
        if project and project.title not in titles:
            titles.append(project.title)
    text = (
        "⏳ <b>Se acabó el Gemini gratis de hoy</b>\n\n"
        f"Esperando: {escape(', '.join(f'«{t}»' for t in titles[:5]))}.\n"
        f"Sigo solo el {when:%d/%m} a las {when:%H:%M}, cuando Google lo renueva. "
        "No se pierde nada y no hace falta que hagas nada.\n"
        "<i>Consejo: con dos vídeos a la vez se gasta el doble. Mientras, puedes hacer en "
        "Flow las imágenes de un vídeo que ya tenga escenas.</i>"
    )
    set_setting(db, "quota_notified", key)
    return [Reply(text)]


def notifications(db: Session) -> list[Reply]:
    """Avisos de las tareas que terminaron (o fallaron) desde la última vez."""
    if not linked_chats(db):
        return []
    replies: list[Reply] = []
    pending = db.scalars(
        select(Job)
        .where(Job.status.in_(("done", "failed")), Job.notified.is_(None))
        .order_by(Job.id)
    ).all()
    for job in pending:
        job.notified = True
        db.commit()
        project = db.get(Project, job.project_id)
        if project is None:
            continue
        try:
            if job.status == "failed":
                replies.append(_failed_reply(job, project))
            else:
                replies.extend(_done_replies(db, job, project))
        except Exception:  # noqa: BLE001 — un aviso roto no debe parar los demás
            log.exception("No se pudo preparar el aviso de la tarea %s", job.id)
    return replies


MAX_VIDEO_BYTES = 49 * 1024 * 1024  # lo que deja mandar Telegram a un bot (50 MB)
SHORT_TEXT_MAX = 2500  # la descripción, para no pasar del límite de un mensaje


def _long_url(db: Session, project_id: int, data: dict) -> str:
    """Enlace del vídeo largo: el que pegaste en Shorts o, si no, el del vídeo publicado
    enlazado con el proyecto (el primero que se publicó: los Shorts van después)."""
    from app.models import Video

    if data.get("long_url"):
        return str(data["long_url"])
    videos = db.scalars(select(Video).where(Video.project_id == project_id)).all()
    # Los Shorts subidos llevan «#shorts» en el título: esos no son el vídeo largo.
    videos = sorted(
        (v for v in videos if v.published and "#short" not in (v.title or "").lower()),
        key=lambda v: v.published,
    )
    return f"https://youtu.be/{videos[0].video_id}" if videos else ""


def short_texts(db: Session, key: str) -> list[Reply]:
    """El Short de hoy listo para subir desde el móvil: el vídeo y, debajo, el título, la
    descripción (con el enlace al vídeo largo) y los hashtags para copiar con un toque."""
    from app.media import safe_path
    from app.pipeline.shorts import description, pinned_comment

    pid, _, number = key.partition(":")
    if not (pid.isdigit() and number.isdigit()) or _project_or_none(db, pid) is None:
        return []
    data = jobs.get_result(db, int(pid), "shorts") or {}
    made = [s for s in data.get("shorts") or [] if isinstance(s, dict)]
    if not 1 <= int(number) <= len(made):
        return []
    short = made[int(number) - 1]
    title = str(short.get("title") or "").strip()
    old = str(short.get("description") or "")
    tags = str(short.get("tags") or " ".join(re.findall(r"#\w+", old)))
    long_url = _long_url(db, int(pid), data)
    text = (description(title, tags, long_url) if title else old)[:SHORT_TEXT_MAX]
    lines = [
        f"📱 <b>Short de hoy: «{escape(title)}»</b>",
        "Toca cada recuadro para copiarlo y pégalo en YouTube:",
        f"\n<b>Título</b>\n<code>{escape(title)}</code>",
        f"\n<b>Descripción</b>\n<code>{escape(text)}</code>",
    ]
    if tags.strip():
        lines.append(f"\n<b>Hashtags</b>\n<code>{escape(tags.strip())}</code>")
    if long_url:
        lines.append(f"\n<b>Comentario fijado</b>\n<code>{escape(pinned_comment(long_url))}</code>")
        lines.append(
            "\n👉 En «Vídeo relacionado» elige el documental: así quien vea el Short "
            "puede saltar al vídeo largo."
        )
    else:
        lines.append(
            "\n⚠️ Aún no tengo el enlace del vídeo largo. Pégalo en la página <b>Shorts</b> "
            "(«Guardar enlace») y lo pondré en la descripción."
        )
    replies = []
    video = safe_path(int(pid), str(short.get("file") or "")) if short.get("file") else None
    try:
        size = video.stat().st_size if video is not None else None
    except OSError:
        size = None
    if size is not None and size < MAX_VIDEO_BYTES:
        replies.append(Reply("🎬 Este es el Short: guárdalo y súbelo desde el móvil.", video=video))
    else:
        why = "pesa más de 49 MB" if size is not None else "no lo encuentro"
        log.warning("Short %s sin vídeo para Telegram: %s", key, why)
        lines.append(
            f"\n⚠️ El vídeo del Short {why}, así que no te lo mando: súbelo desde el ordenador "
            "(página <b>Shorts</b>) o con el «Paquete de subida»."
        )
    replies.append(
        Reply("\n".join(lines), buttons=[[("✅ Ya subí el Short de hoy", f"shortup:{key}")]])
    )
    return replies


def briefing(db: Session, now: datetime | None = None) -> list[Reply]:
    """Un «buenos días» al día, a la hora del piloto automático, con el resumen."""
    now = now or datetime.now()
    today = now.strftime("%Y-%m-%d")
    if not linked_chats(db) or now.hour < autopilot_state(db)["hour"]:
        return []
    if get_setting(db, "briefing_day") == today:
        return []
    set_setting(db, "briefing_day", today)
    week = sum(
        1
        for job in db.scalars(select(Job).where(Job.stage == "edit", Job.status == "done"))
        if job.finished_at and (now - job.finished_at).days < 7
    )
    buttons = [
        [("👉 ¿Qué hago ahora?", "next"), ("💡 Ideas para hoy", "ideas")],
        [("💰 Monetización", "money"), ("🛫 Piloto", "autopilot")],
    ]
    try:  # el plan del día es un extra: si falla, el «buenos días» sale igual
        step = "\n".join(x for x in (coach.today_text(db, now), coach.first_step_text(db)) if x)
        short_key = coach.weekly_plan(db, now).get("today_short_key")
    except Exception:
        log.exception("No se pudo preparar el plan del día para el «buenos días»")
        db.rollback()
        step, short_key = "⚠️ Hoy no pude preparar el plan del día (mira «plan de la semana»).", None
    extra: list[Reply] = []
    if short_key:
        try:  # el Short con sus textos, listo para copiar desde el móvil
            extra = short_texts(db, short_key)
        except Exception:
            log.exception("No se pudieron preparar los textos del Short de hoy")
            db.rollback()
        if not extra:  # sin textos, al menos el botón de «ya lo subí» en el resumen
            log.warning("El Short de hoy (%s) ya no existe: el resumen va sin textos", short_key)
            buttons.insert(0, [("✅ Ya subí el Short de hoy", f"shortup:{short_key}")])
    return [
        Reply(
            "☀️ <b>Buenos días.</b> Resumen del estudio:\n\n"
            f"{status_text(db)}\n\n{tasks_text(db)}\n\n"
            f"🎞️ Vídeos montados en los últimos 7 días: {week}"
            + (f"\n{escape(step)}" if step else ""),
            buttons=buttons,
        ),
        *extra,
    ]


def reminder_alerts(db: Session, now: datetime | None = None) -> list[Reply]:
    if not linked_chats(db):
        agenda.unsent_alerts(db, now)  # sin Telegram: solo los anuncia la pantalla
        return []
    return [
        Reply(
            f"⏱️ <b>¡Tiempo!</b> {escape(item['text'])} terminado."
            if item["kind"] == "timer"
            else f"🎉 <b>¡Logro!</b> {escape(item['text'])}"
            if item["kind"] == "milestone"
            else f"⏰ <b>Recordatorio:</b> {escape(item['text'])}"
        )
        for item in agenda.unsent_alerts(db, now)
    ]


REFERENCE_CHECK_HOURS = 6
REFERENCE_ALERT_RATIO = 3.0  # avisa cuando un vídeo de referencia va ×3 su media


def reference_alerts(db: Session, now: datetime | None = None) -> list[Reply]:
    """Cada pocas horas, avisa de los vídeos que se disparan en los canales de referencia
    (una sola vez por vídeo)."""
    from app import references

    now = now or datetime.now()
    if not linked_chats(db) or not references.handles(db):
        return []
    last = get_setting(db, "ref_alert_checked") or ""
    if last and now - datetime.fromisoformat(last) < timedelta(hours=REFERENCE_CHECK_HOURS):
        return []
    set_setting(db, "ref_alert_checked", now.isoformat(timespec="minutes"))
    seen = set(_json_setting(db, "ref_alerted", []))
    try:
        top = references.top_outliers(references.overview(db, now), limit=10)
    except Exception:  # noqa: BLE001 — un fallo de red no debe parar a JARVIS
        log.info("No se pudieron revisar las referencias", exc_info=True)
        return []
    fresh = [
        v for v in top if (v["ratio"] or 0) >= REFERENCE_ALERT_RATIO and v["days"] <= 14
        and v.get("id") not in seen
    ][:3]  # fmt: skip
    if not fresh:
        return []
    _save_json(db, "ref_alerted", [*seen, *(v.get("id") for v in fresh)][-200:])
    _save_ideas(db, [v["title"] for v in fresh], None)
    lines = [
        f"🔥 <b>{escape(v['title'])}</b> — {escape(v['channel'])}, ×{v['ratio']} su media "
        f"en {round(v['days'])} días"
        for v in fresh
    ]
    return [
        Reply(
            "🔭 <b>Se está disparando en tus referencias</b>\n\n"
            + "\n".join(lines)
            + "\n\n¿Hacemos tu versión? (con tu investigación y tu enfoque)",
            buttons=[[(f"🎬 {n}", f"idea:{n - 1}") for n in range(1, len(fresh) + 1)]],
        )
    ]


def tick(db: Session, now: datetime | None = None) -> list[Reply]:
    """Lo que JARVIS hace por su cuenta cada pocos segundos. Si un paso falla, los demás
    siguen y sus avisos se mandan igual (cada paso ya apuntó que los había preparado)."""
    steps = [
        lambda: notifications(db),
        lambda: quota_notice(db, now),
        lambda: research_notices(db),
        lambda: reference_alerts(db, now),
        lambda: reminder_alerts(db, now),
        lambda: briefing(db, now),
        lambda: weekly_check(db, now),
        lambda: sunday_summary(db, now),
        lambda: year_summary(db, now),
        lambda: month_summary(db, now),
        lambda: rising_alerts(db, now),
        lambda: comment_reminders(db, now),
        lambda: ctr_alerts(db, now),
        lambda: ab_reminders(db, now),
        lambda: stale_stats_alert(db, now),
        lambda: autopilot_tick(db, now),
    ]
    replies: list[Reply] = []
    for step in steps:
        try:
            replies += step()
        except Exception:  # noqa: BLE001 — un paso roto no puede tapar los avisos de otros
            log.exception("Falló un paso de JARVIS")
            db.rollback()
    return replies
