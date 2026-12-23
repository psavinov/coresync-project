"""Quick add from a sentence (I-16.16, plans/16-ai-coach-v2 §4.5): "Run 5 km every Monday at 7am" → an action draft.

Deterministic grammars per language (en / ru / es, all applied: people mix them), no model and no network:

* **frequency** → `repeat_rule` daily / weekly / bi-weekly / monthly / yearly; weekdays ("on Tuesdays and Thursdays",
  "по будням", "los sábados"); "N times a week" → one weekly action on N spread weekdays (the user's best weekdays when
  their rhythm says so);
* **time** "7am", "19:00", "в 7 утра", "a las 7 de la tarde", noon; "after 10pm" keeps its words in the summary;
* **start** "tomorrow", "from Wednesday", "starting next week", "с завтрашнего дня", "a partir del lunes"; a one-off
  "on Friday" starts on the next Friday;
* what is left, cleaned, is the **summary**; unparsed words simply stay in it.

The goal is picked by word overlap (I-03.08 stemming) between the summary and each goal's title, value title and
existing action summaries, plus topic similarity through the suggestion catalogue (its values, goals and actions in
en/ru/es tell which life area words belong to: "jog", "бегать" and "trotar" all point to the fitness values); a tie
or nothing in common leaves the choice to the user. Each field carries a confidence; the
SPA marks them "Suggested" and leaves anything empty that wasn't found. Nothing is created here.
"""
import datetime as dt
import math
import re
import time
import unicodedata
from collections import Counter, defaultdict
from dataclasses import dataclass, field

from suggestions.personal import _STOP, _overlap, _stem as _stem_en

WEEKDAY_STEMS = {   # normalised (accents stripped, й → и, ё → е); matched as word starts
    "en": [("monday", "mon\\b"), ("tuesday", "tues?\\b"), ("wednesday", "wed\\b"), ("thursday", "thu(rs)?\\b"),
           ("friday", "fri\\b"), ("saturday", "sat\\b"), ("sunday", "sun\\b")],
    "ru": [("понедельн",), ("вторн",), ("сред", "среду"), ("четверг",), ("пятниц",), ("суббот",), ("воскресен",)],
    "es": [("lunes",), ("martes",), ("miercoles",), ("jueves",), ("viernes",), ("sabado",), ("domingo",)],
}
NUMBERS = {"one": 1, "two": 2, "twice": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7,
           "один": 1, "одна": 1, "два": 2, "две": 2, "три": 3, "четыре": 4, "пять": 5, "шесть": 6, "семь": 7,
           "una": 1, "uno": 1, "dos": 2, "tres": 3, "cuatro": 4, "cinco": 5, "seis": 6, "siete": 7}
# "N times a week" without a rhythm: evenly spread, weekdays before weekends
SPREAD = {1: (2,), 2: (1, 3), 3: (0, 2, 4), 4: (0, 1, 3, 4), 5: (0, 1, 2, 3, 4), 6: (0, 1, 2, 3, 4, 5),
          7: (0, 1, 2, 3, 4, 5, 6)}
AMBIGUOUS_HOUR = 0.7          # "at 7" with no am/pm or part of day
MAX_SUMMARY = 120


def normalize(text):
    """Case-folded, accents stripped, ё → е, й → и; **same length** as `text`, so spans map back to it."""
    out = []
    for ch in text:
        base = unicodedata.normalize("NFD", ch)[0].lower()
        out.append(base if len(base) == 1 else ch.lower()[:1] or " ")
    return "".join(out)


def _day_alt():
    """Regex alternation per weekday (group per day index), all languages."""
    alts = []
    for i in range(7):
        stems = [s for lang in WEEKDAY_STEMS for s in WEEKDAY_STEMS[lang][i]]
        alts.append("|".join(sorted({s if "\\" in s else re.escape(s) for s in stems}, key=len, reverse=True)))
    return alts


DAY_ALTS = _day_alt()
ANY_DAY = "(?:" + "|".join(DAY_ALTS) + r")\w*"
NUM = r"(\d|one|two|three|four|five|six|seven|один|одна|два|две|три|четыре|пять|шесть|семь|una|uno|dos|tres|cuatro|cinco|seis|siete)"


