# Workflow: Plan and Track a Larger Job

Use when a job has more than about five tasks, several specialists, or several sessions. For less, a short list is enough. The ledger is one JSON file in the project, made with `ledger.py new ledger.json "Name"`, checked and printed by `scripts/ledger.py`.

1. **Requirements.** Split the request into statements that can be observed, one id each, in the user's words where possible. Priority: *critical* (asked for, or the game is broken without it), *high* (the player notices it in the first minutes), *secondary*, *optional*. Anything the user forbade is a requirement too.
2. **Tasks.** Each names its requirements, one role from `references/agents.md`, the files it may touch, what it needs first, and its test, written before the work.
3. **Order.** `ledger.py next ledger.json` gives what can start now, in waves without shared files. Riskiest question first: if the scope cannot be aimed accurately, its model does not matter.
4. **Impact.** Before changing something shared (event, save field, socket name, unit) search for its users and add a regression test for each to the task.
5. **Stages.** After each stage the game builds, runs, and passes the regression list. Set the status then, with the evidence: a number, a file, a test name.
6. **Defects** are tasks: steps, cause, fix, the test that now guards it. A defect found later in something verified sets that task back.
7. **Check.** `ledger.py check ledger.json` refuses verified without evidence, files that are not there, requirements that no task covers, and circles. `ledger.py report ledger.json` writes the table for the final report.

Assets have their own record in `templates/asset-manifest.md`, sounds in `templates/audio-manifest.md`. For a release, `templates/release-report.md`.

Status `implemented` is honest and common; it becomes `verified` only by a run that someone watched or a test that ran.
