# 21 · Security and privacy (cross-cutting)

### SEC-001 · Users can't see each other's data
- Users: Free and Advanced
- Steps: 1. As Free, open a goal and copy its address (`/app/goals/<id>`). 2. Log in as Advanced and open that address.
- Expected: Advanced sees "not found" or nothing — never Free's goal.

### SEC-002 · Logged-out pages don't leak data
- User: Free
- Steps: 1. Log out. 2. Press the browser Back button.
- Expected: No private data is shown; app pages ask you to log in.

### SEC-003 · Session ends after a week idle
- User: a new account
- Before you start: The developer shortens the idle timeout on the local stack.
- Steps: 1. Stay idle past the timeout. 2. Click anything.
- Expected: You are asked to log in again.

### SEC-004 · Sensitive actions ask "Confirm it's you"
- User: a new account
- Steps: 1. Change email, change password, turn off two-step, make new recovery codes, delete account.
- Expected: Each asks for the password (or passkey/two-step code) first, unless you confirmed in the last few minutes.

### SEC-005 · Unverified admin address gets no staff access
- User: a new, unverified account whose email is on the admin list (developer sets it)
- Steps: 1. Open `/admin/kpis`.
- Expected: "This page is for admins only." until the address is verified.

### SEC-006 · Contact details are blocked where strangers can read
- User: Advanced
- Steps: 1. Try email, phone and links in: an invite note, the bio.
- Expected: Refused in both (COM-008, SOC-009).

### SEC-007 · Community shows no identity before both accept
- Users: Advanced and Premium
- Steps: 1. Look at cards, invites and sent invites before acceptance.
- Expected: Only aliases — never name, email, handle or photo — until an invite is accepted.

### SEC-008 · Cookie consent is respected
- User: nobody
- Steps: 1. "Reject all". 2. Browse the site with DevTools › Network open.
- Expected: No requests to analytics or Google Maps.

### SEC-009 · Data export is complete and private
- User: Free
- Steps: See ACC-060.

### SEC-010 · Account deletion is complete
- User: a new account with values, goals, actions, a picture, community card and a contact
- Steps: 1. Delete the account (ACC-071). 2. Ask the developer to search the database for its ID/email.
- Expected: Nothing personal is left (only anonymous audit records allowed by the privacy policy).

### SEC-011 · Password reset doesn't reveal accounts
- Steps: See AUTH-009, AUTH-010.

### SEC-012 · Login slowdown per account
- Steps: See AUTH-005.

### SEC-013 · Calendar link is private and revocable
- Steps: See ACC-040 – ACC-043.

### SEC-014 · HTTPS and security headers (staging/production only)
- User: any
- Steps: 1. Open the site over `http://`. 2. Check response headers in DevTools.
- Expected: Redirect to `https://`; headers include Strict-Transport-Security, Content-Security-Policy,
  X-Content-Type-Options and Referrer-Policy. No console errors about blocked content.

### SEC-015 · Deleted items are gone for good after 30 days
- User: Free (account has data)
- Before you start: delete a goal (don't undo)
- Steps: 1. Wait until 30 days after the deletion and the nightly clean-up has run (an admin can run it sooner).
- Expected: The goal and its actions are removed from the database; before day 30 they are only hidden.
