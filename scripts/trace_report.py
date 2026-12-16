"""Requirement ID -> tests matrix (NFR-03).

Reads every P1 and F requirement from requirements.md and every
``@pytest.mark.req(...)`` tag under tests/, then writes reports/traceability.md.

    python scripts/trace_report.py              # exit 1 if a "Test:" requirement has no test (M12)
    python scripts/trace_report.py --no-fail    # write the report, exit 0 even with gaps

Requirements verified by Demo or Inspect are listed with their method instead.
"""

from __future__ import annotations

import argparse
import ast
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ROW = re.compile(r"^\|\s*([A-Z]{2,4}-\d+)\s*\|\s*(P1|F)\s*\|(.*)\|\s*$")
METHOD = re.compile(r"^\s*(Test|Demo|Inspect)\b", re.I)


def read_requirements(path: Path) -> dict[str, tuple[str, str]]:
    """ID -> (priority, method). Method is Test, Demo or Inspect (Test if unclear)."""
    reqs: dict[str, tuple[str, str]] = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        m = ROW.match(line)
        if not m:
            continue
        rid, prio, rest = m.groups()
        cells = [c.strip() for c in rest.split("|")]
        mm = METHOD.match(cells[-1]) if cells else None
        reqs.setdefault(rid, (prio, mm.group(1).capitalize() if mm else "Test"))
    return reqs


def read_tags(tests_dir: Path) -> dict[str, set[str]]:
    """Requirement ID -> set of 'tests/file.py::test_name'."""
    tags: dict[str, set[str]] = {}
    for path in sorted(tests_dir.rglob("test_*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                continue
            for dec in node.decorator_list:
                if (
                    isinstance(dec, ast.Call)
                    and isinstance(dec.func, ast.Attribute)
                    and dec.func.attr == "req"
                ):
                    for arg in dec.args:
                        if isinstance(arg, ast.Constant) and isinstance(arg.value, str):
                            rel = path.relative_to(ROOT).as_posix()
                            tags.setdefault(arg.value, set()).add(f"{rel}::{node.name}")
    return tags


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument(
        "--no-fail", action="store_true", help="exit 0 even if a Test requirement has no test"
    )
    args = ap.parse_args(argv)

    reqs = read_requirements(ROOT / "requirements.md")
    tags = read_tags(ROOT / "tests")
    unknown = sorted(set(tags) - set(reqs))
    lines = [
        "# Traceability: requirement → tests",
        "",
        "| ID | Pri | Method | Tests |",
        "|---|---|---|---|",
    ]
    gaps = []
    for rid in sorted(reqs, key=lambda r: (r.split("-")[0], int(r.split("-")[1]))):
        prio, method = reqs[rid]
        tests = sorted(tags.get(rid, ()))
        if method == "Test" and not tests:
            gaps.append(rid)
        lines.append(f"| {rid} | {prio} | {method} | {'<br>'.join(tests) or '—'} |")
    covered = len(reqs) - len(gaps)
    lines += [
        "",
        f"**{covered} / {len(reqs)}** requirements covered or verified by Demo/Inspect.",
        f"Without a test: {', '.join(gaps) or 'none'}.",
    ]
    if unknown:
        lines.append(f"Tags that match no requirement: {', '.join(unknown)}.")
    out = ROOT / "reports" / "traceability.md"
    out.parent.mkdir(exist_ok=True)
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"{covered}/{len(reqs)} covered; {len(gaps)} without a test -> {out.relative_to(ROOT)}")
    if unknown:
        print(f"unknown tags: {', '.join(unknown)}")
        return 1
    return 1 if (gaps and not args.no_fail) else 0


if __name__ == "__main__":
    sys.exit(main())
