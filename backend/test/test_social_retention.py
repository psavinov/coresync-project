"""Message retention purge and social data export (I-06.24)."""
import datetime as dt
import io
import json
import zipfile

from conftest import insert_user
from social.models import AbuseReport, Contact, Conversation, Message
from social.retention import purge_closed_conversations, social_export
from util.data_export import build_zip
from util.field_crypto import chat_keyring, message_aad, preview_aad
from util.profiles import ensure_profile

NOW = dt.datetime(2026, 12, 4, 12)


def setup_pair(db, cid="c1", removed_days_ago=None, users=("a", "b")):
    for uid in users:
        if not db.users.find_one({"_id": uid}):
            insert_user(db, user_id=uid, email=f"{uid}@x.io")
            ensure_profile(db, db.users.find_one({"_id": uid}))
            db.profiles.update_one({"_id": uid}, {"$set": {"handle": f"h_{uid}", "handle_lc": f"h_{uid}"}})
    removed = NOW - dt.timedelta(days=removed_days_ago) if removed_days_ago is not None else None
    db.contacts.insert_one(Contact(_id=cid, users=list(users), removed_at=removed, removed_by=users[0]).to_bson())
    ring = chat_keyring()
    db.conversations.insert_one(Conversation(_id=f"v-{cid}", contact_id=cid, participants=list(users),
                                             closed=removed is not None,
                                             last_message_preview_enc=ring.encrypt("hi", preview_aad(f"v-{cid}"))).to_bson())
    for i, sender in enumerate(users * 2):
        db.messages.insert_one(Message(_id=f"{cid}-m{i}", conversation_id=f"v-{cid}", sender=sender,
                                       body_enc=ring.encrypt(f"secret {cid} {i}", message_aad(f"{cid}-m{i}"))).to_bson())


def test_purges_only_contacts_ended_90_days_ago(app_ctx, db):
    setup_pair(db, "old", removed_days_ago=91)
    setup_pair(db, "recent", removed_days_ago=30, users=("a", "c"))
    setup_pair(db, "active", users=("a", "d"))
    out = purge_closed_conversations(db, NOW)
    assert out == {"conversations": 1, "messages": 4, "held": 0}
    assert db.messages.count_documents({"conversation_id": "v-old"}) == 0
    assert db.messages.count_documents({"conversation_id": "v-recent"}) == 4
    assert db.messages.count_documents({"conversation_id": "v-active"}) == 4
    conv = db.conversations.find_one({"_id": "v-old"})
    assert conv["purged_at"] == NOW and "last_message_preview_enc" not in conv and conv["closed"]
    assert db.contacts.find_one({"_id": "old"})                                  # kept for cooldown / was-contact
    assert purge_closed_conversations(db, NOW)["conversations"] == 0             # idempotent


def test_open_report_holds_messages_until_closed(app_ctx, db):
    setup_pair(db, "old", removed_days_ago=120)
    db.abuse_reports.insert_one(AbuseReport(_id="r1", reporter="b", target_user="a", context="message",
                                            reason="harassment").to_bson())
    assert purge_closed_conversations(db, NOW) == {"conversations": 0, "messages": 0, "held": 1}
    db.abuse_reports.update_one({"_id": "r1"}, {"$set": {"status": "actioned"}})
    assert purge_closed_conversations(db, NOW)["messages"] == 4


def test_export_has_own_social_data_and_no_purged_messages(app_ctx, db):
    setup_pair(db, "old", removed_days_ago=91)
    setup_pair(db, "live", users=("a", "c"))
    before = social_export(db, "a")
    assert {c["with_handle"] for c in before["social_contacts"]} == {"h_b", "h_c"}
    assert sorted(m["body"] for m in before["social_messages_sent"]) == ["secret live 0", "secret live 2",
                                                                        "secret old 0", "secret old 2"]
    purge_closed_conversations(db, NOW)
    _, data = build_zip(db, "a", NOW)
    archive = zipfile.ZipFile(io.BytesIO(data))
    raw = "".join(archive.read(n).decode() for n in archive.namelist())
    assert "secret old" not in raw and "secret live 0" in raw
    assert "secret live 1" not in raw                                            # the other person's words
    contacts = json.loads(archive.read("social_contacts.json"))
    assert all("users" not in c and "b" != c.get("with") for c in contacts)


def test_purge_job_is_scheduled():
    from jobs.scheduler import PERIODIC_JOBS
    assert {a.actor_name: c for a, c in PERIODIC_JOBS}["purge_social_messages"] == {"hour": 4, "minute": 30}
