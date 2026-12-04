"""Envelope encryption of chat messages at rest (I-13.19): raw database shows ciphertext only, key rotation."""
import json

import pytest

from conftest import auth
from test_social_chat import chat  # noqa: F401  (fixture)
from test_social_invites import people, send  # noqa: F401  (fixture + helper)
from util.field_crypto import DecryptionError, Keyring, chat_keyring, encrypt_chat, message_aad, preview_aad

OLD, NEW = "o" * 40, "n" * 40


def test_round_trip_binds_record_and_detects_tampering():
    ring = Keyring([NEW], "chat")
    token = ring.encrypt("Hello, Ana", "message:m1")
    assert token.startswith(f"enc1.{ring.current_kid}.") and "Hello" not in token
    assert ring.decrypt(token, "message:m1") == "Hello, Ana"
    assert ring.encrypt("Hello, Ana", "message:m1") != token                    # fresh data key and nonces
    with pytest.raises(DecryptionError):
        ring.decrypt(token, "message:m2")                                       # copied onto another record
    head, kid, wrapped, sealed = token.split(".")
    flipped = sealed[:-2] + ("A" if sealed[-2] != "A" else "B") + sealed[-1]
    with pytest.raises(DecryptionError):
        ring.decrypt(".".join([head, kid, wrapped, flipped]), "message:m1")
    with pytest.raises(DecryptionError):
        Keyring([OLD], "chat").decrypt(token, "message:m1")                     # unknown key


def test_rotation_rewraps_only_the_data_key():
    old = Keyring([OLD], "chat")
    token = old.encrypt("secret", "message:m1")
    rotated = Keyring([NEW, OLD], "chat")
    assert rotated.decrypt(token, "message:m1") == "secret" and rotated.needs_rewrap(token)
    rewrapped = rotated.rewrap(token, "message:m1")
    assert rewrapped.split(".")[3] == token.split(".")[3]                       # ciphertext untouched
    assert rewrapped.split(".")[1] == rotated.current_kid and rotated.rewrap(rewrapped, "message:m1") is None
    assert Keyring([NEW], "chat").decrypt(rewrapped, "message:m1") == "secret"  # old key no longer needed


def test_mac_is_keyed():
    assert Keyring([OLD], "chat").mac("hi") != Keyring([NEW], "chat").mac("hi")


def test_chat_keyring_prefers_dedicated_key_and_keeps_old_ones():
    cfg = {"secret_key": "s" * 40, "chat_encryption_key": NEW, "chat_encryption_key_previous": OLD}
    token = Keyring([OLD], "chat").encrypt("x", "a")
    ring = chat_keyring(cfg)
    assert ring.current_kid == Keyring([NEW], "chat").current_kid and ring.decrypt(token, "a") == "x"
    by_secret = Keyring(["s" * 40], "chat").encrypt("y", "a")
    assert ring.decrypt(by_secret, "a") == "y"                                  # rows from before the dedicated key
    assert chat_keyring({"secret_key": "s" * 40}).current_kid == Keyring(["s" * 40], "chat").current_kid


def test_raw_database_holds_ciphertext_only(client, app, chat):  # noqa: F811
    db, conversation_id, _ = chat
    res = client.post(f"/social/conversations/{conversation_id}/messages", json={"body": "Meet at Café Lumen at 7"},
                      headers=auth("me"))
    assert res.status_code == 201 and res.get_json()["body"] == "Meet at Café Lumen at 7"
    raw = json.dumps([*db.messages.find({}), *db.conversations.find({}), *db.content_fingerprints.find({})], default=str)
    assert "Lumen" not in raw and "Meet at" not in raw
    stored = db.messages.find_one({"_id": res.get_json()["id"]})
    assert "body" not in stored and stored["body_enc"].startswith("enc1.")
    listed = client.get(f"/social/conversations/{conversation_id}/messages", headers=auth("them")).get_json()
    assert [m["body"] for m in listed["items"]] == ["Meet at Café Lumen at 7"]
    convs = client.get("/social/conversations", headers=auth("them")).get_json()["items"]
    assert convs[0]["last_message_preview"] == "Meet at Café Lumen at 7"
    contacts = client.get("/social/contacts", headers=auth("them")).get_json()["items"]
    assert contacts[0]["last_message_preview"] == "Meet at Café Lumen at 7"


def test_migration_and_rotation_script_encrypt_legacy_rows_and_rewrap(app, db):
    import importlib
    from scripts import rotate_chat_key
    migration = importlib.import_module("migrations.versions.0049_encrypt_chat")
    db.messages.insert_one({"_id": "m1", "conversation_id": "k1", "sender": "u1", "body": "plain old text"})
    db.conversations.insert_one({"_id": "k1", "participants": ["u1", "u2"], "last_message_preview": "plain old"})
    old_cfg = {"secret_key": OLD}
    migration.up(db, config=old_cfg)
    message, conversation = db.messages.find_one({"_id": "m1"}), db.conversations.find_one({"_id": "k1"})
    assert "body" not in message and "last_message_preview" not in conversation
    assert "plain" not in json.dumps([message, conversation], default=str)
    assert chat_keyring(old_cfg).decrypt(message["body_enc"], message_aad("m1")) == "plain old text"
    migration.up(db, config=old_cfg)                                            # idempotent, no config needed
    new_cfg = {"secret_key": OLD, "chat_encryption_key": NEW}
    lines = []
    rotate_chat_key.main([], db=db, config=new_cfg, out=lines.append)
    assert "messages rewrapped 1" in lines[0] and "previews rewrapped 1" in lines[0]
    new_only = Keyring([NEW], "chat")
    assert new_only.decrypt(db.messages.find_one({"_id": "m1"})["body_enc"], message_aad("m1")) == "plain old text"
    assert new_only.decrypt(db.conversations.find_one({"_id": "k1"})["last_message_preview_enc"],
                            preview_aad("k1")) == "plain old"
    assert encrypt_chat(db, chat_keyring(new_cfg)) == dict.fromkeys(
        ("messages_encrypted", "messages_rewrapped", "previews_encrypted", "previews_rewrapped"), 0)
