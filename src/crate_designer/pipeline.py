"""One run: intake -> design -> render -> store, with step timings (NFR-05).

PROTOTYPE: the independent checker (M7) is not wired in yet.
"""

from __future__ import annotations

import logging
import time
from dataclasses import dataclass

from .blueprint.renderer import render
from .config import Settings
from .design.designer import design_order
from .intake.manifest_file import ManifestFileSource
from .model.design import Design
from .model.order import Order
from .storage.base import BlueprintRef, BlueprintStore

log = logging.getLogger("crate_designer")


@dataclass
class RunResult:
    order: Order
    design: Design
    blueprint: BlueprintRef


def load_order(settings: Settings) -> Order:
    return ManifestFileSource(settings.runtime.manifest_path, settings).load()


def run(settings: Settings, store: BlueprintStore) -> RunResult:
    t0 = time.perf_counter()
    order = load_order(settings)
    t1 = time.perf_counter()
    design = design_order(order, settings)
    t2 = time.perf_counter()
    html = render(design, order, settings)
    t3 = time.perf_counter()
    ref = store.save(order.order_id, html, design.model_dump_json(indent=2))
    t4 = time.perf_counter()
    log.info(
        "run order=%s intake=%.0fms design=%.0fms render=%.0fms store=%.0fms",
        order.order_id,
        *(1000 * x for x in (t1 - t0, t2 - t1, t3 - t2, t4 - t3)),
    )
    return RunResult(order=order, design=design, blueprint=ref)