def _day_index(token):
    for i, alt in enumerate(DAY_ALTS):
        if re.match(rf"(?:{alt})", token):
            return i
    return None


def _days_in(text):
    return [i for i in (_day_index(m.group(0)) for m in re.finditer(rf"(?<!\w){ANY_DAY}", text)) if i is not None]


# --- frequency ------------------------------------------------------------------------------------------------------
W = r"(?<!\w)"           # word start (works for Cyrillic too)
E = r"(?!\w)"            # word end
FREQUENCY = [
    # bi-weekly first: "every other Saturday", "раз в две недели", "cada dos semanas"
    ("bi-weekly", rf"{W}every (other|second) ({ANY_DAY}|week){E}|{W}every (two|2) weeks{E}|{W}bi-?weekly{E}|"
                  rf"{W}fortnightly{E}|{W}(раз в|каждые) (две|2) недел\w*|{W}раз в две недели|"
                  rf"{W}cada (dos|2) semanas{E}|{W}cada quince dias{E}"),
    ("times", rf"{W}{NUM} times? (a|per|each) week{E}|{W}twice (a|per) week{E}|"
              rf"{W}{NUM} раза? в неделю{E}|{W}{NUM} (veces|vez) (por|a la|a|cada) semana{E}"),
    ("workdays", rf"{W}(on |every )?week ?days{E}|{W}every weekday{E}|{W}по будням{E}|{W}в будни{E}|"
                 rf"{W}каждыи будни\w*|{W}entre semana{E}|{W}de lunes a viernes{E}"),
    ("weekends", rf"{W}(on |every |at )?(the )?weekends?{E}|{W}(каждые |по |на )выходн\w*|"
                 rf"{W}(cada |todos los |los )?fin(es)? de semana{E}"),
    ("days", rf"{W}(every|each) {ANY_DAY}(\s*(,|and|&|or)\s*(on )?{ANY_DAY})*|"
             rf"{W}on (?=\w+s\b){ANY_DAY}(\s*(,|and|&|or)\s*(on )?{ANY_DAY})*|"
             rf"{W}(каждыи|каждую|каждое|по) {ANY_DAY}(\s*(,|и)\s*{ANY_DAY})*|"
             rf"{W}(cada|todos los|los) {ANY_DAY}(\s*(,|y)\s*{ANY_DAY})*"),
    ("daily", rf"{W}(every|each) (day|morning|evening|night|afternoon){E}|{W}daily{E}|{W}nightly{E}|{W}everyday{E}|"
              rf"{W}каждыи (день|вечер){E}|{W}каждое утро{E}|{W}каждую ночь{E}|{W}ежедневн\w*|"
              rf"{W}(todos los dias|cada dia|a diario|diariamente|cada (manana|tarde|noche)|"
              rf"todas las (mananas|tardes|noches)){E}"),
    ("weekly", rf"{W}(every|each) week{E}|{W}weekly{E}|{W}once (a|per) week{E}|{W}каждую неделю{E}|"
               rf"{W}еженедельн\w*|{W}раз в неделю{E}|{W}(cada semana|todas las semanas|semanalmente|"
               rf"una vez (por|a la|a) semana){E}"),
    ("monthly", rf"{W}(every|each) month{E}|{W}monthly{E}|{W}once a month{E}|{W}of (each|every) month{E}|"
                rf"{W}каждыи месяц{E}|{W}ежемесячн\w*|{W}раз в месяц{E}|{W}каждого месяца{E}|"
                rf"{W}(cada mes|todos los meses|mensualmente|una vez al mes|de cada mes){E}"),
    ("yearly", rf"{W}(every|each) year{E}|{W}yearly{E}|{W}annually{E}|{W}once a year{E}|{W}каждыи год{E}|"
               rf"{W}ежегодн\w*|{W}раз в год{E}|{W}(cada ano|todos los anos|anualmente|una vez al ano){E}"),
]
ONE_DAY = rf"{W}(on|this|next) {ANY_DAY}|{W}(в|во) {ANY_DAY}|{W}el {ANY_DAY}"      # a one-off "on Friday"

