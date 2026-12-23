# Postman collection

Every endpoint of the API with an example request, staff routes included. It also opens in tools that read the Postman
v2.1 format (Insomnia, Bruno, Hoppscotch, newman).

| File | Contents |
|------|----------|
| [`CoreSync.postman_collection.json`](CoreSync.postman_collection.json) | The requests, in folders by topic |
| [`CoreSync.postman_environment.json`](CoreSync.postman_environment.json) | The variables, for the local stack |

## Use it

1. In Postman, **Import** both files and pick the environment **CoreSync local**.
2. Set `baseUrl` (default `http://localhost:8000`), `email` and `password`. `eventsUrl` is the live-notifications
   service (`http://localhost:8001`); behind the production proxy it's the same address as `baseUrl`.
3. Run **Sign-up and login › Log in** (or **Account › Sign up**). It stores `token` and `userId`, and every other request
   sends the token. You can also paste a `token` and `userId` yourself.

Create requests store the new id (`valueId`, `goalId`, `actionId`, …) for the ones that follow, so start with
**Create value**, **Create goal** and **Create action**. Dates in the examples are filled in when you send them.

## Good to know

- **The token lasts 15 minutes.** Log in again when you get 401.
- **Two-step login:** *Log in* answers with an `mfa_token` instead; put your code into *Log in: second step*.
- **Staff** requests need an admin account with two-step on. They act on `targetUserId`, never on yourself.
- **Emailed links** (confirm, reset): copy the token from the link into `emailToken`. Local mail is in Mailpit,
  http://localhost:8025.
- **Private beta:** when `SIGNUP_INVITE_CODES` is set, add `"invite_code"` to the *Sign up* body.
- **Don't run the whole collection at once:** it also contains the delete and log-out requests.
- Optional query parameters and `If-Match` are listed but switched off.
- Keep real tokens and passwords in Postman's *current value*; never commit an exported environment that has them.

## Update it

Both files are generated from the code: don't edit them by hand. After an API change run `make api-postman`. New routes with
a body need an example in [`postman_collection.py`](../../../backend/src/scripts/postman_collection.py); the backend tests
fail when an example is missing or the files are stale.
