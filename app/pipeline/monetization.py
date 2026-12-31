"""CONTROL DE CALIDAD: revisa si el vídeo cumple lo que YouTube pide para ganar dinero.

No usa IA ni internet: mira lo que ya hicieron las etapas (guion, escenas, visuales, voz,
vídeo, publicación, miniatura, Shorts) y devuelve una lista de comprobaciones con un
semáforo y qué hacer para arreglar cada una. Se basa en las normas del Programa de
Socios de YouTube:
- Contenido no auténtico (antes «repetitivo»): YouTube no paga vídeos hechos en serie con
  plantilla o que solo leen datos sin aportar nada. Hace falta análisis propio y variedad.
- Contenido reutilizado y derechos: imágenes, vídeos y música con licencia y con créditos.
- Anuncios: los de mitad del vídeo solo se pueden poner a partir de 8 minutos. Las
  palabrotas o temas delicados en el título o al principio limitan los anuncios.
- Contenido alterado o sintético: marcarlo en YouTube Studio si hay imágenes realistas de IA.
"""

import logging
import re
import unicodedata

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Project, StageResult
from app.pipeline.humanize import SHARE_WARN, script_issues, sentences
from app.pipeline.seo import PREVIEW_CHARS, description_start, generic_chapters
from app.pipeline.thumbnail import title_repeat

log = logging.getLogger(__name__)

OK, WARN, FAIL, PENDING = "ok", "warn", "fail", "pending"
POINTS = {OK: 1.0, WARN: 0.5, FAIL: 0.0, PENDING: 0.0}
AREAS = {
    "ads": "Anuncios e ingresos",
    "original": "Originalidad (contenido no auténtico)",
    "rights": "Derechos y avisos",
    "audience": "Retención del público",
    "publish": "Listo para subir",
}

MIDROLL_SECONDS = 8 * 60  # desde aquí YouTube deja poner anuncios a mitad del vídeo
WORDS_PER_SECOND = 2.5
HOOK_MAX_SECONDS = 30
SCENE_MAX_SECONDS = 12
CARD_MAX_SHARE = 0.2
SOURCED_MIN_SHARE = 0.5
TITLE_MAX = 70
NGRAM = 5
OVERLAP_WARN, OVERLAP_FAIL = 0.15, 0.3
SLOW_OPENINGS = ("hola", "bienvenid", "en este video", "en el video de hoy", "hoy vamos a")

# Palabras que hacen que YouTube limite los anuncios (sin tildes, en minúsculas).
# Las palabrotas son lo más grave; los temas delicados se pueden tratar con tono
# informativo, pero mejor fuera del título y del principio.
PROFANITY = {"mierda", "joder", "puta", "puto", "cabron", "gilipollas", "coño", "carajo"}
SENSITIVE = {
    "suicidio",
    "suicido",
    "asesinato",
    "masacre",
    "violacion",
    "cocaina",
    "heroina",
    "terrorismo",
    "terrorista",
    "genocidio",
    "tortura",
    "nazi",
    "nazis",
    "pornografia",
}


def _plain(text: str) -> str:
    """Minúsculas y sin tildes, pero con la «ñ» (si no, «coño» sería «cono»)."""
    text = unicodedata.normalize("NFD", text.lower().replace("ñ", "\0"))
    return "".join(ch for ch in text if unicodedata.category(ch) != "Mn").replace("\0", "ñ")


def _words(text: str) -> list[str]:
    return re.findall(r"[a-zñ0-9]+", _plain(text))


REHOOK_MAX_SECONDS = 120  # más de 2 min sin pregunta ni adelanto: la gente se va
REHOOK = re.compile(
    r"\?|lo que (?:nadie|vino|pas[oó]|ocurri[oó])|todav[ií]a no|a[uú]n (?:no|faltaba|quedaba)|"
    r"lo peor|estaba a punto|pronto (?:descubr|sabr|lleg)|eso no es todo|nadie (?:sab[ií]a|imagin)|"
    r"(?:ya )?ver[aá]s|m[aá]s adelante|lo que (?:est[aá]|iba) a pasar|el giro",
    re.IGNORECASE,
)


FAREWELL_MAX_SECONDS = 12  # más de ~12 s de despedida al final: la gente se va antes
FAREWELL_MAX_WORDS = 25  # una frase más larga ya es historia, no despedida
# Frases de despedida o de pedir cosas (sin tildes): en cuanto se oyen, la gente se va.
FAREWELL = re.compile(
    r"\bsuscrib(?:e|ete|ir|irte|anse|eros)\b|\bcampanita\b|"
    r"\bdale (?:a |al |un )?(?:like|me gusta)\b|\bnos vemos\b|\bhasta la proxima\b|"
    r"\bgracias por (?:ver|llegar|quedarte|vernos)\b|\badios\b|\bchao\b|"
    r"\bno olvides (?:suscrib|dar|darle|dejar|comentar|compartir|activar)|"
    r"\bcomparte (?:este|el) video\b|\b(?:esto|eso) es todo por (?:hoy|ahora)\b|"
    r"\by hasta aqui (?:el|la|este|esta) (?:video|historia|capitulo) de hoy\b"
)
# Frase que lleva a otro vídeo tuyo: es justo lo que conviene al final.
NEXT_VIDEO = re.compile(
    r"\b(?:te dejo|en pantalla|aqui arriba|haz clic|pincha)\b.*\b(?:video|historia)\b|"
    r"\b(?:video|historia)\b.*\b(?:en pantalla|aqui arriba)\b"
)


def farewell_tail(script: dict) -> tuple[float, bool] | None:
    """Segundos (aprox.) de despedida seguida al final del guion y si termina llevando a
    otro vídeo. Mira las frases cortas del final hacia atrás hasta la primera que cuenta
    algo. None si el guion no tiene texto."""
    tail = []
    for section in script.get("sections") or []:
        for paragraph in section.get("paragraphs") or []:
            tail += sentences(paragraph.get("text") or "")
    if not tail:
        return None
    words, leads = 0, False
    for sentence in reversed(tail):
        plain = _plain(sentence)
        if NEXT_VIDEO.search(plain):
            leads = True
            continue
        size = len(sentence.split())
        if size > FAREWELL_MAX_WORDS or not FAREWELL.search(plain):
            break
        words += size
    return words / WORDS_PER_SECOND, leads


# Palabras que ya son un dato concreto aunque no lleven cifras.
NUMBER_WORDS = re.compile(
    r"\b(?:mil|miles|millon|millones|billon|billones|cien|cientos|doble|triple|mitad|"
    r"dos|tres|cuatro|cinco|seis|siete|ocho|nueve|diez|veinte|treinta|cuarenta|cincuenta)\b"
)


NAME = re.compile(r"[A-ZÁÉÍÓÚÑ][\wáéíóúñÁÉÍÓÚÑ]*")
MIN_WORDS = 3  # «EE.» o «Sr.» sueltos son trozos de una abreviatura, no frases


def first_sentence(script: dict) -> str:
    """La primera frase que oirá el espectador (la del gancho)."""
    for section in script.get("sections") or []:
        for paragraph in section.get("paragraphs") or []:
            found = sentences(str(paragraph.get("text") or ""))
            if found:
                first = found[0]
                for rest in found[1:]:  # abreviaturas («EE. UU.»): se junta con lo siguiente
                    if len(first.split()) >= MIN_WORDS:
                        break
                    first += " " + rest
                return first
    return ""


def is_concrete(sentence: str, names: list[str] | tuple = ()) -> bool:
    """¿La frase tiene algo concreto? Una cifra, un año, dinero o un nombre propio. Las
    frases vagas («Esta es una historia increíble») no enganchan, y una pregunta solo
    engancha si también es concreta («¿Cómo perdió Kodak 30.000 millones?»). La primera
    palabra siempre va en mayúscula, así que solo cuenta como nombre si es una sigla o una
    de `names` (las marcas del título, sin tildes)."""
    if re.search(r"\d|[€$%]", sentence) or NUMBER_WORDS.search(_plain(sentence)):
        return True
    for match in NAME.finditer(sentence):
        word = match.group()
        before = sentence[: match.start()].rstrip()
        if word.isupper() and len(word) >= 2:  # siglas: IBM, BBVA, SEAT
            return True
        if before and before[-1] in '«"“:—¡¿(-.!?':
            continue  # mayúscula por empezar cita o frase, no por ser un nombre
        if not before and _plain(word) not in names:
            continue  # «Aquel», «Hace», «Esta»…: mayúscula solo por empezar la frase
        if len(word) >= 2:
            return True
    return False


