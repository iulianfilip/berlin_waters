#!/usr/bin/env python3
"""Change the tracked sensor in a TUM trajectory, keeping the world frame and timestamps."""
from __future__ import annotations

import argparse
from decimal import Decimal, InvalidOperation
from pathlib import Path
import sys

import numpy as np
from yaml import YAMLError

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:sys.path.insert(0, str(ROOT))
from tools.calibration import Calibration, DEFAULT_CALIBRATION, quaternion_to_matrix, matrix_to_quaternion


def read_tum(path: Path):
    """Accept whitespace or comma-separated TUM poses with exact timestamp strings."""
    timestamps, poses = [], []
    previous = None
    for line_number, line in enumerate(path.read_text().splitlines(), 1):
        line = line.split("#", 1)[0].strip()
        if not line:continue
        fields = line.replace(",", " ").split()
        if len(fields) != 8:
            raise ValueError(f"line {line_number}: expected timestamp x y z qx qy qz qw")
        timestamp = Decimal(fields[0])
        values = np.array([float(x) for x in fields[1:]])
        if not timestamp.is_finite() or not np.isfinite(values).all():
            raise ValueError(f"line {line_number}: non-finite trajectory value")
        if previous is not None and timestamp <= previous:
            raise ValueError(f"line {line_number}: timestamps must be strictly increasing")
        matrix = np.eye(4);matrix[:3,:3] = quaternion_to_matrix(values[3:]);matrix[:3,3] = values[:3]
        timestamps.append(fields[0]);poses.append(matrix);previous = timestamp
    if not poses:raise ValueError("trajectory has no poses")
    return timestamps, np.array(poses)


def transform_poses(poses: np.ndarray, calibration: Calibration, target: str, source: str = "body") -> np.ndarray:
    # Input T_world_source; sensor-to-source calibration goes on the right.
    return np.asarray(poses) @ calibration.transform(target, source)


def write_tum(path: Path, timestamps, poses: np.ndarray, source: str, target: str) -> None:
    if path.exists():raise ValueError(f"output already exists: {path}")
    path.parent.mkdir(parents=True, exist_ok=True)
    rows = [f"# tracked frame: {target}; input tracked frame: {source}\n", "# timestamp x y z qx qy qz qw\n"]
    previous_q = None
    for timestamp, pose in zip(timestamps, poses):
        q = matrix_to_quaternion(pose[:3,:3])
        if previous_q is not None and np.dot(q,previous_q)<0:q=-q
        values = np.r_[pose[:3,3],q]
        rows.append(timestamp + " " + " ".join(f"{v:.12f}" for v in values) + "\n")
        previous_q = q
    # Exclusive creation protects existing GT files, including the input.
    with path.open("x", encoding="utf-8") as stream:stream.writelines(rows)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path, nargs="?", help="body-frame TUM GT file (space or comma separated)")
    parser.add_argument("output", type=Path, nargs="?", help="new TUM file, or new directory for --frame all")
    parser.add_argument("--frame", default="velodyne", help="target sensor name, ROS frame ID, or all")
    parser.add_argument("--input-frame", default="body", help="sensor tracked by input GT (default: Xsens body)")
    parser.add_argument("--calibration", type=Path, default=DEFAULT_CALIBRATION)
    parser.add_argument("--list-frames", action="store_true", help="list every available target frame")
    args = parser.parse_args(argv)
    try:
        calibration = Calibration(args.calibration)
        if args.list_frames:
            print("\n".join(calibration.frames));return 0
        if args.input is None or args.output is None:parser.error("provide input and output paths")
        timestamps, poses = read_tum(args.input)
        frames = calibration.frames if args.frame == "all" else (calibration.canonical(args.frame),)
        # Resolve every requested transform before creating outputs.
        converted = {frame:transform_poses(poses,calibration,frame,args.input_frame) for frame in frames}
        if args.frame == "all":
            if args.output.exists():raise ValueError(f"output already exists: {args.output}")
            args.output.mkdir(parents=True)
        for frame, transformed in converted.items():
            output = args.output / f"{args.input.stem}_{frame}.txt" if args.frame == "all" else args.output
            write_tum(output,timestamps,transformed,calibration.canonical(args.input_frame),frame)
            print(f"{frame}: {len(poses)} poses -> {output}")
    except (OSError, ValueError, KeyError, TypeError, InvalidOperation, YAMLError) as error:
        print(f"error: {error}",file=sys.stderr);return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
