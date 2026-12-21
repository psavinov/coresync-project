"""Skip reasons and obstacle themes (I-16.15, plans/16-ai-coach-v2 §4.4).

After a skip the user may tap a chip ("What got in the way?"): that is `action_logs.reason`, structured and
language-independent. A free-text note without a chip is mapped to the same themes by a small lexicon per language
(word starts on moderation-normalised text: case-folded, ё → е, й → и, accents stripped; all languages, people mix
them) when exactly one theme matches best: `reason_inferred` + `reason_score`, derived data deleted with the log, only
for users who opted into AI. Otherwise the note stays unclassified.

Nearest labelled examples with the local sentence model (`nearest`, `ai/theme_examples.py`) were measured and are not
wired in: on notes neither was written from (`python -m ai.evals.skip_themes` in the worker image) they reached
53–66 % accuracy with 19–28 % wrong themes, against 16–19 % accuracy and ≤ 1 wrong in 32 for the lexicon. A wrong
theme asks the wrong question, so precision wins; rerun the eval when the example bank grows.

`counts` turns check-ins into what the AI context may see: per action, skips and misses of the last 14 days and theme
**counts** of the last 28 days. Note text never leaves this module.
"""
import datetime as dt
import math
import re
from functools import lru_cache

from ai.moderation import normalize
from report.occurrences import occurrences

THEMES = ("time", "energy", "forgot", "plans_changed", "motivation", "other")
INFERRED = THEMES[:-1]            # "other" is a chip only: free text that fits nothing stays unclassified
RECENT_DAYS = 14                  # reflection trigger: skipped or missed this often in the last two weeks …
MIN_SLIPS = 2
THEME_DAYS = 28                   # … with one theme at least half of the reasons of the last four weeks
MIN_THEME = 2
MIN_SHARE = 0.5
# Embedding fallback: per theme the mean of its EMBED_TOP best example cosines, at least EMBED_MIN and EMBED_MARGIN
# ahead of the next theme ("no theme" examples compete too). Chosen by leave-one-out on the example bank.
EMBED_TOP = 2
EMBED_MIN = 0.5
EMBED_MARGIN = 0.0
NO_THEME = "_none"