PACE_SLOW = 120  # menos de 120 palabras por minuto: suena lento y la gente se aburre
PACE_FAST = 190  # más de 190: cuesta seguir la historia (lo normal en documental, 140–170;
# las voces sin silencios de sobra van algo más rápidas, por eso el margen)
PACE_MIN_SECONDS = 20  # con menos narración grabada, la cifra no dice nada


SPEED_ORDER = ["Rápida", "Normal", "Lenta"]  # de más deprisa a más despacio (Voz)


def voice_pace(script: dict, voice: dict) -> int | None:
    """Palabras por minuto de la narración grabada. Solo cuentan las grabaciones que siguen
    al día (mismo texto, voz y velocidad: si cambiaste un párrafo y no lo regrabaste, no
    cuenta). None si no hay bastante grabado al día para saberlo, o si la voz es inglesa
    (estas cifras son para narración en español)."""
    from app.pipeline.voice import take_key

    if not isinstance(voice, dict) or str(voice.get("voice") or "").startswith("en_"):
        return None
    texts = {
        p.get("id"): str(p.get("text") or "")
        for section in script.get("sections") or []
        if isinstance(section, dict)
        for p in section.get("paragraphs") or []
        if isinstance(p, dict) and isinstance(p.get("id"), str)
    }
    name, speed, model = voice.get("voice") or "", voice.get("speed") or "", voice.get("model")
    total_words, seconds = 0, 0.0
    for take in voice.get("takes") or []:
        if not isinstance(take, dict) or not isinstance(take.get("paragraph_id"), str):
            continue
        text = texts.get(take["paragraph_id"])
        if text is None or take.get("key") != take_key(text, name, speed, model or ""):
            continue  # párrafo borrado o cambiado después de grabar
        try:
            take_seconds = float(take.get("seconds") or 0)
        except (TypeError, ValueError):
            continue
        if take_seconds > 0:
            total_words += len(text.split())
            seconds += take_seconds
    if seconds < PACE_MIN_SECONDS or not total_words:
        return None
    return round(total_words / seconds * 60)


def pace_fix(pace: int, speed: str) -> str:
    """Qué hacer si la voz va muy deprisa o muy lenta, según la velocidad que ya tiene."""
    step = 1 if pace > PACE_FAST else -1  # deprisa: hacia «Lenta»; lenta: hacia «Rápida»
    current = SPEED_ORDER.index(speed) if speed in SPEED_ORDER else 1
    target = current + step
    if 0 <= target < len(SPEED_ORDER):
        return f"En Voz, elige la velocidad «{SPEED_ORDER[target]}» y vuelve a grabar."
    if step > 0:
        return "Ya está en «Lenta»: parte las frases largas del guion para que respire más."
    return "Ya está en «Rápida»: quita frases de relleno del guion para darle más ritmo."


def _mmss(seconds: float) -> str:
    return f"{int(seconds // 60)}:{int(seconds % 60):02d}"


def rehook_gap(script: dict) -> tuple[float, float] | None:
    """El tramo más largo (inicio y fin en segundos, aprox.) sin preguntas ni adelantos,
    sin contar el final (la conclusión ya cierra la historia). None si el vídeo es corto."""
    marks, t = [0.0], 0.0
    for section in script.get("sections", []):
        if section.get("kind") in ("conclusion", "cta"):
            break
        for paragraph in section["paragraphs"]:
            t += len(paragraph["text"].split()) / WORDS_PER_SECOND
            if REHOOK.search(paragraph["text"]):
                marks.append(t)
    if t < 240:  # menos de 4 min: no hace falta
        return None
    marks.append(t)
    return max(zip(marks[:-1], marks[1:], strict=True), key=lambda pair: pair[1] - pair[0])


def script_text(script: dict | None) -> str:
    return " ".join(p["text"] for s in (script or {}).get("sections", []) for p in s["paragraphs"])


def ngrams(text: str, n: int = NGRAM) -> set[tuple[str, ...]]:
    words = _words(text)
    return {tuple(words[i : i + n]) for i in range(len(words) - n + 1)}


def overlap(text: str, other: str) -> float:
    """Parte de las frases de `text` (en grupos de 5 palabras) que ya están en `other`."""
    mine = ngrams(text)
    return len(mine & ngrams(other)) / len(mine) if mine else 0.0


def _matches(word: str, wordlist: set[str]) -> bool:
    """La palabra o su singular («asesinatos» → «asesinato», «cabrones» → «cabron»)."""
    forms = {word}
    if word.endswith("s"):
        forms.add(word[:-1])
    if word.endswith("es"):
        forms.add(word[:-2])
    return bool(forms & wordlist)


def flagged_words(text: str) -> tuple[list[str], list[str]]:
    words = set(_words(text))
    return (
        sorted(w for w in words if _matches(w, PROFANITY)),
        sorted(w for w in words if _matches(w, SENSITIVE)),
    )


def last_render(results: dict) -> dict:
    """El último montaje del vídeo (borrador o final): {file, seconds, music…}."""
    edit = results.get("edit") or {}
    renders = edit.get("renders", {})
    return renders.get(edit.get("last", "")) or renders.get("final") or renders.get("preview") or {}


def video_seconds(results: dict) -> float | None:
    if last_render(results).get("seconds"):
        return float(last_render(results)["seconds"])
    for stage, key in (("voice", "seconds"), ("storyboard", "total_seconds")):
        value = (results.get(stage) or {}).get(key)
        if value:
            return float(value)
    script = results.get("script")
    return len(script_text(script).split()) / WORDS_PER_SECOND if script else None


def _check(key, area, status, title, detail, fix="", link=""):
    return {
        "key": key,
        "area": area,
        "status": status,
        "title": title,
        "detail": detail,
        "fix": fix,
        "link": link,
    }


def _minutes(seconds: float) -> str:
    m, s = divmod(int(seconds), 60)
    return f"{m}:{s:02}"


LENGTH_SHORTER = 0.8  # menos del 80 % del mínimo elegido: «mucho más corto»
LENGTH_LONGER = 1.2  # más del 120 % del máximo elegido: «mucho más largo»


def length_range(duration: str) -> tuple[float, float] | None:
    """«10–15 min» → (600, 900) segundos; None si no es un rango (p. ej. «Short»)."""
    m = re.fullmatch(r"\s*(\d+)\s*[–-]\s*(\d+)\s*min\s*", duration or "")
    return (int(m[1]) * 60, int(m[2]) * 60) if m else None


def fitting_duration(seconds: float) -> str | None:
    """La duración de la lista en la que cabe un vídeo de `seconds`, si cabe en alguna."""
    from app.models import DURATIONS

    for name in DURATIONS:
        found = length_range(name)
        if found and found[0] <= seconds <= found[1]:
            return name
    return None


def _length_check(project: Project, results: dict) -> list[dict]:
    """Avisa si el vídeo montado dura mucho más o menos que la duración elegida: los
    consejos de duración (el plan de la semana) lo cuentan con la elegida. Si dura lo
    elegido no añade nada (no sube ni baja la nota)."""
    seconds = last_render(results).get("seconds")
    span = length_range(project.duration)
    if not seconds or not span:
        return []  # sin montar aún, o un Short: no hay nada que comparar
    seconds = float(seconds)
    low, high = span
    if low * LENGTH_SHORTER <= seconds <= high * LENGTH_LONGER:
        return []
    shorter = seconds < low * LENGTH_SHORTER
    real = fitting_duration(seconds)
    looks = f" (es más bien de «{real}»)" if real else ""
    # Elegir otra duración la próxima vez no lo arregla: la duración elegida decide
    # cuántas palabras pide el guion, así que el siguiente fallaría igual.
    # En ese orden: si no se rehacen las escenas, los subtítulos llevarían el texto viejo.
    redo = "y luego pulsa «Rehacer escenas», vuelve a hacer la voz y el montaje."
    fix = (
        f"Alarga el guion (botón «Alargar» en los párrafos que se quedan cortos) {redo}"
        if shorter
        else f"Recorta el guion (botón «Resumir» en lo que no hace avanzar la historia) {redo}"
    )
    return [
        _check(
            "length_match", "ads", WARN,
            f"Es mucho más {'corto' if shorter else 'largo'} de lo elegido",
            f"El vídeo montado dura {_minutes(seconds)}{looks} y elegiste "
            f"«{project.duration}». Los consejos de duración lo cuentan como si durara lo "
            "elegido, así que podrían equivocarse.",
            fix, "guion",
        )
        | {"info": True}  # informativo: no baja la nota (ver `review`)
    ]  # fmt: skip


