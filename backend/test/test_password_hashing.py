"""Length-safe password hashing (B-023): long passphrases in any script, old bcrypt hashes upgraded on login."""
import base64
from unittest import mock

import bcrypt
import pytest

import controller.user_controller as user_controller
from conftest import insert_user
from helpers import body
from util import passwords
from util.passwords import HASH_PREFIX, hash_password, needs_rehash, password_problem, verify_password

# 64 Cyrillic characters = 128 UTF-8 bytes, far past bcrypt's 72.
RU_PASSPHRASE = "мой длинный пароль из многих русских слов который раньше не работал"[:64]


def basic(email, password):
    raw = base64.b64encode(f"{email}:{password}".encode()).decode()
    return {"Authorization": f"Basic {raw}"}


def test_new_hashes_use_the_prefixed_format_and_verify():
    stored = hash_password("s3cure-Pa55word", rounds=4)
    assert stored.startswith(HASH_PREFIX + "$2b$04$")
    assert verify_password("s3cure-Pa55word", stored)
    assert not verify_password("s3cure-Pa55word!", stored)
    assert not needs_rehash(stored)


def test_every_character_counts_past_72_bytes():
    assert len(RU_PASSPHRASE) == 64 and len(RU_PASSPHRASE.encode()) > 72
    stored = hash_password(RU_PASSPHRASE, rounds=4)
    assert verify_password(RU_PASSPHRASE, stored)
    assert not verify_password(RU_PASSPHRASE[:-1] + "ы", stored)     # only the last letter differs
    assert not verify_password(RU_PASSPHRASE[:36], stored)


def test_a_64_character_passphrase_in_any_script_is_allowed():
    assert password_problem(RU_PASSPHRASE) is None
    assert password_problem("pássword-" + "ñ" * 55) is None
    assert password_problem("x" * (passwords.MAX_LENGTH + 1)) == passwords.TOO_LONG


def test_legacy_bcrypt_hashes_still_verify():
    legacy = bcrypt.hashpw(b"secret123", bcrypt.gensalt(rounds=4)).decode()
    assert verify_password("secret123", legacy) and needs_rehash(legacy)
    assert not verify_password("secret124", legacy)


@pytest.mark.parametrize("password, stored", [
    (None, "x"), ("pw", None), ("pw", ""), ("pw", "not-a-hash"), ("pw", HASH_PREFIX + "garbage"),
])
def test_verify_never_raises(password, stored):
    assert verify_password(password, stored) is False


def test_login_upgrades_a_legacy_hash(client, db, user):
    assert needs_rehash(db.users.find_one({"_id": "u1"})["password"])
    assert client.post("/auth/login", headers=basic("user@example.com", "secret123")).status_code == 200
    upgraded = db.users.find_one({"_id": "u1"})["password"]
    assert upgraded.startswith(HASH_PREFIX) and verify_password("secret123", upgraded)
    assert client.post("/auth/login", headers=basic("user@example.com", "secret123")).status_code == 200


def test_failed_login_leaves_the_hash_alone(client, db, user):
    before = db.users.find_one({"_id": "u1"})["password"]
    assert client.post("/auth/login", headers=basic("user@example.com", "nope")).status_code == 401
    assert db.users.find_one({"_id": "u1"})["password"] == before


def test_long_password_login_is_401_not_500(client, db, user):
    resp = client.post("/auth/login", headers=basic("user@example.com", "я" * 50))   # 100 bytes
    assert resp.status_code == 401


def test_sign_up_and_log_in_with_a_long_russian_passphrase(client, db):
    with mock.patch.object(user_controller, "check_human", return_value=None):
        resp = client.post("/users", json={
            "name": "Иван", "email": "ivan@example.com", "password": RU_PASSPHRASE, "source": "CORESYNC",
            "date_of_birth": "1990-01-01T00:00:00", "agreed_with_terms": True, "subscribed_to_news": False,
            "altcha": "payload",
        })
    assert resp.status_code == 200, body(resp)
    assert client.post("/auth/login", headers=basic("ivan@example.com", RU_PASSPHRASE)).status_code == 200
    assert client.post("/auth/login", headers=basic("ivan@example.com", RU_PASSPHRASE[:36])).status_code == 401


def test_new_style_hash_in_db_logs_in(client, db):
    insert_user(db)
    db.users.update_one({"_id": "u1"}, {"$set": {"password": hash_password("another-Pa55phrase", rounds=4)}})
    assert client.post("/auth/login", headers=basic("user@example.com", "another-Pa55phrase")).status_code == 200
