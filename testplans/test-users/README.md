# Test users

[`create_test_users.py`](create_test_users.py) makes as many ready-to-use accounts as you need in the **local** stack.
Each one has a verified email, the plan you choose, 3–5 values with goals and repeating actions, and six weeks of
check-ins, so Today and the report have something to show from the first login.

## Before you start

- The stack is running: `docker compose --profile web up -d` ([local development](../../docs/local-development.md)).
- `backend/.venv` exists: `make install`.

## Use

From the repository root:

```sh
backend/.venv/bin/python testplans/test-users/create_test_users.py -n 5
```

```
Password for all: 123456
  tester1@example.com: premium, 3 values, 4 goals, 6 actions, 120 check-ins
  tester2@example.com: premium, 3 values, 4 goals, 6 actions, 129 check-ins
  …
```

Log in at http://localhost:8080 with one of the emails and the password.

| Option | What it does | Default |
|--------|--------------|---------|
| `-n`, `--count` | how many users, 1–1000 | 1 |
| `--plan` | `premium`, `free`, or `mixed` (odd numbers Premium, even numbers Free) | `premium` |
| `--password` | one password for all of them | `123456` |
| `--prefix`, `--domain` | emails are `<prefix><number>@<domain>` | `tester`, `example.com` |
| `--weeks` | weeks of past check-ins, 0–52 | 6 |
| `--empty` | no values, goals or actions: the first login opens the setup wizard | off |
| `--reset` | delete the users in this range that already exist and create them again | off |
| `--delete` | delete **every** user this script made, with all their data, and stop | off |
| `--mongo-uri`, `--database` | another local MongoDB, e.g. when `MONGO_PORT` or the password was changed | the compose stack, `coresync` |

```sh
S="backend/.venv/bin/python testplans/test-users/create_test_users.py"   # zsh: run it as ${=S}
$S -n 10 --plan mixed                      # 5 Premium and 5 Free
$S -n 3 --prefix new --empty               # new1…new3@example.com, for testing the setup wizard
$S -n 10 --reset                           # tester1…tester10 as on day one
$S --delete                                # clean up
```

## Good to know

- Running it again leaves existing users alone and only adds the missing numbers.
- A number always gets the same values and goals; dates count back from today. Today's actions are not checked in.
- `--delete` and `--reset` touch only accounts with the `test_user` mark the script sets, never one you signed up
  yourself, even with a matching email.
- Premium is given as a role, as an admin would: there is no Stripe subscription, so Settings › Subscription has
  nothing to manage. For payments see [25-billing-and-subscriptions.md](../25-billing-and-subscriptions.md).
- Reminders are off. The accounts are more than 7 days old, as Community requires, but have no community profile:
  switch it on in Settings › Social & privacy.
- For the AI coach cards on Today see [`seed_coaching_demo.py`](../../backend/src/scripts/seed_coaching_demo.py).
- It refuses any MongoDB that isn't on `localhost`, because the password is known. Don't point it at a tunnel to a
  shared server.

Tests: `backend/test/test_create_test_users.py`.
