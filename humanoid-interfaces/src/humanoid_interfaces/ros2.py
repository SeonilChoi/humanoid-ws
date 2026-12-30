"""ROS 2 messages (ros2/humanoid_interfaces/msg) as CDR structs, usable without a ROS 2 install.

The gateway runs on the client PC without ROS 2 (D04, D32). It sends these over Zenoh; on the robot the
Zenoh-ROS 2 bridge maps the key `humanoid/<topic>` to the ROS 2 topic `/humanoid/<topic>` with the same
CDR bytes. Field order and types must match the .msg files (tests/test_ros2.py checks this).
"""


import time
from dataclasses import dataclass

from pycdr2 import IdlStruct
from pycdr2.types import float64, uint8, uint16, uint32

from .enums import CommandSource, Mode, PolicyRequest, StopLevel
from .messages import JoyCommand as JoyCommandModel
from .version import MAJOR, MINOR

PREFIX = "humanoid_interfaces::msg::dds_::"

# Zenoh keys (= ROS 2 topics without the leading slash, zenoh-bridge-ros2dds default mapping).
KEY_JOY_COMMAND = "humanoid/joy_command"
KEY_GATEWAY_HEARTBEAT = "humanoid/gateway_heartbeat"
KEY_ROBOT_HEARTBEAT = "humanoid/robot_heartbeat"
KEY_ROBOT_STATUS = "humanoid/robot_status"
KEY_POLICY_SWITCHED = "humanoid/policy_switched"
KEY_SPEECH = "humanoid/speech"

SOURCE = {CommandSource.HUMAN: 0, CommandSource.BEHAVIOR: 1, CommandSource.GATEWAY: 2}
REQUEST_NONE = 0
REQUEST = {
    PolicyRequest.WALK: 1, PolicyRequest.STAND: 2, PolicyRequest.ESTOP: 3, PolicyRequest.DOCK: 4,
    PolicyRequest.UNDOCK: 5, PolicyRequest.REST: 6, PolicyRequest.LOWEST: 7,
}
REQUEST_OF = {v: k for k, v in REQUEST.items()}
MODE_OF = {0: Mode.AUTONOMOUS, 1: Mode.JOYSTICK}
MODE = {v: k for k, v in MODE_OF.items()}
STOP_OF = {0: StopLevel.NONE, 1: StopLevel.PROTECTIVE, 2: StopLevel.EMERGENCY}
STOP = {v: k for k, v in STOP_OF.items()}


@dataclass
class JoyCommand(IdlStruct, typename=PREFIX + "JoyCommand_"):
    major: uint16
    minor: uint16
    stamp: float64
    seq: uint32
    source: uint8
    request: uint8
    vx: float64
    vy: float64
    wz: float64
    dz: float64
    roll: float64
    pitch: float64
    yaw: float64
    valid_for: float64


@dataclass
class Heartbeat(IdlStruct, typename=PREFIX + "Heartbeat_"):
    major: uint16
    minor: uint16
    stamp: float64
    component: str
    counter: uint32


@dataclass
class Speech(IdlStruct, typename=PREFIX + "Speech_"):
    major: uint16
    minor: uint16
    stamp: float64
    seq: uint32
    source: uint8
    text: str


@dataclass
class RobotStatus(IdlStruct, typename=PREFIX + "RobotStatus_"):
    major: uint16
    minor: uint16
    stamp: float64
    seq: uint32
    mode: uint8
    policy: uint8
    stop_level: uint8
    switching: bool
    fallen: bool
    pose_settled: bool
    watchdog_tripped: bool
    last_command_seq: uint32
    cmd_vx: float64
    cmd_vy: float64
    cmd_wz: float64
    meas_vx: float64
    meas_vy: float64
    meas_wz: float64
    battery_soc: float64


@dataclass
class PolicySwitched(IdlStruct, typename=PREFIX + "PolicySwitched_"):
    major: uint16
    minor: uint16
    stamp: float64
    policy: uint8
    command_seq: uint32


def joy_to_cdr(cmd: JoyCommandModel, seq: int) -> "JoyCommand":
    return JoyCommand(
        major=MAJOR, minor=MINOR, stamp=cmd.stamp, seq=seq, source=SOURCE[cmd.source],
        request=REQUEST[cmd.request] if cmd.request else REQUEST_NONE,
        vx=cmd.walk.vx, vy=cmd.walk.vy, wz=cmd.walk.wz,
        dz=cmd.stand.dz, roll=cmd.stand.roll, pitch=cmd.stand.pitch, yaw=cmd.stand.yaw,
        valid_for=cmd.valid_for,
    )


def heartbeat(component: str, counter: int) -> Heartbeat:
    return Heartbeat(major=MAJOR, minor=MINOR, stamp=time.time(), component=component, counter=counter)


def speech(text: str, seq: int, source: CommandSource = CommandSource.GATEWAY) -> Speech:
    return Speech(major=MAJOR, minor=MINOR, stamp=time.time(), seq=seq, source=SOURCE[source], text=text)
