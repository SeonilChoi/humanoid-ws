"""Enumerations shared by every component (system-architecture.md ch.8, interfaces.md)."""

from __future__ import annotations

from enum import Enum


class TaskResult(str, Enum):
    """Task end result (architecture ch.8 end result table)."""

    SUCCEEDED = "succeeded"
    BLOCKED = "blocked"
    TIMEOUT = "timeout"
    CANCELLED = "cancelled"
    REJECTED = "rejected"
    SAFETY_STOP = "safety_stop"


class TaskSource(str, Enum):
    """Who asked for the task. Set by the receiving side, never by the requester."""

    LLM = "llm"
    BEHAVIOR = "behavior"
    OPERATOR = "operator"
    JOYSTICK = "joystick"


class CommandSource(str, Enum):
    """Who produced a joystick-format command (I3). Separate field from TaskSource."""

    HUMAN = "human"
    BEHAVIOR = "behavior"
    GATEWAY = "gateway"


class PolicyRequest(str, Enum):
    """Discrete policy/posture request (I3). Unknown values are rejected; stand is kept."""

    WALK = "walk"
    STAND = "stand"
    ESTOP = "estop"
    # Reserved (minor version may start using these).
    DOCK = "dock"
    UNDOCK = "undock"
    REST = "rest"
    LOWEST = "lowest"


RESERVED_POLICIES = frozenset(
    {PolicyRequest.DOCK, PolicyRequest.UNDOCK, PolicyRequest.REST, PolicyRequest.LOWEST}
)


class CancelResult(str, Enum):
    ACCEPTED = "accepted"
    ALREADY_TERMINAL = "already_terminal"
    UNKNOWN = "unknown"


class Mode(str, Enum):
    AUTONOMOUS = "autonomous"
    JOYSTICK = "joystick"


class StopLevel(str, Enum):
    NONE = "none"
    PROTECTIVE = "protective"
    EMERGENCY = "emergency"


class Link(str, Enum):
    OK = "ok"
    LLM_LOST = "llm_lost"
    LOCAL_LOST = "local_lost"


class Recognition(str, Enum):
    """Identity confidence of a tracked person (architecture ch.4)."""

    CERTAIN = "certain"
    TRACK_ONLY = "track_only"
    UNCERTAIN = "uncertain"
    UNKNOWN = "unknown"
