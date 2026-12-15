"""JSON API routes."""

from __future__ import annotations

from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse

from .. import pipeline
from ..blueprint.renderer import cents
from ..cost.calculator import display_lines, total_of
from ..model.design import Design
from ..model.order import Order


def _manifest_rows(order: Order) -> list[dict]:
    rows = []
    for ln in order.lines:
        p = order.parts[ln.part_id]
        rows.append(
            {
                "line": ln.line_no,
                "part_id": p.id,
                "name": p.name,
                "material": p.material,
                "quantity": ln.quantity,
                "mass_kg": p.mass_kg,
                "dimensions_mm": list(p.dimensions_mm),
            }
        )
    return rows


def _summary(order: Order) -> dict:
    return {
        "order_id": order.order_id,
        "po_number": order.po_number,
        "customer": order.customer,
        "manifest": order.manifest_name,
        "lines": _manifest_rows(order),
        "total_parts": order.total_parts,
        "total_mass_kg": round(order.total_mass_kg, 1),
    }


def _crates(design: Design) -> list[dict]:
    return [
        {
            "crate_no": c.crate_no,
            "contents": c.contents,
            "outer_mm": list(c.outer),
            "gross_kg": c.gross_kg,
            "lift": c.lift.details,
            "cost": cents(c.cost.total),
            "cost_lines": [
                {"name": name, "amount": str(amount)} for name, amount in display_lines(c.cost)
            ],
        }
        for c in design.crates
    ]


def build_router() -> APIRouter:
    r = APIRouter()

    @r.get("/healthz")
    def healthz(request: Request) -> JSONResponse:
        ok = request.app.state.store.writable()
        return JSONResponse(
            status_code=200 if ok else 503,
            content={"ok": ok, **({} if ok else {"reason": "store not writable"})},
        )

    @r.get("/api/orders/current")
    def current(request: Request) -> dict:
        s, store = request.app.state.settings, request.app.state.store
        order = pipeline.load_order(s)
        ref = store.latest(order.order_id)
        return {**_summary(order), "blueprint": ref.model_dump() if ref else None}

    @r.post("/api/design")
    def design(request: Request) -> dict:
        s, store = request.app.state.settings, request.app.state.store
        res = pipeline.run(s, store)
        return {
            **_summary(res.order),
            "crates": _crates(res.design),
            "total_cost": cents(res.design.total_cost),
            "cost_lines": [
                {"name": name, "amount": str(amount)}
                for name, amount in display_lines(total_of(res.design.costs))
            ],
            "total_gross_kg": round(res.design.total_gross_kg, 1),
            "currency": s.cost.currency,
            "notes": res.design.notes,
            "blueprint": res.blueprint.model_dump(),
        }

    return r
