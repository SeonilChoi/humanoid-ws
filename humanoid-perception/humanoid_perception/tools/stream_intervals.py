"""Record the timing of a sensor topic and say whether it is steady (IMU of a LiDAR, body IMU, camera, cloud).

    ros2 run humanoid_perception stream_intervals --topic <topic> --type imu --seconds 30 \
        [--limits <robot config yaml>] [--out intervals.json]

For every message it keeps the header stamp and the arrival time (monotonic clock), then prints the rate, the
interval statistics of both, the gaps, the stamps that go backwards and the speed of the device clock
(stamp span / arrival span). With --limits it reads `stream_intervals.max_irregular` and
`stream_intervals.max_clock_error` from the robot's config and ends with USABLE or NOT USABLE; without it the
numbers are printed for the record only. It only listens: nothing is sent to any device.
Exit code: 0 usable or no limits, 1 not usable, 2 error.
"""

from __future__ import annotations

import argparse
import json
import sys
import time

from humanoid_perception.timing import StreamReport, stream_report, usable_for_fusion

TYPES = {
    "imu": ("sensor_msgs.msg", "Imu"),
    "cloud": ("sensor_msgs.msg", "PointCloud2"),
    "image": ("sensor_msgs.msg", "Image"),
    "pose": ("geometry_msgs.msg", "PoseWithCovarianceStamped"),
}


def format_report(topic: str, r: StreamReport) -> str:
    ms = 1e3
    return "\n".join([
        f"{topic}: {r.messages} messages, {r.rate_hz:.1f} Hz",
        f"  arrival interval ms: mean {r.arrival.mean * ms:.3f}  std {r.arrival.std * ms:.3f}  "
        f"min {r.arrival.min * ms:.3f}  p50 {r.arrival.p50 * ms:.3f}  p99 {r.arrival.p99 * ms:.3f}  "
        f"max {r.arrival.max * ms:.3f}",
        f"  stamp interval ms:   mean {r.stamp.mean * ms:.3f}  std {r.stamp.std * ms:.3f}  "
        f"min {r.stamp.min * ms:.3f}  p50 {r.stamp.p50 * ms:.3f}  p99 {r.stamp.p99 * ms:.3f}  "
        f"max {r.stamp.max * ms:.3f}",
        f"  gaps {r.gaps}, stamps backwards {r.backwards}, irregular {r.irregular:.1%}, "
        f"device clock {r.clock_ratio:.4f}x",
    ])


def load_limits(path: str) -> tuple[float, float]:
    import yaml

    with open(path, encoding="utf-8") as f:
        section = yaml.safe_load(f)["stream_intervals"]
    return float(section["max_irregular"]), float(section["max_clock_error"])


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--topic", required=True)
    ap.add_argument("--type", choices=sorted(TYPES), default="imu")
    ap.add_argument("--seconds", type=float, default=30.0)
    ap.add_argument("--limits", default=None, help="robot config yaml with a stream_intervals section")
    ap.add_argument("--out", default=None, help="write the numbers here (json)")
    args = ap.parse_args()

    try:
        limits = load_limits(args.limits) if args.limits else None
        import importlib

        import rclpy
        from rclpy.qos import qos_profile_sensor_data

        module, name = TYPES[args.type]
        msg_type = getattr(importlib.import_module(module), name)
    except Exception as e:  # missing ROS, bad yaml
        print(f"[stream_intervals] {e}", file=sys.stderr)
        return 2

    stamps: list[float] = []
    arrivals: list[float] = []

    def on_message(m) -> None:
        arrivals.append(time.monotonic())
        stamps.append(m.header.stamp.sec + m.header.stamp.nanosec * 1e-9)

    rclpy.init()
    node = rclpy.create_node("stream_intervals")
    node.create_subscription(msg_type, args.topic, on_message, qos_profile_sensor_data)
    print(f"listening to {args.topic} for {args.seconds:.0f} s", flush=True)
    end = time.monotonic() + args.seconds
    try:
        while rclpy.ok() and time.monotonic() < end:
            rclpy.spin_once(node, timeout_sec=0.05)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()

    report = stream_report(stamps, arrivals)
    print(format_report(args.topic, report))
    result = {"topic": args.topic, "seconds": args.seconds, **report.as_dict()}
    code = 0
    if limits:
        usable, why = usable_for_fusion(report, *limits)
        result["usable"], result["why"] = usable, why
        print("USABLE" if usable else "NOT USABLE: " + "; ".join(why))
        code = 0 if usable else 1
    if args.out:
        with open(args.out, "w", encoding="utf-8") as f:
            json.dump(result, f, indent=2)
        print(f"numbers: {args.out}")
    return code


if __name__ == "__main__":
    sys.exit(main())
