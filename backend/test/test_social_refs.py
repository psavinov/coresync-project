"""Opaque signed user references (I-06.02)."""
import base64
import time

import pytest

from social.refs import make_ref, verify


@pytest.fixture(autouse=True)
def ctx(app):
    with app.test_request_context("/"):
        yield


def test_round_trip_and_target_not_readable():
    ref = make_ref("viewer1", "target42")
    assert verify(ref, "viewer1") == "target42"
    raw = base64.urlsafe_b64decode(ref + "=" * (-len(ref) % 4))
    assert b"target42" not in raw and b"viewer1" not in raw and "target42" not in ref
    assert make_ref("viewer1", "target42") != ref                       # fresh nonce: not trackable


def test_a_ref_cant_be_reused_by_another_viewer():
    ref = make_ref("viewer1", "target42")
    assert verify(ref, "viewer2") is None
    assert verify(ref, "") is None


def test_tampering_is_rejected():
    ref = make_ref("viewer1", "target42")
    raw = bytearray(base64.urlsafe_b64decode(ref + "=" * (-len(ref) % 4)))
    for i in (0, 14, len(raw) - 1):                                     # nonce, ciphertext, tag
        bad = bytearray(raw)
        bad[i] ^= 1
        assert verify(base64.urlsafe_b64encode(bytes(bad)).rstrip(b"=").decode(), "viewer1") is None
    for junk in ("", "x", "!!!", "a" * 500, None, 42, ref[:-4]):
        assert verify(junk, "viewer1") is None


def test_expiry():
    now = time.time()
    ref = make_ref("viewer1", "target42", ttl=60, now=now)
    assert verify(ref, "viewer1", now=now + 59) == "target42"
    assert verify(ref, "viewer1", now=now + 61) is None


def test_kind_is_bound():
    ref = make_ref("viewer1", "target42", kind="candidate")
    assert verify(ref, "viewer1", kind="user") is None
    with pytest.raises(ValueError):
        make_ref("viewer1", "target42", kind="other")
    for target in ("", "viewer1", "a:b"):
        with pytest.raises(ValueError):
            make_ref("viewer1", target)


def test_secret_rotation(app, monkeypatch):
    ref = make_ref("viewer1", "target42")
    old = app.config["secret_key"]
    monkeypatch.setitem(app.config, "secret_key", "n" * 48)
    assert verify(ref, "viewer1") is None
    monkeypatch.setitem(app.config, "secret_key_previous", old)
    assert verify(ref, "viewer1") == "target42"
