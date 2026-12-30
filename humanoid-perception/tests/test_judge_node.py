"""The part of the node that needs no ROS: reading the localizer's diagnostics."""

from types import SimpleNamespace

from humanoid_perception.localization.judge_node import alignment_ok, diagnostics_ok


def status(name, level, **values):
    return SimpleNamespace(name=name, level=level,
                           values=[SimpleNamespace(key=k, value=v) for k, v in values.items()])


def test_no_matching_status_gives_no_verdict():
    assert diagnostics_ok([status("camera: frames", 2)], "localization", 2) is None
    assert diagnostics_ok([], "localization", 2) is None


def test_level_below_fail_is_ok():
    assert diagnostics_ok([status("lidar_localization: alignment", 0)], "localization", 2) is True
    assert diagnostics_ok([status("lidar_localization: alignment", 1)], "localization", 2) is True
    assert diagnostics_ok([status("lidar_localization: alignment", 1)], "localization", 1) is False


def test_worst_matching_status_counts():
    statuses = [status("lidar_localization: a", 0), status("lidar_localization: b", 2), status("other", 0)]
    assert diagnostics_ok(statuses, "localization", 2) is False


def test_byte_levels():
    # rclpy gives DiagnosticStatus.level as bytes
    assert diagnostics_ok([status("lidar_localization: a", b"\x02")], "localization", 2) is False
    assert diagnostics_ok([status("lidar_localization: a", b"\x00")], "localization", 2) is True


def test_alignment_verdict():
    ok = {"healthy"}
    name = "localizer/alignment"
    assert alignment_ok([], name, "failure_category", ok) is None
    assert alignment_ok([status("other", 0, failure_category="bad_match")], name, "failure_category", ok) is None
    assert alignment_ok([status(name, 0, failure_category="healthy")], name, "failure_category", ok) is True
    assert alignment_ok([status(name, 0, failure_category="bad_match")], name, "failure_category", ok) is False
    assert alignment_ok([status(name, 0, other="x")], name, "failure_category", ok) is False
