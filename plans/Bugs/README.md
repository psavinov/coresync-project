# Bugs

One file per bug, `B-NNN-short-name.md`: what happens, how to repeat it, the cause and the fix.

- [`Known-Bugs.md`](Known-Bugs.md): the list with severity and status. Generated.
- [`_TEMPLATE.md`](_TEMPLATE.md): copy it for a new bug and take the next free number.

After a change, run `python3 plans/Bugs/sync-bugs.py`. A fix comes with a test that fails without it. Security problems go to
[`plans/Security/Findings/`](../Security/Findings/README.md) instead.
