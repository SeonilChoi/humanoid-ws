"""The CDR structs match the ROS 2 .msg files field by field, and round-trip."""

import dataclasses
from pathlib import Path

import pytest

from humanoid_interfaces import CommandSource, JoyCommand as JoyModel, PolicyRequest, WalkVelocity
from humanoid_interfaces import ros2

MSG_DIR = Path(__file__).resolve().parents[1] / "ros2" / "humanoid_interfaces" / "msg"
TYPES = {"uint8": "uint8", "uint16": "uint16", "uint32": "uint32", "float64": "float64", "bool": "bool", "string": "str"}


def msg_fields(name):
    out = []
    for line in (MSG_DIR / f"{name}.msg").read_text(encoding="utf-8").splitlines():
        line = line.split("#", 1)[0].strip()
        if not line or "=" in line:
            continue
        typ, field = line.split()[:2]
        out.append((field, TYPES[typ]))
    return out


def struct_fields(cls):
    out = []
    for f in dataclasses.fields(cls):
        meta = getattr(f.type, "__metadata__", None)
        out.append((f.name, meta[0] if meta else f.type.__name__))
    return out


@pytest.mark.parametrize("name", ["JoyCommand", "Heartbeat", "RobotStatus", "PolicySwitched", "Speech"])
def test_struct_matches_msg(name):
    assert struct_fields(getattr(ros2, name)) == msg_fields(name)


def test_constants_match_msg():
    text = (MSG_DIR / "JoyCommand.msg").read_text(encoding="utf-8")
    for req, v in ros2.REQUEST.items():
        assert f"REQUEST_{req.name}={v}" in text
    for src, v in ros2.SOURCE.items():
        assert f"SOURCE_{src.name}={v}" in text


def test_joy_round_trip():
    m = JoyModel(source=CommandSource.GATEWAY, walk=WalkVelocity(vx=0.1, wz=-0.2), request=PolicyRequest.WALK, valid_for=2.0)
    c = ros2.joy_to_cdr(m, seq=7)
    back = ros2.JoyCommand.deserialize(c.serialize())
    assert back == c and back.request == 1 and back.source == 2 and back.vx == pytest.approx(0.1)


def test_speech_round_trip():
    m = ros2.speech("hello", seq=3)
    back = ros2.Speech.deserialize(m.serialize())
    assert (back.text, back.seq, back.source) == ("hello", 3, ros2.SOURCE[CommandSource.GATEWAY])
