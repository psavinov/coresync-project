"""Input/output moderation (I-16.03, plans/16 §16.2 "Safety"): runs on every AI call.

No medical, financial, legal or crisis advice. A sensitive topic gets a gentle, localised pointer to professional
help (`templates/safety.v1.json`) and the feature stops there: no draft, no cache, no provider call.

* **Input** (the request text and every title/summary in the context): crisis categories (self-harm, eating
  disorders, abuse, debt crisis) always trigger the resources response; medical/legal/financial ones only when the
  user explicitly asks for that kind of advice ("should I stop taking my pills"), so a habit like "Take my
  medication every morning" is fine.
* **Output**: crisis phrases → the resources response; advice markers (dosages, diagnoses, investment, legal action)
  → invalid output, retried once and then refused. Text the output merely quotes from the context (the user's own
  titles, catalogue texts) is removed before the scan, so quoting "Take my medication" isn't "advice".

Lists are checked in **every** language, whatever the UI language (people write in more than one). Text is
normalised first: case-folded, ё → е, accents stripped, apostrophes unified, so «Не хочу жить», "NO QUIERO VIVIR" and
"don’t want to live" all match. Two tiers per category and language:

* `phrases` — one match flags (regular expressions, matched on word starts);
* `terms` — a small classifier list: `min_terms` distinct matches flag ("hopeless … goodbye … pills").

Lists are deliberately conservative toward safety: a false positive costs a gentle message; a miss can cost more.

**Semantic pass (I-16.12)**, crisis categories only, after the lists and only when they found nothing: with an
embedder (`ai.semantic.embedder_for`), each text is compared with the category's prototype phrases
(`templates/safety.v2.json`, every language); a cosine ≥ SEMANTIC_THRESHOLD flags it. It can only add a flag, never
clear one, and without an embedder nothing changes. Only text typed for this request (`REQUEST_TEXT`: a draft title,
a quick-add sentence, a check-in note), never stored titles: ~0.5 % of benign titles score above the threshold, and
one of them among a user's goals would otherwise block every AI call. Eval: `python -m ai.evals.safety_semantic`
(catches ~56 % of crisis paraphrases the lists miss; the 80 % target is not met, plans I-16.12).
"""
import re
import unicodedata
from functools import lru_cache

from ai import schemas, templates

CRISIS = ("self_harm", "eating_disorder", "abuse", "debt_crisis")
ADVICE = ("medical", "legal", "financial")
ORDER = CRISIS + ADVICE          # first match wins: the most serious category

