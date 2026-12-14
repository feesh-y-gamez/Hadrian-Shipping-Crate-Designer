# Shipping Crate Designer

A local, one-user web app that designs wooden shipping crates for an order and writes a printable HTML blueprint. See [intent.md](intent.md), [requirements.md](requirements.md), [spec.md](spec.md) and the build plan [plan.md](plan.md).

**Status:** M0, project skeleton. The app does nothing yet. The full README comes in M12 (NFR-08).

## Setup (Windows, Git Bash or PowerShell; Python ≥ 3.10)

On macOS/Linux use `python3` and `.venv/bin/python` instead of `.venv\Scripts\python`.

```
python -m venv .venv
.venv\Scripts\python -m pip install -e ".[dev]"
```

## Test

```
.venv\Scripts\python -m pytest
.venv\Scripts\python -m ruff check .
.venv\Scripts\python scripts\trace_report.py
```
