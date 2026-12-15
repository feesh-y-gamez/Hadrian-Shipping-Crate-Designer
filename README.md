# Shipping Crate Designer

## Start here: the presentation

**Open [presentation/index.html](presentation/index.html) in a browser.** It explains the project: the architecture, the agentic workflow, where phase 1 stands, what is left, and how we got here. It is plain HTML and works offline.

| Page | File |
|---|---|
| Index | [presentation/index.html](presentation/index.html) |
| 1 Architecture | [presentation/4_architecture.html](presentation/4_architecture.html) |
| 2 Agentic workflow | [presentation/5_agentic_workflow.html](presentation/5_agentic_workflow.html) |
| 3 Current state | [presentation/1_current_state.html](presentation/1_current_state.html) |
| 4 What is left (phase 1) | [presentation/2_whats_left.html](presentation/2_whats_left.html) |
| 5 How we got here | [presentation/3_how_we_got_here.html](presentation/3_how_we_got_here.html) |

(The file numbers differ from the page numbers because the pages were reordered later; the links between pages follow the page order.)

---

## Repository

- **GitHub:** https://github.com/feesh-y-gamez/Hadrian-Shipping-Crate-Designer
- **Clone:**
  ```
  git clone https://github.com/feesh-y-gamez/Hadrian-Shipping-Crate-Designer.git
  ```
- **Branches:** `main` is protected by convention: every change comes in on its own branch and pull request (see [CLAUDE.md](CLAUDE.md), "one plan step = one branch = one PR").
- **Workflow monitor (private submodule):** `monitor/` is [rockfish-devs/agentic-dev-monitor](https://github.com/rockfish-devs/agentic-dev-monitor), the dashboard and API that the agentic workflow reports to. That repository is **private**: a plain clone of this repository works for everyone and leaves `monitor/` empty, and only people with access to the monitor can fill it in:
  ```
  git submodule update --init monitor
  ```
  The app and its tests do not need it.

## Run it

Needs **Python 3.10 or newer**. Commands are for Windows; on macOS or Linux use `python3` and `.venv/bin/python` in place of `.venv\Scripts\python`.

1. **Set up once:**
   ```
   python -m venv .venv
   .venv\Scripts\python -m pip install -e ".[dev]"
   ```
2. **Start the server:**
   ```
   .venv\Scripts\python -m crate_designer
   ```
3. **Open** http://127.0.0.1:8080 and click **Design crates**.
4. **The blueprint** is written to `blueprints/` (an HTML file plus the design as JSON). The page links to it; open it in a browser and print it if needed.

The app runs fully offline and only listens on the local machine. Stop it with `Ctrl+C`.

### Input and settings

| What | Where |
|---|---|
| The order (manifest) | [Sample Parts/parts.json](Sample%20Parts/parts.json), plus one `.glb` model per part in the same folder |
| Every setting and price | [config/crate_config.toml](config/crate_config.toml): one file. The values are placeholders until Hadrian confirms them; a bad value stops the app at start-up with a clear message. |

## Test and check

```
.venv\Scripts\python -m pytest
.venv\Scripts\python -m ruff check .
.venv\Scripts\python scripts\trace_report.py
.venv\Scripts\python scripts\compliance_check.py
```

- `pytest` runs the whole suite. Network access is blocked during the tests.
- `trace_report.py` writes `reports/traceability.md`: which requirement each test covers.
- `compliance_check.py` designs the sample order and measures every crate against the rules; it exits with an error if any fails.

## Workflow monitoring

The agentic workflow (CLAUDE.md) reports each stage to the local **agentic-dev-monitor** dashboard. It needs the private `monitor/` submodule (see Repository); without it everything else works and nothing is reported.

```
copy config\monitor.example.json config\monitor.json     (set "path" to this folder)
$env:PYTHONPATH = "monitor\src"; python -m agentic_dev_monitor.server --config config\monitor.json   (own window; Ctrl+C stops it)
```

Open http://127.0.0.1:8765/. Each plan step's branch is one work item (`python scripts\new_step_branch.py M1 config-model "Configuration and data model"` starts one), and `scripts/wf_event.py` sends the stage events (CLAUDE.md, "Workflow monitoring").

## Project documents

| Document | What it is |
|---|---|
| [intent.md](intent.md) → [requirements.md](requirements.md) → [spec.md](spec.md) | What we are building and why; each document is derived from the one before. |
| [plan.md](plan.md) | The build plan: P0, M0, M1 to M12. |
| [ARCHITECTURE.md](ARCHITECTURE.md) | Software architecture of the code, with UML (Mermaid) diagrams. |
| [HANDOFF.md](HANDOFF.md) | Where things stand and what is next. Read it first when you pick up the work. |
| [CLAUDE.md](CLAUDE.md) | Working rules for Claude: the editor workflow, logging and git rules. |
| [phase1-continued-with-monitoring-log.md](phase1-continued-with-monitoring-log.md), [Agentic Workflow Monitoring Log.md](Agentic%20Workflow%20Monitoring%20Log.md), [Phase_1_BUILD_LOG.md](Phase_1_BUILD_LOG.md), [Planning_Build_LOG.md](Planning_Build_LOG.md) | One entry per request: the prompt, the steps taken, the files changed. The current log is the Agentic Workflow Monitoring Log (#81 on: the monitor integration and the PC setup) until M1 starts; phase1-continued-with-monitoring-log takes over from M1. Phase 1 holds #29–#81, Planning #1–#28. |
| [Questions for Maxine.md](Questions%20for%20Maxine.md) | Every open question, with the default in use until it is answered. |
| [intent-requirements-spec-check-phase1.md](intent-requirements-spec-check-phase1.md) | Compliance check of the code against the documents, run by run. |
| [test-reports/](test-reports/) | Test reports and test-validation reports for each step. |
| [conversation_log/](conversation_log/INDEX.md) | Word-for-word transcripts of the Claude Code sessions. |
| [cost-considerations.md](cost-considerations.md), [phase-2-intent-considerations.md](phase-2-intent-considerations.md) | Cost analysis, and ideas parked for phase 2. |

## Folder layout

```
src/crate_designer/   the application (see ARCHITECTURE.md)
tests/                unit and architecture tests
config/               crate_config.toml
Sample Parts/         the sample order: parts.json + GLB models
scripts/              compliance check, traceability report, transcript export
presentation/         the status presentation (start here)
monitor/              agentic-dev-monitor, a private git submodule (see Repository)
.claude/              skills and agent definitions for the agentic workflow
blueprints/, reports/, logs/   generated output (not in git)
maxine_rosa_Builder_part1/     an old snapshot, kept as is
```
