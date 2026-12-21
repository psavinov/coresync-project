"""Back-test of the slip-risk model (I-16.14): `python -m ai.evals.slip_risk_backtest [--users 200]`.

Synthetic histories only (no real data): each user has a few daily or weekly actions whose true done-rate drifts
slowly, plus a personal weekday effect. On every evaluation day of the last 4 weeks the model's chance for each due
occurrence is compared with what happened, and with the baseline "done rate of the last 4 weeks" (DEFAULT_RATE when
there's no history). Reports the Brier score of both (lower is better) and a calibration table (predicted bucket →
observed rate).
"""
import argparse
import datetime as dt
import random

from ai import risk

DAYS = 16 * 7
EVAL_DAYS = 28
START = dt.date(2026, 1, 5)          # a Monday


def _user(rng, uid):
    weekday = [rng.uniform(0.75, 1.15) for _ in range(7)]
    actions, truth = [], {}
    for n in range(rng.randint(1, 4)):
        rule = rng.choice(["daily", "daily", "weekly"])
        aid = f"{uid}-a{n}"
        start = START + dt.timedelta(days=rng.randint(0, 6))
        actions.append({"_id": aid, "repeat": True, "repeat_rule": rule, "start_date": start})
        base = rng.betavariate(2, 2)
        drift = rng.uniform(-0.004, 0.004)
        truth[aid] = (base, drift)
    return actions, truth, weekday


def _simulate(rng, actions, truth, weekday):
    """Logs for every occurrence up to DAYS (done / skipped / nothing), from the true rates."""
    logs, real = [], {}
    end = START + dt.timedelta(days=DAYS - 1)
    for action in actions:
        base, drift = truth[action["_id"]]
        for d in risk.occurrences(action, START, end):
            t = (d - START).days
            p = min(max((base + drift * t) * weekday[d.weekday()], 0.02), 0.98)
            done = rng.random() < p
            real[(action["_id"], d)] = done
            if done:
                logs.append({"action_id": action["_id"], "occurrence_date": d.isoformat(), "status": "done"})
            elif rng.random() < 0.3:
                logs.append({"action_id": action["_id"], "occurrence_date": d.isoformat(), "status": "skipped"})
    return logs, real


def _baseline(action, logs, today):
    start = today - dt.timedelta(days=28)
    days = [d for d in risk.occurrences(action, start, today - dt.timedelta(days=1))]
    if not days:
        return risk.DEFAULT_RATE
    done = {(log["occurrence_date"]) for log in logs if log["action_id"] == action["_id"] and log["status"] == "done"}
    return sum(d.isoformat() in done for d in days) / len(days)


def backtest(users=200, seed=7):
    rng = random.Random(seed)
    model_err = base_err = 0.0
    n = 0
    buckets = {}
    for uid in range(users):
        actions, truth, weekday = _user(rng, uid)
        logs, real = _simulate(rng, actions, truth, weekday)
        for offset in range(DAYS - EVAL_DAYS, DAYS):
            today = START + dt.timedelta(days=offset)
            seen = [log for log in logs if log["occurrence_date"] < today.isoformat()]
            statuses = risk._statuses(seen)
            for action in actions:
                if today not in risk.occurrences(action, today, today):
                    continue
                p, past = risk.chance(action, statuses, today, risk.DEFAULT_RATE)
                if p is None or past["expected"] < risk.MIN_PAST:
                    continue
                outcome = 1.0 if real[(action["_id"], today)] else 0.0
                b = _baseline(action, seen, today)
                model_err += (p - outcome) ** 2
                base_err += (b - outcome) ** 2
                n += 1
                bucket = min(int(p * 10), 9)
                row = buckets.setdefault(bucket, [0, 0.0])
                row[0] += 1
                row[1] += outcome
    calibration = {f"{b / 10:.1f}–{(b + 1) / 10:.1f}": (row[0], round(row[1] / row[0], 3))
                   for b, row in sorted(buckets.items())}
    return {"cases": n, "brier_model": round(model_err / n, 4), "brier_baseline": round(base_err / n, 4),
            "calibration": calibration}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--users", type=int, default=200)
    parser.add_argument("--seed", type=int, default=7)
    args = parser.parse_args(argv)
    result = backtest(args.users, args.seed)
    print(f"cases {result['cases']} · Brier model {result['brier_model']} · baseline {result['brier_baseline']}")
    for bucket, (count, observed) in result["calibration"].items():
        print(f"  predicted {bucket}: {count:5d} cases, observed {observed}")
    return 0 if result["brier_model"] <= result["brier_baseline"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
