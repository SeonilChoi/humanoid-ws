"""Is the robot's pose in the map known? Pure rules: no ROS, no clock, no I/O (tests/test_judge.py).

The localizer says where the robot is; this says whether that answer may be used. "Unknown" is the safe side:
no data, old data, a wide covariance, a failed scan match and a jump that no robot could make all mean unknown,
and so does the time right after start. Known comes back only after the inputs were good for a while.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from enum import Enum
from typing import Optional, Sequence


class Reason(str, Enum):
    OK = "ok"
    STARTING = "starting"            # nothing good seen yet
    NO_CLOUD = "no_cloud"            # the LiDAR stopped sending (unplugged, covered driver, dead link)
    NO_POSE = "no_pose"              # the localizer stopped answering
    BAD_VALUE = "bad_value"          # NaN / infinite pose or covariance
    COVARIANCE = "covariance"        # the localizer's own uncertainty is too wide
    ALIGNMENT = "alignment"          # the localizer reports a failed or lost scan match
    FEW_POINTS = "few_points"        # too few points in the cloud (sensor covered)
    JUMP = "jump"                    # the pose moved faster than the robot can
    RECOVERING = "recovering"        # inputs are good again, waiting out recover_time


@dataclass(frozen=True)
class Limits:
    """All values come from the robot's config file; none has a default here on purpose."""

    cloud_timeout: float       # s without a point cloud
    pose_timeout: float        # s without a pose from the localizer
    max_position_std: float    # m, larger of the x and y standard deviations
    max_yaw_std: float         # rad
    min_points: int            # points per cloud; 0 turns the check off
    max_speed: float           # m/s, faster pose changes are jumps; 0 turns the check off
    jump_margin: float         # m, allowed on top of max_speed * dt (localizer noise)
    recover_time: float        # s of good inputs before the pose counts as known again

    def __post_init__(self) -> None:
        for name in ("cloud_timeout", "pose_timeout", "max_position_std", "max_yaw_std", "recover_time"):
            if not getattr(self, name) > 0.0:
                raise ValueError(f"{name} must be > 0")
        if self.min_points < 0 or self.max_speed < 0.0 or self.jump_margin < 0.0:
            raise ValueError("min_points, max_speed and jump_margin must be >= 0")


@dataclass(frozen=True)
class Verdict:
    known: bool
    reason: Reason
    position_std: Optional[float] = None   # m, from the last pose (None before the first)
    yaw_std: Optional[float] = None        # rad


def position_std(covariance: Sequence[float]) -> float:
    """Larger standard deviation of x and y from a row-major 6x6 pose covariance (x, y, z, roll, pitch, yaw)."""
    return math.sqrt(max(covariance[0], covariance[7], 0.0))


def yaw_std(covariance: Sequence[float]) -> float:
    return math.sqrt(max(covariance[35], 0.0))


class PoseJudge:
    """Feed it what arrives (on_cloud, on_pose, on_alignment) and ask evaluate(now). Times are one monotonic clock."""

    def __init__(self, limits: Limits):
        self.limits = limits
        self._cloud_time: Optional[float] = None
        self._cloud_points: Optional[int] = None
        self._pose_time: Optional[float] = None
        self._pose_xy: Optional[tuple[float, float]] = None
        self._position_std: Optional[float] = None
        self._yaw_std: Optional[float] = None
        self._bad_value = False
        self._alignment_ok = True
        self._jump = False
        self._good_since: Optional[float] = None
        self._was_known = False

    def on_cloud(self, now: float, points: int) -> None:
        self._cloud_time = now
        self._cloud_points = points

    def on_alignment(self, ok: bool) -> None:
        """The localizer's own verdict on its last scan match, when it gives one (diagnostics, status topic)."""
        self._alignment_ok = bool(ok)

    def on_pose(self, now: float, x: float, y: float, covariance: Sequence[float]) -> None:
        values = [x, y, covariance[0], covariance[7], covariance[35]] if len(covariance) == 36 else [math.nan]
        self._bad_value = not all(math.isfinite(v) for v in values)
        if self._bad_value:
            self._pose_time = now
            return
        lim = self.limits
        self._jump = False
        if lim.max_speed > 0.0 and self._pose_xy is not None and self._pose_time is not None:
            dt = max(now - self._pose_time, 0.0)
            moved = math.hypot(x - self._pose_xy[0], y - self._pose_xy[1])
            self._jump = moved > lim.max_speed * dt + lim.jump_margin
        self._pose_time = now
        self._pose_xy = (x, y)
        self._position_std = position_std(covariance)
        self._yaw_std = yaw_std(covariance)

    def _fault(self, now: float) -> Optional[Reason]:
        lim = self.limits
        if self._cloud_time is None and self._pose_time is None:
            return Reason.STARTING
        if self._cloud_time is None or now - self._cloud_time > lim.cloud_timeout:
            return Reason.NO_CLOUD
        if lim.min_points > 0 and (self._cloud_points or 0) < lim.min_points:
            return Reason.FEW_POINTS
        if self._pose_time is None or now - self._pose_time > lim.pose_timeout:
            return Reason.NO_POSE
        if self._bad_value:
            return Reason.BAD_VALUE
        if not self._alignment_ok:
            return Reason.ALIGNMENT
        if self._position_std is None or self._position_std > lim.max_position_std:
            return Reason.COVARIANCE
        if self._yaw_std is None or self._yaw_std > lim.max_yaw_std:
            return Reason.COVARIANCE
        if self._jump:
            return Reason.JUMP
        return None

    def evaluate(self, now: float) -> Verdict:
        fault = self._fault(now)
        if fault is not None:
            self._good_since = None
            self._was_known = False
            return Verdict(False, fault, self._position_std, self._yaw_std)
        if self._good_since is None:
            self._good_since = now
        if not self._was_known and now - self._good_since < self.limits.recover_time:
            return Verdict(False, Reason.RECOVERING, self._position_std, self._yaw_std)
        self._was_known = True
        return Verdict(True, Reason.OK, self._position_std, self._yaw_std)
