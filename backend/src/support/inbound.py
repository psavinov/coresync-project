"""Inbound support mailbox → tickets (I-11.13, plans/11 §11.3 "Inbound mail", plans/14 §14.4).

A worker job (`jobs/support_mailbox.py`) reads the support@ mailbox over IMAP every 5 minutes and hands each new
message to `process_message`:

* **Threading.** A message continues an existing ticket when (in this order)
  1. its In-Reply-To / References name one of our replies (`<support.<ticket id>.<message id>@…>`, set by
     `service.send_reply`) or an earlier email stored on a ticket (`messages.message_id`), or
  2. its subject carries the ticket reference, `[#T7K2Q9]` (the `support_reply` subject; for mail clients that drop
     the headers).
  Either way the sender must be the ticket's address: knowing a reference is not enough to write into someone
  else's ticket; such mail opens a new ticket instead. A `closed` ticket is not reopened: the mail starts a new one.
* **Append.** The text (quoted history cut off) is added as a user message; a `pending` or `resolved` ticket goes
  back to `open`.
* **New ticket.** Otherwise `service.create_ticket(source="email", type="support")`, linked to the account with that
  address if there is one **and the sender is verified** (below).
* **Sender verification (SF-019).** The From header alone proves nothing. A mail counts as `sender_verified` only
  when the topmost `Authentication-Results` header was added by *our* receiving server (`SUPPORT_AUTHSERV_ID`; any
  header below it is ignored, it may have come from the sender) and says `dmarc=pass` for the From domain, or `dkim=pass`
  with a signing domain aligned to it (no `dmarc=fail`), and the reply address is the From address. Unverified mail
  never links an account and never writes into a verified ticket; it opens (or continues) a ticket marked
  `sender_verified: false`. With `SUPPORT_AUTHSERV_ID` unset nothing is verified.
* **Not tickets.** Auto-replies and bulk mail (Auto-Submitted, Precedence bulk/junk/list, X-Autoreply,
  mailer-daemon / postmaster senders) and our own outgoing addresses are ignored, so two autoresponders can't loop.
  A Message-ID already stored is skipped, so a message that couldn't be deleted is never filed twice.

Attachments are not kept (only the text); the ticket notes how many there were.
"""
import email
import email.policy
import email.utils
import html
import logging
import re

from db.model.base import new_id
from support.service import COLLECTION, MAX_BODY, MAX_SUBJECT, create_ticket, support_email
from util.time_util import utcnow
from util.users import normalize_email

log = logging.getLogger(__name__)

REF_RE = re.compile(r"\[#(T[A-Z0-9]{5})\]")
OUR_REPLY_RE = re.compile(r"<support\.([A-Za-z0-9_-]{1,64})\.[A-Za-z0-9_-]{1,64}@[^>]+>")
MESSAGE_ID_RE = re.compile(r"<[^<>\s]{1,250}>")
AUTOMATED_SENDERS = re.compile(r"^(mailer-daemon|postmaster|no-?reply|bounce[s+]?)", re.IGNORECASE)
QUOTE_HEADER_RE = re.compile(
    r"^(On .{0,200} wrote:|El .{0,200} escribió:|.{0,200} пишет:|-{2,} ?Original Message ?-{2,}|-{5,}|From: .+)$",
    re.IGNORECASE)
REOPEN = ("pending", "resolved")


def _text_of(msg):
    """The plain-text body (HTML converted when there's no text part) and the number of attachments."""
    attachments = sum(1 for part in msg.walk() if part.get_content_disposition() == "attachment")
    part = msg.get_body(("plain", "html"))
    if part is None:
        return "", attachments
    try:
        content = part.get_content()
    except (LookupError, ValueError):      # unknown charset
        content = part.get_payload(decode=True).decode("utf-8", "replace")
    if part.get_content_type() == "text/html":
        content = re.sub(r"(?is)<(script|style)\b.*?</\1>", "", content)
        content = re.sub(r"(?i)<br\s*/?>|</p>|</div>|</li>", "\n", content)
        content = html.unescape(re.sub(r"<[^>]+>", "", content))
    return content, attachments


