"""Orthographic views of one crate as inline SVG (BLP-04, BLP-05).

Structure views show the outside of the crate in crate coordinates (mm; x along the length,
y across, z up): the plan with the lid off, the lid, both long sides and both ends. Every
member is its box projected on the view plane, drawn far side first, so nearer members cover
the ones behind them. Packed units are dashed outlines (hidden lines) labelled with the part ID,
never the part's shape.

Loading views show the inside: plan, front and end of the packed units and the foam blocks.

Labels are the members' and foam blocks' own labels, the ones the cut list and the foam cut list
use (spec §4.6). A label is written where its shape shows and the text fits. A label that fits
nowhere is written small on the view where its shape is largest, so every member and foam label
appears on at least one view (BLP-05).
"""

from __future__ import annotations

from dataclasses import dataclass, field

from markupsafe import Markup, escape

from ..model.design import Box3, CrateDesign, Placement

W_PX = 640  # drawing width of a view, in SVG units
H_MAX_PX = 460  # a tall view is scaled down to this height
FONT_PX = 10
SMALL_PX = 7
CHAR_PX = 0.62  # average character width, as a share of the font size
PAD_PX = 34  # room around the drawing for the dimension lines
LID_ROLES = ("lid", "lid_cleat")


@dataclass(frozen=True)
class ViewSpec:
    """One orthographic view: the crate axes that run right (u) and up (v) on the page, the
    axis the viewer looks along, and from which side."""

    key: str
    title: str
    u: int
    v: int
    depth: int
    u_flip: bool  # the u axis runs right-to-left on the page
    from_high: bool  # the viewer stands on the high side of the depth axis


VIEWS = {
    "plan": ViewSpec("plan", "Plan, lid off (from above)", 0, 1, 2, False, True),
    "lid": ViewSpec("lid", "Lid (from above)", 0, 1, 2, False, True),
    "front": ViewSpec("front", "Front long side (from −y)", 0, 2, 1, False, False),
    "back": ViewSpec("back", "Back long side (from +y)", 0, 2, 1, True, True),
    "left": ViewSpec("left", "Left end (from −x)", 1, 2, 0, True, False),
    "right": ViewSpec("right", "Right end (from +x)", 1, 2, 0, False, True),
    "load_plan": ViewSpec("load_plan", "Loading plan (from above, inside)", 0, 1, 2, False, True),
    "load_front": ViewSpec("load_front", "Loading front (inside)", 0, 2, 1, False, False),
    "load_end": ViewSpec("load_end", "Loading end (inside)", 1, 2, 0, True, False),
}
STRUCTURE = ("plan", "lid", "front", "back", "left", "right")
LOADING = ("load_plan", "load_front", "load_end")


@dataclass
class Shape:
    """One box seen in one view, in view millimetres (u right, v up)."""

    u0: float
    u1: float
    v0: float
    v1: float
    near: float  # how close the box's nearest face is to the viewer (larger = nearer)
    cls: str  # "member", "foam" or "unit"
    label: str
    opaque: bool


@dataclass
class View:
    """A view ready to draw: its shapes and the labels chosen for it."""

    spec: ViewSpec
    shapes: list[Shape]
    frame: tuple[float, float, float, float]  # u0, u1, v0, v1 of the drawing
    dims: tuple[float, float]  # the dimension values written under and beside it (mm)
    labels: list[tuple[float, float, str, str]] = field(default_factory=list)  # u, v, text, cls

    @property
    def scale(self) -> float:
        u0, u1, v0, v1 = self.frame
        return min(W_PX / max(u1 - u0, 1.0), H_MAX_PX / max(v1 - v0, 1.0))


def _range(box: Box3, axis: int) -> tuple[float, float]:
    return ((box.x0, box.x1), (box.y0, box.y1), (box.z0, box.z1))[axis]


def unit_box(p: Placement) -> Box3:
    """A placement's packed-unit box in crate coordinates."""
    return Box3(x0=p.x, y0=p.y, z0=p.z, x1=p.x + p.size[0], y1=p.y + p.size[1], z1=p.z + p.size[2])


def _shape(spec: ViewSpec, box: Box3, cls: str, label: str, opaque: bool) -> Shape:
    u0, u1 = _range(box, spec.u)
    if spec.u_flip:
        u0, u1 = -u1, -u0
    v0, v1 = _range(box, spec.v)
    d0, d1 = _range(box, spec.depth)
    return Shape(u0, u1, v0, v1, d1 if spec.from_high else -d0, cls, label, opaque)


def _boxes(crate: CrateDesign, key: str) -> list[tuple[Box3, str, str, bool]]:
    """The boxes a view shows: (box, class, label, opaque), in a fixed order."""
    units = [
        (unit_box(p), "unit", f"{p.part_id} #{p.instance_no}", False) for p in crate.placements
    ]
    if key in LOADING:
        foam = [(f.box, "foam", f.label, True) for f in crate.foam_blocks]
        return foam + units
    if key == "lid":
        return [(m.box, "member", m.label, True) for m in crate.members if m.role in LID_ROLES]
    members = [
        (m.box, "member", m.label, True)
        for m in crate.members
        if key != "plan" or m.role not in LID_ROLES
    ]
    return members + units