def _ads_checks(project: Project, results: dict, title: str) -> list[dict]:
    checks = []
    seconds = video_seconds(results)
    if project.duration == "Short":
        checks.append(_check("midroll", "ads", OK, "Short", "Los Shorts cobran por visitas."))
    elif seconds is None:
        checks.append(_check("midroll", "ads", PENDING, "Duración", "Falta el guion.", "", "guion"))
    elif seconds >= MIDROLL_SECONDS:
        checks.append(
            _check(
                "midroll",
                "ads",
                OK,
                f"Dura {_minutes(seconds)}: admite anuncios a mitad del vídeo",
                "Con 8 minutos o más puedes activar varios anuncios y ganar más por visita.",
            )
        )
    else:
        checks.append(
            _check(
                "midroll",
                "ads",
                WARN,
                f"Dura {_minutes(seconds)}: menos de 8 minutos",
                "Por debajo de 8 minutos solo hay anuncios al principio y al final.",
                "Crea el próximo proyecto con la duración «10–15 min» o alarga el guion.",
                "guion",
            )
        )

    beginning = " ".join(_words(script_text(results.get("script")))[:40])
    bad_title, sensitive_title = flagged_words(title)
    bad_start, _ = flagged_words(beginning)
    bad_all, sensitive_all = flagged_words(script_text(results.get("script")))
    if bad_title or bad_start or sensitive_title:
        found = ", ".join(sorted(set(bad_title + bad_start + sensitive_title)))
        checks.append(
            _check(
                "friendly",
                "ads",
                FAIL,
                "Palabras que quitan anuncios en el título o al principio",
                f"Encontradas: {found}. YouTube limita los anuncios por esto.",
                "Cámbialas por palabras neutras (p. ej. «quiebra» en vez de «masacre»).",
                "guion",
            )
        )
    elif bad_all or sensitive_all:
        found = ", ".join(bad_all + sensitive_all)
        checks.append(
            _check(
                "friendly",
                "ads",
                WARN,
                "Temas delicados dentro del guion",
                f"Encontradas: {found}. Se puede hablar de ello con tono informativo,"
                " pero sin detalles gráficos ni palabrotas.",
                "Revisa esos párrafos en el guion.",
                "guion",
            )
        )
    elif results.get("script"):
        checks.append(
            _check("friendly", "ads", OK, "Lenguaje apto para anunciantes", "Sin palabrotas.")
        )
    checks += _publish_words_check(results)
    return checks


def _as_text(value) -> str:
    """Texto de un campo que puede ser una lista (etiquetas) o una cadena."""
    if isinstance(value, str):
        return value
    if isinstance(value, list):
        return " ".join(str(item) for item in value)
    return ""


def _own_description(description: str) -> str:
    """La descripción sin lo que añade el programa (las fuentes, los enlaces y los títulos
    de otros vídeos del canal, que no son el texto de este vídeo)."""
    text = re.sub(r"▶️ Más historias del canal\n(?:- .*(?:\n|$))*", "", description)
    text = text.split("📚 Fuentes")[0]
    return re.sub(r"https?://\S+|www\.\S+", " ", text)


def _publish_words_check(results: dict) -> list[dict]:
    """Lo primero que mira YouTube (y los anunciantes) no es solo el guion: también el
    texto de la miniatura, la descripción, las etiquetas y el comentario fijado."""
    checks = []
    thumb = results.get("thumbnail") if isinstance(results.get("thumbnail"), dict) else {}
    variants = [v for v in thumb.get("variants") or [] if isinstance(v, dict)]
    selected = thumb.get("selected")
    chosen = isinstance(selected, int) and 0 <= selected < len(variants)
    texts = [str(v.get("text") or "") for v in ([variants[selected]] if chosen else variants)]
    if any(t.strip() for t in texts):
        bad, sensitive = flagged_words(" ".join(texts))
        found = ", ".join(sorted(set(bad + sensitive)))
        if found and chosen:
            checks.append(
                _check(
                    "friendly_thumb",
                    "ads",
                    FAIL,
                    "Palabras que quitan anuncios en la miniatura",
                    f"Encontradas: {found}. La miniatura cuenta tanto como el título.",
                    "En Miniatura, cambia el texto por palabras neutras o elige otra.",
                    "miniatura",
                )
            )
        elif found:
            checks.append(
                _check(
                    "friendly_thumb",
                    "ads",
                    WARN,
                    "Alguna miniatura tiene palabras que quitan anuncios",
                    f"Encontradas: {found}. Si eliges esa, YouTube limitará los anuncios.",
                    "En Miniatura, elige otra o cambia su texto.",
                    "miniatura",
                )
            )
        else:
            checks.append(
                _check(
                    "friendly_thumb",
                    "ads",
                    OK,
                    "Texto de la miniatura apto para anunciantes",
                    "Sin palabrotas ni temas delicados.",
                )
            )

    seo = results.get("publish") if isinstance(results.get("publish"), dict) else {}
    fields = {
        "la descripción": _own_description(_as_text(seo.get("description"))),
        "las etiquetas": _as_text(seo.get("tags")) + " " + _as_text(seo.get("hashtags")),
        "el comentario fijado": _as_text(seo.get("pinned_comment")),
    }
    if any(text.strip() for text in fields.values()):
        bad, sensitive, bad_places, sensitive_places = [], [], [], []
        for place, text in fields.items():
            b, sen = flagged_words(text)
            if b:
                bad_places.append(place)
            if sen:
                sensitive_places.append(place)
            bad += b
            sensitive += sen
        if bad:  # el título dice dónde están las palabrotas, no los temas delicados
            status, title = FAIL, f"Palabrotas en {' y '.join(bad_places)}"
            fix = "Cámbialas en Publicación antes de copiar los textos a YouTube."
        elif sensitive:
            status, title = WARN, f"Temas delicados en {' y '.join(sensitive_places)}"
            fix = "Quítalos de las etiquetas y cuéntalo con tono informativo en la descripción."
        else:
            status, title, fix = (
                OK,
                "Descripción, etiquetas y comentario aptos para anunciantes",
                "",
            )
        found = ", ".join(sorted(set(bad + sensitive)))
        checks.append(
            _check(
                "friendly_texts",
                "ads",
                status,
                title,
                f"Encontradas: {found}." if found else "Sin palabrotas ni temas delicados.",
                fix,
                "publicacion" if found else "",
            )
        )
    return checks


def _look_check(results: dict, recent_styles: list[dict]) -> list[dict]:
    """¿El acabado (tono de color y música) es distinto al del último vídeo del canal?"""
    from app.pipeline.render import LOOKS

    style = last_render(results).get("style") or {}
    if not style or not recent_styles:
        return []
    previous = recent_styles[0]
    look = LOOKS.get(style.get("look"), ("Cine", ""))[0] if style.get("film_look") else "sin filtro"
    same_look = style.get("look") == previous.get("look") and style.get(
        "film_look"
    ) == previous.get("film_look")
    same_music = bool(style.get("music")) and style.get("music") == previous.get("music")
    repeated = same_look and same_music
    return [
        _check(
            "look",
            "original",
            WARN if repeated else OK,
            "Mismo tono de color y misma música que el último vídeo"
            if repeated
            else f"Acabado distinto al último vídeo (tono {look})",
            "Cambiar el aspecto entre vídeos ayuda a que el canal no parezca hecho en serie.",
            "En Vídeo, elige «Automático» en Tono de color y en Música y vuelve a montarlo."
            if repeated
            else "",
            "video",
        )
    ]


HOOK_SIMILAR = 0.6  # tanto parecido entre dos primeras frases: el público nota la plantilla
HOOK_MIN_WORDS = 6  # con menos palabras («¿Qué pasó?») no se sabe si es una plantilla


def _hook_words(sentence: str) -> list[str]:
    """Las palabras de una frase sin las cifras: lo que se repite es la forma («En X, la
    empresa Y valía Z millones»), no los datos."""
    return [w for w in _words(sentence) if not w.isdigit()]