def strip_quoted(text):
    """Cut the quoted history a mail client adds under a reply ("On … wrote:" and the `>` lines)."""
    kept = []
    for line in text.replace("\r\n", "\n").split("\n"):
        stripped = line.strip()
        if QUOTE_HEADER_RE.match(stripped) and kept:
            break
        if stripped.startswith(">"):
            continue
        kept.append(line.rstrip())
    result = "\n".join(kept).strip()
    return re.sub(r"\n{3,}", "\n\n", result) or text.strip()


def parse(raw):
    """Raw email bytes → the fields the mailbox needs (`None` values when absent)."""
    msg = email.message_from_bytes(raw if isinstance(raw, bytes) else raw.encode(), policy=email.policy.default)
    name, address = email.utils.parseaddr(str(msg.get("Reply-To") or msg.get("From") or ""))
    from_name, from_address = email.utils.parseaddr(str(msg.get("From") or ""))
    body, attachments = _text_of(msg)
    references = MESSAGE_ID_RE.findall(" ".join(str(msg.get(h) or "") for h in ("In-Reply-To", "References")))
    message_id = MESSAGE_ID_RE.search(str(msg.get("Message-ID") or ""))
    return {
        "email": normalize_email(address or from_address or ""),
        "from": normalize_email(from_address or ""),
        "name": (name or from_name or "").strip()[:100],
        "subject": re.sub(r"\s+", " ", str(msg.get("Subject") or "")).strip()[:MAX_SUBJECT],
        "body": strip_quoted(body)[:MAX_BODY],
        "attachments": attachments,
        "message_id": message_id.group(0) if message_id else None,
        "references": references,
        "automated": _is_automated(msg, from_address),
        "verified": sender_verified(msg, normalize_email(from_address or ""), _authserv_id())
        and normalize_email(address or from_address or "") == normalize_email(from_address or ""),
    }


def _authserv_id():
    from flask import current_app, has_app_context
    return current_app.config.get("support_authserv_id") if has_app_context() else None


_COMMENT_RE = re.compile(r"\([^()]*\)")


def _auth_results(msg, authserv_id):
    """Result set ({method: [(result, {prop: value})]}) of the topmost `Authentication-Results` header, if our
    server added it (its id). Anything below it may have come with the message from the sender, so it's ignored,
    even with our id: a split result (one header per milter) then only loses verification, never grants it."""
    if not authserv_id:
        return []
    wanted = authserv_id.strip().lower()
    found = []
    for header in (msg.get_all("Authentication-Results") or [])[:1]:
        parts = [p.strip() for p in _COMMENT_RE.sub("", str(header)).split(";")]
        if not parts or not parts[0] or parts[0].split()[0].lower() != wanted:
            break
        results = {}
        for part in parts[1:]:
            tokens = part.split()
            if not tokens or "=" not in tokens[0]:
                continue
            method, result = (x.strip().lower() for x in tokens[0].split("=", 1))
            props = {}
            for token in tokens[1:]:
                key, _, value = token.partition("=")
                if value:
                    props[key.lower()] = value.strip().strip('"').lower()
            results.setdefault(method, []).append((result, props))
        found.append(results)
    return found


def _aligned(domain, from_domain):
    domain = (domain or "").rsplit("@", 1)[-1].strip(".")
    return bool(domain) and (domain == from_domain or from_domain.endswith("." + domain)
                             or domain.endswith("." + from_domain))


def sender_verified(msg, from_address, authserv_id):
    """True when our server's Authentication-Results show the From domain passed DMARC, or an aligned DKIM pass."""
    from_domain = (from_address or "").rsplit("@", 1)[-1].lower() if "@" in (from_address or "") else ""
    if not from_domain:
        return False
    verified = False
    for results in _auth_results(msg, authserv_id):
        for result, props in results.get("dmarc", []):
            if result == "fail":
                return False
            if result == "pass" and props.get("header.from", from_domain) == from_domain:
                verified = True
        for result, props in results.get("dkim", []):
            if result == "pass" and _aligned(props.get("header.d") or props.get("header.i"), from_domain):
                verified = True
    return verified


