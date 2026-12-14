"""LocalFolderStore: timestamped files, never overwritten (BLP-14)."""

from __future__ import annotations

import os
import tempfile
from datetime import datetime, timezone
from pathlib import Path

from .base import SAFE_NAME, BlueprintRef


def _age_key(name: str) -> tuple[str, int]:
    """Oldest first: by timestamp, then by the collision suffix (-2, -3 ... -10 sort as numbers)."""
    stem = name[: -len(".html")].split("_", 1)[1]
    stamp, _, n = stem.partition("-")
    return stamp, int(n) if n else 1


class LocalFolderStore:
    def __init__(self, folder: Path) -> None:
        self.folder = Path(folder)

    def _ref(self, name: str) -> BlueprintRef:
        return BlueprintRef(filename=name, folder=str(self.folder), url=f"/blueprints/{name}")

    def save(self, order_id: str, html: str, design_json: str) -> BlueprintRef:
        self.folder.mkdir(parents=True, exist_ok=True)
        stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%f")[:-3] + "Z"
        base, n = f"{order_id}_{stamp}", 1
        name = f"{base}.html"
        while (self.folder / name).exists():
            n += 1
            name = f"{base}-{n}.html"
        for target, text in ((name, html), (name[:-5] + ".design.json", design_json)):
            fd, tmp = tempfile.mkstemp(dir=self.folder, suffix=".tmp")
            with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as fh:
                fh.write(text)
            os.replace(tmp, self.folder / target)
        return self._ref(name)

    def latest(self, order_id: str) -> BlueprintRef | None:
        if not self.folder.is_dir():
            return None
        names = sorted(
            (p.name for p in self.folder.glob(f"{order_id}_*.html") if SAFE_NAME.match(p.name)),
            key=_age_key,
        )
        return self._ref(names[-1]) if names else None

    def open(self, filename: str) -> bytes:
        if not SAFE_NAME.match(filename):
            raise FileNotFoundError(filename)
        return (self.folder / filename).read_bytes()

    def writable(self) -> bool:
        try:
            self.folder.mkdir(parents=True, exist_ok=True)
            return os.access(self.folder, os.W_OK)
        except OSError:
            return False
