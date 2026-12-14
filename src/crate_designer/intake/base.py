"""OrderSource protocol: anything that can produce an Order (ORD-10)."""

from typing import Protocol

from ..model.order import Order


class OrderSource(Protocol):
    def load(self) -> Order: ...
