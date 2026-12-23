# Code metrics

Size and complexity of the code before and after the clean-up.

| Path | Contents |
|------|----------|
| [`SCOPE.md`](SCOPE.md) | What was measured, what was left out and why |
| [`HOTSPOTS.md`](HOTSPOTS.md) | The 20 most complex, most changed files |
| [`collect.sh`](collect.sh) | Measures everything again |
| [`summarize.py`](summarize.py), [`pyimports.py`](pyimports.py) | Summary, and the import graph of the backend |
| [`baseline/`](baseline/README.md) | Before the clean-up |
| [`after/`](after/README.md) | After it |

The tools stay outside the repository; the top of `collect.sh` explains how to install them.
