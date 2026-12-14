"""BlueprintStore protocol and BlueprintRef (BLP-13..15)."""

from __future__ import annotations

import re
from typing import Protocol

from pydantic import BaseModel

SAFE_NAME = re.compile(r"^ORD-[0-9a-f]{10}_[0-9TZ]+(-\d+)?\.html$")


class BlueprintRef(BaseModel):
    filename: str
    folder: str
    url: str


class BlueprintStore(Protocol):
    def save(self, order_id: str, html: str, design_json: str) -> BlueprintRef: ...
    def latest(self, order_id: str) -> BlueprintRef | None: ...
    def open(self, filename: str) -> bytes: ...
    def writable(self) -> bool: ...