def _hook_repeat_check(results: dict, other_hooks: list[tuple[str, str]]) -> list[dict]:
    """Avisa si la primera frase del guion es casi igual al principio de otro vídeo del
    canal (`other_hooks`: título y primera frase). Si no se parece, no añade nada."""
    import difflib

    script = results.get("script")
    if not script:
        return []
    mine = _hook_words(first_sentence(script))
    if len(mine) < HOOK_MIN_WORDS:
        return []
    for title, hook in other_hooks:
        theirs = _hook_words(hook)
        if len(theirs) < HOOK_MIN_WORDS:
            continue
        if difflib.SequenceMatcher(None, mine, theirs).ratio() >= HOOK_SIMILAR:
            short = hook if len(hook) <= 120 else hook[:119] + "…"
            return [
                _check(
                    "hook_repeat", "original", WARN, "El gancho empieza casi igual que otro vídeo",
                    f"La primera frase se parece mucho a la de «{title}»: «{short}». Quien ve "
                    "tus vídeos nota la plantilla y se va antes.",
                    "Cambia la primera frase: empieza por otro dato o por otro momento de la "
                    "historia (botón «Reescribir con IA» del primer párrafo).",
                    "guion",
                )
            ]  # fmt: skip
    return []


# Ya pide que comenten aunque no pregunte («cuéntame en los comentarios…»).
ASKS_COMMENTS = re.compile(
    r"\bcomenta|\bcomentario|\bcuenta(?:me|nos)\b|\bdej(?:ame|anos)\b|\bdi(?:me|nos)\b"
)


def _comment_ask_check(project: Project, results: dict) -> list[dict]:
    """Avisa si el final del guion no hace ninguna pregunta al público: una pregunta («¿Y
    tú qué habrías hecho?») hace que la gente comente, y eso ayuda al vídeo. Es un consejo
    que no cuenta en la nota; si ya pregunta, no añade nada."""
    script = results.get("script")
    if not script or project.duration == "Short":
        return []  # sin guion aún; los Shorts tienen su propio texto
    sections = [s for s in script.get("sections") or [] if isinstance(s, dict)]
    if not sections:
        return []
    # La llamada a la acción si la hay; si no, la conclusión; si no, la última sección (una
    # pregunta retórica de la conclusión, «¿La lección?», no es para el público).
    ending = next(
        (
            [s]
            for kind in ("cta", "conclusion")
            for s in reversed(sections)
            if s.get("kind") == kind
        ),
        sections[-1:],
    )
    paragraphs = ending[0].get("paragraphs")
    text = " ".join(
        str(p.get("text") or "")
        for p in (paragraphs if isinstance(paragraphs, list) else [])
        if isinstance(p, dict)
    )
    if not text.strip() or "?" in text or ASKS_COMMENTS.search(_plain(text)):
        return []
    fix = (
        "En Guion, escribe a mano una pregunta sobre la historia justo antes de la frase que "
        "lleva a otro vídeo (y antes de cualquier despedida), y pulsa «Guardar cambios»."
    )
    if results.get("voice") or results.get("edit"):
        # Cambiar el guion no cambia el vídeo ya grabado: hay que rehacerlo (o dejarlo).
        fix += (
            " Como ya hay voz, después pulsa «Rehacer escenas», vuelve a hacer la voz y el "
            "montaje (o déjalo para el próximo vídeo)."
        )
    return [
        _check(
            "comment_ask", "publish", WARN, "El final no hace ninguna pregunta",
            "Una pregunta al final («¿Y tú qué habrías hecho en su lugar?») hace que la gente "
            "comente, y YouTube enseña más los vídeos con comentarios.",
            fix,
            "guion",
        )
        | {"info": True}  # un consejo: no baja la nota ni impide «listo para subir»
    ]  # fmt: skip


def _original_checks(results: dict, others: list[str], structures: list[str]) -> list[dict]:
    script = results.get("script")
    if not script:
        return [_check("original", "original", PENDING, "Originalidad", "Falta el guion.")]
    text = script_text(script)
    checks = []
    worst = max((overlap(text, other) for other in others), default=0.0)
    pct = round(worst * 100)
    if worst >= OVERLAP_FAIL:
        status, title = FAIL, f"El {pct} % del guion se repite de otro vídeo tuyo"
    elif worst >= OVERLAP_WARN:
        status, title = WARN, f"El {pct} % del guion se parece a otro vídeo tuyo"
    else:
        status, title = OK, "Guion distinto a tus otros vídeos"
    checks.append(
        _check(
            "repeat",
            "original",
            status,
            title,
            "YouTube no paga canales con vídeos hechos en serie con la misma plantilla.",
            ""
            if status == OK
            else "Reescribe los párrafos repetidos (botón «Reescribir con IA» de cada párrafo).",
            "guion",
        )
    )

    from app.pipeline.script import STRUCTURES

    structure = (script.get("params") or {}).get("structure")
    name = script.get("structure_name") or (
        STRUCTURES[structure][0] if structure in STRUCTURES else ""
    )
    if structure and name:
        repeated = bool(structures) and structures[0] == structure
        checks.append(
            _check(
                "structure",
                "original",
                WARN if repeated else OK,
                f"Misma estructura que el último vídeo ({name})"
                if repeated
                else f"Estructura «{name}», distinta a la del último vídeo",
                "Cambiar la forma de contar cada historia demuestra que no es una plantilla.",
                "Vuelve a escribir el guion con Estructura «Automática»." if repeated else "",
                "guion",
            )
        )

    paragraphs = [p for s in script["sections"] for p in s["paragraphs"]]
    facts = [
        p
        for s in script["sections"]
        if s["kind"] in ("development", "climax")
        for p in s["paragraphs"]
    ] or paragraphs
    sourced = sum(1 for p in facts if p.get("sources")) / len(facts) if facts else 0
    checks.append(
        _check(
            "sources",
            "original",
            OK if sourced >= SOURCED_MIN_SHARE else WARN,
            f"{round(sourced * 100)} % de los datos con fuente",
            "Los datos comprobables dan valor propio y protegen de quejas por desinformación.",
            "" if sourced >= SOURCED_MIN_SHARE else "Vuelve a investigar o reescribe esos datos.",
            "guion",
        )
    )

    edited = script.get("edited", 0)
    checks.append(
        _check(
            "human",
            "original",
            OK if edited else WARN,
            "Guion revisado por ti" if edited else "Guion sin retocar",
            "Tu toque personal (opinión, lección, humor) es lo que separa un canal monetizable"
            " de uno automático.",
            "" if edited else "Cambia al menos un par de párrafos con tus palabras.",
            "guion",
        )
    )
    return checks


