"""ULIDs (I-08.02): 26-char, Crockford base32, sortable by creation time; used as inbox ids and SSE event ids.

48-bit millisecond timestamp + 80 random bits. Ids made in the same millisecond by this process increase
monotonically (the random part is incremented), so `_id` order is creation order.
"""
import os
import threading
import time

ALPHABET = "0123456789ABCDEFGHJKMNPQRSTVWXYZ"
_lock = threading.Lock()
_last = [0, 0]   # [ms, random]


def _encode(number, length):
    chars = []
    for _ in range(length):
        number, rem = divmod(number, 32)
        chars.append(ALPHABET[rem])
    return "".join(reversed(chars))


def new_ulid(now_ms=None):
    """A new ULID; `now_ms` (tests, back-fills) builds one for that time without touching the monotonic state."""
    if now_ms is not None:
        return _encode(int(now_ms), 10) + _encode(int.from_bytes(os.urandom(10), "big"), 16)
    with _lock:
        ms = int(time.time() * 1000)
        if ms <= _last[0]:
            ms, rand = _last[0], _last[1] + 1
        else:
            rand = int.from_bytes(os.urandom(10), "big")
        _last[0], _last[1] = ms, rand
    return _encode(ms, 10) + _encode(rand % (1 << 80), 16)


def ulid_time_ms(value):
    ms = 0
    for char in value[:10]:
        ms = ms * 32 + ALPHABET.index(char)
    return ms
