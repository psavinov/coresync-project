"""Refresh data/disposable_domains.txt from the CC0 disposable-email-domains project (I-13.09).

    .venv/bin/python scripts/update_disposable_domains.py      # from backend/
"""
import sys
import urllib.request
from pathlib import Path

BASE = "https://raw.githubusercontent.com/disposable-email-domains/disposable-email-domains/main/"
# Never block these, whatever upstream says (big real providers in our markets).
KEEP = {"gmail.com", "googlemail.com", "outlook.com", "hotmail.com", "live.com", "yahoo.com", "icloud.com", "me.com",
        "proton.me", "protonmail.com", "gmx.de", "gmx.net", "web.de", "yandex.ru", "ya.ru", "mail.ru", "bk.ru", "inbox.ru",
        "list.ru", "rambler.ru", "hotmail.es", "outlook.es", "yahoo.es", "telefonica.net"}
TARGET = Path(__file__).resolve().parents[1] / "src" / "data" / "disposable_domains.txt"


def fetch(name):
    with urllib.request.urlopen(BASE + name, timeout=30) as response:   # nosec B310: fixed https URL
        return {line.strip().lower() for line in response.read().decode().splitlines() if line.strip() and not line.startswith("#")}


def build(blocklist, allowlist):
    header = ["# Disposable email domains (I-13.09). Source: github.com/disposable-email-domains/disposable-email-domains",
              "# (CC0), minus a local keep-list of major providers. Regenerate: python scripts/update_disposable_domains.py"]
    return "\n".join(header + sorted(blocklist - allowlist)) + "\n"


def main():
    text = build(fetch("disposable_email_blocklist.conf"), KEEP)
    TARGET.write_text(text)
    print(f"{TARGET}: {text.count(chr(10)) - 2} domains")
    return 0


if __name__ == "__main__":   # pragma: no cover
    sys.exit(main())
