"""Email template rendering, snapshots and dev preview (plans/11 I-11.02).

Snapshots live in test/snapshots/email/<template>.<lang>.txt. After an intended change:
    UPDATE_SNAPSHOTS=1 .venv/bin/pytest test/test_email_templates.py
"""
import os

import pytest
from jinja2 import UndefinedError
from markupsafe import escape

from app_factory import create_app
from controller.dev_email_controller import SAMPLE_PARAMS
from email_delivery import MemoryBackend
from email_delivery.templates import (LEGAL_ENTITY, LEGAL_FOOTER, available_templates, format_address, render,
                                     render_parts, resolve_lang)

SNAPSHOTS = os.path.join(os.path.dirname(__file__), "snapshots", "email")
CASES = [(t, lang) for t in available_templates() for lang in ("en", "ru", "es")]


def snapshot_text(template, lang):
    subject, text, html, used = render_parts(template, lang, SAMPLE_PARAMS[template])
    # The entity comes from legal_entity.json: keep snapshots the same whatever it says.
    text = text.replace(LEGAL_FOOTER, "<legal footer>")
    html = html and html.replace(str(escape(LEGAL_FOOTER)), "<legal footer>")
    return f"lang: {used}\nsubject: {subject}\n\n{text}\n--- html bytes: {len(html or '')} ---\n"


@pytest.mark.parametrize("template, lang", CASES)
def test_snapshot(template, lang):
    assert template in SAMPLE_PARAMS, f"add sample params for {template} in dev_email_controller.py"
    actual = snapshot_text(template, lang)
    path = os.path.join(SNAPSHOTS, f"{template}.{lang}.txt")
    if os.environ.get("UPDATE_SNAPSHOTS") or not os.path.exists(path):
        os.makedirs(SNAPSHOTS, exist_ok=True)
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(actual)
    with open(path, encoding="utf-8") as fh:
        assert actual == fh.read()


@pytest.mark.parametrize("template, lang", CASES)
def test_every_email_names_the_entity_and_its_address(template, lang):
    """The sender's identity and postal address in every footer (LSSI art. 10, CAN-SPAM), from legal_entity.json."""
    _, text, html, _ = render_parts(template, lang, SAMPLE_PARAMS[template])
    assert LEGAL_FOOTER in text and str(escape(LEGAL_FOOTER)) in html
    assert LEGAL_FOOTER.startswith(LEGAL_ENTITY["name"]) and format_address(LEGAL_ENTITY["address"]) in LEGAL_FOOTER


def test_address_format_matches_the_web_app():
    address = {"street": "Calle 1", "postalCode": "28001", "city": "Madrid", "country": "Spain"}
    assert format_address(address) == "Calle 1, 28001 Madrid, Spain"


def test_html_is_escaped_and_complete():
    msg = render("verify_email", "ada@example.com", "en", {"name": "<script>x</script>", "link": "http://l"})
    assert "&lt;script&gt;" in msg.html and "<script>x" not in msg.html
    assert "<script>x</script>" in msg.text            # plain text isn't HTML
    assert "{{" not in msg.html and "{{" not in msg.text
    assert msg.subject == "Confirm your email for CoreSync"
    assert "You received this email" in msg.html


def test_missing_param_is_an_error():
    with pytest.raises(UndefinedError):
        render("verify_email", "a@b.c", "en", {"name": "Ada"})


def test_language_fallback():
    assert resolve_lang("verify_email", "xx") == "en"
    with pytest.raises(LookupError):
        resolve_lang("does-not-exist", "en")


def test_sender_send_uses_templates():
    sender = MemoryBackend("CoreSync <no-reply@coresync.me>")
    sender.send("verify_email", "ada@example.com", "es", SAMPLE_PARAMS["verify_email"])
    mime = sender.outbox[0]
    assert mime["Subject"] and mime.get_body(("html",)) is not None


def test_dev_preview_only_in_dev_mode(db):
    dev = create_app({"TESTING": True, "dev_mode": True}).test_client()
    assert dev.get("/dev/emails").status_code == 200
    resp = dev.get("/dev/emails/verify_email?lang=en&name=Grace")
    assert resp.status_code == 200 and "Grace" in resp.get_data(as_text=True)
    text = dev.get("/dev/emails/verify_email?format=text").get_data(as_text=True)
    assert text.startswith("Subject: Confirm your email")
    assert dev.get("/dev/emails/nope").status_code == 404
    prod = create_app({"TESTING": True}).test_client()
    assert prod.get("/dev/emails").status_code == 404


def test_every_template_has_all_languages_and_no_fallback():
    for template in available_templates():
        for lang in ("en", "ru", "es"):
            assert resolve_lang(template, lang) == lang, (template, lang)


@pytest.mark.parametrize("template", available_templates())
def test_templates_render_their_link_and_language(template):
    for lang in ("en", "ru", "es"):
        msg = render(template, "ada@example.com", lang, SAMPLE_PARAMS[template])
        params = SAMPLE_PARAMS[template]
        link = next(params[k] for k in ("link", "sessions_link", "support_email") if k in params)
        assert link in msg.text and link in msg.html
        assert f'lang="{lang}"' in msg.html


@pytest.mark.parametrize("lang", ["en", "ru", "es"])
def test_reminder_subject_carries_no_user_text(lang):
    """SF-018: the action text stays in the body; the subject (lock screens, inbox lists) is generic."""
    msg = render("reminder_due", "ada@example.com", lang, {**SAMPLE_PARAMS["reminder_due"], "summary": "MARKER-secret-action"})
    assert "MARKER-secret-action" not in msg.subject
    assert "MARKER-secret-action" in msg.text
