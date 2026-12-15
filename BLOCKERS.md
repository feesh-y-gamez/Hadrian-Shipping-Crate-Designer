# Blockers and decisions taken without asking (M1–M3 run, log #109)

Maxine (log #109): don't stop for every question; put blockers here and keep going. Each row says what was decided so work could continue, and what needs her.

| # | Step | Blocker or decision | What was done | Needs Maxine |
|---|---|---|---|---|
| B-1 | all | `main` lacks the A14 fix: PR #5 (`fix/a14-waste-ratio`) passed stages 3–5 but is not merged. A14 changes DES-15(b) in requirements and spec, and the same `config.py`, `packer.py`, `model/design.py` that M1–M3 rebuild. | `feat/m1-config-model` is branched from `fix/a14-waste-ratio` (`94b8b2c`), not `main`. M2 and M3 stack on M1. | Merge PR #5 first; then the M1 PR's diff is M1 only. |
| B-2 | all | `main` has no monitoring scripts (`wf_event.py`, `new_step_branch.py`): they are only on `integrate-workflow-monitoring`. | Branches made with `git switch -c`; no monitor events. Maxine said that's fine (log #108). | — |
| B-3 | all | Stage 6 (push, PR) needs Maxine's OK (CLAUDE.md Git rules). | Branches are committed locally, not pushed. | OK to push and open the PRs. |
| B-4 | M1 | The old test `test_assumed_values_lists_every_value_flat` said the lumber catalog is not an assumed value. CFG-05 and spec O-4 say the placeholder strength ratings are "labeled assumed". | The assertion now expects catalog rows (runtime still excluded). | Confirm. |