# --- start ----------------------------------------------------------------------------------------------------------
START = [
    ("next_week", rf"{W}(starting|from|beginning) next week{E}|{W}со? следующеи недели{E}|"
                  rf"{W}(a partir de|desde) la (semana que viene|proxima semana){E}"),
    ("tomorrow", rf"{W}(starting|from|beginning) tomorrow{E}|{W}с завтрашнего дня{E}|{W}с завтра{E}|"
                 rf"{W}(a partir de|desde) manana{E}"),
    ("today", rf"{W}(starting|from) today{E}|{W}с сегодняшнего дня{E}|{W}(a partir de|desde) hoy{E}"),
    ("from_day", rf"{W}(starting|from|beginning) (on )?{ANY_DAY}|{W}со? {ANY_DAY}|"
                 rf"{W}(a partir del|desde el) {ANY_DAY}"),
    ("tomorrow", rf"{W}tomorrow{E}|{W}завтра{E}|{W}(?<!la )(?<!cada )(?<!por la )(?<!de la )manana{E}"),
    ("today", rf"{W}today{E}|{W}сегодня{E}|{W}hoy{E}"),
]

# --- time -----------------------------------------------------------------------------------------------------------
KEEP_TIME_WORDS = rf"{W}(after|before|by|until|после|до|despues de|antes de)\s*(las )?$"
TIME = [
    ("noon", rf"{W}(at )?noon{E}|{W}(at )?midday{E}|{W}в полдень{E}|{W}al mediodia{E}"),
    ("ampm", rf"{W}(at )?(\d{{1,2}})(?::(\d{{2}}))?\s*(am|pm|a\.m\.|p\.m\.)(?!\w)"),
    ("ru", rf"{W}в (\d{{1,2}})(?::(\d{{2}}))?( (утра|вечера|дня|ночи))?{E}|{W}(\d{{1,2}})(?::(\d{{2}}))? (утра|вечера|ночи){E}"),
    ("es", rf"{W}a las? (\d{{1,2}})(?::(\d{{2}}))?( de la (manana|tarde|noche))?{E}|"
           rf"{W}(\d{{1,2}})(?::(\d{{2}}))? de la (manana|tarde|noche){E}"),
    ("clock", rf"{W}(at )?(\d{{1,2}}):(\d{{2}}){E}"),
    ("at", rf"{W}at (\d{{1,2}}){E}"),
]
EVENING = re.compile(r"evening|night|вечер|ночь|tarde|noche")
MORNING = re.compile(r"morning|утр|manana")
LEFTOVER = re.compile(r"^(and|at|on|in|from|every|each|the|и|в|во|по|с|со|a|al|el|los|las|la|de|desde|cada|y)\s+|"
                      r"\s+(and|at|on|in|from|every|each|the|и|в|во|по|с|со|a|al|el|los|las|la|de|desde|cada|y)$",
                      re.I)


@dataclass
class Parsed:
    summary: str = ""
    repeat_rule: str | None = None
    weekdays: list = field(default_factory=list)
    times_per_week: int | None = None
    time: str | None = None
    start: dt.date | None = None
    confidence: dict = field(default_factory=dict)


def _hhmm(hour, minute, part=None, context=""):
    hour, minute = int(hour), int(minute or 0)
    if part in ("pm", "p.m.", "вечера", "tarde", "noche") and hour < 12:
        hour += 12
    if part in ("дня",) and hour < 7:
        hour += 12
    if part in ("ночи",) and hour == 12:
        hour = 0
    if part in ("am", "a.m.", "утра", "manana") and hour == 12:
        hour = 0
    if part is None and hour < 12 and EVENING.search(context) and not MORNING.search(context) and hour >= 5:
        hour += 12
    if hour > 23 or minute > 59:
        return None
    return f"{hour:02d}:{minute:02d}"


