# Project instructions

## Commit rules
- Format: `[<task-id>] <summary>`, e.g. `[I-09.10] Add <Icon> component backed by Lucide`.
- The task identifier comes first, in square brackets. Use the plan's task ID (e.g. `I-09.10`); for work outside a planned task use a short tag such as `[chore]`.
- Whole message (subject line) is at most 128 characters and says what was actually done.
- Single-line message; no body unless explicitly requested.
- No co-authoring: never add `Co-Authored-By` or any other attribution/trailer lines.
- Never commit secrets (`.env`, keys, credentials). `plans/` is git-ignored and must stay untracked.
