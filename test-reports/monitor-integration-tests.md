# monitor-integration test report

## Section: 2026-12-15, test builder (stage 3)

### Scope

- **Step:** `phase1#monitor-integration` (not a plan.md step; log #82). **Branch:** `integrate-workflow-monitoring`, HEAD `177e46b` plus uncommitted changes.
- **Code under test:** new `scripts/wf_event.py` (`work_item_id`, `current_branch`, `build_args`, `main`) and new `scripts/new_step_branch.py` (`branch_name`, `new_work_item_id`, `create`, `main`); `config/monitor.example.json`.
- **Not tested (docs only):** CLAUDE.md section, the three agent files, README, .gitignore.
- **New test files:** `tests/unit/test_wf_event.py` (41 tests collected), `tests/unit/test_new_step_branch.py` (27 collected). scripts/ is not a package; the tests import it through `sys.path`.
- **Method:** each test builds a temporary git repo (`git init -b main`, empty commits with or without a `Work-Item:` trailer). The monitor logger is replaced by a fake script that writes its argv to a JSON file, so no server or network is used. Expected values are written out by hand. `create` takes a recording `report` function. No test calls the real logger.
- **No `req` marks:** this step has no requirement IDs in requirements.md (it is workflow tooling), so the tests are not tagged and trace_report is unchanged (80/94 covered, same as before).

### Summary

| | |
|---|---|
| New tests | **68** (all pass); whole suite **265 passed, 0 failed** |
| ruff | clean |
| Coverage `scripts/wf_event.py` | 99 % (miss: line 125, `sys.exit(main())` under `__main__`) |
| Coverage `scripts/new_step_branch.py` | 98 % (miss: line 80, the same `__main__` line) |
| `monitor.example.json` validator test | ran (not skipped): `monitor/` is checked out here |

Mutation spot checks (on the source, restored after each): dropping the "no trailer" guard, removing `--branch` from the rejected flags, making plan stages append an extra argument, removing the `origin/main` fallback, and changing the trailer key in `create` and the empty-commit flag. Every mutation made at least one test fail. The `--branch` mutation first survived because my sed missed the line; it was caught on the corrected edit.

### Tests (`test_wf_event.py`)

| Test | Code under test | What it proves, and what wrong code it catches |
|---|---|---|
| `test_work_item_id_reads_trailer` | `work_item_id` | A branch whose first commit has `Work-Item: aaaa...` gives exactly that id. Catches a wrong trailer key or format. |
| `..._newest_trailer_wins` | `work_item_id` | Two trailers on the branch plus a later commit with no trailer: the newest trailer is returned, not the first and not None. |
| `..._none_without_trailer` | `work_item_id` | A branch with plain commits gives None. |
| `..._ignores_trailer_already_on_main` | `work_item_id` | A trailer on a commit that is already on `main` is not counted (the `main..HEAD` range). Catches a bare `git log` that reads all history. |
| `..._on_main_itself_is_none` | `work_item_id` | On `main` the range is empty, so None. |
| `..._origin_main_fallback` | `work_item_id` | With the local `main` deleted and `refs/remotes/origin/main` present, the id is still found. Catches the fallback being removed (mutation checked). |
| `..._no_main_at_all` | `work_item_id` | Neither ref exists: None, not an exception. |
| `test_current_branch` | `current_branch` | Returns `feat/m1-x`. |
| `test_git_failure_raises_usage_error` | `_git` | A directory that is not a repo gives `UsageError`, not a raw CalledProcessError. |
| `test_build_args_work_item_stage_appends_git_fields` (6, one per work-item role) | `build_args` | For each of the six stages the result is argv + `--work-item <id> --repo hadrian --branch feat/m1-x`, in that order. Catches a role missing from the list or wrong fields. |
| `test_build_args_plan_stage_passes_through` (6) | `build_args` | Each plan-level stage is returned unchanged, even in a repo with no trailer. Catches adding git fields or requiring a trailer. |
| `test_build_args_flush` | `build_args` | `flush` needs no role. |
| `test_build_args_bad_command` (2) | `build_args` | Empty argv and an unknown command give `UsageError`. |
| `test_build_args_rejects_caller_git_fields` (3) | `build_args` | `--work-item`, `--repo` and `--branch` supplied by the caller are each refused. Catches dropping any one of the three. |
| `..._requires_role`, `..._role_flag_without_value` | `build_args`/`_role` | No `--role`, and `--role` as the last argument, both give an error. |
| `..._unknown_role` | `build_args` | `--role wizard` is refused. |
| `..._work_item_stage_without_trailer` | `build_args` | A work-item stage on a branch with no trailer gives `UsageError` naming `Work-Item` (mutation checked). |
| `test_stage_lists_are_the_twelve_disjoint` | constants | 6 + 6 = 12 distinct stages. |
| `test_main_runs_logger_with_built_args` | `main` | The fake logger receives the full built argv and `main` returns its exit code 0. |
| `..._plan_stage_sent_without_git_fields` | `main` | A plan-level call reaches the logger unchanged. |
| `..._returns_logger_exit_code` | `main` | The logger exiting 7 gives `main` 7. |
| `..._usage_error_exits_2_and_does_not_call_logger` | `main` | Exit 2, a `wf_event:` message on stderr, and the logger is never run. |
| `..._work_item_stage_without_trailer_exits_2` | `main` | Same for a missing trailer. |
| `..._missing_logger_exits_0_with_note` | `main` | A missing logger file gives exit 0 and a "monitor/ is empty" note. Catches a failing exit in a public clone. |
| `..._uses_sys_argv_when_argv_none` | `main` | With `argv=None` it reads `sys.argv[1:]`. |
| `test_example_config_passes_monitor_validator` | `config/monitor.example.json` | Runs `python -m agentic_dev_monitor.config --check` with `PYTHONPATH=monitor/src`; must exit 0. Skips with a reason if `monitor/src` is missing. |
| `test_example_config_names_the_wrapper_repo` | config vs `REPO_NAME` | The config has a repo named like `REPO_NAME` with `landed_branch` equal to `LANDED_BRANCH`, so the wrapper's `--repo hadrian` matches the config. |

### Tests (`test_new_step_branch.py`)

| Test | Code under test | What it proves |
|---|---|---|
| `test_branch_name_valid` (3) | `branch_name` | `M1`+`config-model` gives `feat/m1-config-model`; `M12`, `P0` also work. Step is lower-cased. |
| `test_branch_name_bad_step` (8) | `branch_name` | `""`, `m1`, `M`, `M123`, `X1`, `P1`, `"M1 "`, `feat/M1` all raise `ValueError`. Covers the regex edges (anchored, 1-2 digits, only P0). |
| `test_branch_name_bad_name` (7) | `branch_name` | Empty, leading dash, upper case, space, underscore, slash and dot all raise. |
| `test_new_work_item_id_is_32_hex_and_unique` | `new_work_item_id` | 32 lower-case hex digits, two calls differ. |
| `test_create_end_to_end` | `create` | In a temp repo: the branch is checked out; exactly one commit on top of `main`; that commit is empty (no diff vs main); its message starts with `Start M1: ...` and has `Work-Item: <id>`; `wf_event.work_item_id` reads back the same id; the recorded reports are exactly `created` then `ended`, both for `phase1#M1` with role `chunk-start`, with the expected flags and `cwd`. |
| `test_create_invalid_input_makes_nothing` | `create` | A bad step raises before any branch or report. |
| `test_create_missing_base_raises`, `test_create_existing_branch_raises` | `create`/`_git` | A missing base or an existing branch raises `CalledProcessError`. |
| `test_main_success_prints_branch_and_id` | `main` | Prints `feat/m1-x  Work-Item: <id>`, returns 0, passes step/name/title/base (default `main`). |
| `test_main_base_option` | `main` | `--base develop` is passed through. |
| `test_main_value_error_exits_2`, `test_main_git_failure_exits_2` | `main` | Both error kinds give exit 2 and a `new_step_branch:` message. |

### Not covered

- The `if __name__ == "__main__"` lines in both scripts (the logic is in `main`, tested directly).
- `create`/`main` with the real `wf_event.main` as `report` and the real monitor (needs the server; the recording function stands in).
- Failure of the first `git` call leaving a half-made state (e.g. a branch made but the commit fails); the script does not clean up, and no test asserts either way.
- Docs and agent-file changes (CLAUDE.md, README, agent files, .gitignore): not code.

### Bugs found

None. No code under `src/` or `scripts/` was changed.

## Re-run after gaps 2–4 and F-42 (log #85) — 2026-12-15

Gap 1 was accepted as is (one branch per work item, log #84) and is not tested.

### Code changes under test
- `wf_event.work_item_id`: several `Work-Item:` trailers on one commit gives the first, with a warning on stderr (gap 2).
- `new_step_branch.create`: first commit subject is `Start <step>: <title> (phase1#<step>)`, blank line, `Work-Item: <id>` (F-42). If the commit fails, it switches back, deletes the new branch and re-raises `CalledProcessError` (gap 4).
- Gap 3: no code change (`main` already passes `cwd=cwd`); test added.

### Tests added or changed
| Test | Gap | What it proves |
|---|---|---|
| `test_create_end_to_end` (changed, stricter) | F-42 | Line 1 of the message is exactly `Start M1: Configuration and data model (phase1#M1)`, line 2 is blank, and the trailer is still read back. |
| `test_work_item_id_multiple_trailers_first_wins_with_warning` (new) | 2 | Two trailers (`1…`, `2…`) give `1…`; stderr says "2 Work-Item trailers" and "first". Mutation `values[-1]` fails it. |
| `test_work_item_id_single_trailer_no_warning` (new) | 2 | One trailer gives no stderr output. |
| `test_main_runs_logger_in_given_cwd` (new) | 3 | A fake logger records `os.getcwd()`; it equals the `cwd` argument. Mutation dropping `cwd=cwd` fails it. |
| `test_create_commit_failure_removes_branch_and_restores_head` (new) | 4 | Temp repo with no identity (user.name/email unset, `HOME` in tmp, `GIT_CONFIG_GLOBAL=/dev/null`, `GIT_AUTHOR_*`/`GIT_COMMITTER_*` removed): `CalledProcessError` is raised, no report is sent, HEAD is back on `main`, and branch `feat/m1-x` is gone. Mutation turning `branch -D` into `branch --list` fails it. |

### Results
- Full suite: 269 passed, 0 failed. The two touched test files: 72 passed.
- `ruff check tests scripts`: all checks passed.
- Coverage: `scripts/new_step_branch.py` 98% (missing line 92, the `__main__` guard); `scripts/wf_event.py` 99% (missing line 128, the `__main__` guard).
- Three mutation spot-checks (above) each failed the intended test; files restored afterwards.

### Not covered
- The `__main__` guards in both scripts.
- A failure of the first `git switch -c` leaves nothing to clean up, and is covered by the existing missing-base/existing-branch tests.
- Restoring HEAD when the previous HEAD was detached (`previous == "HEAD"`): the code skips the switch; no test.

### Bugs found
None. No code under `src/` or `scripts/` was changed in this re-run.

---

## Re-run after step ids and the walkthrough (log #89) · 2026-12-15

Branch `integrate-workflow-monitoring`; monitor submodule pinned at `3e62455` (index and checkout agree). Item `phase1#monitor-integration`.

### Code changes under test
- `scripts/new_step_branch.py`: new `step_id(step)` (`M1`->`M-1`, `M12`->`M-12`, `P0`->`P-0`; `ValueError` when `STEP_RE` refuses). `create` uses it for the commit message `Start M1: <title> (phase1#M-1)` and for the `created`/`ended` reports.
- CLAUDE.md and the three agent files: logger examples now use `phase1#M-1`.

### Tests added or changed
| Test | Code under test | What it proves / what would fail it |
|---|---|---|
| `test_create_end_to_end` (changed, not weakened) | `new_step_branch.create` | Subject is exactly `Start M1: Configuration and data model (phase1#M-1)` and both reports are for `phase1#M-1`. Returning the unconverted step fails it. |
| `test_step_id_inserts_dash` (5 cases) | `step_id` | `M1`->`M-1`, `M12`->`M-12`, `M0`->`M-0`, `P0`->`P-0`, `M99`->`M-99`, values written by hand. |
| `test_step_id_rejects_non_steps` (9 cases) | `step_id` | `""`, `m1`, `M`, `M123`, `X1`, `P1`, `M-1`, `"M1 "`, `phase1#M1` raise `ValueError` "plan.md step". |
| `test_monitor_ref_regex_reads_create_commit_message` | `create` + monitor `adapters/plans.py:REF` | The monitor's own `REF.findall` on the message `create` wrote gives `[("phase1","M-1")]`; on the old `phase1#M1` form it gives `[]`. Skips when `monitor/src` is missing. Mutation (`step_id` returns the step) fails it. |
| `test_extracts_every_command_in_the_briefs` | brief extraction | 9 commands: CLAUDE.md 1, test-builder 2, test-validator 3, requirements-validator 3; no `<...>` placeholder left. A reworded brief that hides a command, or a new unknown placeholder, fails it. |
| `test_every_command_exits_zero` | `wf_event.main` + scratch server | Each of the 9 commands, run in a temp git repo (main plus a branch whose first commit has a `Work-Item:` trailer) against a scratch server (own free ports, own data dir, own `AGENTIC_DEV_MONITOR_STATE`, `OTEL_EXPORTER_OTLP_ENDPOINT` set), exits 0 and leaves nothing in the spool. Mutation (a bad flag `--phaze` in test-builder.md) fails it. |
| `test_every_role_is_one_of_the_twelve` | briefs | Every `--role` is in the twelve stages. |
| `test_work_item_flags_added_on_work_item_stages_only` | `wf_event.build_args` | Plan-level roles get no `--work-item`; work-item roles get the trailer id and branch; no brief writes `--work-item/--repo/--branch` itself. |
| `test_tree_has_the_agent_step_under_each_named_stage` | server tree via `GET /api/v1/traces/<wi>/tree` | The twelve stage rows are in order; each command's `--role` row holds that agent (`--agent`, or `--from` for the handoff); for `started`/`ended` a span step of that agent exists. Mutation `--phaze` fails it. |
| `test_stage_without_a_brief_stays_empty` | tree | `land` and `completed-mark` have no span (no brief logs them). |
| `test_monitor_checkout_is_the_pinned_commit` | submodule | `git ls-files -s monitor` is mode 160000 and equals `git rev-parse HEAD` in `monitor/`. |

Whole file skips with the reason "monitor/ is empty (private submodule not checked out)" when `monitor/bin/log_workflow_event.py` is missing. Network is 127.0.0.1 only. The scratch server is started in a module fixture and terminated in teardown; the file takes about 1 s.

### Results
- Full suite: 291 passed, 0 failed (about 12 s). `ruff check .`: all checks passed.
- Coverage: `crate_designer` 97% total (unchanged; no `src/` change). `scripts/new_step_branch.py` 98% (missing line 104, the `__main__` guard); `scripts/wf_event.py` 99% (missing line 128, the `__main__` guard).
- Mutation spot-checks, each restored afterwards: `step_id` returning the step unchanged failed 7 tests; a wrong flag in `.claude/agents/test-builder.md` failed 2 tests of the briefs file.
- `scripts/trace_report.py`: 80/94 requirements covered (unchanged by this step; the new tests carry `NFR-03`).

### Not covered
- `__main__` guards in both scripts.
- Plan-level events are checked for their absence of `--work-item` through `build_args`, not by reading the plan's trace back from the server.
- Commands in the briefs that are not written as one backtick span (none today) would not be extracted.
- The `decision` event's verdict row is not read back (the walkthrough asks only for the stage row and agent step).

### Bugs found
None. No code under `src/` or `scripts/` was changed.

## Re-run after gaps 1–2 and the detached-HEAD fix (log #90) · 2026-12-15

Branch `integrate-workflow-monitoring`, item `phase1#monitor-integration`. Files changed (tests only): `tests/unit/test_monitor_briefs.py`, `tests/unit/test_new_step_branch.py`. No code under `src/` or `scripts/` changed by the test builder.

### Tests added
| Test | Code under test | What it proves / what would fail it |
|---|---|---|
| `test_each_command_has_its_owners_role_and_agent` (gap 1) | the 9 brief commands | A hard-coded `OWNERS` table (`test-builder.md` -> `test`/`test-builder`; `test-validator.md` -> `validate`/`test-validator`; `requirements-validator.md` -> `validate`/`requirements-validator`) and the CLAUDE.md example (`handoff`, `--role edit`, `--from editor`, no `--agent`). Each command has exactly one `--role`, one `--agent` (agent files) or one `--from` (CLAUDE.md). Mutations now caught: CLAUDE.md example `--role edit` -> `--role land`; an extra `--role edit` added to a test-builder line. |
| `test_each_stage_row_holds_its_owners_agent` (gap 1) | scratch server tree | The `test`, `validate` and `edit` rows of the read-back tree hold `test-builder`, `test-validator`, `requirements-validator` and `editor` (hard-coded, not read from the command). Fails with the `land` mutation (the `edit` row loses `editor`). |
| `test_every_command_starts_with_the_real_script_path` (gap 2) | brief commands | `scripts/wf_event.py` exists in the repo; all 9 commands start with `python` or `.venv/bin/python` plus that path. |
| `test_one_command_run_as_a_real_subprocess_reaches_the_tree` (gap 2, note 3) | `scripts/wf_event.py` as `__main__` | The test-validator `decision` command (verdict changed to `FAIL`, a unique why) runs as `[sys.executable, "scripts/wf_event.py", ...]` with cwd a temp repo (a copy of the script plus a symlink to `monitor/`, so the script's root is the temp repo) and env pointing at the scratch server. Exit 0, and `GET /api/v1/logs?event=workflow.decision` returns exactly one row with that why, `FAIL` and `test-validator`. |
| `test_create_commit_failure_from_detached_head_restores_detached_head` | `new_step_branch.create` | Temp repo detached at `HEAD~1` (not main's tip), no git identity: `create` raises `CalledProcessError`, branch `feat/m1-x` is gone, HEAD is still detached at the same sha. Mutation (`--detach main`) fails it. |
| `test_create_commit_failure_returns_to_a_third_branch` | `create` | Start on `dev` (not main, not the base): HEAD returns to `dev` at its sha, new branch gone. Mutation (the `previous` branch switch disabled) fails it, along with the older restore test. |

### Results
- Full suite: 297 passed, 0 failed (about 11 s). `ruff check .`: all checks passed (two lint findings in my first draft were fixed).
- Coverage: `crate_designer` 97% (unchanged). `scripts/new_step_branch.py` 98% (missing: `__main__` guard); `scripts/wf_event.py` 99% (missing: `__main__` guard in-process; the subprocess test runs a copy).
- Mutation spot-checks (each restored, files compared identical): CLAUDE.md example `--role land` fails 2 tests; extra `--role edit` fails 1; `--detach main` fails 1; disabled branch switch fails 2.
- `scripts/trace_report.py`: 80/94 (unchanged).

### Not covered
- `__main__` guards.
- The subprocess test runs a copy of `wf_event.py` in the temp repo, not the repo's own file at its own path (which would use the real branch's work-item); the repo's file existence and the command prefix are asserted separately.
- The server's `/logs` row shape is read as text (why, verdict, agent), not field by field.
- Plan-level events are not read back from the plan's trace.

### Bugs found
None.