LEXICON = {
    "time": {
        "en": [r"no time", r"out of time", r"(not|never) enough time", r"busy", r"meetings?", r"(work|office) ran late",
               r"(worked|working|stayed) late", r"late at (work|the office)", r"overtime", r"deadline", r"packed",
               r"schedule", r"too full", r"(couldn'?t|could not|didn'?t) fit", r"no slot", r"back[- ]to[- ]back",
               r"swamped", r"rushed"],
        "ru": [r"нет времени", r"не хватил\w* времени", r"не успе", r"занят", r"совещани", r"встреч",
               r"задерж\w* на работе", r"завал", r"дедлаин", r"расписан", r"допоздна", r"запар", r"аврал",
               r"было не до"],
        "es": [r"(no|sin) (tuve |tengo |hubo )?tiempo", r"falt\w* (de )?tiempo", r"no me dio tiempo", r"reunion",
               r"mucho trabajo", r"tarde del trabajo", r"ocupad", r"entrega", r"agenda", r"horas extra", r"liad",
               r"plazo", r"a tope"],
    },
    "energy": {
        "en": [r"tired", r"exhausted", r"slept (badly|poorly|little)", r"(didn'?t|did not|couldn'?t) sleep",
               r"sick", r"ill\b", r"headache", r"migraine", r"hurts?\b", r"pain", r"(no|low|zero) energy",
               r"(a|the) cold\b", r"flu\b", r"under the weather", r"fever", r"drained", r"burn(t|ed)? ?out", r"resting", r"sore", r"injur",
               r"worn out"],
        "ru": [r"устал", r"не высп", r"заболе", r"болит", r"болею", r"боле(л|ла|ю)\b", r"нет сил", r"сил нет",
               r"без сил", r"простуд", r"вымотан", r"температур", r"плохо себя чувств", r"выгоран", r"выгорел",
               r"мигрен", r"разбит", r"травм"],
        "es": [r"cansad", r"dormi (mal|fatal|poco)", r"no dormi", r"enferm", r"dolor", r"duele", r"sin energia",
               r"sin fuerzas", r"resfriad", r"agotad", r"fiebre", r"(encontraba|encuentro|senti\w*) mal", r"gripe",
               r"migran", r"descans", r"lesion", r"quemad"],
    },
    "forgot": {
        "en": [r"forg[eo]t", r"slipped my mind", r"(didn'?t|did not) remember", r"remembered (too late|only)",
               r"(didn'?t see|missed|ignored) the (reminder|notification)", r"lost track", r"out of my (head|mind)"],
        "ru": [r"забыл", r"забыв", r"вылетело из головы", r"вспомнил\w* (только|слишком|поздно)", r"не вспомнил",
               r"(не увидел\w*|пропустил\w*) (напоминани|уведомлени)", r"закрутил", r"из головы"],
        "es": [r"olvid", r"se me paso", r"me acorde (solo|demasiado|tarde)", r"no me acorde",
               r"(no vi|perdi|ignore) (el recordatorio|la notificacion)", r"de la cabeza"],
    },
    "plans_changed": {
        "en": [r"plans? (changed|fell through)", r"change of plans?", r"came over", r"(unexpected|surprise) visit",
               r"visitors", r"guests", r"travel", r"(business|work) trip", r"on a trip", r"closed", r"rain",
               r"weather(?<!under the weather)", r"came up", r"(the|a) doctor", r"hospital", r"delayed", r"cancel", r"emergency",
               r"flight", r"vacation", r"holiday"],
        "ru": [r"план\w* (поменял|изменил)", r"(поменял|изменил)\w* план", r"гост", r"приехал", r"к врачу",
               r"в больниц", r"командировк", r"закрыт", r"дожд", r"погод", r"случил", r"рейс", r"отпуск", r"уехал",
               r"отменил"],
        "es": [r"cambio de planes", r"cambiaron (los )?planes", r"vinieron", r"visita", r"al medico", r"hospital",
               r"de viaje", r"viaje de trabajo", r"cerrad", r"llov", r"lluvia", r"surgio", r"vuelo", r"vacaciones",
               r"imprevist", r"emergencia", r"cancel"],
    },
    "motivation": {
        "en": [r"(didn'?t|did not|don'?t) feel like", r"motivat", r"(couldn'?t|could not) be bothered", r"lazy",
               r"laziness", r"(don'?t|do not|didn'?t) see the point", r"pointless", r"bored", r"boring",
               r"procrastinat", r"(didn'?t|did not|don'?t) want to", r"not in the mood", r"lost interest",
               r"no interest", r"meh about"],
        "ru": [r"не хотел", r"не хоте(лось|тся)", r"мотивац", r"лень", r"ленив", r"смысл", r"надоел", r"прокрастин",
               r"не захотел", r"настроени", r"интерес"],
        "es": [r"no me apetec", r"motivacion", r"pereza", r"vagancia", r"\bvag[oa]\b", r"sentido", r"aburr",
               r"procrastin", r"no quis", r"no queria", r"humor", r"interes"],
    },
}



def examples():
    """{theme or NO_THEME: [texts]} from the labelled bank, all languages together."""
    from ai.theme_examples import EXAMPLES, MORE
    out = {}
    for bank in (EXAMPLES, MORE):
        for notes in bank.values():
            for text, theme in notes:
                out.setdefault(theme or NO_THEME, []).append(text)
    return out


@lru_cache(maxsize=1)
def _compiled():
    return {theme: [re.compile(rf"(?<!\w){p}") for lang in sorted(langs) for p in langs[lang]]
            for theme, langs in LEXICON.items()}


