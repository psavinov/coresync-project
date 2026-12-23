# Tips

Short tips that appear once, next to the thing they explain.

| File | Contents |
|------|----------|
| [`registry.js`](registry.js) | The closed list of tips |
| [`rules.js`](rules.js) | When a tip may appear: one at a time, two per visit, never again after being ignored three times |
| [`HintsProvider.js`](HintsProvider.js), [`Hint.js`](Hint.js) | State and display |

The server stores which tips were dismissed and accepts only known ids, so a new tip also goes into
[`backend/src/util/ui_hints.py`](../../../../backend/src/util/ui_hints.py). Design: [tips concept](../../../../plans/Design/UX-Hints.md).
