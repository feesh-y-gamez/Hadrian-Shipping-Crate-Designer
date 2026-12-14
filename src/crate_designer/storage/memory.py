"""InMemoryStore for tests (BLP-15)."""

from __future__ import annotations

from .base import BlueprintRef


class InMemoryStore:
    def __init__(self) -> None:
        self.files: dict[str, bytes] = {}
        self._n = 0

    def save(self, order_id: str, html: str, design_json: str) -> BlueprintRef:
        self._n += 1
        name = f"{order_id}_{self._n:020d}Z.html"
        self.files[name] = html.encode("utf-8")
        self.files[name[:-5] + ".design.json"] = design_json.encode("utf-8")
        return BlueprintRef(filename=name, folder="(memory)", url=f"/blueprints/{name}")

    def latest(self, order_id: str) -> BlueprintRef | None:
        names = sorted(n for n in self.files if n.startswith(order_id) and n.endswith(".html"))
        if not names:
            return None
        return BlueprintRef(filename=names[-1], folder="(memory)", url=f"/blueprints/{names[-1]}")

    def open(self, filename: str) -> bytes:
        return self.files[filename]

    def writable(self) -> bool:
        return True