def _rights_checks(results: dict, music_licenses: dict | None = None) -> list[dict]:
    checks = []
    visuals = results.get("visuals")
    items = list((visuals or {}).get("items", {}).values())
    if not visuals:
        checks.append(_check("license", "rights", PENDING, "Visuales", "Aún no hay visuales."))
    else:
        unknown = [e for e in items if e.get("kind") != "card" and not e.get("license")]
        checks.append(
            _check(
                "license",
                "rights",
                WARN if unknown else OK,
                f"{len(unknown)} visuales sin licencia" if unknown else "Visuales con licencia",
                "Las imágenes de bancos gratis y las de IA no dan problemas de derechos.",
                "Cambia esas escenas por otras del banco o generadas con IA." if unknown else "",
                "visuales",
            )
        )
        if any(e.get("ai") for e in items):
            checks.append(
                _check(
                    "synthetic",
                    "rights",
                    WARN,
                    "Hay imágenes de IA: ¿alguna parece una foto real?",
                    "YouTube solo pide avisar si la IA puede confundirse con algo real (una"
                    " persona real o un hecho que no pasó). Las ilustraciones no hace falta.",
                    "Si alguna parece real: YouTube Studio → Detalles → «Contenido alterado»"
                    " → «Sí».",
                    "publicacion",
                )
            )

    voice = results.get("voice") or {}
    tier = voice.get("eleven_tier") or ""
    if voice.get("provider") == "elevenlabs" and tier and tier != "free":
        checks.append(
            _check("voice", "rights", OK, "ElevenLabs con plan de pago", "Permite monetizar.")
        )
    elif voice.get("provider") == "elevenlabs":
        checks.append(
            _check(
                "voice",
                "rights",
                WARN,
                "ElevenLabs con plan gratis" if tier == "free" else "Voz de ElevenLabs",
                "Sirve mientras creces, pero el plan gratis no permite monetizar y pide citar a"
                " ElevenLabs (ya va en la descripción).",
                "Paga el plan más barato (Starter) justo antes de solicitar la monetización,"
                " o regraba con la voz gratis de Microsoft (Jorge).",
                "voz",
            )
        )
    elif voice:
        checks.append(
            _check("voice", "rights", OK, "Voz libre de uso", "Voz de Microsoft sin coste.")
        )

    music = last_render(results).get("music")
    if music:
        from app.music_rights import SOURCES, status

        info = (music_licenses or {}).get(music)
        state = status(info)
        if state == "ok":
            source = SOURCES[info["source"]][0]
            checks.append(
                _check("music", "rights", OK, f"Música con licencia: {music}", f"Origen: {source}.")
            )
        elif state == "credit":
            checks.append(
                _check(
                    "music",
                    "rights",
                    WARN,
                    f"Música: {music} (falta la atribución)",
                    "Las licencias CC BY obligan a citar al autor en la descripción.",
                    "En Vídeo → Biblioteca de música, escribe el texto de atribución.",
                    "video",
                )
            )
        else:
            checks.append(
                _check(
                    "music",
                    "rights",
                    WARN,
                    f"Música: {music}",
                    "Solo es segura la música de la Biblioteca de audio de YouTube o con licencia.",
                    "En Vídeo → Biblioteca de música, apunta de dónde salió; si no lo sabes, "
                    "cámbiala antes de subir.",
                    "video",
                )
            )
    return checks


def _audience_checks(results: dict) -> list[dict]:
    checks = []
    script = results.get("script")
    if script:
        hook = [s for s in script["sections"] if s["kind"] in ("hook", "promise")]
        hook_seconds = len(script_text({"sections": hook}).split()) / WORDS_PER_SECOND
        first = _plain(script_text(script)[:60])
        slow = any(first.startswith(_plain(w)) for w in SLOW_OPENINGS)
        good = hook and hook_seconds <= HOOK_MAX_SECONDS and not slow
        checks.append(
            _check(
                "hook",
                "audience",
                OK if good else WARN,
                "Gancho rápido" if good else "El principio tarda en enganchar",
                "Los primeros 30 segundos deciden si la gente se queda.",
                ""
                if good
                else "Empieza con lo más intrigante, sin saludar ni decir «en este vídeo».",
                "guion",
            )
        )

    opening = first_sentence(script) if script else ""
    if opening:
        concrete = is_concrete(opening, title_brands(script.get("title") or ""))
        checks.append(
            _check(
                "hook_fact",
                "audience",
                OK if concrete else WARN,
                "La primera frase tiene un dato concreto"
                if concrete
                else "La primera frase es vaga",
                f"Primera frase: «{opening[:160]}». Una cifra, un año o un nombre enganchan "
                "más que una frase general.",
                ""
                if concrete
                else "Cambia la primera frase del guion por el dato más sorprendente de la "
                "historia (o pulsa «Reescribir con IA» en ese párrafo).",
                "guion",
            )
        )

    if script:
        gap = rehook_gap(script)
        if gap:
            start, end = gap
            ok = end - start <= REHOOK_MAX_SECONDS
            checks.append(
                _check(
                    "rehook",
                    "audience",
                    OK if ok else WARN,
                    "Preguntas o adelantos repartidos por el vídeo"
                    if ok
                    else f"Tramo de {_mmss(start)} a {_mmss(end)} sin preguntas ni adelantos",
                    "Los canales que más retienen re-enganchan cada 60–90 s con una pregunta "
                    "o un adelanto de lo que viene.",
                    ""
                    if ok
                    else "Reescribe un párrafo de ese tramo con «Reescribir con IA» para que "
                    "termine con una pregunta o un adelanto.",
                    "guion",
                )
            )

    if script:
        human = script_issues(script)
        flagged = len(human["paragraphs"])
        ok = not human["total"] or flagged / human["total"] <= SHARE_WARN
        checks.append(
            _check(
                "human",
                "audience",
                OK if ok else WARN,
                "El guion suena natural"
                if ok
                else f"{flagged} párrafos con frases largas, repeticiones o relleno",
                "Las frases cortas y sin muletillas se entienden mejor al oírlas y suenan "
                "menos a texto hecho por máquina.",
                "" if ok else "En el guion están marcadas en amarillo: pulsa «Hacerlo más humano».",
                "guion",
            )
        )

    ending = farewell_tail(script) if script else None
    if ending:
        seconds, leads = ending
        ok = seconds <= FAREWELL_MAX_SECONDS
        if not ok:
            title = f"Despedida de {round(seconds)} s al final"
        elif leads:
            title = "El final lleva a otro vídeo tuyo"
        else:
            title = "Final sin despedida larga"
        checks.append(
            _check(
                "ending",
                "audience",
                OK if ok else WARN,
                title,
                "En cuanto se oye «suscríbete» o «nos vemos», mucha gente cierra el vídeo y "
                "YouTube no le enseña otro tuyo.",
                ""
                if ok
                else "Deja la despedida en una frase y termina con la que lleva a otro vídeo "
                "(en Publicación → Pantalla final tienes la frase lista).",
                "guion",
            )
        )

    voice_data = results.get("voice") or {}
    pace = voice_pace(script, voice_data) if script else None
    if pace is not None:
        speed = voice_data.get("speed") or ""
        if pace > PACE_FAST:
            status, title = WARN, f"La voz va deprisa: {pace} palabras por minuto"
            fix = pace_fix(pace, speed)
        elif pace < PACE_SLOW:
            status, title = WARN, f"La voz va lenta: {pace} palabras por minuto"
            fix = pace_fix(pace, speed)
        else:
            status, title, fix = OK, f"Ritmo de la voz: {pace} palabras por minuto", ""
        checks.append(
            _check(
                "pace_voice",
                "audience",
                status,
                title,
                "En documental suena natural entre 140 y 170 palabras por minuto: mucho "
                "más rápido cuesta seguirlo y mucho más lento aburre.",
                fix,
                "voz",
            )
        )

    board = results.get("storyboard")
    if board and board.get("scenes"):
        scenes = board["scenes"]
        average = sum(s["seconds"] for s in scenes) / len(scenes)
        checks.append(
            _check(
                "pace",
                "audience",
                OK if average <= SCENE_MAX_SECONDS else WARN,
                f"Cambio de imagen cada {round(average)} s de media",
                "Cambiar de imagen a menudo mantiene la atención.",
                "" if average <= SCENE_MAX_SECONDS else "Divide los párrafos largos del guion.",
                "escenas",
            )
        )

    checks += _opening_visual_check(results)

    items = list((results.get("visuals") or {}).get("items", {}).values())
    if items:
        cards = sum(1 for e in items if e.get("kind") == "card") / len(items)
        checks.append(
            _check(
                "cards",
                "audience",
                OK if cards <= CARD_MAX_SHARE else WARN,
                f"{round(cards * 100)} % de escenas solo con texto",
                "Muchas tarjetas de texto parecen un vídeo de poco esfuerzo.",
                "" if cards <= CARD_MAX_SHARE else "Pon imágenes en esas escenas (IA o banco).",
                "visuales",
            )
        )
    return checks


OPENING_SHOT_MAX = 8  # primer plano de más de 8 s: en los primeros segundos se nota lento
# Una imagen lleva un movimiento suave de principio a fin y cada párrafo (máx. ~14 s) trae
# la suya: solo es lenta si el primer párrafo quedó sin partir.
OPENING_IMAGE_MAX = 15


def _scene_number(scene: dict) -> float:
    try:
        return float(scene.get("number") or 0)
    except (TypeError, ValueError):
        return float("inf")


