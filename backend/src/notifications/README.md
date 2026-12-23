# Notifications

What the app tells a user, and through which channel.

| File | Contents |
|------|----------|
| [`service.py`](service.py) | `notify()`: the one function that creates a notification |
| [`producers.py`](producers.py) | The app events that call it |
| [`model.py`](model.py), [`repository.py`](repository.py) | The inbox document and its storage |
| [`preferences.py`](preferences.py) | Channels per type, quiet hours, morning summary time |
| [`router.py`](router.py) | Decides who also gets an email or a push, and retries |
| [`digests.py`](digests.py), [`morning.py`](morning.py) | Daily and weekly emails, the morning summary |
| [`controller.py`](controller.py) | The inbox API |

Notifications store a code and parameters, not a sentence, so they can be shown in the user's language. A new type needs
an entry in `model.py`, texts in the SPA and in [`backend/src/web_push/text.json`](../web_push/text.json).
