#!/usr/bin/env python3
"""Decode Cloudini point clouds into a standard ROS 2 MCAP bag without ROS 2."""

from __future__ import annotations

import argparse
from copy import deepcopy
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from typing import Any, Sequence

import yaml

COMPRESSED_TYPE = "point_cloud_interfaces/msg/CompressedPointCloud2"
POINTCLOUD_TYPE = "sensor_msgs/msg/PointCloud2"


class DecodeError(RuntimeError):
    """Invalid input or unsuccessful Cloudini conversion."""


def load_source(bag: Path) -> tuple[Path, dict[str, Any], tuple[Path, ...]]:
    """Validate the metadata and all MCAP parts without reading payloads."""
    bag = bag.expanduser().resolve()
    if bag.is_file() and bag.suffix == ".mcap":
        bag = bag.parent
    metadata = bag / "metadata.yaml"
    if not metadata.is_file():
        raise DecodeError(f"bag directory must contain metadata.yaml: {bag}")
    document = yaml.safe_load(metadata.read_text(encoding="utf-8"))
    info = document["rosbag2_bagfile_information"]
    if info["storage_identifier"] != "mcap":
        raise DecodeError("input must be an MCAP bag")
    names = info["relative_file_paths"]
    if not names or len(set(names)) != len(names):
        raise DecodeError("metadata must list unique MCAP filenames")
    paths = []
    for name in names:
        relative = Path(name)
        if relative.is_absolute() or len(relative.parts) != 1 or relative.suffix != ".mcap":
            raise DecodeError(f"expected an MCAP filename in metadata: {name}")
        path = bag / relative
        if not path.is_file() or path.is_symlink():
            raise DecodeError(f"MCAP file is missing or is a symbolic link: {path}")
        paths.append(path)
    if not any(
        entry["topic_metadata"]["type"] == COMPRESSED_TYPE
        for entry in info["topics_with_message_count"]
    ):
        raise DecodeError("bag has no Cloudini CompressedPointCloud2 topics")
    return bag, document, tuple(paths)


def decoded_metadata(document: dict[str, Any]) -> dict[str, Any]:
    """Retain bag metadata and replace compressed types and their ROS hashes."""
    from rosbags.typesys import Stores, get_typestore

    result = deepcopy(document)
    pointcloud_hash = get_typestore(Stores.ROS2_HUMBLE).hash_rihs01(POINTCLOUD_TYPE)
    for entry in result["rosbag2_bagfile_information"]["topics_with_message_count"]:
        topic = entry["topic_metadata"]
        if topic["type"] == COMPRESSED_TYPE:
            topic["type"] = POINTCLOUD_TYPE
            topic["type_description_hash"] = pointcloud_hash
    return result


def validate_decoded_bag(bag: Path, document: dict[str, Any]) -> None:
    """Check output schemas, counts, and recording times from the MCAP summary."""
    from rosbags.rosbag2 import Reader

    info = document["rosbag2_bagfile_information"]
    expected = {
        entry["topic_metadata"]["name"]: (
            entry["topic_metadata"]["type"], int(entry["message_count"])
        )
        for entry in info["topics_with_message_count"]
    }
    with Reader(bag) as reader:
        actual: dict[str, tuple[str, int]] = {}
        # Inspect the MCAP storage connections, independently of metadata.yaml.
        for storage in reader.storage.storages:
            for connection in storage.connections:
                previous = actual.get(connection.topic, (connection.msgtype, 0))
                if previous[0] != connection.msgtype:
                    raise DecodeError(f"inconsistent output types: {connection.topic}")
                actual[connection.topic] = (connection.msgtype, previous[1] + connection.msgcount)
        if actual != expected:
            raise DecodeError("decoded MCAP topic types or counts differ from the source")
        statistics = [storage.statistics for storage in reader.storage.storages]
        if sum(item.message_count for item in statistics) != int(info["message_count"]):
            raise DecodeError("decoded message count differs from the source")
        start = int(info["starting_time"]["nanoseconds_since_epoch"])
        finish = start + int(info["duration"]["nanoseconds"])
        if min(item.start_time for item in statistics) != start or max(item.end_time for item in statistics) != finish:
            raise DecodeError("decoded recording timestamps differ from the source")


def decode_bag(source: Path, destination: Path, converter: str) -> Path:
    """Write to a fresh directory, publishing only after successful decoding."""
    bag, document, paths = load_source(source)
    destination = destination.expanduser().absolute()
    if destination.exists() or destination.is_symlink():
        raise DecodeError(f"output already exists; choose a new directory: {destination}")
    if destination.resolve() == bag or bag in destination.resolve().parents:
        raise DecodeError("output must be outside the source bag directory")
    binary = shutil.which(str(Path(converter).expanduser()))
    if binary is None:
        raise DecodeError(
            "Cloudini converter not found; install cloudini_rosbag_converter "
            "or pass --converter /path/to/cloudini_rosbag_converter"
        )
    destination.parent.mkdir(parents=True, exist_ok=True)
    result = decoded_metadata(document)
    from rosbags.rosbag2 import Reader

    with Reader(bag) as reader:
        compressed_parts = {
            Path(storage.path).name for storage in reader.storage.storages
            if any(c.msgtype == COMPRESSED_TYPE for c in storage.connections)
        }
    with tempfile.TemporaryDirectory(prefix=f".{destination.name}_decode_", dir=destination.parent) as temporary:
        staging = Path(temporary) / "bag"
        staging.mkdir()
        for path in paths:
            if path.name not in compressed_parts:
                shutil.copyfile(path, staging / path.name)
                continue
            subprocess.run(
                [binary, "-f", str(path), "-o", str(staging / path.name), "-d", "-m", "zstd"],
                check=True,
            )
            if not (staging / path.name).is_file():
                raise DecodeError(f"converter did not produce {path.name}")
        (staging / "metadata.yaml").write_text(
            yaml.safe_dump(result, sort_keys=False), encoding="utf-8"
        )
        validate_decoded_bag(staging, result)
        # mkdir refuses a concurrent output rather than replacing another bag.
        destination.mkdir()
        try:
            for path in staging.iterdir():
                path.rename(destination / path.name)
        except BaseException:
            shutil.rmtree(destination)
            raise
    return destination


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("bag", type=Path, help="MCAP bag directory (or a part with metadata.yaml; all listed parts are decoded)")
    parser.add_argument("output", type=Path, help="new decoded bag directory; MCAP filenames are retained")
    parser.add_argument(
        "--converter", default="cloudini_rosbag_converter",
        help="Cloudini V6-capable converter executable (default: search PATH)",
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        output = decode_bag(args.bag, args.output, args.converter)
    except KeyboardInterrupt:
        print("\nDecoding interrupted", file=sys.stderr)
        return 130
    except (DecodeError, OSError, ValueError, KeyError, TypeError, yaml.YAMLError, subprocess.CalledProcessError, ImportError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    print(f"Decoded bag: {output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
