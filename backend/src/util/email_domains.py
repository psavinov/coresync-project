"""Disposable-email blocklist (I-13.09): sign-up and email changes reject throwaway mail domains.

The list is `data/disposable_domains.txt`, one domain per line, taken from the public CC0 project
https://github.com/disposable-email-domains/disposable-email-domains (minus a keep-list of major providers). Refresh it with
`python scripts/update_disposable_domains.py`. A sub-domain of a listed domain is disposable too.
Google sign-ups aren't checked: Google has verified the address.
"""
from functools import lru_cache
from pathlib import Path

DOMAINS_FILE = Path(__file__).resolve().parents[1] / "data" / "disposable_domains.txt"


@lru_cache(maxsize=1)
def load(path=DOMAINS_FILE):
    try:
        lines = Path(path).read_text().splitlines()
    except FileNotFoundError:
        return frozenset()
    return frozenset(line.strip().lower() for line in lines if line.strip() and not line.startswith("#"))


def is_disposable(email, domains=None):
    domains = load() if domains is None else domains
    domain = (email or "").rsplit("@", 1)[-1].strip().lower().rstrip(".")
    parts = domain.split(".")
    return any(".".join(parts[i:]) in domains for i in range(len(parts) - 1))
