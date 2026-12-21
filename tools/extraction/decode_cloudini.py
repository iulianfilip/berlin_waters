#!/usr/bin/env python3
"""Decode Cloudini point clouds into a standard ROS 2 SQLite (.db3) bag without ROS 2."""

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

REPOSITORY_ROOT = Path(__file__).resolve().parents[2]
if str(REPOSITORY_ROOT) not in sys.path:
    sys.path.insert(0, str(REPOSITORY_ROOT))
from tools.cloudini import converter_command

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
    """Check topic types, counts, and timestamps against the output storage."""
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
        # Inspect storage connections independently of metadata.yaml.
        for storage in reader.storage.storages:
            for connection in storage.connections:
                previous = actual.get(connection.topic, (connection.msgtype, 0))
                if previous[0] != connection.msgtype:
                    raise DecodeError(f"inconsistent output types: {connection.topic}")
                actual[connection.topic] = (connection.msgtype, previous[1] + connection.msgcount)
        if actual != expected:
            raise DecodeError("decoded topic types or counts differ from the source")
        summaries = []
        for storage in reader.storage.storages:
            if hasattr(storage, "statistics"):
                item = storage.statistics
                summaries.append((item.message_count, item.start_time, item.end_time))
            else:
                item = storage.metadata
                summaries.append((item.message_count, item.start_time, item.end_time - 1))
        if sum(count for count, _, _ in summaries) != int(info["message_count"]):
            raise DecodeError("decoded message count differs from the source")
        start = int(info["starting_time"]["nanoseconds_since_epoch"])
        finish = start + int(info["duration"]["nanoseconds"])
        populated = [(first, last) for count, first, last in summaries if count]
        if populated and (min(first for first, _ in populated) != start or max(last for _, last in populated) != finish):
            raise DecodeError("decoded recording timestamps differ from the source")


def decode_sqlite(bag: Path, staging: Path, document: dict[str, Any]) -> None:
    """Stream clouds into SQLite; copy other serialized messages unchanged."""
    from rosbags.rosbag2 import Writer
    from rosbags.rosbag2.enums import StoragePlugin
    from rosbags.typesys import Stores, get_typestore

    from tools.bag_reader import BagReader
    from tools.cloudini import MessageDecoder, deserialize_message

    working = staging.parent / "sqlite" / bag.name
    decoder = MessageDecoder()
    with BagReader(bag, default_typestore=get_typestore(Stores.ROS2_HUMBLE)) as reader:
        with Writer(working, version=8, storage_plugin=StoragePlugin.SQLITE3) as writer:
            connections = {}
            for connection in reader.connections:
                msgtype = POINTCLOUD_TYPE if connection.msgtype == COMPRESSED_TYPE else connection.msgtype
                connections[id(connection)] = writer.add_connection(
                    connection.topic, msgtype,
                    typestore=decoder.typestore if connection.msgtype == COMPRESSED_TYPE else reader.typestore,
                    serialization_format=connection.ext.serialization_format,
                    offered_qos_profiles=connection.ext.offered_qos_profiles,
                )
            for connection, timestamp, raw in reader.messages():
                output = connections[id(connection)]
                if connection.msgtype == COMPRESSED_TYPE:
                    message = deserialize_message(reader, raw, connection.msgtype, decoder)
                    raw = decoder.typestore.serialize_cdr(message, POINTCLOUD_TYPE)
                writer.write(output, timestamp, raw)
    metadata_path = working / "metadata.yaml"
    result = yaml.safe_load(metadata_path.read_text(encoding="utf-8"))
    info = result["rosbag2_bagfile_information"]
    original = document["rosbag2_bagfile_information"]
    for key in ("custom_data", "ros_distro"):
        if key in original:
            info[key] = original[key]
    metadata_path.write_text(yaml.safe_dump(result, sort_keys=False), encoding="utf-8")
    working.rename(staging)


def decode_bag(
    source: Path, destination: Path, converter: str | None = None,
    *, storage: str = "sqlite3",
) -> Path:
    """Write to a fresh directory, publishing only after successful decoding."""
    bag, document, paths = load_source(source)
    destination = destination.expanduser().absolute()
    if destination.exists() or destination.is_symlink():
        raise DecodeError(f"output already exists; choose a new directory: {destination}")
    if destination.resolve() == bag or bag in destination.resolve().parents:
        raise DecodeError("output must be outside the source bag directory")
    if storage not in {"sqlite3", "mcap"}:
        raise DecodeError("output storage must be sqlite3 or mcap")
    if converter is not None and storage != "mcap":
        raise DecodeError("--converter applies only to --storage mcap; SQLite uses the installed decoder")
    command = converter_command(converter) if storage == "mcap" else None
    destination.parent.mkdir(parents=True, exist_ok=True)
    result = decoded_metadata(document)
    from rosbags.rosbag2 import Reader

    compressed_parts = set()
    if storage == "mcap":
        with Reader(bag) as reader:
            compressed_parts = {
                Path(part.path).name for part in reader.storage.storages
                if any(c.msgtype == COMPRESSED_TYPE for c in part.connections)
            }
    with tempfile.TemporaryDirectory(prefix=f".{destination.name}_decode_", dir=destination.parent) as temporary:
        staging = Path(temporary) / "bag"
        if storage == "sqlite3":
            decode_sqlite(bag, staging, document)
        else:
            staging.mkdir()
            for path in paths:
                if path.name not in compressed_parts:
                    shutil.copyfile(path, staging / path.name)
                    continue
                subprocess.run(
                    [*command, "-f", str(path), "-o", str(staging / path.name), "-d", "-m", "zstd"],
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
    parser.add_argument("output", type=Path, help="new decoded bag directory (default: one scene-named .db3 file and metadata.yaml)")
    parser.add_argument(
        "--storage", choices=("sqlite3", "mcap"), default="sqlite3",
        help="output storage (default: sqlite3); mcap retains the source MCAP filenames",
    )
    parser.add_argument(
        "--converter", default=None,
        help="optional native converter for --storage mcap (default: install automatically)",
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        output = decode_bag(args.bag, args.output, args.converter, storage=args.storage)
    except KeyboardInterrupt:
        print("\nDecoding interrupted", file=sys.stderr)
        return 130
    except (RuntimeError, OSError, ValueError, KeyError, TypeError, yaml.YAMLError, subprocess.CalledProcessError, ImportError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    print(f"Decoded bag: {output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
