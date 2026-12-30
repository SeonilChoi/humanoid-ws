import pytest
from pydantic import ValidationError

from humanoid_interfaces import (
    EMOTIONS,
    CommandSource,
    Hello,
    JoyCommand,
    PolicyRequest,
    TaskEnded,
    TaskResult,
    TaskSource,
    is_compatible,
    MAJOR,
)


def test_major_version_gate():
    assert is_compatible(MAJOR)
    assert not is_compatible(MAJOR + 1)
    assert Hello(component="x").major == MAJOR


def test_joy_command_requires_source_and_validity():
    with pytest.raises(ValidationError):
        JoyCommand(valid_for=0.5)  # no source
    with pytest.raises(ValidationError):
        JoyCommand(source=CommandSource.GATEWAY, valid_for=0.0)
    c = JoyCommand(source=CommandSource.GATEWAY, valid_for=0.5, request=PolicyRequest.STAND)
    assert c.stamp > 0


def test_unknown_policy_and_extra_fields_rejected():
    with pytest.raises(ValidationError):
        JoyCommand(source="gateway", valid_for=0.5, request="fly")
    with pytest.raises(ValidationError):
        TaskEnded(task_id="t", source=TaskSource.LLM, result=TaskResult.SUCCEEDED, seq=1, bogus=1)


def test_emotion_list_single_source():
    assert "neutral" in EMOTIONS and len(set(EMOTIONS)) == len(EMOTIONS)
