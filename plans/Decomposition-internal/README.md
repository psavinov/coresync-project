# Internal tasks

The plans cut into tasks that can be built and tested on one machine, without outside services. All of them are done.

- [`PROGRESS.md`](PROGRESS.md): every task with its status. Generated.
- [`NEXT.md`](NEXT.md): what comes next.
- [`NEXT-history/`](NEXT-history/README.md): the earlier waves of work.

There is one folder per plan, with the plan's number and name, and one file per task. `I-09.10` is task 10 of plan 9. Each file has the
goal, the steps, the acceptance criteria and notes for whoever continues.

The **task file is the source of truth**. Update its status and boxes, then run `python3 plans/sync-progress.py`. Don't put other
Markdown files into the task folders: the script reads each one as a task. Work that needs an outside service is in
[`plans/Decomposition-external/`](../Decomposition-external/README.md).
