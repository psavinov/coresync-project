# Email template sources

One folder per email, with an `.mjml` file (HTML) and a `.txt` file (plain text, subject on the first line) per
language: `en`, `ru`, `es`. How to build, check and preview them: [`backend/email-templates/`](../README.md).

| Template | Sent when |
|----------|-----------|
| **verify_email** | someone signs up and has to confirm the address |
| **reset_password** | a password reset was requested |
| **confirm_email_change** | to the new address, to confirm an email change |
| **email_change_requested** | to the old address, with a way to cancel the change |
| **email_changed** | the email change is complete |
| **password_changed** | the password was changed |
| **new_login** | a login from a new device |
| **security_factor_changed** | a sign-in factor was added or removed |
| **account_inactive** | an unused account is close to being deleted |
| **reminder_due** | an action's reminder is due |
| **digest** | the daily or weekly summary of notifications |
| **support_reply** | support answered a ticket |
| **billing_receipt**, **billing_payment_failed**, **billing_trial_ending** | payment events |

Shared header, footer and styles: [`_partials/`](_partials/README.md). The build skips folders whose name starts with `_`.
