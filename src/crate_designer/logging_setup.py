"""JSON-lines logging (M10, NFR-05, spec §4.9).

Each record is one JSON object on one line, written to `log_dir/crate_designer.log` and to the
console: `ts`, `level`, `event` (the message), and any fields given with `event(...)`, such as
`order_id`, `step` and `duration_ms`.
"""

from __future__ import annotations

import json
import logging
import sys
from datetime import datetime, timezone
from pathlib import Path

LOGGER = "crate_designer"
LOG_FILE = "crate_designer.log"
_OURS = "_crate_designer_handler"  # marks the handlers setup_logging added


class JsonFormatter(logging.Formatter):
    """One JSON object per record: ts (UTC, ISO 8601), level, event, then the record's fields.
    An exception, if any, goes in `error` (the trace stays in the log, never on the page)."""

    def format(self, record: logging.LogRecord) -> str:
        line = {
            "ts": datetime.fromtimestamp(record.created, timezone.utc).isoformat(
                timespec="milliseconds"
            ),
            "level": record.levelname,
            "event": record.getMessage(),
            **getattr(record, "fields", {}),
        }
        if record.exc_info:
            line["error"] = self.formatException(record.exc_info)
        return json.dumps(line, default=str, ensure_ascii=False)


def setup_logging(log_dir: Path, level: int = logging.INFO) -> Path:
    """Send the app's log to `log_dir/crate_designer.log` and the console as JSON lines and
    return the file's path. Calling it again replaces the handlers it added before."""
    log_dir = Path(log_dir)
    log_dir.mkdir(parents=True, exist_ok=True)
    path = log_dir / LOG_FILE
    log = logging.getLogger(LOGGER)
    for h in [h for h in log.handlers if getattr(h, _OURS, False)]:
        log.removeHandler(h)
        h.close()
    for handler in (logging.FileHandler(path, encoding="utf-8"), logging.StreamHandler(sys.stderr)):
        handler.setFormatter(JsonFormatter())
        setattr(handler, _OURS, True)
        log.addHandler(handler)
    log.setLevel(level)
    log.propagate = False
    return path


def event(log: logging.Logger, name: str, level: int = logging.INFO, **fields) -> None:
    """Log the event `name` with its fields (they become JSON keys)."""
    log.log(level, name, extra={"fields": fields})
