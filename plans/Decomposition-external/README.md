# External tasks

Tasks that need someone or something outside this repository: hosting, DNS, Stripe, app stores, a lawyer. Some are done, most
wait for a decision or an account.

- [`PROGRESS.md`](PROGRESS.md): every task with its status. Generated.

There is one folder per plan, with the plan's number and name, and one file per task. `E-12.12` is task 12 of plan 12. The task file is the
source of truth: update it, then run `python3 plans/sync-progress.py`. Don't put other Markdown files into the task folders: the
script reads each one as a task.

Where to start: [overview and deployment guide](../00-overview-run-deploy.md). Tasks without outside needs:
[`plans/Decomposition-internal/`](../Decomposition-internal/README.md).
