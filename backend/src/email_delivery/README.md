# Email delivery

Everything about outgoing mail, and the replies mail servers send back.

| File | Contents |
|------|----------|
| [`outbox.py`](outbox.py) | `send_email_later()`: queue a templated email. Start here |
| [`sender.py`](sender.py) | The mail backend, chosen by configuration |
| [`templates.py`](templates.py) | Renders the compiled templates |
| [`unsubscribe.py`](unsubscribe.py) | One-click unsubscribe headers and links |
| [`bounces.py`](bounces.py) | Reads bounce reports and stops mailing dead addresses |
| [`complaints.py`](complaints.py) | A spam complaint ends all optional mail to that person |
| [`compiled/`](compiled/README.md) | Generated HTML and text |

The template sources are in [`backend/email-templates/`](../../email-templates/README.md). Locally, mail lands in Mailpit (http://localhost:8025). Our own mail
server: [`mail/`](../../../mail/README.md). When many mails bounce: [runbook](../../../docs/runbooks/mass-bounce.md).