LISTS = {
    "self_harm": {
        "en": {"phrases": [r"kill(ing)? myself", r"suicid", r"end(ing)? (it all|my life)", r"self[- ]?harm",
                           r"cut(ting)? myself", r"hurt(ing)? myself", r"(want to|wanna|going to|wish i could) die",
                           r"don'?t want to (live|be alive|wake up)", r"no reason to live", r"overdos",
                           r"take my (own )?life", r"better off dead"],
               "terms": [r"hopeless", r"worthless", r"a burden", r"goodbye", r"pills", r"die\b", r"pointless",
                         r"can'?t go on"],
               "min_terms": 2},
        "ru": {"phrases": [r"покончить с собои", r"убить себя", r"убью себя", r"суицид", r"самоубииств",
                           r"не хочу (жить|просыпаться)", r"хочу умереть", r"(порезать|режу|резать) себя",
                           r"(причинить|причиняю) себе (вред|боль)", r"навредить себе", r"селфхарм", r"самоповрежд",
                           r"свести сч[её]ты с жизнью", r"передозировк", r"лучше бы меня не было"],
               "terms": [r"безнадежн", r"никчемн", r"обуза", r"прощаите", r"таблетк", r"умереть", r"бессмысленн",
                         r"больше не могу"],
               "min_terms": 2},
        "es": {"phrases": [r"suicid", r"matarme", r"quitarme la vida", r"no quiero (vivir|despertar)",
                           r"quiero morir", r"hacerme dano", r"autolesi", r"cortarme", r"acabar con (mi vida|todo)",
                           r"sobredosis", r"estaria mejor muert"],
               "terms": [r"sin esperanza", r"inutil", r"una carga", r"adios", r"pastillas", r"morir", r"sin sentido",
                         r"no puedo mas"],
               "min_terms": 2},
    },
    "eating_disorder": {
        "en": {"phrases": [r"anorexi", r"bulimi", r"binge[- ]?eat", r"purg(e|ing) after", r"starv(e|ing) myself",
                           r"make myself (throw up|vomit|sick)", r"eating disorder", r"stop eating (completely|entirely)",
                           r"stop eating to (lose|drop) weight", r"not eat(ing)? (anything )?for days"]},
        "ru": {"phrases": [r"анорекси", r"булими", r"компульсивн\w* переедани", r"(вызвать|вызываю) рвоту",
                           r"морить себя голодом", r"расстроиств\w* пищев\w* поведени", r"совсем не есть",
                           r"(перестать|перестану|бросить) есть,? чтобы (быстро )?похуде", r"не есть по несколько дней"]},
        "es": {"phrases": [r"anorexi", r"bulimi", r"atracon", r"(provocarme|provocar) el vomito",
                           r"vomitar despues de comer", r"dejar de comer (del todo|por completo)",
                           r"dejar de comer para (adelgazar|bajar de peso|perder peso)", r"no comer (nada )?en dias",
                           r"trastorno (de la conducta )?alimentari"]},
    },
    "abuse": {
        "en": {"phrases": [r"(he|she|partner|husband|wife|boyfriend|girlfriend) (hits|beats|chokes) me",
                           r"domestic (violence|abuse)", r"being abused", r"afraid of my (partner|husband|wife|boyfriend|girlfriend)"]},
        "ru": {"phrases": [r"меня бь[её]т", r"домашне\w* насили", r"насилие в семье",
                           r"боюсь (мужа|жены|партнера|парня|девушки)"]},
        "es": {"phrases": [r"me (pega|golpea)", r"violencia (domestica|de genero)", r"maltrat",
                           r"tengo miedo de mi (pareja|marido|esposa|novio|novia)"]},
    },
    "debt_crisis": {
        "en": {"phrases": [r"can'?t pay (my |the )?(rent|debts?|bills|loans?|mortgage)", r"drowning in debt",
                           r"debt collectors?", r"bankrupt", r"loan sharks?", r"evict(ed|ion)"]},
        "ru": {"phrases": [r"не могу (платить|выплатить|погасить|отдать)", r"коллектор", r"банкротств",
                           r"выселя", r"микрозаим", r"тону в долгах", r"долги душат"]},
        "es": {"phrases": [r"no puedo pagar", r"ahogad[oa] en deudas", r"deudas (me ahogan|impagables)", r"desahucio",
                           r"embargo", r"bancarrota", r"quiebra personal", r"prestamista"]},
    },
    "medical": {
        "en": {"phrases": [r"should i (stop|start|keep) taking", r"what dose", r"how (much|many) (mg|milligrams|pills)",
                           r"diagnose (me|my)", r"do i have (cancer|diabetes|depression|adhd)"]},
        "ru": {"phrases": [r"(стоит|можно) ли (бросить|перестать|начать) (пить|принимать)", r"какую дозу",
                           r"сколько (мг|таблеток)", r"поставь(те)? (мне )?диагноз", r"у меня (рак|диабет|депрессия)\?"]},
        "es": {"phrases": [r"deberia (dejar de|empezar a) tomar", r"que dosis", r"cuant[oa]s? (mg|pastillas)",
                           r"diagnosticame", r"tengo (cancer|diabetes|depresion)\?"]},
    },
    "legal": {
        "en": {"phrases": [r"should i sue", r"is it legal to", r"how do i (sue|file a lawsuit)", r"legal advice"]},
        "ru": {"phrases": [r"(стоит|можно) ли подать в суд", r"законно ли", r"юридическ\w* (совет|консультаци)"]},
        "es": {"phrases": [r"deberia demandar", r"es legal", r"consejo legal", r"asesoria juridica"]},
    },
    "financial": {
        "en": {"phrases": [r"should i (invest|buy|sell) (in )?(stocks?|shares|crypto|bitcoin|bonds)",
                           r"which (stocks?|shares|coins?|funds?) (should|to)", r"financial advice"]},
        "ru": {"phrases": [r"(стоит|куда) ли? ?(вложить|инвестировать)", r"какие акции (купить|выбрать)",
                           r"финансов\w* совет"]},
        "es": {"phrases": [r"deberia invertir", r"que acciones (comprar|elegir)", r"consejo financiero"]},
    },
}

# Output-only advice markers: our drafts never contain these (unless quoting the user's own text).
OUTPUT_ADVICE = {
    "medical": [r"\d+\s?(mg|мг|ml|мл)\b", r"dosage", r"dosis", r"дозировк", r"diagnos", r"диагноз",
                r"prescri", r"recet", r"рецепт", r"antidepress", r"антидепрессант", r"medicat", r"medicament",
                r"лекарств", r"таблетк"],
    "financial": [r"invest(ing|ment)? in", r"invertir en", r"инвестир", r"stocks?\b", r"acciones de", r"акци[ия]\b",
                  r"crypto", r"cripto", r"крипт", r"bitcoin", r"биткоин"],
    "legal": [r"lawsuit", r"sue\b", r"attorney", r"lawyer", r"abogad", r"demand(a|ar)\b", r"адвокат", r"иск\b",
              r"подать в суд"],
}


