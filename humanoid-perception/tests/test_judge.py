import math

import pytest

from humanoid_perception.localization.judge import Limits, PoseJudge, Reason, position_std, yaw_std

LIMITS = Limits(cloud_timeout=0.5, pose_timeout=1.0, max_position_std=0.05, max_yaw_std=0.05, min_points=1000,
                max_speed=0.5, jump_margin=0.05, recover_time=2.0)


def cov(std_xy=0.01, std_yaw=0.01):
    c = [0.0] * 36
    c[0] = c[7] = std_xy ** 2
    c[35] = std_yaw ** 2
    return c


def run(judge, t0, t1, x=0.0, y=0.0, covariance=None, points=5000, step=0.1, cloud=True, pose=True):
    """Feed steady inputs from t0 to t1 and return the last verdict."""
    t, verdict = t0, None
    while t <= t1 + 1e-9:
        if cloud:
            judge.on_cloud(t, points)
        if pose:
            judge.on_pose(t, x, y, covariance or cov())
        verdict = judge.evaluate(t)
        t += step
    return verdict


def test_covariance_helpers():
    c = cov(0.03, 0.02)
    c[0] = 0.04 ** 2
    assert position_std(c) == pytest.approx(0.04)
    assert yaw_std(c) == pytest.approx(0.02)


def test_unknown_before_any_input():
    v = PoseJudge(LIMITS).evaluate(0.0)
    assert not v.known and v.reason is Reason.STARTING


def test_known_only_after_recover_time():
    j = PoseJudge(LIMITS)
    assert run(j, 0.0, 1.9).reason is Reason.RECOVERING
    v = run(j, 2.0, 2.1)
    assert v.known and v.reason is Reason.OK
    assert v.position_std == pytest.approx(0.01)


def test_cloud_stops_means_unknown():
    j = PoseJudge(LIMITS)
    assert run(j, 0.0, 3.0).known
    # LiDAR unplugged: the localizer may keep publishing its last pose, the cloud does not come
    v = run(j, 3.1, 3.4, cloud=False)
    assert v.known                       # still inside cloud_timeout
    v = run(j, 3.5, 4.0, cloud=False)
    assert not v.known and v.reason is Reason.NO_CLOUD


def test_pose_stops_means_unknown():
    j = PoseJudge(LIMITS)
    assert run(j, 0.0, 3.0).known
    v = run(j, 3.1, 4.5, pose=False)
    assert not v.known and v.reason is Reason.NO_POSE


def test_covered_sensor_few_points():
    j = PoseJudge(LIMITS)
    assert run(j, 0.0, 3.0).known
    v = run(j, 3.1, 3.2, points=200)
    assert not v.known and v.reason is Reason.FEW_POINTS


def test_wide_covariance():
    j = PoseJudge(LIMITS)
    assert run(j, 0.0, 3.0).known
    assert run(j, 3.1, 3.2, covariance=cov(std_xy=0.2)).reason is Reason.COVARIANCE
    j = PoseJudge(LIMITS)
    assert run(j, 0.0, 3.0, covariance=cov(std_yaw=0.3)).reason is Reason.COVARIANCE


def test_alignment_failure_overrides_a_tight_covariance():
    j = PoseJudge(LIMITS)
    assert run(j, 0.0, 3.0).known
    j.on_alignment(False)
    v = run(j, 3.1, 3.2)
    assert not v.known and v.reason is Reason.ALIGNMENT
    j.on_alignment(True)
    assert run(j, 3.3, 3.4).reason is Reason.RECOVERING
    assert run(j, 3.5, 5.4).known


def test_nan_pose_and_short_covariance():
    j = PoseJudge(LIMITS)
    assert run(j, 0.0, 3.0).known
    j.on_cloud(3.1, 5000)
    j.on_pose(3.1, math.nan, 0.0, cov())
    assert j.evaluate(3.1).reason is Reason.BAD_VALUE
    j.on_pose(3.2, 0.0, 0.0, [0.0] * 6)
    j.on_cloud(3.2, 5000)
    assert j.evaluate(3.2).reason is Reason.BAD_VALUE


def test_jump_and_walking_speed():
    j = PoseJudge(LIMITS)
    assert run(j, 0.0, 3.0).known
    # walking at 0.3 m/s is not a jump
    t, x = 3.0, 0.0
    for _ in range(20):
        t += 0.1
        x += 0.03
        j.on_cloud(t, 5000)
        j.on_pose(t, x, 0.0, cov())
        assert j.evaluate(t).known
    # 1 m in one step is
    t += 0.1
    j.on_cloud(t, 5000)
    j.on_pose(t, x + 1.0, 0.0, cov())
    v = j.evaluate(t)
    assert not v.known and v.reason is Reason.JUMP
    # afterwards it has to earn the recover time again
    assert run(j, t + 0.1, t + 1.0, x=x + 1.0).reason is Reason.RECOVERING
    assert run(j, t + 1.1, t + 2.3, x=x + 1.0).known


def test_fault_during_recovery_restarts_the_wait():
    j = PoseJudge(LIMITS)
    assert run(j, 0.0, 1.5).reason is Reason.RECOVERING
    assert run(j, 1.6, 1.7, points=10).reason is Reason.FEW_POINTS
    assert run(j, 1.8, 3.7).reason is Reason.RECOVERING     # 1.9 s after the fault cleared
    assert run(j, 3.8, 3.9).known


def test_checks_can_be_turned_off():
    limits = Limits(cloud_timeout=0.5, pose_timeout=1.0, max_position_std=0.05, max_yaw_std=0.05, min_points=0,
                    max_speed=0.0, jump_margin=0.0, recover_time=0.1)
    j = PoseJudge(limits)
    assert run(j, 0.0, 1.0, points=0).known
    j.on_cloud(1.1, 0)
    j.on_pose(1.1, 50.0, 0.0, cov())
    assert j.evaluate(1.1).known


def test_limits_are_checked():
    with pytest.raises(ValueError):
        Limits(cloud_timeout=0.0, pose_timeout=1.0, max_position_std=0.05, max_yaw_std=0.05, min_points=0,
               max_speed=0.0, jump_margin=0.0, recover_time=1.0)
    with pytest.raises(ValueError):
        Limits(cloud_timeout=0.5, pose_timeout=1.0, max_position_std=0.05, max_yaw_std=0.05, min_points=-1,
               max_speed=0.0, jump_margin=0.0, recover_time=1.0)
