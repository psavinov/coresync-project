"""Print the suggestion acceptance report used to tune ranking (I-03.17 step 3). Read-only.

    docker compose exec -T api python - < backend/scripts/suggestion_acceptance_report.py
    backend/.venv/bin/python backend/scripts/suggestion_acceptance_report.py [--top N] [--json]   # venv + .env

Counts are distinct users per template within the 180-day event TTL. A kind is `ready_to_tune` once at least
TUNING_MIN_TEMPLATES templates were each shown to PRIOR_WEIGHT or more users (suggestions/events.py).
"""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from app_factory import create_app  # noqa: E402
from jobs import _db  # noqa: E402
from suggestions.events import PRIOR_WEIGHT, TUNING_MIN_TEMPLATES, acceptance_report  # noqa: E402


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--top", type=int, default=10)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    create_app().app_context().push()
    report = acceptance_report(_db(), top=args.top)
    if args.json:
        print(json.dumps(report, indent=2, ensure_ascii=False))
        return 0
    for kind, r in report.items():
        state = "ready to tune" if r["ready_to_tune"] else \
            f"not enough data (need {TUNING_MIN_TEMPLATES} templates shown to ≥ {PRIOR_WEIGHT} users)"
        print(f"{kind}: {r['shown_templates']}/{r['templates']} templates shown, {r['seasoned_templates']} seasoned · "
              f"shown {r['shown']} accepted {r['accepted']} dismissed {r['dismissed']} · prior {r['prior']:.1%} · {state}")
        for label in ("best", "worst", "most_dismissed"):
            if r[label]:
                print(f"  {label}:")
                for row in r[label]:
                    print(f"    {row['template_id']:<60} shown {row['shown']:>5} acc {row['accepted']:>5} "
                          f"dis {row['dismissed']:>5} score {row['score']:.3f}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