def _time(norm, context=None):
    """(time, confidence, span, keep_words) or None. `context`: the whole sentence (a part of the day said before it
    was taken as the frequency, "every evening at 7", still means 19:00)."""
    context = context or norm
    for kind, pattern in TIME:
        m = re.search(pattern, norm)
        if not m:
            continue
        if kind == "noon":
            value, conf = "12:00", 1.0
        elif kind == "ampm":
            value, conf = _hhmm(m.group(2), m.group(3), m.group(4)), 1.0
        elif kind == "ru":
            hour, minute, part = (m.group(1), m.group(2), m.group(4)) if m.group(1) else (m.group(5), m.group(6), m.group(7))
            value = _hhmm(hour, minute, part, context)
            conf = 1.0 if part or minute or int(hour) > 12 else AMBIGUOUS_HOUR
        elif kind == "es":
            hour, minute, part = (m.group(1), m.group(2), m.group(4)) if m.group(1) else (m.group(5), m.group(6), m.group(7))
            value = _hhmm(hour, minute, part, context)
            conf = 1.0 if part or minute or int(hour) > 12 else AMBIGUOUS_HOUR
        elif kind == "clock":
            value, conf = _hhmm(m.group(2), m.group(3)), 1.0
        else:
            value = _hhmm(m.group(1), 0, None, context)
            conf = AMBIGUOUS_HOUR
        if value:
            keep = bool(re.search(KEEP_TIME_WORDS, norm[:m.start()]))
            return value, conf, m.span(), keep
    return None


def _next(today, weekday, strictly_after=False):
    ahead = (weekday - today.weekday()) % 7
    if ahead == 0 and strictly_after:
        ahead = 7
    return today + dt.timedelta(days=ahead)


def spread(n, rates=None):
    """`n` weekdays for "n times a week": the user's best weekdays when `rates` (done rate per weekday 0–6) has them,
    kept apart where possible; else SPREAD."""
    n = max(1, min(7, n))
    if not rates or len([r for r in rates if r is not None]) < 7:
        return list(SPREAD[n])
    order = sorted(range(7), key=lambda d: (-rates[d], d))
    chosen = []
    for day in order:                                   # best first, skipping a neighbour of a day already chosen
        if len(chosen) < n and all(abs(day - c) not in (1, 6) for c in chosen):
            chosen.append(day)
    for day in order:                                   # then fill up
        if len(chosen) < n and day not in chosen:
            chosen.append(day)
    return sorted(chosen)


class _Text:
    """The normalised sentence; matched parts are blanked (so later rules don't see them) and remembered (so the
    summary leaves them out)."""

    def __init__(self, original):
        self.norm = self.full = normalize(original)
        self.cut = []

    def take(self, m, keep=False):
        if not keep:
            self.cut.append(m.span())
        self.norm = self.norm[:m.start()] + " " * (m.end() - m.start()) + self.norm[m.end():]


def _parse_start(text, today, out):
    for kind, pattern in START:
        m = re.search(pattern, text.norm)
        if not m:
            continue
        if kind == "from_day":
            days = _days_in(m.group(0))
            if not days:
                continue
            out.start = _next(today, days[0])
        else:
            out.start = {"next_week": _next(today, 0, strictly_after=True), "tomorrow": today + dt.timedelta(days=1),
                         "today": today}[kind]
        out.confidence["start"] = 1.0
        text.take(m)
        return


def _times_per_week(span):
    if re.search(r"twice", span):
        return 2
    number = re.search(NUM, span)
    token = number.group(1) if number else ""
    return int(token) if token.isdigit() else NUMBERS.get(token, 2)


def _parse_frequency(text, out, weekday_rates):
    for kind, pattern in FREQUENCY:
        m = re.search(pattern, text.norm)
        if not m:
            continue
        span = m.group(0)
        out.repeat_rule = "bi-weekly" if kind == "bi-weekly" else (
            "weekly" if kind in ("times", "workdays", "weekends", "days") else kind)
        if kind == "times":
            n = _times_per_week(span)
            if n > 1:                                   # "once a week" is just weekly
                out.times_per_week, out.weekdays = n, spread(n, weekday_rates)
        elif kind in ("workdays", "weekends"):
            out.weekdays = [0, 1, 2, 3, 4] if kind == "workdays" else [5, 6]
        elif kind in ("days", "bi-weekly"):
            out.weekdays = sorted(set(_days_in(span)))
        out.confidence["repeat_rule"] = 1.0
        text.take(m)
        return