def _is_automated(msg, from_address):
    auto = str(msg.get("Auto-Submitted") or "no").strip().lower()
    precedence = str(msg.get("Precedence") or "").strip().lower()
    return (auto != "no" or precedence in ("bulk", "junk", "list") or bool(msg.get("X-Autoreply"))
            or bool(msg.get("X-Autorespond")) or bool(AUTOMATED_SENDERS.match(from_address or "")))


def _our_addresses():
    from flask import current_app
    ours = {normalize_email(support_email())}
    if current_app.config.get("email_from"):
        ours.add(normalize_email(email.utils.parseaddr(current_app.config["email_from"])[1]))
    return ours


def find_thread(db, mail):
    """The ticket this mail continues, or None. Only tickets of the same address count."""
    tickets = db[COLLECTION]
    for ref in reversed(mail["references"]):
        ours = OUR_REPLY_RE.match(ref)
        query = {"_id": ours.group(1)} if ours else {"messages.message_id": ref}
        ticket = tickets.find_one(query)
        if _may_write(ticket, mail):
            return ticket
    match = REF_RE.search(mail["subject"])
    if match:
        ticket = tickets.find_one({"ref": match.group(1)})
        if _may_write(ticket, mail):
            return ticket
    return None


def _may_write(ticket, mail):
    """Same address, and (SF-019) unverified mail only continues tickets that are unverified themselves: never one
    linked to an account or opened by a verified sender or the signed-in widget."""
    if not ticket or ticket.get("email") != mail["email"]:
        return False
    return mail["verified"] or (ticket.get("user_id") is None and ticket.get("sender_verified") is False)


def _body_with_note(mail):
    body = mail["body"] or "(no text)"
    if mail["attachments"]:
        body += f"\n\n[{mail['attachments']} attachment(s) not kept]"
    return body[:MAX_BODY]


def process_message(db, raw, now=None):
    """File one email. Returns "created", "appended", "duplicate" or "ignored"."""
    now = now or utcnow()
    mail = parse(raw)
    if mail["automated"] or not mail["email"] or mail["from"] in _our_addresses() \
            or mail["email"] in _our_addresses():
        log.info("support mailbox: ignored an automated or own message")
        return "ignored"
    if mail["message_id"] and db[COLLECTION].find_one({"messages.message_id": mail["message_id"]}, {"_id": 1}):
        return "duplicate"
    ticket = find_thread(db, mail)
    if ticket is not None and ticket.get("status") != "closed":
        message = {"_id": new_id(), "from": "user", "author": None, "body": _body_with_note(mail), "at": now,
                   "emailed": False, "message_id": mail["message_id"], "sender_verified": mail["verified"]}
        changes = {"updated_at": now, "last_message_at": now}
        if ticket.get("status") in REOPEN:
            changes["status"] = "open"
        db[COLLECTION].update_one({"_id": ticket["_id"]}, {"$push": {"messages": message}, "$set": changes})
        return "appended"
    subject = REF_RE.sub("", mail["subject"]).strip() or "(no subject)"
    created = create_ticket(db, email=mail["email"], name=mail["name"] or None, subject=subject,
                            body=_body_with_note(mail), type="support", source="email", now=now,
                            link_account=mail["verified"])
    db[COLLECTION].update_one({"_id": created["_id"], "messages._id": created["messages"][0]["_id"]},
                              {"$set": {"sender_verified": mail["verified"],
                                        "messages.$.message_id": mail["message_id"],
                                        "messages.$.sender_verified": mail["verified"]}})
    if not mail["verified"]:
        log.info("support mailbox: sender not verified; ticket %s not linked to an account", created["ref"])
    return "created"


def read_mailbox(db, imap):
    """File every unseen message of an open imaplib-style connection; filed (or ignored) ones are deleted."""
    imap.select("INBOX")
    _, data = imap.search(None, "UNSEEN")
    outcomes = []
    for num in (data[0].split() if data and data[0] else []):
        _, parts = imap.fetch(num, "(RFC822)")
        raw = next((p[1] for p in parts if isinstance(p, tuple)), b"")
        try:
            outcomes.append(process_message(db, raw))
        except Exception:                     # one bad message must not block the rest; it stays (seen) for a person
            log.exception("could not file support message %s", num)
            continue
        imap.store(num, "+FLAGS", "\\Deleted")
    imap.expunge()
    return outcomes
