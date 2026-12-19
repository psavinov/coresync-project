"""Render compiled email templates (plans/11 I-11.02).

Sources are MJML in `backend/email-templates/src/` and are compiled by Node into
`email_delivery/compiled/<template>/<lang>.html` (+ `<lang>.txt`), which is committed,
so the Python image needs no Node. Rendering uses Jinja2 with StrictUndefined:
a missing parameter is an error, never a blank in a user's inbox.
"""
import json
import os

from jinja2 import Environment, FileSystemLoader, StrictUndefined, select_autoescape

from email_delivery.sender import EmailMessage

COMPILED_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "compiled")
DEFAULT_LANG = "en"
LANGS = ("en", "ru", "es")

# The legal entity behind CoreSync (name and postal address in every email footer); docs/legal-entity.md.
LEGAL_ENTITY_FILE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "legal_entity.json")
with open(LEGAL_ENTITY_FILE, encoding="utf-8") as _fh:
    LEGAL_ENTITY = json.load(_fh)


def format_address(address):
    """"1 Example Street, 00000 Example City, Spain", the same as the web app's formatAddress."""
    city = " ".join(part for part in (address.get("postalCode"), address.get("city")) if part)
    return ", ".join(part for part in (address.get("street"), city, address.get("country")) if part)


LEGAL_FOOTER = f"{LEGAL_ENTITY['name']} · {format_address(LEGAL_ENTITY['address'])}"

# Parameters every template can use; templates may override them.
COMMON_PARAMS = {
    "en": {"footer_note": "You received this email because you have a CoreSync account.", "legal_footer": LEGAL_FOOTER},
    "ru": {"footer_note": "Вы получили это письмо, потому что у вас есть аккаунт CoreSync.", "legal_footer": LEGAL_FOOTER},
    "es": {"footer_note": "Recibes este correo porque tienes una cuenta de CoreSync.", "legal_footer": LEGAL_FOOTER},
}

_html_env = Environment(loader=FileSystemLoader(COMPILED_DIR), undefined=StrictUndefined,
                        autoescape=select_autoescape(["html"]))
# Plain-text bodies must not be HTML-escaped; the HTML environment above escapes.
_text_env = Environment(loader=FileSystemLoader(COMPILED_DIR), undefined=StrictUndefined,
                        autoescape=False, keep_trailing_newline=True)  # nosec B701


class TemplateNotFound(LookupError):
    pass


def available_templates():
    if not os.path.isdir(COMPILED_DIR):
        return []
    return sorted(d for d in os.listdir(COMPILED_DIR) if os.path.isdir(os.path.join(COMPILED_DIR, d)))


def resolve_lang(template, lang):
    """Requested language if that template has it, else English."""
    if lang in LANGS and os.path.isfile(os.path.join(COMPILED_DIR, template, f"{lang}.txt")):
        return lang
    if os.path.isfile(os.path.join(COMPILED_DIR, template, f"{DEFAULT_LANG}.txt")):
        return DEFAULT_LANG
    raise TemplateNotFound(template)


def render_parts(template, lang, params):
    """(subject, text, html or None, lang used)."""
    lang = resolve_lang(template, lang)
    context = {**COMMON_PARAMS.get(lang, COMMON_PARAMS[DEFAULT_LANG]), **params}
    text = _text_env.get_template(f"{template}/{lang}.txt").render(context)
    first, _, body = text.partition("\n")
    if not first.startswith("Subject:"):
        raise ValueError(f"{template}/{lang}.txt must start with 'Subject: ...'")
    subject = first[len("Subject:"):].strip()
    html = None
    if os.path.isfile(os.path.join(COMPILED_DIR, template, f"{lang}.html")):
        html = _html_env.get_template(f"{template}/{lang}.html").render({**context, "subject": subject})
    return subject, body.lstrip("\n"), html, lang


def render(template, to, lang=DEFAULT_LANG, params=None, category="transactional", headers=None):
    subject, text, html, _ = render_parts(template, lang, params or {})
    return EmailMessage(to=to, subject=subject, text=text, html=html, category=category,
                        headers=dict(headers or {}))
