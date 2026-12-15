# monitor-integration test validation

## Section: 2026-12-15, test validator (stage 4)

**Verdict: GAPS FOUND** (all low severity; the core behaviour is well covered and proven).

Step `phase1#monitor-integration` (log #82). Reviewed `scripts/wf_event.py`, `scripts/new_step_branch.py`, `config/monitor.example.json` against `tests/unit/test_wf_event.py` and `tests/unit/test_new_step_branch.py` and the builder's report. Re-ran both files: 68 passed (report claims 68 new tests: matches).

### Findings

| # | Severity | file:line | What is missing or wrong | Suggested test |
|---|---|---|---|---|
| 1 | gap | scripts/wf_event.py:53-60 (`for ref in (landed, origin/landed)`) | Only the case "local main absent, origin/main present" is tested. The preference order when both exist is not. Mutation M4 (origin first) passed. With a stale local `main` or a stale `origin/main`, the wrong base would include or drop commits and could return a trailer from another branch. | Repo with both refs, where `origin/main` is behind `main` and the commit that carries a trailer is on `main` only. Assert `work_item_id` is None on the feature branch. |
| 2 | gap | scripts/wf_event.py:62 (`split(",")[0]`) | Two `Work-Item:` trailers in one commit message are not tested; the "first value" rule is unpinned. Mutation M2 (`[-1]`) passed. | Commit with `Work-Item: aaa..` and `Work-Item: bbb..` in one message. Assert the id the code is meant to return. |
| 3 | weak test | scripts/wf_event.py:122 (`cwd=cwd` for the logger) | The fake logger test does not check the logger runs in `cwd`. Mutation M3 (drop `cwd=cwd`) passed. Low impact (logger path is absolute), but the logger may read relative config. | Fake logger that writes `os.getcwd()` to the output file. Assert it equals `cwd`. |
| 4 | gap, judged minor | scripts/new_step_branch.py:61-63 | Report says cleanup is untested. If `switch -c` works and the empty commit fails (for example no `user.name`), a branch with no trailer is left, and a rerun fails with "branch exists". Not tested and not handled. Worth a test or a one-line fix, but it does not block. | Temp repo with no identity (`GIT_AUTHOR_*` unset, `user.useConfigOnly`). Call `create`, expect `CalledProcessError`. Then assert the intended state (branch removed, or documented as left). |
| 5 | accepted | scripts/wf_event.py:125, scripts/new_step_branch.py:80 | `__main__` guard uncovered. Judged not to matter: one line, and `main` is tested. A subprocess smoke test (`python scripts/wf_event.py flush` with a missing logger, expect exit 0 and the note) would be cheap if wanted. | optional |
| 6 | note | tests/unit/test_wf_event.py:228 | The config-validator test skips where `monitor/` is empty (public clone, CI); in this scratch tree it was skipped, in the main tree it ran. This is by design. | none |

The report's claims were otherwise accurate: tests assert outcomes with hand-written expected values; `test_create_end_to_end` checks branch, one empty commit, message, trailer round trip and the exact two reports.

### Mutation check (scratch worktree `../_tv_scratch`, removed afterwards; builder's mutations not repeated)

| # | File and change | Result |
|---|---|---|
| M1 | wf_event `WORK_ITEM_STAGES`: drop `land` | caught (`test_stage_lists_are_the_twelve_disjoint`) |
| M2 | wf_event trailer parse `[0]` to `[-1]` | **missed** |
| M3 | wf_event `main`: drop `cwd=cwd` on logger run | **missed** |
| M4 | wf_event: try `origin/main` before `main` | **missed** |
| M5 | wf_event `REPO_NAME` changed | caught |
| M6 | new_step_branch `--type feature` to `bug` | caught |
| M7 | new_step_branch `--phase branching` to `editing` | caught |
| M8 | new_step_branch `switch` ignores `base` | caught |
| M9 | new_step_branch `main` stops catching `CalledProcessError` | caught |
| M10 | new_step_branch `NAME_RE` allows underscore | caught |
| M11 | wf_event usage error returns 1 not 2 | caught |
| M12 | new_step_branch: drop `cwd` from the first report call | caught |
| M13 | new_step_branch: change the printed line format | caught |

10 of 13 caught; 3 missed (findings 1-3).

### Coverage

`scripts/wf_event.py` 99 % (missed line 125); `scripts/new_step_branch.py` 98 % (missed line 80). Both are the `__main__` lines.

## Re-run after gaps 2–4 and F-42 (log #85) — 2026-12-15

**Verdict: PASS** (gaps 2, 3, 4 and F-42 are closed by tests that fail when the code is broken). Gap 1 was accepted by Maxine (log #84) and is not re-raised. Two minor findings below, none blocking.

### Baseline
Scratch worktree, the two touched test files: 71 passed, 1 skipped (the monitor-validator test, `monitor/` not checked out here; unchanged and not part of this fix).

### Mutation check (scratch worktree, each reverted)
| # | File / line | Change | Result |
|---|---|---|---|
| 1 | wf_event.py `return values[0]` (gap 2) | `values[-1]` | Caught (multi-trailer test) |
| 2 | wf_event.py `if len(values) > 1` (gap 2) | `> 5`, warning never printed | Caught |
| 3 | wf_event.py `main` `subprocess.run(..., cwd=cwd)` (gap 3) | dropped `cwd=cwd` | Caught (`test_main_runs_logger_in_given_cwd`) |
| 4 | new_step_branch.py `branch -D` (gap 4) | `branch --list` | Caught |
| 5 | new_step_branch.py restore HEAD (gap 4) | `if False:`, no switch back | Caught |
| 6 | new_step_branch.py `raise` after cleanup (gap 4) | `pass`, swallowed error | Caught |
| 7 | new_step_branch.py message (F-42) | dropped ` ({item})` | Caught |
| 8 | new_step_branch.py message (F-42) | removed blank line before trailer | Caught |
| 9 | new_step_branch.py `previous != "HEAD"` | `==` | Caught |
| 10 | new_step_branch.py switch target | `previous` replaced by `base` | **MISSED** |

### Findings
| # | Severity | file:line | What | Suggested test |
|---|---|---|---|---|
| 1 | weak test | scripts/new_step_branch.py:73 (`git switch -q previous`) | Mutation 10 survives: the failure test starts on `main`, which is also the base, so "switch back to the previous branch" and "switch to base" look the same. | Start the temp repo on a third branch `dev`, force the commit to fail, assert HEAD is `dev` afterwards. |
| 2 | gap (low), the builder's not-covered item | scripts/new_step_branch.py:72 | Judged: it is a real defect, not only an untested line. With a detached HEAD, `previous == "HEAD"`, so no switch happens, the new branch stays checked out, and `git branch -D` fails ("cannot delete branch ... used by worktree"; confirmed by hand). The branch without a Work-Item commit is left behind, which is the state gap 4 was meant to prevent. It is an edge case (stage 1 normally starts from a branch), so it does not change the verdict. | Code: when detached, switch to `base` (or `--detach previous`'s hash) before `branch -D`. Test: detached HEAD, failing commit, assert the branch is gone and `CalledProcessError` is raised. |

### Other checks
- Gap 2 test asserts both the returned value (`1…`, not `2…`) and the stderr text; the single-trailer test asserts no stderr. Both independent of the code.
- F-42 test checks line 1 exactly, line 2 blank, and the trailer read back, with the expected string written out in the test.
- Gap 4 test removes git identity so the commit really fails, and asserts error raised, no report sent, HEAD on `main`, branch gone.
- Coverage, as the builder reported: new_step_branch.py 98% (line 92, `__main__` guard), wf_event.py 99% (line 128, `__main__` guard). Changed lines are all executed.

## Re-run after step ids and the walkthrough (log #89) — 2026-12-15

**Verdict: GAPS FOUND** (one real gap, one low). The `step_id` tests are strong; the briefs test follows the walkthrough's step 6 but derives its expectation from the brief it checks. The detached-HEAD finding of the earlier run is open with Maxine and is not re-raised.

### Baseline
Main tree: `test_new_step_branch.py` + `test_monitor_briefs.py` 50 passed. Coverage `new_step_branch.py` 98% (line 104, `__main__` guard); `wf_event.py` 99% in the full run per the builder (line 128, `__main__` guard); the 75% above is only these two test files. Every line of `step_id` and the changed `create` lines is executed. Scratch worktree (tar copy, `.venv` linked, `monitor/` files copied, no `.git`): all pass except `test_monitor_checkout_is_the_pinned_commit`, which needs git metadata for the submodule (expected; it passes in the main tree).

### Checked against walkthrough step 6
| Walkthrough asks | Test | Verdict |
|---|---|---|
| extract every logger command, fill placeholders | `extract_commands`, per-file count and no `<` left | ok |
| scratch server: own config, ports, data folder, `AGENTIC_DEV_MONITOR_STATE` | fixture does all four, plus the OTLP env var | ok |
| run each command "by the path the briefs give" | calls `wf_event.main` in-process, not `python scripts/wf_event.py` as a subprocess; the `python` / `.venv/bin/python` prefix is stripped by the regex | weak (finding 2) |
| read the tree back, the named stage row has that agent's step | `test_tree_has_the_agent_step_under_each_named_stage` | row is taken from the brief itself (finding 1) |
| every `--role` one of the twelve | `test_every_role_is_one_of_the_twelve` | ok |
| `--work-item` on stages 4 to 9 only | `test_work_item_flags_added_on_work_item_stages_only`, via `build_args`; `WORK_ITEM_STAGES` is exactly chunk-start..land (4-9) and the stage-list test pins it | ok |
| checkout at the pinned commit | `test_monitor_checkout_is_the_pinned_commit` (index mode 160000 == HEAD of `monitor/`) | ok; skipped with `monitor/` empty |
| orchestrator doc says how to make id/commit and to put id, repo, branch in every dispatch | not tested (prose) | acceptable, no test can check it |

### Findings
| # | Severity | file:line | What | Suggested test |
|---|---|---|---|---|
| 1 | gap | tests/unit/test_monitor_briefs.py:214-225 (`test_tree_has_the_agent_step_under_each_named_stage`), 187-189 | The expected stage is read from the command's own `--role`, so a brief that names a wrong but valid stage passes (it only proves the server files the event where the brief says). Mutation: CLAUDE.md example `--role edit` to `--role land` passed; so did `--role edit` appended to the requirements-validator `decision` line (first `--role` wins in `opt`). | Hard-code the owner table: `{test-builder: test, test-validator: validate, requirements-validator: validate, CLAUDE.md example (--from editor): edit}` and assert each command's `--role` equals it, and that a command has exactly one `--role`. |
| 2 | weak test (low) | tests/unit/test_monitor_briefs.py:51-58, 111-113 | Commands run in-process via `wf_event.main`, not by the path the brief gives, so a wrong script path or interpreter name in a brief would not show. Only the extraction regex checks the prefix. | Assert each extracted command starts with `scripts/wf_event.py` that exists, and run one of them as `subprocess [sys.executable, ...]` in the scratch repo. |
| 3 | note | builder's "Not covered" | Judged: the four items are fair. `decision` rows not read back is the one worth closing together with finding 1 (read the verdict row for the two validators). Plan-level absence of `--work-item` through `build_args` is adequate. Single-backtick extraction is guarded by the per-file counts (9 commands). | optional: assert the decision verdict text in the tree |

The builder's report matches the code: the 9 commands, 5 + 9 `step_id` cases, the REF test (message gives `[("phase1","M-1")]`), the 291-pass claim not re-run by me (only the two files, 50 passed).

### Mutation check (scratch worktree `/home/claude/_tv_scratch`, removed afterwards; builder's mutations not repeated)
| # | File and change | Result |
|---|---|---|
| 1 | `step_id` returns `M-1` for `M12` (`step[1]` not `step[1:]`) | caught (`test_step_id_inserts_dash[M12-M-12]`) |
| 2 | commit subject cites `phase1#{step}` (`M1`) not the item | caught (`test_monitor_ref_regex_reads_create_commit_message`) |
| 3 | `ended` report uses `phase1#M1` while `created` uses `M-1` | caught (`test_create_end_to_end`) |
| 4 | test-validator.md `ended` line: agent name misspelt | caught (tree test) |
| 5 | test-builder.md `--outcome dne` | caught (`test_every_command_exits_zero`) |
| 6 | test-builder.md `--role test` changed to `--role validate` | caught (tree test: no test-builder step in the validate row of... row check fails) |
| 7 | CLAUDE.md example `--role edit` to `--role land` | **missed** (finding 1) |
| 8 | requirements-validator.md decision line gets an extra `--role edit` | **missed** (finding 1) |

Mutation 6 note: it was caught only because the validate row did not hold `test-builder`... it failed at test_monitor_briefs.py:221, an assertion on the row text; kept as caught. Mutation 7 and 8 were run without the pin test (scratch tree has no `.git`). 6 of 8 caught.

### Coverage
`scripts/new_step_branch.py` 98% (missed line 104, `__main__`); `scripts/wf_event.py` 99% (missed 128, `__main__`) with the full suite. No `src/` change.

## Re-run after gaps 1–2 and the detached-HEAD fix (log #90) · 2026-12-15

**Verdict: PASS.** Both earlier gaps and the detached-HEAD defect are closed; no new gaps.

Method: scratch worktree `../_tv_scratch` (HEAD plus the uncommitted files copied in, `monitor/` copied, `.venv` symlinked), removed afterwards. Baseline there: 99 passed, 1 failed. The failure is `test_monitor_checkout_is_the_pinned_commit`, an artifact of the scratch copy (the submodule is not staged in the worktree index). It passes in the main tree (builder: 297 passed). It was deselected for the mutation runs.

### Mutation check (file, change, result)
| # | Change | Result |
|---|---|---|
| 1 | Re-try: CLAUDE.md:82 example `--role edit` -> `--role land` | CAUGHT (`test_each_command_has_its_owners_role_and_agent`, `test_each_stage_row_holds_its_owners_agent`) |
| 2 | Re-try: extra `--role edit` on test-builder.md:22 | CAUGHT (owner-table test) |
| 3 | Wrong script path `wf_evnt.py` in test-builder.md:22 | CAUGHT (`test_every_command_starts_with_the_real_script_path`, plus 2 more) |
| 4 | test-validator.md first `--agent test-validator` -> `test-builder` | CAUGHT (owner table, tree test) |
| 5 | CLAUDE.md example `--from editor` -> `--from main` | CAUGHT (owner table, stage-row test) |
| 6 | requirements-validator.md `--outcome done` -> `nope` | CAUGHT (exit-zero test, tree test) |
| 7 | new_step_branch.py:83 `--detach previous_sha` -> `--detach "HEAD"` | CAUGHT (detached-HEAD test) |
| 8 | new_step_branch.py:82 `elif previous_sha:` -> `elif False:` | CAUGHT (detached-HEAD test) |
| 9 | new_step_branch.py:80 `previous != "HEAD"` -> `previous` | CAUGHT (detached-HEAD test) |
| 10 | new_step_branch.py:81 restore to `base` instead of `previous` (third-branch case) | CAUGHT (`test_create_commit_failure_returns_to_a_third_branch`) |

10 of 10 caught; the two earlier misses (1, 2) are now caught. All files restored.

### Findings
| # | Severity | Where | Note |
|---|---|---|---|
| 1 | note, not a gap | tests/unit/test_monitor_briefs.py:294-300 (subprocess test) | The test writes `wf_event.py`'s current text into the temp repo and symlinks `monitor/`. The copy is made at test time, so it cannot drift from the repo script. A copy is also needed: `ROOT` comes from `__file__` (wf_event.py:34), so running the repo file would use the real branch's work-item and could write to the real repo. Existence and the command prefix of the real path are asserted separately (line 277). The remaining risk is only a bug that depends on the script's location, and none exists. No test needed. |
| 2 | note | scratch-only | `test_monitor_checkout_is_the_pinned_commit` needs a staged submodule, so it fails in a plain worktree. It is correct for the real tree. |

### Coverage
Unchanged from the builder's figures: `scripts/new_step_branch.py` 98% (missing only the `__main__` guard), `scripts/wf_event.py` 99% (`__main__` guard; the subprocess test runs the copy). The new detach branch (lines 82-83) is exercised by the detached-HEAD test, as mutations 7-9 show.