def _parse_days(text, today, out):
    """Weekdays after a rule that had none ("every other week on Saturdays"), or a one-off "on Friday"."""
    if out.repeat_rule in ("bi-weekly", "weekly") and not out.weekdays and not out.times_per_week:
        m = re.search(rf"{W}(on|по|los) {ANY_DAY}(\s*(,|and|и|y)\s*{ANY_DAY})*", text.norm)
        if m:
            out.weekdays = sorted(set(_days_in(m.group(0))))
            text.take(m)
    if out.repeat_rule is None:
        m = re.search(ONE_DAY, text.norm)
        if m and _days_in(m.group(0)):
            out.weekdays = [_days_in(m.group(0))[0]]
            if out.start is None:
                out.start = _next(today, out.weekdays[0])
                out.confidence["start"] = 1.0
            text.take(m)
    if out.weekdays:
        out.confidence["weekdays"] = 1.0
        if out.start is not None and out.repeat_rule:          # "from next week, every Tuesday" → that Tuesday
            out.start = min(_next(out.start, d) for d in out.weekdays)


def parse(text, today, weekday_rates=None):
    """The draft for `text` on the user's local `today`. `weekday_rates`: done rate per weekday (rhythm) to place
    "N times a week"."""
    original = " ".join(str(text or "").split())
    sentence = _Text(original)
    out = Parsed()
    _parse_start(sentence, today, out)
    _parse_frequency(sentence, out, weekday_rates)
    _parse_days(sentence, today, out)
    found = _time(sentence.norm, sentence.full)
    if found:
        out.time, out.confidence["time"], span, keep = found
        if not keep:
            sentence.cut.append(span)
    out.summary = _summary(original, sentence.cut)
    if out.summary:
        out.confidence["summary"] = 1.0
    return out


def _summary(original, spans):
    chars = list(original)
    for start, end in spans:
        for i in range(start, end):
            chars[i] = "\x00"
    text = re.sub(r"\x00+", " | ", "".join(chars))
    parts = [p.strip(" ,.;:-—") for p in text.split("|")]
    parts = [p for p in parts if p]
    text = " ".join(parts)
    for _ in range(3):
        text = LEFTOVER.sub("", text.strip(" ,.;:-—")).strip()
    text = re.sub(r"\s+", " ", text).strip(" ,.;:-—")
    return (text[:1].upper() + text[1:])[:MAX_SUMMARY] if text else ""


# --- goal ---------------------------------------------------------------------------------------------------------
# Light stemming for the goal pick: English as I-03.08, Russian and Spanish endings stripped (longest first).
RU_ENDINGS = sorted("""ешься ется ются ться ать ять ить еть уть ость ами ями ого его ому ему ыми ими ой ей ую юю ая яя
    ое ее ые ие ых их ом ем ам ям ах ях ов ев ия ие ий ка ки ку ок ть у ю а я ы и е о ь""".split(), key=len, reverse=True)
ES_ENDINGS = sorted("""aciones iciones amiento imiento mente ación ición ando iendo ados idos adas idas ar er ir
    es as os a o e s""".split(), key=len, reverse=True)
STOP = set(_STOP) | set("""los las del una uno con para por sin que mis tus sus nuevo nueva cada todos todas
    для при без как это мои свои новые каждый каждую раз после перед""".split())
TOKEN = re.compile(r"[^\W\d_]+")
MIN_STEM = 3


def _stem(word):
    if re.search(r"[а-я]", word):
        endings = RU_ENDINGS
    elif re.search(r"[a-z]", word):
        word = _stem_en(word)
        endings = ES_ENDINGS
    else:
        return word
    for ending in endings:
        if word.endswith(ending) and len(word) - len(ending) >= MIN_STEM:
            return word[: -len(ending)]
    return word


def words(text):
    """Normalised, stemmed content words of `text` (en / ru / es)."""
    return {_stem(w) for w in TOKEN.findall(normalize(str(text or ""))) if len(w) >= 3 and w not in STOP}


TOPIC_WEIGHT = 4.0        # a perfect topic match counts like two title words (grid on the labelled set)
TOPIC_MIN = 0.35          # below this, topics alone don't pick a goal
TIE = 0.1                 # top two closer than this: the user chooses
PREFIX = 5                # unknown words borrow the topics of catalogue words with the same first letters
CACHE_SECONDS = 3600


def _iter_texts(doc, fields):
    for texts in (doc.get("i18n") or {}).values():
        for name in fields:
            value = texts.get(name)
            yield from (value if isinstance(value, list) else [value] if value else [])