def _opening_visual_check(results: dict) -> list[dict]:
    """Lo primero que se ve decide si la gente se queda: que no sea una tarjeta de solo
    texto ni un plano largo y quieto."""
    board = results.get("storyboard") or {}
    scenes = [s for s in board.get("scenes") or [] if isinstance(s, dict)]
    items = (results.get("visuals") or {}).get("items") or {}
    if not scenes or not isinstance(items, dict) or not items:
        return []  # aún no hay visuales
    first = min(scenes, key=_scene_number)
    try:
        seconds = float(first.get("seconds") or 0)
    except (TypeError, ValueError):
        seconds = 0.0
    if seconds <= 0:
        return []  # no se sabe cuánto dura: no se puede decir nada
    item = items.get(first.get("paragraph_id"))
    # Sin visual, el montaje pone una tarjeta de texto. Un gráfico va en un solo plano
    # animado; una imagen, en un plano que se mueve; los vídeos de banco, tal cual.
    kind = (
        "chart"
        if first.get("chart")
        else (item or {}).get("kind")
        if isinstance(item, dict)
        else "card"
    )
    limit = OPENING_IMAGE_MAX if kind == "image" else OPENING_SHOT_MAX
    fixes = {
        "image": "En Guion, acorta el primer párrafo para que la primera imagen cambie antes.",
        "video": "En Visuales, cambia el vídeo de la primera escena por una imagen (se mueve "
        "sola) o por un clip más corto.",
        "chart": "Deja el gráfico para más adelante y empieza con una imagen.",
    }
    if kind == "card":
        status, title = WARN, "El vídeo empieza con una tarjeta de solo texto"
        fix = "En Visuales, pon una imagen o un vídeo en la primera escena."
    elif seconds > limit:
        status, title = WARN, f"El primer plano dura {round(seconds)} s"
        fix = fixes.get(kind, fixes["video"])
    else:
        status, title, fix = OK, "El vídeo empieza con imagen y ritmo", ""
    return [
        _check(
            "opening_visual",
            "audience",
            status,
            title,
            "Los primeros segundos deciden si la gente se queda: mejor una imagen que se "
            "mueva y cambie pronto.",
            fix,
            "visuales",
        )
    ]


def _publish_checks(project: Project, results: dict, title: str) -> list[dict]:
    checks = []
    seo = results.get("publish")
    if not seo:
        checks.append(
            _check(
                "seo",
                "publish",
                PENDING,
                "Textos de publicación",
                "Falta preparar título, descripción y etiquetas.",
                link="publicacion",
            )
        )
    else:
        long_title = len(title) > TITLE_MAX
        checks.append(
            _check(
                "title",
                "publish",
                WARN if long_title else OK,
                f"Título de {len(title)} caracteres",
                "Más de 70 se corta en el móvil.",
                "Elige un título más corto." if long_title else "",
                "publicacion",
            )
        )
        start = description_start(
            seo.get("description"),
            (seo.get("searches") or {}).get("keyword"),
            title_brands(title),
        )
        if start["ok"] is not None:
            if start["ok"]:
                label, fix = "La descripción empieza diciendo de qué va", ""
            elif start["starts_badly"]:
                label = "La descripción empieza con enlaces, hashtags o capítulos"
                fix = "Pon primero una frase que diga de qué va el vídeo."
            else:
                label = "El principio de la descripción no dice de qué va el vídeo"
                fix = (
                    "Pulsa «Volver a generar» en Publicación o cambia la primera frase para "
                    "que nombre la marca o lo que la gente busca."
                )
            checks.append(
                _check(
                    "description",
                    "publish",
                    OK if start["ok"] else WARN,
                    label,
                    f"En la búsqueda solo se ven unos {PREVIEW_CHARS} caracteres: "
                    f"«{start['preview']}».",
                    fix,
                    "publicacion",
                )
            )
        stored = seo.get("chapters")
        items = [c for c in stored if isinstance(c, dict)] if isinstance(stored, list) else []
        generic = generic_chapters(items)
        if items:
            checks.append(
                _check(
                    "chapter_names",
                    "publish",
                    WARN if generic else OK,
                    "Capítulos con nombres que no dicen nada"
                    if generic
                    else "Ningún capítulo tiene un nombre genérico",
                    "Los capítulos salen en la búsqueda de Google y en la barra del vídeo: un "
                    "nombre concreto hace que la gente salte ahí en vez de irse."
                    + (
                        " Genéricos: " + ", ".join(f"«{g}»" for g in generic) + "."
                        if generic
                        else ""
                    ),
                    ""
                    if not generic
                    else "Al pegar la descripción en YouTube, cambia esos nombres por lo que pasa "
                    "en esa parte (p. ej. «1975: la cámara escondida»).",
                    "publicacion",
                )
            )
        exact = seo.get("chapters") and seo.get("chapters_exact")
        checks.append(
            _check(
                "chapters",
                "publish",
                OK if exact else WARN,
                "Capítulos exactos" if exact else "Capítulos aproximados o sin capítulos",
                "Los capítulos ayudan a salir en Google y a que vean más minutos.",
                "" if exact else "Graba la voz y pulsa «Volver a generar» en Publicación.",
                "publicacion",
            )
        )

    thumb = results.get("thumbnail")
    chosen = thumb and thumb.get("selected") is not None
    checks.append(
        _check(
            "thumbnail",
            "publish",
            OK if chosen else PENDING,
            "Miniatura elegida" if chosen else "Falta elegir la miniatura",
            "La miniatura decide gran parte de los clics.",
            link="miniatura",
        )
    )
    variants = (thumb or {}).get("variants") or []
    selected = (thumb or {}).get("selected")
    picked = (
        variants[selected] if isinstance(selected, int) and 0 <= selected < len(variants) else None
    )
    repeat = title_repeat(picked.get("text"), title) if isinstance(picked, dict) else None
    if repeat and repeat["ok"] is not None:
        words = ", ".join(f"«{w}»" for w in repeat["repeated"])
        checks.append(
            _check(
                "thumb_title",
                "publish",
                OK if repeat["ok"] else WARN,
                "La miniatura añade algo al título"
                if repeat["ok"]
                else "El texto de la miniatura repite el título",
                "Título y miniatura se ven juntos: si dicen lo mismo, se desperdicia uno."
                + ("" if repeat["ok"] else f" Repite: {words}."),
                ""
                if repeat["ok"]
                else "En Miniatura, cambia el texto por algo que el título no diga (una "
                "cifra, una emoción o una pregunta) o elige otra.",
                "miniatura",
            )
        )
    if project.duration != "Short":
        made = results.get("shorts") or {}
        if not made.get("shorts"):
            status, label = PENDING, "Sin Shorts"
        elif made.get("long_url"):
            status, label = OK, "Shorts preparados y enlazados al documental"
        else:
            status, label = OK, "Shorts preparados (falta pegar el enlace del vídeo largo)"
        checks.append(
            _check(
                "shorts",
                "publish",
                status,
                label,
                "Los Shorts traen suscriptores nuevos hacia el vídeo largo.",
                link="shorts",
            )
        )
    return checks


PROMISE_SECONDS = 45  # en lo que dura el gancho, el vídeo debe tocar lo que promete el título
PROMISE_SKIP = {"porque", "cuando", "nadie", "todos", "todas", "sobre", "entre", "nunca",
                "hasta", "desde", "despues", "antes", "historia", "verdad", "realmente",
                "increible", "secreto", "jamas", "mundo", "los", "las", "una", "uno", "del",
                "por", "que", "como", "asi", "este", "esta", "por que"}  # fmt: skip


def title_words(title: str) -> list[str]:
    """Las palabras con contenido del título (marcas, hechos), sin las de relleno."""
    seen, found = set(), []
    for word in _words(title):
        if len(word) >= 5 and word not in PROMISE_SKIP and word not in seen:
            seen.add(word)
            found.append(word)
    return found


def title_brands(title: str) -> list[str]:
    """Nombres propios del título (con mayúscula, aunque sean cortos: Nike, Zara, Seat)."""
    found = []
    for token in re.findall(r"[A-ZÁÉÍÓÚÑ][\wáéíóúñ]*", title):
        word = _plain(token)
        if len(word) >= 3 and word not in PROMISE_SKIP and word not in found:
            found.append(word)
    return found


