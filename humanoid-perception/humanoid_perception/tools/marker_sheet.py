"""Marked-point check of the localization: fill in the estimates, then compare with the floor measurements.

    ros2 run humanoid_perception marker_sheet capture markers.csv --pose-topic <topic> [--seconds 3]
    ros2 run humanoid_perception marker_sheet check markers.csv --limits <robot config yaml>

The sheet is a CSV: name, true_x, true_y, est_x, est_y (docs/markers_template.csv). Measure true_x / true_y on the
floor in the map frame first.
- capture: for each row, put the sensor on the marker, press Enter, and the pose is averaged over --seconds and
  written into est_x / est_y (plus est_std, the spread of that average). It only listens.
- check: prints the error per marker and PASS when every marker is measured and within
  `markers.max_error` of the robot's config, with at least `markers.min_markers` markers. No ROS needed.
Exit code: 0 pass, 1 fail, 2 error.
"""

from __future__ import annotations

import argparse
import math
import sys
import time

from humanoid_perception.markers import compare, read_sheet, write_sheet


def check(args: argparse.Namespace) -> int:
    import yaml

    with open(args.limits, encoding="utf-8") as f:
        section = yaml.safe_load(f)["markers"]
    limit, min_markers = float(section["max_error"]), int(section["min_markers"])
    result = compare(read_sheet(args.sheet), limit, min_markers)
    print(f"{'marker':<12} {'error_m':>8}  result")
    for r in result.rows:
        if r.error is None:
            print(f"{r.name:<12} {'-':>8}  not measured")
        else:
            print(f"{r.name:<12} {r.error:>8.3f}  {'ok' if r.ok else 'OVER'}")
    worst = "-" if result.worst is None else f"{result.worst:.3f} m"
    print(f"{'PASS' if result.passed else 'FAIL'}: {result.measured} measured (need {min_markers}), worst {worst}, "
          f"limit {limit:.3f} m")
    return 0 if result.passed else 1


def capture(args: argparse.Namespace) -> int:
    try:
        import rclpy
        from geometry_msgs.msg import PoseWithCovarianceStamped
    except ImportError as e:
        print(f"[marker_sheet] {e}: source ROS 2 first", file=sys.stderr)
        return 2
    rows = read_sheet(args.sheet)
    samples: list[tuple[float, float]] = []
    rclpy.init()
    node = rclpy.create_node("marker_sheet")
    node.create_subscription(PoseWithCovarianceStamped, args.pose_topic,
                             lambda m: samples.append((m.pose.pose.position.x, m.pose.pose.position.y)), 10)
    try:
        for row in rows:
            answer = input(f"marker {row['name']} ({row['true_x']}, {row['true_y']}): Enter = measure, s = skip, "
                           "q = quit > ").strip().lower()
            if answer == "q":
                break
            if answer == "s":
                continue
            samples.clear()
            end = time.monotonic() + args.seconds
            while rclpy.ok() and time.monotonic() < end:
                rclpy.spin_once(node, timeout_sec=0.05)
            if not samples:
                print(f"  no pose on {args.pose_topic}: not written")
                continue
            n = len(samples)
            mx, my = sum(s[0] for s in samples) / n, sum(s[1] for s in samples) / n
            spread = math.sqrt(sum((s[0] - mx) ** 2 + (s[1] - my) ** 2 for s in samples) / n)
            row["est_x"], row["est_y"], row["est_std"] = f"{mx:.4f}", f"{my:.4f}", f"{spread:.4f}"
            print(f"  est ({mx:.3f}, {my:.3f}) from {n} poses, spread {spread:.3f} m")
    except (KeyboardInterrupt, EOFError):
        print()
    finally:
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()
    for row in rows:
        row.setdefault("est_std", "")
    write_sheet(args.sheet, rows)
    print(f"written: {args.sheet}")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="command", required=True)
    c = sub.add_parser("capture")
    c.add_argument("sheet")
    c.add_argument("--pose-topic", required=True)
    c.add_argument("--seconds", type=float, default=3.0)
    k = sub.add_parser("check")
    k.add_argument("sheet")
    k.add_argument("--limits", required=True, help="robot config yaml with a markers section")
    args = ap.parse_args()
    try:
        return capture(args) if args.command == "capture" else check(args)
    except (OSError, ValueError, KeyError) as e:
        print(f"[marker_sheet] {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
