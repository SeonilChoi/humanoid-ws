"""Shared message definitions for the humanoid stack (see humanoid-ws/docs/interfaces.md)."""

from .emotions import EMOTIONS, Emotion
from .enums import (
    RESERVED_POLICIES,
    CancelResult,
    CommandSource,
    Link,
    Mode,
    PolicyRequest,
    Recognition,
    StopLevel,
    TaskResult,
    TaskSource,
)
from .messages import (
    Hello,
    JoyCommand,
    Person,
    SceneSummary,
    StandPose,
    StatusNotice,
    TaskEnded,
    TaskStarted,
    WalkVelocity,
)
from .version import MAJOR, MINOR, VERSION, is_compatible

__all__ = [
    "EMOTIONS", "Emotion", "RESERVED_POLICIES", "CancelResult", "CommandSource", "Link", "Mode",
    "PolicyRequest", "Recognition", "StopLevel", "TaskResult", "TaskSource", "Hello", "JoyCommand",
    "Person", "SceneSummary", "StandPose", "StatusNotice", "TaskEnded", "TaskStarted", "WalkVelocity",
    "MAJOR", "MINOR", "VERSION", "is_compatible",
]
