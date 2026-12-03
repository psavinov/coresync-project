"""Compare keyword and embedding mapping of custom values on the labelled sample (I-03.18 step 3).

    python backend/scripts/eval_custom_value_mapping.py [--model-dir DIR] [--sample FILE] [--misses]

Needs the worker's packages (`pip install -r backend/requirements-embeddings.txt`) and the model files
(`python backend/scripts/fetch_embeddings_model.py DIR`). Reads the content tree, not the database.
A mapping is a hit when any of its top-3 keys is an expected one; top-1 counts only the first key.
"""
import argparse
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from suggestions import embeddings  # noqa: E402
from suggestions.content import load_tree  # noqa: E402
from suggestions.personal import map_custom_value  # noqa: E402

SAMPLE = ROOT / "test" / "data" / "custom_value_mapping_sample.yaml"


def templates_from_content():
    raw = load_tree()
    values = [{"_id": v["id"], "i18n": v["i18n"]} for v in raw["values"]]
    goals = [{"_id": g["id"], "value_keys": g["value_keys"], "i18n": g["i18n"]} for g in raw["goals"]]
    return values, goals


def score(rows):
    n = len(rows) or 1
    return sum(r[0] for r in rows) / n, sum(r[1] for r in rows) / n


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--model-dir", default=embeddings.MODEL_DIR)
    parser.add_argument("--sample", default=str(SAMPLE))
    parser.add_argument("--misses", action="store_true", help="list the titles embeddings got wrong")
    args = parser.parse_args(argv)

    sample = yaml.safe_load(Path(args.sample).read_text(encoding="utf-8"))
    values, goals = templates_from_content()
    embedder = embeddings.Embedder(args.model_dir)
    goal_titles = embeddings.goal_titles_by_value(goals)
    for doc in values:
        titles = list(dict.fromkeys(goal_titles.get(doc["_id"], ())))
        doc["embedding"] = {"vectors": embedder.encode(embeddings.template_texts(doc)),
                            "goal_vectors": embedder.encode(titles) if titles else []}
    query_vectors = embedder.encode([row["title"] for row in sample])

    results = {"keywords": {}, "embeddings": {}, "combined": {}}
    misses = []
    for row, vector in zip(sample, query_vectors):
        expect = set(row["expect"])
        kw = map_custom_value(row["title"], values, goals)
        emb = [k for k, _ in embeddings.nearest(vector, values)]
        combined = emb or kw      # what the API serves: embeddings when they match, keywords otherwise
        for name, keys in (("keywords", kw), ("embeddings", emb), ("combined", combined)):
            hit1 = bool(keys) and keys[0] in expect
            hit3 = bool(set(keys[:3]) & expect)
            results[name].setdefault(row["lang"], []).append((hit1, hit3))
            results[name].setdefault("all", []).append((hit1, hit3))
        if not set(emb[:3]) & expect:
            misses.append(f"  {row['lang']} {row['title']!r}: got {emb or '—'}, want {sorted(expect)}")

    langs = sorted({row["lang"] for row in sample}) + ["all"]
    print(f"{len(sample)} titles · model {embeddings.MODEL_ID}")
    print(f"{'method':<11}" + "".join(f"{lang + ' top-1':>11}{lang + ' top-3':>11}" for lang in langs))
    for name, by_lang in results.items():
        cells = "".join(f"{score(by_lang[lang])[0]:>11.0%}{score(by_lang[lang])[1]:>11.0%}" for lang in langs)
        print(f"{name:<11}{cells}")
    if args.misses and misses:
        print("embedding misses:\n" + "\n".join(misses))
    return 0


if __name__ == "__main__":
    sys.exit(main())