class Topics:
    """Word → weighted value keys, from the suggestion catalogue (values, goals, actions; all languages). Words used
    by many values weigh less (idf)."""

    def __init__(self, values, goals, actions):
        counts = defaultdict(Counter)
        goal_keys = {}
        for value in values:
            key = value.get("id") or value.get("_id")
            for text in _iter_texts(value, ("title", "description", "keywords")):
                for w in words(text):
                    counts[w][key] += 2
        for goal in goals:
            keys = goal.get("value_keys") or []
            goal_keys[goal.get("id") or goal.get("_id")] = keys
            for text in _iter_texts(goal, ("title",)):
                for w in words(text):
                    for key in keys:
                        counts[w][key] += 1
        for action in actions:
            keys = {k for gid in action.get("goal_template_ids") or [] for k in goal_keys.get(gid, [])}
            for text in _iter_texts(action, ("summary",)):
                for w in words(text):
                    for key in keys:
                        counts[w][key] += 1
        n_keys = max(1, len({k for c in counts.values() for k in c}))
        self.vectors = {}
        for w, c in counts.items():
            idf = math.log(1 + n_keys / len(c))
            total = sum(c.values())
            self.vectors[w] = {k: idf * v / total for k, v in c.items()}
        self.by_prefix = defaultdict(list)
        for w in self.vectors:
            if len(w) >= PREFIX:
                self.by_prefix[w[:PREFIX]].append(w)

    def of(self, text):
        out = Counter()
        for w in words(text):
            if w in self.vectors:
                out.update(self.vectors[w])
            elif len(w) >= PREFIX and self.by_prefix.get(w[:PREFIX]):
                near = self.by_prefix[w[:PREFIX]]
                for other in near:
                    out.update({k: v / len(near) for k, v in self.vectors[other].items()})
        return out

    @staticmethod
    def cosine(a, b):
        dot = sum(v * b.get(k, 0.0) for k, v in a.items())
        norm = math.sqrt(sum(v * v for v in a.values())) * math.sqrt(sum(v * v for v in b.values()))
        return dot / norm if norm else 0.0


_topics = {"at": 0.0, "index": None}


def topics_from_db(db):
    """The catalogue's Topics, rebuilt at most hourly (None when the catalogue is empty)."""
    if _topics["index"] is None or time.monotonic() - _topics["at"] > CACHE_SECONDS:
        values = list(db.value_templates.find({"active": {"$ne": False}}, {"i18n": 1}))
        goals = list(db.goal_templates.find({"active": {"$ne": False}}, {"i18n": 1, "value_keys": 1}))
        actions = list(db.action_templates.find({"active": {"$ne": False}}, {"i18n": 1, "goal_template_ids": 1}))
        _topics.update(at=time.monotonic(), index=Topics(values, goals, actions) if values else None)
    return _topics["index"]


def pick_goal(summary, goals, topics=None):
    """`goals`: [{"id", "title", "value_title", "actions": [summaries]}]. Returns (goal_id or None, [tied ids],
    confidence). Title words count double, the value's and the goal's actions' words once, plus the topic
    similarity (× TOPIC_WEIGHT) when the catalogue is there."""
    mine = words(summary)
    if not mine:
        return None, [], 0.0
    mine_topics = topics.of(summary) if topics else None
    scored = []
    for goal in goals:
        words_score = (2 * _overlap(mine, words(goal.get("title")))
                       + _overlap(mine, words(goal.get("value_title")))
                       + max((_overlap(mine, words(a)) for a in goal.get("actions") or []), default=0))
        topic = 0.0
        if mine_topics:
            text = " ".join([goal.get("title") or "", goal.get("value_title") or "", *(goal.get("actions") or [])])
            topic = Topics.cosine(mine_topics, topics.of(text))
        if words_score == 0 and topic < TOPIC_MIN:
            continue
        scored.append((words_score + TOPIC_WEIGHT * topic, goal["id"]))
    scored.sort(key=lambda s: -s[0])
    if not scored:
        return None, [], 0.0
    tied = [gid for score, gid in scored if scored[0][0] - score < TIE]
    if len(tied) > 1:
        return None, tied, 0.0
    runner_up = scored[1][0] if len(scored) > 1 else 0.0
    return scored[0][1], [], round(min(1.0, 0.5 + 0.25 * (scored[0][0] - runner_up)), 2)
