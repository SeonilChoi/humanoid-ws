"""Record sensor topics to a bag file (camera pictures, clouds) with the storage settings of the robot's config.

    ros2 run humanoid_perception record --config <robot config>/record.yaml --out <folder> [--set NAME] [--dry-run]

The config names the storage, its compression preset and one or more topic sets:

    storage: mcap
    preset: zstd_fast
    sets:
      camera: [/camera/depth/image_raw, /camera/color/image_raw]

It starts `ros2 bag record` and waits; Ctrl+C ends the recording. --dry-run prints the command only.
Pictures and sound are test records: record only in the closed test area with nobody in it, and delete what is
not needed after the test.
"""

from __future__ import annotations

import argparse
import os
import subprocess
import sys

# distributions whose `ros2 bag record` takes the topics as plain arguments (later ones want --topics)
POSITIONAL_TOPIC_DISTROS = {"foxy", "galactic", "humble", "iron"}


def record_command(distro: str, storage: str, preset: str, out: str, topics: list[str]) -> list[str]:
    if not topics:
        raise ValueError("no topics to record")
    if not out:
        raise ValueError("no output folder")
    cmd = ["ros2", "bag", "record", "-s", storage]
    if preset:
        cmd += ["--storage-preset-profile", preset]
    cmd += ["-o", out]
    cmd += topics if distro in POSITIONAL_TOPIC_DISTROS else ["--topics", *topics]
    return cmd


def topics_of(config: dict, name: str | None) -> list[str]:
    sets = config.get("sets") or {}
    if name is None:
        if len(sets) != 1:
            raise ValueError(f"pick a set with --set: {', '.join(sorted(sets)) or 'none defined'}")
        name = next(iter(sets))
    if name not in sets:
        raise ValueError(f"no set {name!r}: {', '.join(sorted(sets))}")
    return [str(t) for t in sets[name]]


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--config", required=True)
    ap.add_argument("--out", required=True, help="bag folder to create")
    ap.add_argument("--set", default=None, help="topic set of the config (needed when it has several)")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()
    try:
        import yaml

        with open(args.config, encoding="utf-8") as f:
            config = yaml.safe_load(f)
        cmd = record_command(os.environ.get("ROS_DISTRO", ""), str(config["storage"]), str(config.get("preset", "")),
                             args.out, topics_of(config, args.set))
    except (OSError, KeyError, ValueError) as e:
        print(f"[record] {e}", file=sys.stderr)
        return 2
    print(" ".join(cmd), flush=True)
    if args.dry_run:
        return 0
    try:
        return subprocess.call(cmd)
    except KeyboardInterrupt:
        return 0


if __name__ == "__main__":
    sys.exit(main())
