"""Interval statistics of a sensor stream (pure; tests/test_timing.py).

A stream has two clocks: the stamp the device or its driver put on each message, and the time the message arrived
here. Comparing them shows irregular delivery (arrival gaps), a device clock that runs at another speed
(stamp span / arrival span far from 1) and stamps that go backwards.
"""

from __future__ import annotations

import math
from dataclasses import asdict, dataclass
from typing import Sequence


@dataclass(frozen=True)
class Intervals:
    count: int = 0
    mean: float = 0.0
    std: float = 0.0
    min: float = 0.0
    p50: float = 0.0
    p99: float = 0.0
    max: float = 0.0


def percentile(sorted_values: Sequence[float], q: float) -> float:
    """Nearest-rank percentile (q in 0..1) of an ascending sequence; 0 when empty."""
    if not sorted_values:
        return 0.0
    index = max(math.ceil(q * len(sorted_values)), 1) - 1
    return sorted_values[min(index, len(sorted_values) - 1)]


def intervals(times: Sequence[float]) -> Intervals:
    """Statistics of the differences between consecutive times (seconds)."""
    if len(times) < 2:
        return Intervals()
    d = sorted(b - a for a, b in zip(times, times[1:]))
    mean = sum(d) / len(d)
    var = sum((v - mean) ** 2 for v in d) / len(d)
    return Intervals(len(d), mean, math.sqrt(var), d[0], percentile(d, 0.5), percentile(d, 0.99), d[-1])


@dataclass(frozen=True)
class StreamReport:
    messages: int
    rate_hz: float            # by arrival
    arrival: Intervals
    stamp: Intervals
    backwards: int            # stamps not later than the one before
    gaps: int                 # arrival intervals longer than gap_factor * the median interval
    clock_ratio: float        # stamp span / arrival span; 1 = the device clock runs at our speed
    irregular: float          # share of arrival intervals outside median * (1 +- tolerance)

    def as_dict(self) -> dict:
        return asdict(self)


def stream_report(stamps: Sequence[float], arrivals: Sequence[float], gap_factor: float = 3.0,
                  tolerance: float = 0.5) -> StreamReport:
    if len(stamps) != len(arrivals):
        raise ValueError("stamps and arrivals must have the same length")
    n = len(arrivals)
    arrival = intervals(arrivals)
    stamp = intervals(stamps)
    if n < 2:
        return StreamReport(n, 0.0, arrival, stamp, 0, 0, 0.0, 0.0)
    span = arrivals[-1] - arrivals[0]
    d = [b - a for a, b in zip(arrivals, arrivals[1:])]
    median = arrival.p50
    gaps = sum(1 for v in d if median > 0 and v > gap_factor * median)
    off = sum(1 for v in d if median > 0 and abs(v - median) > tolerance * median)
    backwards = sum(1 for a, b in zip(stamps, stamps[1:]) if b <= a)
    ratio = (stamps[-1] - stamps[0]) / span if span > 0 else 0.0
    return StreamReport(n, (n - 1) / span if span > 0 else 0.0, arrival, stamp, backwards, gaps, ratio, off / len(d))


def usable_for_fusion(report: StreamReport, max_irregular: float, max_clock_error: float) -> tuple[bool, list[str]]:
    """Rule of thumb for an IMU that a LiDAR-inertial filter integrates: steady delivery, a sane clock, no steps back.

    The limits come from the robot's config. Returns (usable, reasons it is not).
    """
    why = []
    if report.messages < 2:
        why.append("no data")
    if report.backwards:
        why.append(f"{report.backwards} stamps go backwards")
    if report.gaps:
        why.append(f"{report.gaps} gaps")
    if report.irregular > max_irregular:
        why.append(f"{report.irregular:.1%} of the intervals are irregular (limit {max_irregular:.1%})")
    if report.messages >= 2 and abs(report.clock_ratio - 1.0) > max_clock_error:
        why.append(f"device clock runs at {report.clock_ratio:.3f}x (limit 1 +- {max_clock_error:g})")
    return (not why, why)
