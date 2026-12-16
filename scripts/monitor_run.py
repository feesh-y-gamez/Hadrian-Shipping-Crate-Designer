"""Run the monitor's server and sampler in this one window, until Ctrl+C or the window closes.

    python scripts/monitor_run.py [--config config/monitor.json]

Run it from the repo root (the config's repo path is "."). Why not `monitor/bin/start`: at the pin,
`bin/start` on Windows starts both with no console at all (`DETACHED_PROCESS`), so Windows opens a
new console window for every git command the poller runs, a burst of pop-ups about every 30 s (Q-39,
log #127). Here both run as children of this window and share its console, so their git commands
open no windows. The pinned monitor is not changed.

- The server and sampler write to `<data_dir>/server.log` and `sampler.log`, and their pid files are
  written as `bin/start` writes them, so `python monitor/bin/stop --config config/monitor.json` also
  stops them.
- Refuses to start when either one is already running.
- When one of the two exits, the other is stopped too, and the exit code says which.
"""

from __future__ import annotations

import argparse
import os
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MONITOR_SRC = ROOT / "monitor" / "src"
DEFAULT_CONFIG = Path("config") / "monitor.json"
POLL_SECS = 1.0


def monitor_modules():
    """The monitor's ctl and config modules, imported from the submodule
    (raises SystemExit when it is
    empty).
    """
    if not (MONITOR_SRC / "agentic_dev_monitor").is_dir():
        raise SystemExit("monitor_run: monitor/ is empty; run git submodule update --init")
    sys.path.insert(0, str(MONITOR_SRC))
    from agentic_dev_monitor import config, ctl

    return ctl, config


def child_command(module: str, config_path: str) -> list[str]:
    """The command line of one monitor process: this Python, `-m <module>`, the config file."""
    return [sys.executable, "-m", module, "--config", config_path]


def child_env() -> dict[str, str]:
    """This environment, with the submodule's `src` first on PYTHONPATH."""
    env = dict(os.environ)
    old = env.get("PYTHONPATH")
    env["PYTHONPATH"] = str(MONITOR_SRC) + (os.pathsep + old if old else "")
    return env


def start_children(ctl, cfg, config_path: str) -> dict[str, subprocess.Popen]:
    """Start the server and sampler in this console (no detach flags),
    logs and pid files as bin/start
    has them.
    """
    procs = {}
    for name, module in ctl.PROCESSES:
        with open(os.path.join(cfg["data_dir"], f"{name}.log"), "ab") as log:
            procs[name] = subprocess.Popen(
                child_command(module, config_path),
                stdin=subprocess.DEVNULL,
                stdout=log,
                stderr=log,
                env=child_env(),
            )
        with open(ctl.pid_file(cfg, name), "w") as f:
            f.write(str(procs[name].pid))
    return procs


def stop_children(ctl, cfg, procs: dict[str, subprocess.Popen]) -> None:
    """Stop every child still running and remove the pid files."""
    for name, proc in procs.items():
        if proc.poll() is None:
            proc.terminate()
            try:
                proc.wait(timeout=10)
            except subprocess.TimeoutExpired:
                proc.kill()
        try:
            os.remove(ctl.pid_file(cfg, name))
        except FileNotFoundError:
            pass


def first_exited(procs: dict[str, subprocess.Popen]) -> str | None:
    """The name of a child that has exited, or None while all run."""
    return next((name for name, proc in procs.items() if proc.poll() is not None), None)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--config", default=str(DEFAULT_CONFIG))
    args = ap.parse_args(argv)
    ctl, config = monitor_modules()
    try:
        cfg = config.load(args.config)
    except config.ConfigError as err:
        print(f"config: {err}", file=sys.stderr)
        return 1
    os.makedirs(cfg["data_dir"], exist_ok=True)
    running = [
        name
        for name, _ in ctl.PROCESSES
        if (pid := ctl.read_pid(cfg, name)) and ctl.is_running(pid)
    ]
    if running:
        print(
            f"monitor_run: already running: {', '.join(running)} (stop with monitor/bin/stop)",
            file=sys.stderr,
        )
        return 1
    procs = start_children(ctl, cfg, os.path.abspath(args.config))
    try:
        ctl.flush_spool(cfg)
        print(f"dashboard: {ctl.dashboard_url(cfg)}")
        print("The monitor runs in this window. Ctrl+C or closing the window stops it.", flush=True)
        while (gone := first_exited(procs)) is None:
            time.sleep(POLL_SECS)
        print(
            f"monitor_run: the {gone} exited ({procs[gone].returncode}); stopping the rest",
            file=sys.stderr,
        )
        return 2
    except KeyboardInterrupt:
        print("monitor_run: stopping")
        return 0
    finally:
        stop_children(ctl, cfg, procs)


if __name__ == "__main__":
    sys.exit(main())
