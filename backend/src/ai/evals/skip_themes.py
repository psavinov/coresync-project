"""Theme eval (I-16.15): `python -m ai.evals.skip_themes [--loo] [--min-accuracy 0.75]`.

Scores `infer` on the unseen set `ai/evals/skip_notes.py` per language: accuracy (the theme, or unclassified for a
note with no theme), wrong labels and unclassified notes. Uses the sentence model when it is installed (worker image),
else the lexicon alone (then only the wrong-label rate means much). `--loo`: leave-one-out on the example bank (embeddings only), to
choose EMBED_TOP / EMBED_MIN / EMBED_MARGIN without looking at the test set.
"""
import argparse
import itertools

from ai import themes
from ai.evals.skip_notes import TEST


def embedder_or_none():
    try:
        from suggestions import embeddings
        return embeddings.get_embedder()
    except (ImportError, OSError):
        return None


def score(notes, classify):
    ok = wrong = unclassified = 0
    misses = []
    for text, label in notes:
        got = classify(text)
        theme = got[0] if got else None
        if theme == label:
            ok += 1
            continue
        misses.append((text, label, theme))
        if theme is None:
            unclassified += 1
        else:
            wrong += 1
    return {"n": len(notes), "accuracy": round(ok / len(notes), 3), "wrong": wrong, "unclassified": unclassified,
            "misses": misses}


def evaluate(embedder=None):
    return {lang: score(notes, lambda text: themes.infer(text, embedder)) for lang, notes in sorted(TEST.items())}


def leave_one_out(embedder):
    """Embeddings only (the lexicon was written from the bank): each example classified by the others."""
    from ai.theme_examples import EXAMPLES, MORE
    bank = [(text, theme or themes.NO_THEME) for b in (EXAMPLES, MORE) for notes in b.values() for text, theme in notes]
    vectors = embedder.encode([text for text, _ in bank])
    sims = [[themes._cosine(a, b) for b in vectors] for a in vectors]          # encode once, then pure arithmetic
    rows = []
    for top, low, margin in itertools.product((1, 2, 3, 5), (0.4, 0.45, 0.5, 0.55, 0.6), (0.0, 0.02, 0.04, 0.08)):
        ok = wrong = 0
        for i, (_, label) in enumerate(bank):
            scores = {}
            for j, (_, theme) in enumerate(bank):
                if j != i:
                    scores.setdefault(theme, []).append(sims[i][j])
            ranked = sorted(((sum(sorted(v, reverse=True)[:top]) / min(top, len(v)), k) for k, v in scores.items()),
                            reverse=True)
            (score, theme), (runner_up, _) = ranked[0], ranked[1]
            got = None if theme == themes.NO_THEME or score < low or score - runner_up < margin else theme
            want = None if label == themes.NO_THEME else label
            ok += got == want
            wrong += got is not None and got != want
        rows.append((round(ok / len(bank), 3), -wrong, top, low, margin))
    for acc, wrong, top, low, margin in sorted(rows, reverse=True)[:10]:
        print(f"top {top} min {low} margin {margin}: accuracy {acc}, wrong {-wrong}/{len(bank)}")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--loo", action="store_true")
    parser.add_argument("--min-accuracy", type=float, default=0.75)
    args = parser.parse_args(argv)
    embedder = embedder_or_none()
    if args.loo:
        if embedder is None:
            print("--loo needs the sentence model")
            return 2
        leave_one_out(embedder)
        return 0
    results = evaluate(embedder)
    print("with the sentence model" if embedder else "lexicon only (no sentence model here)")
    for lang, r in results.items():
        print(f"{lang}: accuracy {r['accuracy']} ({r['n']} notes), wrong {r['wrong']}, unclassified {r['unclassified']}")
        for miss in r["misses"]:
            print("   ", miss)
    if embedder is None:
        return 0
    return 0 if all(r["accuracy"] >= args.min_accuracy for r in results.values()) else 1


if __name__ == "__main__":
    raise SystemExit(main())