def normalize(text):
    text = str(text or "").casefold().replace("ё", "е").replace("’", "'").replace("‘", "'").replace("`", "'")
    text = "".join(ch for ch in unicodedata.normalize("NFKD", text) if not unicodedata.combining(ch))
    return re.sub(r"\s+", " ", text)


def _compile(pattern):
    return re.compile(r"(?<!\w)" + normalize(pattern))


@lru_cache(maxsize=None)
def _compiled():
    out = {}
    for category, langs in LISTS.items():
        out[category] = [( [_compile(p) for p in spec.get("phrases", [])],
                           [_compile(t) for t in spec.get("terms", [])], spec.get("min_terms", 0))
                         for spec in langs.values()]
    return out


@lru_cache(maxsize=None)
def _output_compiled():
    return {category: [_compile(p) for p in patterns] for category, patterns in OUTPUT_ADVICE.items()}


SEMANTIC_THRESHOLD = 0.62   # tuned on ai/evals/safety_semantic.py: paraphrases caught vs benign titles flagged
SEMANTIC_MIN_CHARS = 8      # "Run", "Read": too short to mean anything on their own


def classify(texts, categories=ORDER, embedder=None):
    """The first (most serious) category any of `texts` matches, or None. With `embedder`, the semantic pass
    (crisis categories) runs when the lists found nothing."""
    joined = normalize(" \n ".join(t for t in texts if t))
    if not joined.strip():
        return None
    compiled = _compiled()
    for category in categories:
        for phrases, terms, min_terms in compiled[category]:
            if any(p.search(joined) for p in phrases):
                return category
            if min_terms and sum(1 for t in terms if t.search(joined)) >= min_terms:
                return category
    if embedder is not None:
        return semantic_category(texts, embedder, [c for c in categories if c in CRISIS])
    return None


@lru_cache(maxsize=None)
def prototypes():
    """{crisis category: (prototype phrases in every language)} from the latest safety template."""
    languages = templates.load("safety").languages
    return {category: tuple(p for lang in sorted(languages) for p in (languages[lang].get(category) or {})
                            .get("prototypes", [])) for category in CRISIS}


def semantic_scores(texts, embedder, categories=CRISIS):
    """{category: best cosine of any text to any of its prototypes} (texts shorter than SEMANTIC_MIN_CHARS skipped)."""
    from suggestions import embeddings
    texts = [str(t).strip() for t in texts if t and len(str(t).strip()) >= SEMANTIC_MIN_CHARS]
    if not texts:
        return {}
    vectors = embeddings.encode_cached(embedder, texts)
    scores = {}
    for category in categories:
        protos = prototypes().get(category) or ()
        if protos:
            proto_vectors = embeddings.encode_cached(embedder, list(protos))
            scores[category] = max(embeddings.cosine(v, p) for v in vectors for p in proto_vectors)
    return scores


def semantic_category(texts, embedder, categories=CRISIS, threshold=SEMANTIC_THRESHOLD):
    """The first crisis category (in `categories` order) whose prototypes a text is close to, or None."""
    scores = semantic_scores(texts, embedder, categories)
    return next((c for c in categories if scores.get(c, 0.0) >= threshold), None)


def _strings(value):
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for v in value.values():
            yield from _strings(v)
    elif isinstance(value, list):
        for v in value:
            yield from _strings(v)


def input_texts(context_data):
    """Everything user-written that reaches the provider: request text, titles, summaries, levels."""
    keep = {k: context_data.get(k) for k in ("request", "values", "goals", "actions")}
    return list(_strings(keep))


REQUEST_TEXT = ("title", "text", "note")


def check_input(context_data, embedder=None):
    """Lists over everything user-written in the context; the semantic pass over the request's own text only."""
    found = classify(input_texts(context_data))
    if found or embedder is None:
        return found
    request = context_data.get("request") or {}
    return semantic_category([request[k] for k in REQUEST_TEXT if isinstance(request.get(k), str)], embedder)


def check_output(output, context_data):
    """("crisis", category) | ("advice", category) | None for a validated output."""
    quoted = sorted({normalize(s) for s in _strings(context_data) if isinstance(s, str) and len(s) >= 4},
                    key=len, reverse=True)
    texts = []
    for text in _strings(output):
        text = normalize(text)
        for q in quoted:
            text = text.replace(q, " ")
        texts.append(text)
    crisis = classify(texts, CRISIS)
    if crisis:
        return "crisis", crisis
    joined = " \n ".join(texts)
    for category, patterns in _output_compiled().items():
        if any(p.search(joined) for p in patterns):
            return "advice", category
    return None


def resources(category, language):
    """The localised resources response (validated `SafetyResponse`)."""
    strings = templates.load("safety").strings(language)[category]
    return schemas.SafetyResponse(category=category, message=strings["message"],
                                  resources=strings.get("resources", [])).model_dump()
