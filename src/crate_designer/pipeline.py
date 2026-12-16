"""One run: intake -> design -> check -> render -> store (spec §2.3), logged as JSON lines with
a step and its duration for each stage (NFR-05, spec §4.9).

The independent checker (M7) runs on every design. If any rule fails, the run stops with
CheckFailed and nothing is written to the store (DES-12, DES-16).
"""

from __future__ import annotations

import logging
import time
from dataclasses import dataclass

from .blueprint.renderer import render
from .checker.rules import CheckReport, check
from .config import Settings
from .design.designer import design_order
from .errors import CheckFailed, CrateDesignerError
from .intake.manifest_file import ManifestFileSource
from .logging_setup import event
from .model.design import Design
from .model.order import Order
from .storage.base import BlueprintRef, BlueprintStore

log = logging.getLogger("crate_designer")


@dataclass
class RunResult:
    order: Order
    design: Design
    report: CheckReport
    blueprint: BlueprintRef


def load_order(settings: Settings) -> Order:
    return ManifestFileSource(settings.runtime.manifest_path, settings).load()


def _ms(since: float) -> float:
    return round((time.perf_counter() - since) * 1000, 1)


def check_failed(report: CheckReport) -> CheckFailed:
    """The error for a design the checker rejects: every failed rule, crate and reason; the
    first failure's rule ID in `rule`."""
    first = report.failures[0]
    reasons = "; ".join(f"{f.rule_id} crate {f.crate_no}: {f.reason}" for f in report.failures)
    return CheckFailed(
        f"the independent checker rejected the design ({len(report.failures)} failed): {reasons}",
        rule=first.rule_id,
    )


def run(settings: Settings, store: BlueprintStore) -> RunResult:
    """Run the whole flow once. Logs `run_start`, one `step` per stage (intake, geometry,
    split, check, render, store) with `duration_ms`, then `run_end`, or `run_failed` with the
    step, the error code, message and rule. Every line carries `order_id` (None until the
    manifest is read)."""
    t_run = time.perf_counter()
    order_id, step = None, "intake"
    try:
        t = time.perf_counter()
        source = ManifestFileSource(settings.runtime.manifest_path, settings)
        order = source.load()
        intake_ms = _ms(t)
        order_id = order.order_id
        event(log, "run_start", order_id=order_id, parts=order.total_parts)
        geometry_ms = round(source.geometry_ms, 1)
        event(log, "step", order_id=order_id, step="intake", duration_ms=intake_ms - geometry_ms)
        event(log, "step", order_id=order_id, step="geometry", duration_ms=geometry_ms)

        step, t = "split", time.perf_counter()
        design = design_order(order, settings)
        event(
            log,
            "step",
            order_id=order_id,
            step="split",
            duration_ms=_ms(t),
            crates=len(design.crates),
        )

        step, t = "check", time.perf_counter()
        report = check(design, settings)
        event(
            log,
            "step",
            order_id=order_id,
            step="check",
            duration_ms=_ms(t),
            passed=report.passed,
            failures=len(report.failures),
        )
        if not report.passed:
            raise check_failed(report)  # nothing is rendered or stored

        step, t = "render", time.perf_counter()
        html = render(design, order, settings)
        event(log, "step", order_id=order_id, step="render", duration_ms=_ms(t))

        step, t = "store", time.perf_counter()
        ref = store.save(order.order_id, html, design.model_dump_json(indent=2))
        event(log, "step", order_id=order_id, step="store", duration_ms=_ms(t), file=ref.filename)
    except CrateDesignerError as exc:
        event(
            log,
            "run_failed",
            logging.ERROR,
            order_id=order_id,
            step=step,
            code=exc.code,
            message=exc.message,
            rule=exc.rule,
            part_id=exc.part_id,
            duration_ms=_ms(t_run),
        )
        raise
    except Exception as exc:
        event(
            log,
            "run_failed",
            logging.ERROR,
            order_id=order_id,
            step=step,
            code="internal_error",
            message=type(exc).__name__,
            duration_ms=_ms(t_run),
        )
        raise
    event(log, "run_end", order_id=order_id, duration_ms=_ms(t_run), file=ref.filename)
    return RunResult(order=order, design=design, report=report, blueprint=ref)
