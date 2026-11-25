"""Build `src/data/common_passwords.sha1` (plans/11 I-13.07).

    cd backend && .venv/bin/python scripts/build_password_blocklist.py [extra-list.txt ...]

Always includes zxcvbn's 30k most common passwords. Extra plain-text lists (one
password per line, e.g. a public "top 1M leaked passwords" list downloaded once)
are hashed locally; only SHA-1 hashes are stored, sorted and de-duplicated.
"""
import hashlib
import os
import sys

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src", "data", "common_passwords.sha1")


def main(paths):
    from zxcvbn.frequency_lists import FREQUENCY_LISTS
    words = set(FREQUENCY_LISTS["passwords"])
    for path in paths:
        with open(path, encoding="utf-8", errors="ignore") as fh:
            words.update(line.rstrip("\r\n") for line in fh)
    hashes = sorted({hashlib.sha1(w.encode("utf-8")).hexdigest() for w in words if w})
    with open(OUT, "w", encoding="ascii") as fh:
        fh.write("\n".join(hashes) + "\n")
    print(f"wrote {len(hashes)} hashes to {os.path.normpath(OUT)}")


if __name__ == "__main__":
    main(sys.argv[1:])
