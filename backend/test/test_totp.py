"""TOTP against the RFC 6238 test vectors (I-13.04)."""
import base64
import hashlib

from auth import totp

RFC_SECRET = base64.b32encode(b"12345678901234567890").decode()


def test_rfc_6238_sha1_vectors():
    for t, code in [(59, "94287082"), (1111111109, "07081804"), (1111111111, "14050471"),
                    (1234567890, "89005924"), (2000000000, "69279037"), (20000000000, "65353130")]:
        assert totp.hotp(RFC_SECRET, t // 30, digits=8) == code
    assert totp.hotp(b"12345678901234567890123456789012", 59 // 30, digits=8, digest=hashlib.sha256) == "46119246"


def test_verify_accepts_a_small_window_and_refuses_replay():
    secret = totp.generate_secret()
    now = 1_800_000_000
    code = totp.hotp(secret, totp.step_at(now))
    step = totp.verify(secret, code, now)
    assert step == totp.step_at(now)
    assert totp.verify(secret, code, now + 30) == step               # previous code still accepted
    assert totp.verify(secret, code, now + 90) is None               # too old
    assert totp.verify(secret, code, now, last_step=step) is None    # already used
    assert totp.verify(secret, code[:3] + " " + code[3:], now) == step
    assert totp.verify(secret, "abcdef", now) is None and totp.verify(secret, "", now) is None


def test_secret_and_uri():
    secret = totp.generate_secret()
    assert len(secret) == 32 and base64.b32decode(secret)
    uri = totp.otpauth_uri(secret, "me@example.com")
    assert uri.startswith("otpauth://totp/CoreSync%3Ame%40example.com?secret=" + secret)
    assert "issuer=CoreSync" in uri and "period=30" in uri
