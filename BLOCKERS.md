# Blockers and decisions taken without asking (M1–M3 run, log #109)

Maxine (log #109): don't stop for every question; put blockers here and keep going. Each row says what was decided so work could continue, and what needs her.

| # | Step | Blocker or decision | What was done | Needs Maxine |
|---|---|---|---|---|
| B-1 | all | `main` lacks the A14 fix: PR #5 (`fix/a14-waste-ratio`) passed stages 3–5 but is not merged. A14 changes DES-15(b) in requirements and spec, and the same `config.py`, `packer.py`, `model/design.py` that M1–M3 rebuild. | `feat/m1-config-model` is branched from `fix/a14-waste-ratio` (`94b8b2c`), not `main`. M2 and M3 stack on M1. | Merge PR #5 first; then the M1 PR's diff is M1 only. |
| B-2 | all | `main` has no monitoring scripts (`wf_event.py`, `new_step_branch.py`): they are only on `integrate-workflow-monitoring`. | Branches made with `git switch -c`; no monitor events. Maxine said that's fine (log #108). | — |
| B-3 | all | Stage 6 (push, PR) needs Maxine's OK (CLAUDE.md Git rules). | Branches are committed locally, not pushed. | OK to push and open the PRs. |
| B-4 | M1 | The old test `test_assumed_values_lists_every_value_flat` said the lumber catalog is not an assumed value. CFG-05 and spec O-4 say the placeholder strength ratings are "labeled assumed". | The assertion now expects catalog rows (runtime still excluded). | Confirm. |
| B-5 | M3–M6 | "1 test per function" (Maxine, mid-run) can be read several ways. | Read as one test function per code function, cases inside (parametrized), from M3 on; [Q-26](Questions%20for%20Maxine.md#q-26). M1/M2 tests left as written. | Reading confirmed ("yes", (a)). Open: consolidate the M1/M2 tests too? |
| B-6 | M4–M6 | Scope extended to M6 (Maxine, stepping away). | Each step stacks on the previous one: `feat/m4-…` on M3, `feat/m5-…` on M4, `feat/m6-…` on M5. | — |
| B-7 | M8 | **Speed risk.** A 60-unit crate takes 4–7 s to design (structure, strength, foam). M8's splitter will design many candidate crates per order, and UI-08 allows 30 s in total. | M4 and M5 were sped up from 23–28 s (id maps, a pre-filter, foam cut once per layout, restraints only for the kept crate). Watch it in M8; Q-31 item 5. | Decide in M8 whether a time limit or fewer candidates is acceptable. |
| B-8 | M5 | Test validator finding (log #109 step 38): `test_blueprint.py` has many test functions for `render()`. They were written before Q-26, and the new foam test followed the same pattern. | Left as is. | Fold them into one `test_render()`, or leave the tests written before the rule? |
| B-9 | M4–M6 | Stacked branches. M1 → M2 → … → M6, each merged forward (the latest is `58afd39` M5 → M6). The main tree's M1 branch also has uncommitted workflow-rule edits (log #109 step 18: the validator marks plan.md) and the build log. | Nothing pushed; `feat/m6-cost` holds all of M1–M6. | OK to push the six branches and open six stacked PRs (or one PR from `feat/m6-cost`)? |