def _promise_check(results: dict, title: str) -> list[dict]:
    """¿El principio del vídeo habla de lo que promete el título? Si no, la gente que hizo
    clic se siente engañada y se va (y YouTube lo nota). Si el título nombra una marca,
    tiene que salir; si no, basta con una de sus palabras importantes."""
    script = results.get("script")
    brands, words = title_brands(title), title_words(title)
    if not script or not (brands or len(words) >= 2):
        return []
    opening = _words(script_text(script))[: int(PROMISE_SECONDS * WORDS_PER_SECOND)]
    if len(opening) < 20:
        return []  # guion casi vacío: lo avisan otras comprobaciones
    if brands:
        said = set(opening)
        missing = [b for b in brands if b not in said]
        ok = len(missing) < len(brands)
    else:
        stems = {w[:5] for w in opening}
        missing = [w for w in words if w[:5] not in stems]
        ok = len(missing) < len(words)
    return [
        _check(
            "promise",
            "audience",
            OK if ok else WARN,
            "El principio cumple lo que promete el título"
            if ok
            else "El principio no habla de lo que promete el título",
            "Quien hace clic espera ver pronto lo del título; si no aparece, se va enseguida.",
            ""
            if ok
            else f"Menciona en los primeros {PROMISE_SECONDS} segundos: "
            + ", ".join(f"«{w}»" for w in missing[:3]),
            "guion",
        )
    ]


def chosen_title(results: dict, project: Project) -> str:
    seo = results.get("publish") or {}
    if seo.get("titles"):
        return seo["titles"][0]
    return (results.get("script") or {}).get("title") or project.title


FACTS_STALE = "_factcheck_stale"  # en `results`: el guion cambió después de comprobar


def _facts_check(results: dict) -> list[dict]:
    """Datos comprobados con fuentes fiables (botón del Guion): una cifra mal dicha quita
    credibilidad y comentarios de «eso es falso». Solo cuando ya hay guion."""
    if not results.get("script"):
        return []
    facts = results.get("factcheck")
    link = "guion#datos"
    if not isinstance(facts, dict) or not facts.get("claims"):
        return [
            _check(
                "facts", "publish", WARN, "Datos sin comprobar",
                "Las cifras, fechas y nombres del guion no se han comprobado con fuentes "
                "fiables.",
                "En Guion, pulsa «Comprobar datos con fuentes fiables».", link,
            )
        ]  # fmt: skip
    claims = [c for c in facts["claims"] if isinstance(c, dict)]
    counts: dict[str, int] = {}
    for claim in claims:  # se cuenta desde los datos, no desde un resumen que puede faltar
        status = str(claim.get("status") or "sin_confirmar")
        counts[status] = counts.get(status, 0) + 1
    wrong, confirmed = counts.get("corregir", 0), counts.get("confirmado", 0)
    doubtful = len(claims) - wrong - confirmed  # una fuente, solo Wikipedia o sin confirmar
    if results.get(FACTS_STALE):  # lo primero: lo comprobado puede ser de otro guion
        return [
            _check(
                "facts", "publish", WARN, "El guion cambió después de comprobar los datos",
                "Lo comprobado puede no coincidir con el guion de ahora.",
                "En Guion, vuelve a pulsar «Comprobar datos con fuentes fiables».", link,
            )
        ]  # fmt: skip
    if wrong:
        return [
            _check(
                "facts", "publish", WARN,
                f"{wrong} dato{'' if wrong == 1 else 's'} para corregir",
                "Alguna fuente fiable dice otra cosa que el guion.",
                "En Guion → Comprobar datos, mira la corrección y cambia esa frase.", link,
            )
        ]  # fmt: skip
    if doubtful or not confirmed:
        return [
            _check(
                "facts", "publish", WARN,
                f"{doubtful} dato{'' if doubtful == 1 else 's'} sin confirmar del todo",
                f"{confirmed} confirmado{'' if confirmed == 1 else 's'}; el resto solo tiene "
                "una fuente, solo sale en Wikipedia o no se pudo confirmar.",
                "En Guion → Comprobar datos, revísalos: si no se pueden confirmar, quítalos o "
                "dilos con prudencia («según…», «se calcula que…»).", link,
            )
        ]  # fmt: skip
    return [
        _check(
            "facts", "publish", OK, "Datos comprobados",
            f"Los {confirmed} datos del guion están confirmados con fuentes fiables.",
        )
    ]  # fmt: skip


SHORTS_UPLOADED = "_shorts_uploaded"  # en `results`: los Shorts de este vídeo ya en YouTube


def _without_hashtags(title: str) -> str:
    return re.sub(r"\s*#\w+", "", title).strip()


def uploaded_shorts(db: Session, project: Project, results: dict) -> dict | None:
    """El vídeo largo ya publicado y los Shorts de este proyecto que ya están en YouTube
    (por su título), con si enlazan al largo en la descripción (None: no se sabe)."""
    import json

    from app.models import Video
    from app.pipeline.end_screen import _is_short_title, _plain

    titles = {
        _plain(_without_hashtags(str(short["title"])))
        for short in (results.get("shorts") or {}).get("shorts") or []
        if isinstance(short, dict) and short.get("title")
    }
    titles.discard("")

    def is_short(video: Video) -> bool:  # YouTube suele añadir «#shorts» al título
        return _is_short_title(_without_hashtags(video.title), titles)

    own = db.scalars(select(Video).where(Video.project_id == project.id)).all()
    longs = [v for v in own if not is_short(v)]
    if not titles or not longs:
        return None
    long_ids = {v.video_id for v in longs}
    shorts = []
    candidates = select(Video).where(
        (Video.project_id.is_(None)) | (Video.project_id == project.id)  # no los de otro
    )
    for video in db.scalars(candidates):
        if video.video_id in long_ids or not is_short(video):
            continue
        try:
            links = json.loads(video.links) if video.links else None
        except ValueError:
            links = None
        ids = {x for x in links if isinstance(x, str)} if isinstance(links, list) else None
        shorts.append(
            {
                "title": video.title,
                "linked": None if ids is None else bool(long_ids & ids),
                "video_id": video.video_id,
                "published": video.published,
            }
        )
    return {"shorts": shorts}


def _shorts_link_check(results: dict) -> list[dict]:
    """Los Shorts ya subidos de este vídeo deben llevar al largo: si no, quien ve el Short
    no tiene cómo llegar al vídeo que da el dinero."""
    found = results.get(SHORTS_UPLOADED) or {}
    if found.get("error"):
        return [
            _check(
                "shorts_link", "publish", WARN, "No se pudieron revisar los Shorts subidos",
                "Algo falló al mirar si los Shorts de este vídeo llevan al vídeo largo.",
                "Vuelve a abrir el control de calidad más tarde; si sigue, avisa a Claude.",
            )
        ]  # fmt: skip
    every = found.get("shorts") or []
    shorts = [s for s in every if s.get("linked") is not None]
    if not shorts:  # aún no hay Shorts subidos, o no se puede saber qué enlazan
        return []
    unknown = len(every) - len(shorts)
    missing = [s["title"] for s in shorts if not s["linked"]]
    if missing:
        names = ", ".join(f"«{t}»" for t in missing[:3])
        n = len(missing)
        return [
            _check(
                "shorts_link", "publish", WARN,
                f"{n} Short{'' if n == 1 else 's'} sin enlace al vídeo largo",
                f"{names}: en su descripción no está el enlace al vídeo largo, así que quien "
                "ve el Short no tiene cómo llegar a él.",
                "En YouTube Studio abre ese Short y pega el enlace del vídeo largo en la "
                "descripción, o elígelo en «Vídeo relacionado». Si ya lo pusiste como "
                "vídeo relacionado, puedes ignorar este aviso.", "shorts",
            )
        ]  # fmt: skip
    n = len(shorts)
    detail = (
        f"{'El Short subido enlaza' if n == 1 else f'Los {n} Shorts subidos enlazan'} "
        "al vídeo largo en su descripción."
    )
    if unknown:
        detail += f" De {unknown} más no se pudo leer la descripción."
    return [_check("shorts_link", "publish", OK, "Los Shorts llevan al vídeo largo", detail)]


SHORTS_LINK_ERROR = {"error": True}


CHANNEL_TITLES = "_channel_titles"  # en `results`: títulos de los vídeos largos del canal
TITLE_SIMILAR = 0.8  # parecido (0–1) a partir del cual dos títulos compiten entre sí
TITLE_FUZZY_MIN = 15  # con títulos más cortos solo cuenta si son iguales
CHANNEL_TITLES_ERROR: list[str] = []  # marca de «no se pudieron leer» (se compara con «is»)


def _title_key(title: str) -> str:
    from app.pipeline.end_screen import _plain

    return " ".join(re.findall(r"[a-z0-9ñ]+", _plain(title)))


