# Report

Compares the effort put into each value with how much it matters to the user.

| File | Contents |
|------|----------|
| [`engine.py`](engine.py) | The calculation. Pure functions |
| [`rules.py`](rules.py) | Thresholds and the algorithm version |
| [`occurrences.py`](occurrences.py) | How often an action was due, and how often it was done |
| [`insights.py`](insights.py) | Problems, tips and wins as stable codes |
| [`rhythm.py`](rhythm.py) | On which days check-ins happen |
| [`whatif.py`](whatif.py) | The score after a hypothetical change |
| [`store.py`](store.py), [`compare.py`](compare.py), [`retention.py`](retention.py) | Snapshots, comparing two of them, how many are kept |
| [`weekly.py`](weekly.py), [`recap.py`](recap.py) | The Sunday snapshot and the weekly recap |

Raise `ALGORITHM_VERSION` in `rules.py` whenever a change moves the numbers: old snapshots keep the version they were made
with. The endpoints are in [`backend/src/controller/report_controller.py`](../controller/report_controller.py).
