# Handoff — where we are (2026-12-13)

**Read this first** if you are picking up the Shipping Crate Designer project (a new agent or a new session). Then read [CLAUDE.md](CLAUDE.md) for the working rules.

## 1. The project in one paragraph

Hadrian ships precision metal parts in custom wooden crates. **Shipping Crate Designer** will be a local Python web server (one user, the shipping manager) with one button. It loads the order manifest `Sample Parts/parts.json` and its 3D models (GLB), designs the crates (how many, what goes in each, structure, lifting), and writes a printable HTML **blueprint** with cut list, fasteners, assembly steps, cost and weight. Phase 1 covers one order; phase 2 adds many orders.

## 2. Status

| Area | State |
|---|---|
| Intent → requirements sync | ✅ Done ([Log #2](Planning_Build_LOG.md#entry-2)). Requirements edited: DEP-01, ORD-03, DES-04, Appendix C. |
| Spec | ✅ First version: [spec.md](spec.md) (FastAPI, Jinja2, Pydantic, trimesh, TOML config; architecture, data model, algorithms, file manifest, tests). |
| Packing model | ✅ Decided: parts are packed as **bounding boxes** ([Q-1](Questions%20for%20Maxine.md#q-1)). |
| Per-part packaging | ✅ **Decided** ([Q-10](Questions%20for%20Maxine.md#q-10), log #24): bubble wrap + its own cardboard box per part, and foam blocks filling every gap. intent.md, requirements.md (DES-17, DES-18, CST-11) and spec.md are updated. Cost ≈ $955 at web-sourced prices ([cost-considerations.md §9](cost-considerations.md)). Wooden blocking for parts over 15 kg is confirmed (Q-11). No full compartments (Q-13). |
| Implementation plan | ✅ [plan.md](plan.md): milestones M0–M12 mapped to requirement IDs (log #26). |
| Code | 🟡 **M0 done** and a **rough end-to-end prototype (P0)** running, on branch `feat/m0-skeleton` (logs #30, #32). 17 tests pass. Start it with `.venv/Scripts/python -m crate_designer` → http://127.0.0.1:8080. Next: **M1** (make config + data model real). |
| Git | PRs #1, #2 and #3 are merged into `main` (log #28). Later changes go on a new branch first. |
| Phase 2 ideas | [phase-2-intent-considerations.md](phase-2-intent-considerations.md) (log #25). |

## 3. Where everything is

| File | What it is |
|---|---|
| [intent.md](intent.md) | Product intent (what and why). The source of truth. |
| [requirements.md](requirements.md) | Numbered, testable requirements derived from intent. |
| [spec.md](spec.md) | Technical spec derived from requirements. §8 lists its open items. |
| [plan.md](plan.md) | Phase 1 build plan: milestones M0–M12 with requirement IDs and done-when checks. |
| [cost-considerations.md](cost-considerations.md) | Per-part packaging options A–E with cost, weight and risk, plus a recommendation. |
| [Questions for Maxine.md](Questions%20for%20Maxine.md) | Every open and answered question (Q-1…Q-13) with the defaults in use. |
| [Phase_1_BUILD_LOG.md](Phase_1_BUILD_LOG.md) | **Current log:** every prompt of the phase 1 build (verbatim), the steps taken, files changed and a response summary. Entries #29 onwards. |
| [Planning_Build_LOG.md](Planning_Build_LOG.md) | **Planning history** (was `BUILD_LOG.md`): entries #1–#28. Closed. |
| [conversation_log/INDEX.md](conversation_log/INDEX.md) | Index of every session's verbatim log, oldest first, kept up automatically. |
| [conversation_log/](conversation_log/) | **Full verbatim history:** every prompt, response, command and result. Auto-written after every turn by a Stop hook. |
| [CLAUDE.md](CLAUDE.md) | Working rules: keep the logs, record questions, keep the docs in sync. |
| `scripts/export_transcript.py` | Writes conversation_log/ (run by the hook in `.claude/settings.json`). |
| `scripts/packaging_costs.py` | Re-computes the packaging cost tables. |
| `Sample Parts/` | `parts.json` (3 parts, 9 order lines, 33 parts, 621.9 kg) and 3 GLB models. |
| `maxine_rosa_Builder_part1/` (+ `.zip`) | Old snapshot of the docs. Don't edit ([Q-7](Questions%20for%20Maxine.md#q-7)). |

## 4. Open questions (need Maxine)

- Q-11 and Q-13 answered (blocking yes, no compartments). **Q-12:** web-sourced prices adopted; real Hadrian prices welcome.
- **Q-2, Q-3, Q-4:** confirm requirement edits already made (DES-04 clearance exemption, `material` required, Windows support).
- **Q-5:** how to test PDF printing. **Q-6:** check intent against the PDF brief? **Q-7:** what to do with the old snapshot folder. **Q-8:** review-only in phase 1?

## 5. Next steps (in order)

1. ~~Q-10…Q-13~~ done (logs #24–#26).
2. Clear the remaining open questions (Q-2…Q-8), or keep their defaults.
3. ~~Implementation plan~~ done: [plan.md](plan.md).
4. ~~Commit and merge logs #23–#27~~ done (PR #3).
5. ~~M0~~ built. Continue with **M1** (config and data model) in [plan.md](plan.md).

## 6. Environment notes

- Windows 11, Git Bash. **Python 3.10.11**. `uv` is not installed. The project venv is `.venv/` (git-ignored): `python -m venv .venv` then `.venv/Scripts/python -m pip install -e ".[dev]"`. Installed: fastapi 0.162, uvicorn 0.54, pydantic 2.14, trimesh 5.2, numpy 2.2, pytest 9.2, pytest-socket 0.8, ruff 0.17.
- Checks: `.venv/Scripts/python -m pytest`, `.venv/Scripts/python -m ruff check .`, `.venv/Scripts/python scripts/trace_report.py`.
- **Moving to another machine:** see §8.
- The logging hook is live: `.claude/settings.json` has a Stop hook that runs `scripts/export_transcript.py`.

## 7. How to continue the history

Keep following [CLAUDE.md](CLAUDE.md):
- add a [Phase_1_BUILD_LOG.md](Phase_1_BUILD_LOG.md) entry for every prompt, starting at **#34**;
- add new questions as **Q-15** onwards;
- conversation_log/ fills itself.

## 8. Continuing on another machine

1. **Push first** (on this machine): commit and push the current branch, including `conversation_log/`. Anything not pushed stays here.
2. On the new machine: install Git, Python ≥ 3.10, GitHub CLI (`gh auth login`) and Claude Code.
3. `git clone https://github.com/feesh-y-gamez/Hadrian-Shipping-Crate-Designer.git`, then check out the working branch (or `main` if it's merged).
4. Create the venv and install (§6). The venv is never committed; it is rebuilt per machine.
5. Open the folder in Claude Code and say "read HANDOFF.md". The logging hook comes with the repo (`.claude/settings.json`), so the logs keep going.
6. What does **not** travel: Claude's raw session transcripts and memory (they live in the user profile on each machine). The committed `conversation_log/` is the portable copy, and BUILD_LOG/Q numbering continues from the files.
