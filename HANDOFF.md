# Handoff — where we are (2026-12-12)

**Read this first** if you are picking up the Shipping Crate Designer project (a new agent or a new session). Then read [CLAUDE.md](CLAUDE.md) for the working rules.

## 1. The project in one paragraph

Hadrian ships precision metal parts in custom wooden crates. **Shipping Crate Designer** will be a local Python web server (one user, the shipping manager) with one button. It loads the order manifest `Sample Parts/parts.json` and its 3D models (GLB), designs the crates (how many, what goes in each, structure, lifting), and writes a printable HTML **blueprint** with cut list, fasteners, assembly steps, cost and weight. Phase 1 covers one order; phase 2 adds many orders.

## 2. Status

| Area | State |
|---|---|
| Intent → requirements sync | ✅ Done ([Log #2](BUILD_LOG.md#entry-2)). Requirements edited: DEP-01, ORD-03, DES-04, Appendix C. |
| Spec | ✅ First version: [spec.md](spec.md) (FastAPI, Jinja2, Pydantic, trimesh, TOML config; architecture, data model, algorithms, file manifest, tests). |
| Packing model | ✅ Decided: parts are packed as **bounding boxes** ([Q-1](Questions%20for%20Maxine.md#q-1)). |
| Per-part packaging | 🟡 Maxine chose **bubble wrap + a cardboard box per part** ([Q-9](Questions%20for%20Maxine.md#q-9)). That conflicts with intent.md's "no cardboard" and "bubble wrap not modeled" rules, so it is **blocked on [Q-10](Questions%20for%20Maxine.md#q-10)**. All options and costs: [cost-considerations.md](cost-considerations.md). |
| Implementation plan | ⬜ Not started. |
| Code | ⬜ None yet. |
| Git | Committed on branch **`docs/requirements-spec-packaging`**, pushed to `origin` but not merged into `main` ([Log #14](BUILD_LOG.md#entry-14)). |

## 3. Where everything is

| File | What it is |
|---|---|
| [intent.md](intent.md) | Product intent (what and why). The source of truth. |
| [requirements.md](requirements.md) | Numbered, testable requirements derived from intent. |
| [spec.md](spec.md) | Technical spec derived from requirements. §8 lists its open items. |
| [cost-considerations.md](cost-considerations.md) | Per-part packaging options A–E with cost, weight and risk, plus a recommendation. |
| [Questions for Maxine.md](Questions%20for%20Maxine.md) | Every open and answered question (Q-1…Q-10) with the defaults in use. |
| [BUILD_LOG.md](BUILD_LOG.md) | **History:** one entry per prompt (verbatim), the steps taken, files changed and a response summary. Entries #1–#13. |
| [conversation_log/INDEX.md](conversation_log/INDEX.md) | Index of every session's verbatim log, oldest first, kept up automatically. |
| [conversation_log/](conversation_log/) | **Full verbatim history:** every prompt, response, command and result. Auto-written after every turn by a Stop hook. |
| [CLAUDE.md](CLAUDE.md) | Working rules: keep the logs, record questions, keep the docs in sync. |
| `scripts/export_transcript.py` | Writes conversation_log/ (run by the hook in `.claude/settings.json`). |
| `scripts/packaging_costs.py` | Re-computes the packaging cost tables. |
| `Sample Parts/` | `parts.json` (3 parts, 9 order lines, 33 parts, 621.9 kg) and 3 GLB models. |
| `maxine_rosa_Builder_part1/` (+ `.zip`) | Old snapshot of the docs. Don't edit ([Q-7](Questions%20for%20Maxine.md#q-7)). |

## 4. Open questions (need Maxine)

- **Q-10 (blocking):** may cardboard and bubble wrap be used *inside* the wooden crate? If yes, reword intent.md, then apply [cost-considerations.md §7](cost-considerations.md#7-what-changes-if-d-is-chosen) to the requirements, config and spec.
- **Q-2, Q-3, Q-4:** confirm requirement edits already made (DES-04 clearance exemption, `material` required, Windows support).
- **Q-5:** how to test PDF printing. **Q-6:** check intent against the PDF brief? **Q-7:** what to do with the old snapshot folder. **Q-8:** review-only in phase 1?

## 5. Next steps (in order)

1. Get the **Q-10** answer.
   - **Yes:** update intent.md, requirements.md (new DES-17, DES-04, cut list, CST packaging line, config keys) and spec.md (envelope = part + wrap + box wall; packer packs boxes).
   - **No:** use option A (wooden cells) from cost-considerations.md.
2. Clear the remaining open questions (Q-2…Q-8), or keep their defaults.
3. Write the **implementation plan**: build order and milestones mapped to requirement IDs.
4. Merge `docs/requirements-spec-packaging` into `main` when Maxine is happy, and commit later changes (ask first).
5. Start building, in the order the plan sets.

## 6. Environment notes

- Windows 11, Git Bash. **Python 3.10.11**. `uv` is not installed. `numpy` is installed; `trimesh` is not yet. The spec targets Python ≥ 3.10 with venv + pip.
- The logging hook is live: `.claude/settings.json` has a Stop hook that runs `scripts/export_transcript.py`.

## 7. How to continue the history

Keep following [CLAUDE.md](CLAUDE.md):
- add a BUILD_LOG.md entry for every prompt, starting at **#16**;
- add new questions as **Q-11** onwards;
- conversation_log/ fills itself.