def _frame(spec: ViewSpec, crate: CrateDesign, shapes: list[Shape]):
    """The drawing frame and the dimension values: the interior for loading views, the extent
    of the drawn members for structure views (the outer size)."""
    if spec.key in LOADING or not crate.members:
        inside = Box3(x0=0, y0=0, z0=0, x1=crate.interior[0], y1=crate.interior[1],
                      z1=crate.interior[2])  # fmt: skip
        s = _shape(spec, inside, "", "", False)
        frame = (s.u0, s.u1, s.v0, s.v1)
    else:
        solid = [s for s in shapes if s.cls == "member"] or shapes
        frame = (
            min(s.u0 for s in solid),
            max(s.u1 for s in solid),
            min(s.v0 for s in solid),
            max(s.v1 for s in solid),
        )
    return frame, (frame[1] - frame[0], frame[3] - frame[2])


def _text_fits(shape: Shape, text: str, scale: float, font: float) -> bool:
    return (shape.u1 - shape.u0) * scale >= CHAR_PX * font * len(text) + 4 and (
        shape.v1 - shape.v0
    ) * scale >= font + 2


def _points(shape: Shape) -> list[tuple[float, float]]:
    """Candidate label points in a shape: the centre first, then a 3 × 3 grid."""
    cu, cv = (shape.u0 + shape.u1) / 2, (shape.v0 + shape.v1) / 2
    pts = [(cu, cv)]
    for fu in (0.25, 0.5, 0.75):
        for fv in (0.25, 0.5, 0.75):
            p = (shape.u0 + fu * (shape.u1 - shape.u0), shape.v0 + fv * (shape.v1 - shape.v0))
            if p != (cu, cv):
                pts.append(p)
    return pts


def _shown(point: tuple[float, float], shape: Shape, shapes: list[Shape]) -> bool:
    """True when no nearer opaque shape covers `point` of `shape`."""
    u, v = point
    return not any(
        o is not shape
        and o.opaque
        and o.near > shape.near + 1e-6
        and o.u0 < u < o.u1
        and o.v0 < v < o.v1
        for o in shapes
    )


def _build(crate: CrateDesign, keys: tuple[str, ...]) -> list[View]:
    views = []
    for key in keys:
        spec = VIEWS[key]
        shapes = [_shape(spec, *b) for b in _boxes(crate, key)]
        shapes.sort(key=lambda s: (s.cls == "unit", s.near))  # far first; outlines on top
        frame, dims = _frame(spec, crate, shapes)
        views.append(View(spec, shapes, frame, dims))
    return views


def _collides(view: View, u: float, v: float, text: str, font: float) -> bool:
    """True when a label of `text` at (u, v) would overlap a label already on the view."""
    half_w = CHAR_PX * font * len(text) / 2 / view.scale
    half_h = (font + 1) / 2 / view.scale
    for lu, lv, other, cls in view.labels:
        f = SMALL_PX if cls == "small" else FONT_PX
        ow = CHAR_PX * f * len(other) / 2 / view.scale
        oh = (f + 1) / 2 / view.scale
        if abs(lu - u) < half_w + ow and abs(lv - v) < half_h + oh:
            return True
    return False


def _place_labels(views: list[View]) -> None:
    """Label every unit where it fits (BLP-04), every member and foam block where it shows and
    fits, then the rest small, on the view where the shape is largest (BLP-05)."""
    placed: set[str] = set()
    for view in views:
        for shape in reversed(view.shapes):  # nearest first
            if not shape.label or not _text_fits(shape, shape.label, view.scale, FONT_PX):
                continue
            if shape.cls == "unit":
                u, v = (shape.u0 + shape.u1) / 2, (shape.v0 + shape.v1) / 2
                view.labels.append((u, v, shape.label, "unit"))
                continue
            for u, v in _points(shape):
                if _shown((u, v), shape, view.shapes) and not _collides(
                    view, u, v, shape.label, FONT_PX
                ):
                    view.labels.append((u, v, shape.label, shape.cls))
                    placed.add(shape.label)
                    break
    best: dict[str, tuple[float, View, Shape]] = {}
    for view in views:
        for shape in view.shapes:
            if shape.cls == "unit" or not shape.label or shape.label in placed:
                continue
            area = (shape.u1 - shape.u0) * (shape.v1 - shape.v0) * view.scale**2
            if shape.label not in best or area > best[shape.label][0]:
                best[shape.label] = (area, view, shape)
    for label in sorted(best, key=label_key):
        _, view, shape = best[label]
        pts = [p for p in _points(shape) if _shown(p, shape, view.shapes)] or _points(shape)
        u, v = pts[0]
        step = (SMALL_PX + 1) / view.scale
        for p in pts:  # a free spot if there is one, else shift down until clear
            if not _collides(view, *p, label, SMALL_PX):
                u, v = p
                break
        else:
            while _collides(view, u, v, label, SMALL_PX):
                v -= step
        view.labels.append((u, v, label, "small"))


