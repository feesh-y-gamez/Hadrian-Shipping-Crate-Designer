# Phase 1 Build Log

Every prompt given to Claude while building phase 1 of Shipping Crate Designer, word for word, with the steps Claude took. Use it to review each step together. It follows [plan.md](plan.md), milestones M0–M12.

The planning history (entries #1–#28) is in [Planning_Build_LOG.md](Planning_Build_LOG.md). Numbering continues from there.
Open questions live in [Questions for Maxine.md](Questions%20for%20Maxine.md).
The full, word-for-word conversation (every prompt, response, command and result) is written automatically to [conversation_log/](conversation_log/).

**Review status:** ☐ not reviewed · ☑ reviewed

---

<a id="entry-29"></a>
## #29 — Split the build log: planning vs phase 1 · 2026-12-13 · ☐

> before we start, rename current log to Planning_Build_LOG.md and create a new one called "Phase_1_BUILD_LOG.md" we will use the phase one to log everything like we have been doing. ok ?

**Follow-up** *(sent while #29 was in progress)*
> ( everything in this build out phase )

**Steps**
1. Found every reference to `BUILD_LOG.md` outside `conversation_log/` (CLAUDE.md, HANDOFF.md, the questions file, plan.md, the phase-2 doc, `scripts/export_transcript.py`).
2. Renamed `BUILD_LOG.md` → `Planning_Build_LOG.md` with `git mv` (history kept, content unchanged). Appended a closing note pointing to the new log.
3. Created `Phase_1_BUILD_LOG.md` with the same format; it will hold everything in the phase 1 build.
4. Pointed the log links at the new file names: `Log #n` links in the questions file, plan.md, the phase-2 doc and HANDOFF.md now go to `Planning_Build_LOG.md` (#1–#28). Only the link targets changed, no wording; disclosed here per the append-only rule. The old log's own text and `conversation_log/` were not touched, so they still mention `BUILD_LOG.md` as it was then.
5. Updated CLAUDE.md: log every prompt of the build phase in `Phase_1_BUILD_LOG.md`; the planning log is closed; both are append-only.
6. Updated `scripts/export_transcript.py` so new conversation-log headers link both logs.
7. Updated HANDOFF.md: file table lists both logs; next entry #30.
8. Wrote question [Q-14](Questions%20for%20Maxine.md#q-14) (continue numbering at #29 or restart at #1? default: continue).

**Files changed:** `Planning_Build_LOG.md` (renamed from `BUILD_LOG.md`, note appended), `Phase_1_BUILD_LOG.md` (new), `CLAUDE.md`, `HANDOFF.md`, `Questions for Maxine.md`, `plan.md`, `phase-2-intent-considerations.md`, `scripts/export_transcript.py`. Not committed.

**Response:** confirmed the split; phase 1 work is logged in the new file from #29, and the planning log is closed.

<a id="entry-30"></a>
## #30 — M0: project skeleton · 2026-12-13 · ☐

> Start M0

**Follow-up** *(sent while #30 was in progress)*
> btw: while this is going, how can i ensure i can continue this project on another machine ?

**Steps**
1. Created branch `feat/m0-skeleton` from `main` (it carries the uncommitted log-split changes from #28–#29).
2. Wrote `pyproject.toml`: runtime deps (FastAPI, Uvicorn, Jinja2, Pydantic v2, trimesh, numpy, tomli on 3.10) and dev deps (pytest, httpx, pytest-socket, ruff); the `req` marker; `--allow-hosts=127.0.0.1,::1` so tests can only reach loopback; ruff settings (the two planning-era scripts are excluded from lint).
3. Created the package tree from spec §5 under `src/crate_designer/`: every module as a one-line docstring naming its milestone. Added `tests/unit`, `tests/e2e`, `tests/fixtures`, and a short `README.md` (the full one is M12).
4. Extended `.gitignore`: `.venv/`, caches, `blueprints/`, `logs/`, `reports/`.
5. Wrote `tests/conftest.py`, and `tests/test_architecture.py`: walks every module with `ast` and enforces spec §2.2 (checker imports only model + config; model imports nothing; design, cost and blueprint have their forbidden lists; only web knows HTTP). A parametrized self-test proves it catches bad imports, and a test proves non-loopback sockets are blocked.
6. Wrote `scripts/trace_report.py`: reads P1/F rows from requirements.md with their method (Test/Demo/Inspect), reads `@pytest.mark.req` tags, writes `reports/traceability.md`; `--strict` fails on gaps (switched on in M12).
7. Created `.venv` and installed: fastapi 0.162.5, uvicorn 0.54.0, pydantic 2.14.4, trimesh 5.2.5, numpy 2.2.6, pytest 9.2.0, pytest-socket 0.8.1, ruff 0.17.7.
8. Ran the checks: **12 passed**; `ruff check` clean; `ruff format` applied; trace report 29/94 (the rest come with M1–M12).
9. Ticked M0 in plan.md. Updated HANDOFF.md: code status, venv and check commands, and a new §8 "Continuing on another machine" (answer to the follow-up).

**Files changed:** `pyproject.toml`, `README.md`, `.gitignore`, `src/crate_designer/**` (new), `tests/**` (new), `scripts/trace_report.py` (new), `plan.md`, `HANDOFF.md`, `Phase_1_BUILD_LOG.md`. Not committed.

**Response:** M0 is built and green. Explained how to move machines: push, clone, rebuild the venv, open in Claude Code and read HANDOFF.md; raw transcripts and memory don't travel, conversation_log/ does.

<a id="entry-31"></a>
## #31 — Is there a running prototype? · 2026-12-13 · ☐

> do we have a running prototype yet?

**Steps**
1. Checked plan.md: only M0 (skeleton) is built; nothing runs yet. The first clickable version arrives with M11 (web app), and the first useful output from code is M8 (a full design) and M9 (a blueprint).

**Files changed:** `Phase_1_BUILD_LOG.md`.

**Response:** no, not yet. Only the skeleton and test setup exist. Offered a faster path to something visible: a thin end-to-end slice before filling in each stage.

<a id="entry-32"></a>
## #32 — P0: rough end-to-end prototype · 2026-12-13 · ☐

> Prototype first

**Follow-ups** *(sent while #32 was in progress)*
> can you ensure our log shows these steps you are executing ?
> * Read config keys and sample manifest * Write config, model, intake * Write simple design and cost * Write blueprint, storage, web page * Add smoke tests and run everything * Start server and try it in browser * Update plan, handoff and log #32

> ty

**Steps** *(one per task-list item, as asked)*
1. **Read config keys and sample manifest.** Read requirements Appendix A and `Sample Parts/parts.json`. Checked with trimesh that each GLB's bounds match `dimensions_mm` exactly, in the same axis order.
2. **Write config, model, intake.**
   - `config/crate_config.toml`: every Appendix A key, with the web-sourced packaging prices and a 6-item lumber catalog.
   - `config.py`: pydantic sections; `CRATE_CONFIG` override; paths relative to the config file; `config_hash`; errors given as `config error: <key>: <reason>`.
   - Also `errors.py`, `units.py` and `model/order.py`, plus a prototype subset of `model/design.py`.
   - `intake/geometry.py` and `intake/manifest_file.py`: validation, path confinement, size check against the GLB, order lines, stable order ID.
3. **Write simple design and cost.**
   - `packaging.py` is the real DES-17 (+34 mm per axis, 30 kg box limit).
   - `orient.py`: lowest height.
   - `packer.py`: a regular one-tier grid with the smallest crate surface.
   - `structure.py`: skids or runners, deck, bearers under each row, ply walls and lid with cleats, blocking and hold-downs above 15 kg.
   - `designer.py`: one crate per part ID, estimated foam.
   - `cost/calculator.py`: the full CST formula in Decimal.
   - First run: 3 crates, ≈ 1,114 kg, ≈ $6,104.
4. **Write blueprint, storage, web page.**
   - Blueprint: self-contained HTML (Jinja2, inline CSS and SVG) with a PROTOTYPE banner, header, order summary, crates and cost, and per crate: plan and side views, packing list, foam estimate, cut list, assembly steps and cost breakdown. Then the wood spec and the assumed values.
   - Storage: `LocalFolderStore` (timestamped, never overwrites, safe names only) and `InMemoryStore`.
   - `pipeline.py`: intake → design → render → store.
   - Web: FastAPI app (`/`, `/api/orders/current`, `/api/design`, `/blueprints/{name}`, `/healthz`; errors as 422 or 500 with no trace shown) and a one-button page whose JS uses `textContent` only.
   - `__main__.py`: `python -m crate_designer`.
5. **Add smoke tests and run everything.**
   - `tests/test_prototype_smoke.py`: the sample loads (9 / 33 / 621.9 kg); every part is placed once in its own box; boxes fit and don't overlap; the design is deterministic; one click through the web app gives a self-contained blueprint; path traversal returns 404.
   - The first run failed because the SVG `xmlns` URL broke the "no external links" check. Removed it (inline SVG doesn't need it).
   - Fixed 3 lint findings and silenced 2 third-party deprecation warnings. Result: **17 passed**, ruff clean.
6. **Start server and try it in browser.** Added `.claude/launch.json` and started the server in the built-in browser. The page loaded the 9-line manifest. Clicked **Design crates** and got 3 crates. Opened the blueprint and checked the plan view (13 bracket boxes in a 7 × 2 grid) and the side view. The server is left running.
7. **Update plan, handoff and log #32.**
   - plan.md: new **P0** section with the table of prototype shortcuts and the milestone that replaces each.
   - CLAUDE.md: log steps now follow the on-screen task list, one numbered step per item (the follow-up).
   - HANDOFF.md: code status and the start command; next log #33.

**Files changed:** `config/crate_config.toml` (new), `src/crate_designer/**`, `tests/test_prototype_smoke.py` (new), `pyproject.toml`, `.claude/launch.json` (new), `plan.md`, `CLAUDE.md`, `HANDOFF.md`, `Phase_1_BUILD_LOG.md`. Not committed.

**Response:** the prototype runs; summarized what it does and its shortcuts, and that the milestones now replace each shortcut. Confirmed the log follows the task-list steps from now on.

<a id="entry-33"></a>
## #33 — Commit log split, M0 and prototype · 2026-12-13 · ☐

> Commit the working tree changes with a sensible message.

**Steps**
1. **Check working tree.** On branch `feat/m0-skeleton` (not main). Changes from #29–#32: the log split, the M0 skeleton, the P0 prototype, and the doc updates. `.venv/`, `blueprints/` and `reports/` are git-ignored.
2. **Log entry #33.** Wrote this entry.
3. **Commit all changes.** Staged everything, including `conversation_log/`, and committed. Not pushed.

**Files changed:** `Phase_1_BUILD_LOG.md`, plus the commit.

**Response:** reported the commit and branch; push and PR are next if wanted.
