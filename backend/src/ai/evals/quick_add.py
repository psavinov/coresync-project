"""Quick-add eval (I-16.16): `python -m ai.evals.quick_add [--set SET|HELD_OUT] [--verbose]`.

Per language: frequency (rule, named weekdays, "N times a week") and time both right (target ≥ 90 %), start right
where the sentence says when, and goal top-1 where a goal fits (target ≥ 75 %) plus wrong picks where none fits.
"""
import argparse

from ai import quickadd
from ai.evals import quick_add_set as data


def goals_for(lang):
    return [{"id": key, "title": title, "value_title": value, "actions": actions}
            for key, (title, value, actions) in data.GOALS[lang].items()]


_TOPICS = {}


def catalogue_topics():
    """Topics from the catalogue files in the repo (the API reads the same data from the database)."""
    if "index" not in _TOPICS:
        from suggestions import content
        tree = content.load_tree()
        _TOPICS["index"] = quickadd.Topics(tree["values"], tree["goals"], tree["actions"])
    return _TOPICS["index"]


def check(text, want, lang):
    got = quickadd.parse(text, data.TODAY)
    freq = got.repeat_rule == want["f"]
    if want["d"] is not None:
        freq = freq and tuple(got.weekdays) == want["d"]
    if want["n"] is not None:
        freq = freq and got.times_per_week == want["n"] and len(got.weekdays) == want["n"]
    time = got.time == want["t"]
    start = None if want["s"] is None else got.start == data.TODAY + __import__("datetime").timedelta(days=want["s"])
    goal, tied, _ = quickadd.pick_goal(got.summary, goals_for(lang), catalogue_topics())
    return {"freq": freq, "time": time, "start": start, "goal": goal, "tied": tied, "got": got}


def evaluate(cases=None):
    cases = cases or data.SET
    out = {}
    for lang, items in sorted(cases.items()):
        rows = [(text, want, check(text, want, lang)) for text, want in items]
        both = sum(r["freq"] and r["time"] for _, _, r in rows)
        starts = [r["start"] for _, _, r in rows if r["start"] is not None]
        fits = [(want["g"], r["goal"]) for _, want, r in rows if want["g"]]
        none = [r["goal"] for _, want, r in rows if not want["g"]]
        out[lang] = {
            "n": len(rows),
            "freq_time": round(both / len(rows), 3),
            "freq": round(sum(r["freq"] for _, _, r in rows) / len(rows), 3),
            "time": round(sum(r["time"] for _, _, r in rows) / len(rows), 3),
            "start": round(sum(starts) / len(starts), 3) if starts else None,
            "goal_top1": round(sum(w == g for w, g in fits) / len(fits), 3) if fits else None,
            "goal_wrong_when_none": sum(g is not None for g in none),
            "misses": [(text, want, {"f": r["got"].repeat_rule, "d": r["got"].weekdays, "n": r["got"].times_per_week,
                                     "t": r["got"].time, "s": r["got"].start, "g": r["goal"], "tied": r["tied"],
                                     "summary": r["got"].summary})
                       for text, want, r in rows
                       if not (r["freq"] and r["time"] and r["start"] is not False and r["goal"] == want["g"])],
        }
    return out


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--set", default="SET")
    parser.add_argument("--verbose", action="store_true")
    args = parser.parse_args(argv)
    results = evaluate(getattr(data, args.set))
    ok = True
    for lang, r in results.items():
        print(f"{lang}: frequency+time {r['freq_time']} (frequency {r['freq']}, time {r['time']}), start {r['start']}, "
              f"goal top-1 {r['goal_top1']}, wrong goal when none fits {r['goal_wrong_when_none']} — {r['n']} sentences")
        ok = ok and r["freq_time"] >= 0.9 and (r["goal_top1"] or 0) >= 0.75
        if args.verbose:
            for miss in r["misses"]:
                print("   ", miss)
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
