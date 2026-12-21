"""Goal-sharpening relevance (I-16.12 step 5): does the catalogue goal picked for a vague draft match the label?

    cd backend/src && python -m ai.evals.sharpening [--grid] [--verbose]

Word overlap alone (today's rules) vs the blend with meaning similarity (needs the embeddings model: the API's ONNX
runtime with EMBEDDINGS_RUNTIME=onnx, else the worker's torch). Pool: the value's 10 catalogue goals in the draft's
language. `NONE`: drafts where no goal fits (a pick there is wrong). Exits 1 unless the blend beats words
in every language.
"""
import argparse
import sys

from ai import catalogue, rules
from ai.evals.sharpening_set import NONE, SET
from suggestions import embeddings
from suggestions.content import load_tree
from suggestions.personal import localize_goal


def pools():
    raw = load_tree()
    out = {}
    for doc in raw["goals"]:
        for key in doc["value_keys"]:
            for lang in SET:
                out.setdefault((key, lang), []).append({"id": doc["id"], **{
                    k: v for k, v in localize_goal({"_id": doc["id"], "i18n": doc["i18n"]}, lang).items()
                    if k in ("title", "min", "mid", "max")}})
    return out


def score(embedder, weight=rules.SEMANTIC_WEIGHT, floor=rules.MIN_BLEND, verbose=False, sims=None):
    goals = pools()
    result = {}
    for lang, cases in SET.items():
        words_hit = blend_hit = 0
        for key, draft, expect in cases:
            pool = goals[(key, lang)]
            sim = sims[(lang, draft)] if sims is not None else catalogue.similarity(draft, pool, embedder)
            by_words = rules.pick_catalogue_goal(draft, pool)
            by_blend = rules.pick_catalogue_goal(draft, pool, sim, weight, floor)
            words_hit += bool(by_words) and by_words["id"] in expect
            blend_hit += bool(by_blend) and by_blend["id"] in expect
            if verbose and not (by_blend and by_blend["id"] in expect):
                print(f"  {lang} {draft!r}: got {by_blend and by_blend['id']}, want {sorted(expect)}")
        wrong_words = wrong_blend = 0
        for key, draft in NONE[lang]:
            pool = goals[(key, lang)]
            sim = sims[(lang, draft)] if sims is not None else catalogue.similarity(draft, pool, embedder)
            wrong_words += rules.pick_catalogue_goal(draft, pool) is not None
            picked = rules.pick_catalogue_goal(draft, pool, sim, weight, floor)
            wrong_blend += picked is not None
            if verbose and picked:
                print(f"  {lang} {draft!r}: picked {picked['id']}, want none")
        result[lang] = (round(words_hit / len(cases), 3), round(blend_hit / len(cases), 3), wrong_words, wrong_blend)
    return result


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--grid", action="store_true", help="try other weights and floors")
    parser.add_argument("--verbose", action="store_true")
    args = parser.parse_args(argv)
    embedder = embeddings.get_embedder()
    goals = pools()
    sims = {(lang, draft): catalogue.similarity(draft, goals[(key, lang)], embedder)
            for lang, cases in SET.items() for key, draft, _ in cases}
    sims.update({(lang, draft): catalogue.similarity(draft, goals[(key, lang)], embedder)
                 for lang, cases in NONE.items() for key, draft in cases})
    result = score(embedder, verbose=args.verbose, sims=sims)
    print(f"runtime {embeddings.runtime()} · weight {rules.SEMANTIC_WEIGHT} · floor {rules.MIN_BLEND}")
    for lang, (w, b, ww, wb) in result.items():
        print(f"{lang}: words top-1 {w:.3f} → blend {b:.3f} ({len(SET[lang])} drafts); "
              f"a pick where none fits {ww} → {wb} of {len(NONE[lang])}")
    if args.grid:
        for weight in (0.5, 0.6, 0.7, 0.8, 0.9, 1.0):
            for floor in (0.3, 0.4, 0.45, 0.5):
                r = score(embedder, weight, floor, sims=sims)
                print(f"  weight {weight} floor {floor}: "
                      + " ".join(f"{lang} {b:.3f}/{wb}" for lang, (_, b, _, wb) in r.items()))
    return 0 if all(b > w for w, b, _, _ in result.values()) else 1


if __name__ == "__main__":
    sys.exit(main())
