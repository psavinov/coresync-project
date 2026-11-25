"""Outgoing email (plans/11 I-11.01). See sender.py."""
from email_delivery.sender import (ConsoleBackend, EmailMessage, MemoryBackend, SmtpBackend,  # noqa: F401
                                   get_email_sender, set_email_sender)
