"""Message definitions (interfaces.md). Units are SI (m, s, rad); every message carries a send time."""

from __future__ import annotations

import time
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field

from .enums import (
    CommandSource,
    Link,
    Mode,
    PolicyRequest,
    Recognition,
    StopLevel,
    TaskResult,
    TaskSource,
)
from .version import MAJOR, MINOR


def now() -> float:
    return time.time()


class Message(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    stamp: float = Field(default_factory=now, description="send time, s since epoch")


# --- connection --------------------------------------------------------------


class Hello(Message):
    """Version check on connect. Peers refuse to connect when major differs."""

    component: str
    major: int = MAJOR
    minor: int = MINOR


# --- I3: joystick-format command ---------------------------------------------


class WalkVelocity(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    vx: float = 0.0  # m/s, robot frame
    vy: float = 0.0  # m/s
    wz: float = 0.0  # rad/s


class StandPose(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    dz: float = 0.0  # m, trunk height offset
    roll: float = 0.0  # rad
    pitch: float = 0.0  # rad
    yaw: float = 0.0  # rad


class JoyCommand(Message):
    """Continuous values + discrete request + source, same shape as joystick input.

    After `valid_for` seconds the continuous values become zero and the receiver switches to stand.
    """

    source: CommandSource
    walk: WalkVelocity = WalkVelocity()
    stand: StandPose = StandPose()
    request: Optional[PolicyRequest] = None
    valid_for: float = Field(gt=0.0, description="s")


# --- I1/I2: tasks and events -------------------------------------------------


class TaskStarted(Message):
    task_id: str
    source: TaskSource
    seq: int


class TaskEnded(Message):
    task_id: str
    source: TaskSource
    result: TaskResult
    reason: str = ""
    seq: int


class Person(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    track_id: str
    recognition: Recognition
    name: Optional[str] = None  # only a registered person
    distance: float  # m, robot frame
    bearing: float  # rad, robot frame, left positive


class SceneSummary(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    people: tuple[Person, ...] = ()
    conversation_partner: Optional[str] = None  # track_id


class StatusNotice(Message):
    mode: Mode
    policy: PolicyRequest
    stop_level: StopLevel
    link: Link
    battery_soc: Optional[float] = None  # 0..1, None = unknown
    active_task: Optional[str] = None
    seq: int