def _own_titles(results: dict, project: Project) -> list[str]:
    seo = results.get("publish") or {}
    titles = [project.title, project.topic, (results.get("script") or {}).get("title")]
    titles += seo.get("titles") or []
    return [str(t) for t in titles if t]


def _repeated_title_check(results: dict, title: str) -> list[dict]:
    """El título no debe ser casi igual al de otro vídeo ya publicado del canal: los dos
    competirían en la búsqueda y YouTube no sabría cuál enseñar."""
    import difflib

    published = results.get(CHANNEL_TITLES)
    if published is CHANNEL_TITLES_ERROR:
        return [
            _check(
                "title_repeat", "publish", WARN, "No se pudo comparar el título",
                "Algo falló al leer los títulos de tus vídeos publicados.",
                "Vuelve a abrir el control de calidad más tarde; si sigue, avisa a Claude.",
            )
        ]  # fmt: skip
    mine = _title_key(title or "")
    if not published or not mine:
        return []  # aún no hay vídeos publicados con los que comparar (o no hay título)

    def digits(key: str) -> set[str]:
        return set(re.findall(r"\d+", key))

    def similar(key: str) -> bool:
        if key == mine:
            return True
        if min(len(key), len(mine)) < TITLE_FUZZY_MIN or digits(key) != digits(mine):
            return False  # «Kodak» y «Kodak 2», o «Parte 1» y «Parte 2»: no son el mismo
        return difflib.SequenceMatcher(None, mine, key).ratio() >= TITLE_SIMILAR

    close = [other for other in published if (key := _title_key(other)) and similar(key)]
    if close:
        return [
            _check(
                "title_repeat", "publish", WARN, "Título casi igual a otro vídeo tuyo",
                f"Se parece mucho a «{close[0]}», ya publicado en el canal: competirían "
                "entre ellos en la búsqueda.",
                "En Publicación, elige otro de los títulos o cambia las palabras del "
                "principio (lo que más se ve).", "publicacion",
            )
        ]  # fmt: skip
    return [
        _check(
            "title_repeat", "publish", OK, "Título distinto a los del canal",
            "No se parece a ninguno de tus vídeos publicados que salen en Rendimiento.",
        )
    ]  # fmt: skip


def review(
    project: Project,
    results: dict,
    other_scripts: list[str],
    recent_structures: list[str] | None = None,
    recent_styles: list[dict] | None = None,
    music_licenses: dict | None = None,
    other_hooks: list[tuple[str, str]] | None = None,
) -> dict:
    """Revisa el proyecto. `other_scripts` son los guiones de los demás vídeos del canal y
    `recent_structures` sus estructuras, del vídeo más nuevo al más viejo."""
    title = chosen_title(results, project)
    checks = (
        _ads_checks(project, results, title)
        + _length_check(project, results)
        + _original_checks(results, other_scripts, recent_structures or [])
        + _hook_repeat_check(results, other_hooks or [])
        + _look_check(results, recent_styles or [])
        + _rights_checks(results, music_licenses)
        + _audience_checks(results)
        + _comment_ask_check(project, results)
        + _promise_check(results, title)
        + _publish_checks(project, results, title)
        + _facts_check(results)
        + _shorts_link_check(results)
        + _repeated_title_check(results, title)
    )
    # Los avisos solo informativos (p. ej. la duración real) no cuentan en la nota: no
    # pueden impedir que un vídeo esté «listo para subir».
    scored = [c for c in checks if not c.get("info")]
    score = round(100 * sum(POINTS[c["status"]] for c in scored) / len(scored)) if scored else 0
    fails = sum(1 for c in checks if c["status"] == FAIL)
    pending = sum(1 for c in checks if c["status"] == PENDING)
    if fails:
        verdict = "Hay cosas que pueden quitarte los anuncios: arréglalas antes de subir."
    elif pending:
        verdict = "Aún faltan etapas por terminar."
    elif score >= 85:
        verdict = "Listo para subir y monetizar."
    else:
        verdict = "Se puede subir, pero mejorando los avisos ganarás más."
    return {
        "score": score,
        "verdict": verdict,
        "checks": checks,
        "counts": {s: sum(1 for c in checks if c["status"] == s) for s in POINTS},
        "title": title,
    }


def project_review(db: Session, project: Project) -> dict:
    """Revisa un proyecto guardado comparando su guion con los demás vídeos del canal."""
    rows = db.scalars(select(StageResult).where(StageResult.project_id == project.id)).all()
    results = {r.stage: r.data for r in rows}
    when = {r.stage: r.updated_at for r in rows if r.updated_at}
    if "script" in when and "factcheck" in when:
        # El guion cambió después de comprobar los datos: lo comprobado puede ya no valer.
        results[FACTS_STALE] = when["script"] > when["factcheck"]
    try:  # otro extra: los títulos del canal, para no repetir uno (cuando ya hay título)
        if results.get("publish") or results.get("script"):
            from app.pipeline.end_screen import channel_long_videos

            # Un vídeo sin enlazar que se llama igual que este proyecto es casi seguro
            # este mismo vídeo ya subido: no cuenta como repetido.
            own = {_title_key(t) for t in _own_titles(results, project)}
            results[CHANNEL_TITLES] = [
                v.title
                for v in channel_long_videos(db, project)
                if v.project_id is not None or _title_key(v.title) not in own
            ]
    except Exception:  # noqa: BLE001 — se dice en el control de calidad, no se esconde
        log.exception("No se pudieron leer los títulos del canal (proyecto %s)", project.id)
        db.rollback()
        results[CHANNEL_TITLES] = CHANNEL_TITLES_ERROR
    try:  # un extra: si falla, el resto del control de calidad sigue saliendo
        results[SHORTS_UPLOADED] = uploaded_shorts(db, project, results)
    except Exception:  # noqa: BLE001 — se dice en el control de calidad, no se esconde
        log.exception("No se pudieron revisar los Shorts subidos del proyecto %s", project.id)
        db.rollback()
        results[SHORTS_UPLOADED] = SHORTS_LINK_ERROR
    others = db.scalars(
        select(StageResult)
        .join(Project, Project.id == StageResult.project_id)
        .where(
            StageResult.stage == "script",
            Project.channel_id == project.channel_id,
            Project.id != project.id,
        )
        .order_by(Project.id.desc())
    ).all()
    structures = [s for r in others if (s := (r.data.get("params") or {}).get("structure"))]
    edits = db.scalars(
        select(StageResult)
        .join(Project, Project.id == StageResult.project_id)
        .where(
            StageResult.stage == "edit",
            Project.channel_id == project.channel_id,
            Project.id != project.id,
        )
        .order_by(Project.id.desc())
    )
    styles = [style for r in edits if (style := last_render({"edit": r.data}).get("style"))]
    texts = [script_text(r.data) for r in others]
    named = {pid: (title, topic) for pid, title, topic in db.execute(
        select(Project.id, Project.title, Project.topic)
    )}  # fmt: skip
    mine = _title_key(project.topic or "")
    hooks = [
        (named.get(r.project_id, ("", ""))[0] or "otro vídeo", hook)
        for r in others
        # Solo los anteriores: un borrador nuevo no debe bajar la nota de uno ya terminado.
        # Y otro proyecto del mismo tema (rehacer un vídeo) no es «otro vídeo» que copia.
        if r.project_id < project.id
        and _title_key(named.get(r.project_id, ("", ""))[1] or "") != mine
        and (hook := first_sentence(r.data))
    ]
    from app.music_rights import licenses

    return review(project, results, texts, structures, styles, licenses(db), hooks)


def summary_text(qc: dict) -> str:
    """Resumen corto (para JARVIS): la nota y lo que hay que arreglar primero."""
    icons = {FAIL: "⛔", WARN: "⚠️", PENDING: "⏳"}
    order = {FAIL: 0, WARN: 1, PENDING: 2}
    # Los avisos solo informativos (no cuentan en la nota) van detrás: no pueden dejar fuera
    # de los 5 uno que sí baja la nota.
    todo = sorted(
        (c for c in qc["checks"] if c["status"] != OK),
        key=lambda c: (bool(c.get("info")), order[c["status"]]),
    )
    lines = [f"Nota de monetización: {qc['score']}/100. {qc['verdict']}"]
    lines += [
        f"{icons[c['status']]} {c['title']}" + (f" → {c['fix']}" if c["fix"] else "")
        for c in todo[:5]
    ]
    return "\n".join(lines)
