# AI evaluations

Offline checks of the AI coach on synthetic and hand-labelled data. No user data, no database, no network.

```sh
make ai-evals                                                     # the main set
cd backend/src && ../.venv/bin/python -m ai.evals.skip_themes     # one of the others
```

| File | Checks |
|------|--------|
| [`run.py`](run.py) | Runs every use case and language and compares the scores with [`baseline.json`](baseline.json) |
| [`situations.py`](situations.py) | Generates the synthetic users |
| [`rubric.py`](rubric.py) | How one answer is scored: valid, safe, relevant and so on |
| [`quick_add.py`](quick_add.py), [`quick_add_set.py`](quick_add_set.py) | Sentences → actions |
| [`sharpening.py`](sharpening.py), [`sharpening_set.py`](sharpening_set.py) | Picking the right catalogue goal |
| [`skip_themes.py`](skip_themes.py), [`skip_notes.py`](skip_notes.py) | Themes in skip notes |
| [`safety_semantic.py`](safety_semantic.py) | Crisis wording that the phrase lists miss |
| [`slip_risk_backtest.py`](slip_risk_backtest.py) | The slip-risk model on synthetic histories |

After an intended change, update the baseline with `python -m ai.evals.run --update-baseline` and commit it. The labelled
sets were written before the code they test: don't tune them to fit.