def label_key(label: str) -> tuple[str, int, str]:
    """Sort labels as a person reads them: by prefix, then number (B2 before B10)."""
    head = label.rstrip("0123456789")
    tail = label[len(head) :]
    return (head, int(tail) if tail else 0, label)


def _draw(view: View, crate_no: int) -> Markup:
    u0, u1, v0, v1 = view.frame
    k = view.scale
    w_px, h_px = (u1 - u0) * k, (v1 - v0) * k

    def px(u: float, v: float) -> tuple[float, float]:
        return (u - u0) * k, (v1 - v) * k

    title = f"{view.spec.title}, crate {crate_no}"
    width = (w_px + 2 * PAD_PX) / (W_PX + 2 * PAD_PX)
    out = [
        f'<svg class="view" viewBox="{-PAD_PX} -12 {w_px + 2 * PAD_PX:.0f} '
        f'{h_px + PAD_PX + 24:.0f}" style="width:{width:.0%}" '
        f'role="img" aria-label="{escape(title)}">',
        f'<rect x="0" y="0" width="{w_px:.1f}" height="{h_px:.1f}" class="crate"/>',
    ]
    hidden = view.spec.key not in LOADING  # boxes behind the wood: outline only
    for s in view.shapes:
        x, y = px(s.u0, s.v1)
        cls = "unit hidden" if hidden and s.cls == "unit" else s.cls
        out.append(
            f'<rect x="{x:.1f}" y="{y:.1f}" width="{(s.u1 - s.u0) * k:.1f}" '
            f'height="{(s.v1 - s.v0) * k:.1f}" class="{cls}"/>'
        )
    for u, v, text, cls in view.labels:
        x, y = px(u, v)
        if cls == "unit":  # part ID on every box that has room (BLP-04)
            words = text.split(" ")
            tspans = "".join(
                f'<tspan x="{x:.1f}" dy="{0 if i == 0 else 12}">{escape(t)}</tspan>'
                for i, t in enumerate(words)
            )
            out.append(
                f'<text x="{x:.1f}" y="{y - 6 * (len(words) - 1) + 4:.1f}" '
                f'class="ulabel">{tspans}</text>'
            )
        else:
            size = SMALL_PX if cls == "small" else FONT_PX
            out.append(
                f'<text x="{x:.1f}" y="{y + size / 2 - 1:.1f}" class="lbl {cls}" '
                f'data-label="{escape(text)}">{escape(text)}</text>'
            )
    dw, dh = view.dims
    out.append(
        f'<line x1="0" y1="{h_px + 12:.1f}" x2="{w_px:.1f}" y2="{h_px + 12:.1f}" class="dim"/>'
        f'<text x="{w_px / 2:.1f}" y="{h_px + 26:.1f}" class="dimt">{dw:.0f} mm</text>'
        f'<line x1="-12" y1="0" x2="-12" y2="{h_px:.1f}" class="dim"/>'
        f'<text x="-18" y="{h_px / 2:.1f}" class="dimt" '
        f'transform="rotate(-90 -18 {h_px / 2:.1f})">{dh:.0f} mm</text>'
    )
    out.append("</svg>")
    return Markup("".join(out))


@dataclass(frozen=True)
class CrateViews:
    """All views of one crate, and the member and foam labels written on them."""

    structure: list[tuple[str, Markup]]
    loading: list[tuple[str, Markup]]
    labels: frozenset[str]


def crate_views(crate: CrateDesign) -> CrateViews:
    """The structure and loading views of one crate, labelled together (BLP-04, BLP-05)."""
    keys = (STRUCTURE if crate.members else ()) + LOADING
    views = _build(crate, keys)
    _place_labels(views)
    drawn = [(v.spec.title, _draw(v, crate.crate_no)) for v in views]
    labels = frozenset(t for v in views for _, _, t, cls in v.labels if cls != "unit")
    n = len(drawn) - len(LOADING)
    return CrateViews(structure=drawn[:n], loading=drawn[n:], labels=labels)


def _one(crate: CrateDesign, key: str) -> Markup:
    views = _build(crate, (key,))
    _place_labels(views)
    return _draw(views[0], crate.crate_no)


def plan_view(crate: CrateDesign) -> Markup:
    """The loading plan: units and foam from above, with the interior length and width."""
    return _one(crate, "load_plan")


def front_view(crate: CrateDesign) -> Markup:
    """The loading front: units and foam seen from the front long side, length and height."""
    return _one(crate, "load_front")


def side_view(crate: CrateDesign) -> Markup:
    """The loading end: units and foam seen from the left end, width and height."""
    return _one(crate, "load_end")