def lexicon(text):
    """(theme, score) when one theme has the most pattern matches (all languages: people mix them), else None.
    Score = that theme's share of all matches."""
    norm = normalize(text or "")
    hits = {theme: sum(1 for p in patterns if p.search(norm)) for theme, patterns in _compiled().items()}
    ranked = sorted(hits.items(), key=lambda kv: -kv[1])
    (best, n), (_, second) = ranked[0], ranked[1]
    if n == 0 or n == second:
        return None
    return best, round(n / sum(hits.values()), 2)


def _cosine(a, b):
    return math.fsum(x * y for x, y in zip(a, b))            # unit vectors


@lru_cache(maxsize=4)
def _example_vectors(embedder):
    return {theme: list(zip(texts, embedder.encode(texts))) for theme, texts in examples().items()}


def nearest(text, embedder, exclude=None, top=None, min_score=None, margin=None):
    """(theme, score) from the nearest labelled examples when clearly closest, else None. `exclude`: an example text
    to leave out (leave-one-out evaluation); the other arguments override the constants (tuning)."""
    top, min_score = top or EMBED_TOP, EMBED_MIN if min_score is None else min_score
    margin = EMBED_MARGIN if margin is None else margin
    [vector] = embedder.encode([text])
    scores = {}
    for theme, pairs in _example_vectors(embedder).items():
        best = sorted((_cosine(vector, v) for t, v in pairs if t != exclude), reverse=True)[:top]
        if best:
            scores[theme] = sum(best) / len(best)
    ranked = sorted(scores.items(), key=lambda kv: -kv[1])
    (theme, score), (_, runner_up) = ranked[0], ranked[1]
    if theme == NO_THEME or score < min_score or score - runner_up < margin:
        return None
    return theme, round(score, 2)


def infer(text, embedder=None):
    """(theme, score, method) for a free-text skip note, or None (unclassified). `embedder`: also try the nearest
    examples (evaluation only, see the module notes)."""
    if not (text or "").strip():
        return None
    found = lexicon(text)
    if found:
        return (*found, "lexicon")
    if embedder is not None:
        found = nearest(text, embedder)
        if found:
            return (*found, "embeddings")
    return None


def reason_of(log):
    """The chip, else the inferred theme, else None."""
    return log.get("reason") or log.get("reason_inferred")


def counts(actions, logs, today):
    """{action_id: {"skipped", "missed", "themes": {theme: n}}} for actions with any reason in the last 28 days.
    Skips and misses: the last 14 days before today (today may still happen). Never any note text."""
    out = {}
    recent_start = today - dt.timedelta(days=RECENT_DAYS)
    theme_start = (today - dt.timedelta(days=THEME_DAYS)).isoformat()
    by_action = {}
    for log in logs:
        by_action.setdefault(str(log["action_id"]), []).append(log)
    for action in actions:
        aid = str(action["_id"])
        own = by_action.get(aid, [])
        themes = {}
        for log in own:
            reason = reason_of(log)
            if log["status"] == "skipped" and reason and log["occurrence_date"] >= theme_start:
                themes[reason] = themes.get(reason, 0) + 1
        if not themes:
            continue
        status = {log["occurrence_date"]: log["status"] for log in own}
        due = [d.isoformat() for d in occurrences(action, recent_start, today - dt.timedelta(days=1))]
        out[aid] = {"skipped": sum(1 for d in due if status.get(d) == "skipped"),
                    "missed": sum(1 for d in due if d not in status),
                    "themes": dict(sorted(themes.items()))}
    return out


def dominant(entry):
    """The theme a reflection prompt is about, or None: ≥ 2 skips or misses in 14 days, and one theme (not "other")
    with ≥ 2 of the reasons and ≥ 50 % of them."""
    if entry["skipped"] + entry["missed"] < MIN_SLIPS:
        return None
    total = sum(entry["themes"].values())
    theme, n = max(entry["themes"].items(), key=lambda kv: (kv[1], -THEMES.index(kv[0])))
    if theme == "other" or n < MIN_THEME or n / total < MIN_SHARE:
        return None
    return theme
