"""pose_judge: publishes whether the pose in the map may be used (rules in judge.py).

    ros2 run humanoid_perception pose_judge --ros-args --params-file <robot config>/pose_judge.yaml

    sub  <cloud_topic>        sensor_msgs/PointCloud2             the LiDAR is alive, and how many points it sees
    sub  <pose_topic>         geometry_msgs/PoseWithCovarianceStamped   the localizer's pose and its own uncertainty
    sub  <health_topic>       diagnostic_msgs/DiagnosticArray     optional: the localizer's health report
    sub  <alignment_topic>    diagnostic_msgs/DiagnosticArray     optional: the localizer's verdict on each scan match
    pub  perception/pose_known   std_msgs/Bool      false = pose unknown (the safe side)
    pub  perception/pose_state   std_msgs/String    json: known, reason, position_std, yaw_std, x, y, age

Both outputs are sent at `rate_hz` whether or not anything arrives, so silence from this node also means unknown
to whoever listens. This node only listens and reports: it sends nothing to the controller and cannot move or stop
the robot. Turning "unknown" into a protective stop is the receiver's job.
These two topics are a stand-in inside the robot until the I5 message exists in humanoid-interfaces.

Every limit is a required parameter (no defaults): they are robot values and live in the robot's config.
"""

from __future__ import annotations

import json
import sys
import time

from humanoid_perception.localization.judge import Limits, PoseJudge


def diagnostics_ok(statuses, name_contains: str, fail_level: int):
    """None when no status matches name_contains, else whether every matching one is below fail_level."""
    levels = []
    for s in statuses:
        if name_contains in s.name:
            level = s.level if isinstance(s.level, int) else int.from_bytes(s.level, "little")
            levels.append(level)
    if not levels:
        return None
    return max(levels) < fail_level


def alignment_ok(statuses, status_name: str, key: str, ok_values) -> "bool | None":
    """None when no status is named status_name, else whether its `key` value is one of ok_values.

    A matching status without the key counts as not ok: an answer we cannot read is not a good answer.
    """
    for s in statuses:
        if s.name == status_name:
            values = {kv.key: kv.value for kv in s.values}
            return values.get(key) in ok_values
    return None


def main() -> int:
    try:
        import rclpy
        from diagnostic_msgs.msg import DiagnosticArray
        from geometry_msgs.msg import PoseWithCovarianceStamped
        from rclpy.qos import QoSProfile, ReliabilityPolicy, qos_profile_sensor_data
        from sensor_msgs.msg import PointCloud2
        from std_msgs.msg import Bool, String
    except ImportError as e:
        print(f"[pose_judge] {e}: source ROS 2 first", file=sys.stderr)
        return 2

    rclpy.init()
    node = rclpy.create_node("pose_judge")

    def required(name: str, kind):
        node.declare_parameter(name, kind)
        return node.get_parameter(name).value

    P = rclpy.Parameter.Type
    try:
        cloud_topic = required("cloud_topic", P.STRING)
        pose_topic = required("pose_topic", P.STRING)
        rate_hz = required("rate_hz", P.DOUBLE)
        health_topic = required("health_topic", P.STRING)               # "" = do not use the health report
        health_name = required("health_name", P.STRING)                 # part of the status name to watch
        health_fail_level = required("health_fail_level", P.INTEGER)    # 1 WARN, 2 ERROR, 3 STALE
        alignment_topic = required("alignment_topic", P.STRING)         # "" = do not use the scan-match verdict
        alignment_name = required("alignment_name", P.STRING)           # exact status name
        alignment_key = required("alignment_key", P.STRING)             # key whose value is the verdict
        alignment_ok_values = required("alignment_ok_values", P.STRING_ARRAY)
        limits = Limits(
            cloud_timeout=required("cloud_timeout", P.DOUBLE),
            pose_timeout=required("pose_timeout", P.DOUBLE),
            max_position_std=required("max_position_std", P.DOUBLE),
            max_yaw_std=required("max_yaw_std", P.DOUBLE),
            min_points=required("min_points", P.INTEGER),
            max_speed=required("max_speed", P.DOUBLE),
            jump_margin=required("jump_margin", P.DOUBLE),
            recover_time=required("recover_time", P.DOUBLE),
        )
        if not rate_hz > 0.0:
            raise ValueError("rate_hz must be > 0")
    except Exception as e:  # a missing or wrong parameter: do not run with guessed limits
        print(f"[pose_judge] parameter error: {e}", file=sys.stderr)
        node.destroy_node()
        rclpy.shutdown()
        return 2

    judge = PoseJudge(limits)
    last_pose = {"x": None, "y": None, "time": None}

    def on_cloud(m) -> None:
        judge.on_cloud(time.monotonic(), int(m.width) * int(m.height))

    def on_pose(m) -> None:
        now = time.monotonic()
        p = m.pose.pose.position
        judge.on_pose(now, p.x, p.y, list(m.pose.covariance))
        last_pose.update(x=p.x, y=p.y, time=now)

    verdicts = {"health": True, "alignment": True}

    def on_health(m) -> None:
        ok = diagnostics_ok(m.status, health_name, health_fail_level)
        if ok is not None:
            verdicts["health"] = ok
            judge.on_alignment(verdicts["health"] and verdicts["alignment"])

    def on_alignment(m) -> None:
        ok = alignment_ok(m.status, alignment_name, alignment_key, set(alignment_ok_values))
        if ok is not None:
            verdicts["alignment"] = ok
            judge.on_alignment(verdicts["health"] and verdicts["alignment"])

    node.create_subscription(PointCloud2, cloud_topic, on_cloud, qos_profile_sensor_data)
    node.create_subscription(PoseWithCovarianceStamped, pose_topic, on_pose, 10)
    if health_topic:
        node.create_subscription(DiagnosticArray, health_topic, on_health, 10)
    if alignment_topic:
        node.create_subscription(DiagnosticArray, alignment_topic, on_alignment, 10)
    out_qos = QoSProfile(depth=1, reliability=ReliabilityPolicy.RELIABLE)
    known_pub = node.create_publisher(Bool, "perception/pose_known", out_qos)
    state_pub = node.create_publisher(String, "perception/pose_state", out_qos)

    previous = [None]

    def tick() -> None:
        now = time.monotonic()
        v = judge.evaluate(now)
        known_pub.publish(Bool(data=v.known))
        state = {"known": v.known, "reason": v.reason.value, "position_std": v.position_std, "yaw_std": v.yaw_std,
                 "x": last_pose["x"], "y": last_pose["y"],
                 "age": None if last_pose["time"] is None else round(now - last_pose["time"], 3)}
        state_pub.publish(String(data=json.dumps(state)))
        if (v.known, v.reason) != previous[0]:
            previous[0] = (v.known, v.reason)
            node.get_logger().info(f"pose {'KNOWN' if v.known else 'UNKNOWN'} ({v.reason.value})")

    node.create_timer(1.0 / rate_hz, tick)
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()
    return 0


if __name__ == "__main__":
    sys.exit(main())
