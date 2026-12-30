"""Compare the estimated position with marked points on the floor (pure; tests/test_markers.py).

The sheet is a CSV with one row per marker: name, true_x, true_y (measured on the floor, map frame, metres) and
est_x, est_y (what the localizer said while the sensor stood on the marker). Extra columns are kept.
"""

from __future__ import annotations

import csv
import math
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, Optional

COLUMNS = ("name", "true_x", "true_y", "est_x", "est_y")


@dataclass(frozen=True)
class MarkerResult:
    name: str
    error: Optional[float]      # m; None when the row has no estimate yet
    ok: Optional[bool]


@dataclass(frozen=True)
class SheetResult:
    rows: tuple[MarkerResult, ...]
    measured: int
    worst: Optional[float]
    passed: bool                # enough markers measured and every one within the limit


def _number(text: Optional[str]) -> Optional[float]:
    try:
        value = float(text) if text is not None and str(text).strip() != "" else None
    except ValueError:
        return None
    return value if value is not None and math.isfinite(value) else None


def compare(rows: Iterable[dict], limit: float, min_markers: int) -> SheetResult:
    out = []
    for row in rows:
        tx, ty = _number(row.get("true_x")), _number(row.get("true_y"))
        ex, ey = _number(row.get("est_x")), _number(row.get("est_y"))
        if None in (tx, ty, ex, ey):
            out.append(MarkerResult(str(row.get("name", "")), None, None))
            continue
        error = math.hypot(ex - tx, ey - ty)
        out.append(MarkerResult(str(row.get("name", "")), error, error <= limit))
    errors = [r.error for r in out if r.error is not None]
    passed = len(errors) >= min_markers and len(errors) == len(out) and all(r.ok for r in out)
    return SheetResult(tuple(out), len(errors), max(errors) if errors else None, passed)


def read_sheet(path: str | Path) -> list[dict]:
    with open(path, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    missing = [c for c in COLUMNS if rows and c not in rows[0]]
    if missing:
        raise ValueError(f"{path}: missing columns {', '.join(missing)}")
    return rows


def write_sheet(path: str | Path, rows: list[dict]) -> None:
    fields = list(COLUMNS) + [k for k in (rows[0].keys() if rows else []) if k not in COLUMNS]
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)
