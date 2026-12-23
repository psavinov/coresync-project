# AI text templates

The texts and instructions of each AI use case, one JSON file per version: `<use_case>.v<N>.json`, with the strings for
every app language. [`backend/src/ai/templates.py`](../templates.py) loads them.

| Use case | Current file |
|----------|--------------|
| Sharpen a goal | [`goal_sharpening.v1.json`](goal_sharpening.v1.json) |
| Ideas for a custom value | [`custom_value_ideas.v1.json`](custom_value_ideas.v1.json) |
| Explain a report value | [`report_explanation.v1.json`](report_explanation.v1.json) |
| Weekly summary | [`weekly_summary.v2.json`](weekly_summary.v2.json) |
| Suggest a better time | [`reschedule.v1.json`](reschedule.v1.json) |
| Slip-risk hint | [`slip_risk.v1.json`](slip_risk.v1.json) |
| Question after repeated skips | [`reflection_prompt.v1.json`](reflection_prompt.v1.json) |
| Help texts, helplines and example crisis phrases | [`safety.v2.json`](safety.v2.json) |

To change a text, add a new version instead of editing a released one: the version is part of the cache key and of the
stored result. Then run `make ai-evals`. Review the helplines before launch and once a year.
