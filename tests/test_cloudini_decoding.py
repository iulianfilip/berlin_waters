"""Cloudini metadata/safety checks and an optional native V6 round-trip test.

Set CLOUDINI_CONVERTER to run the converter integration test.
"""
from __future__ import annotations

import hashlib
import os
import shutil
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

import numpy as np
import yaml
from rosbags.rosbag2 import Reader, Writer
from rosbags.rosbag2.enums import StoragePlugin
from rosbags.typesys import Stores, get_typestore, get_types_from_msg

from tools.extraction.decode_cloudini import (
    COMPRESSED_TYPE, POINTCLOUD_TYPE, DecodeError, decode_bag,
    decoded_metadata, load_source,
)
from tools.extraction.extract import decode_pointcloud2, inspect_bag, BagInspectionError
from tools.visualization.rerun.view_bag import build_view_plan
from tools.visualization.rerun.view import ViewerError

STORE = get_typestore(Stores.ROS2_HUMBLE)
CONVERTER = os.environ.get("CLOUDINI_CONVERTER")


class MetadataTests(unittest.TestCase):
    def test_type_hash_is_repaired_without_changing_other_topics(self):
        original = {"rosbag2_bagfile_information": {"topics_with_message_count": [
            {"message_count": 2, "topic_metadata": {"name": "/livox/lidar", "type": COMPRESSED_TYPE, "type_description_hash": "compressed_hash"}},
            {"message_count": 3, "topic_metadata": {"name": "/xsens/imu/data", "type": "sensor_msgs/msg/Imu", "type_description_hash": "imu_hash"}},
        ]}}
        result = decoded_metadata(original)
        topics = result["rosbag2_bagfile_information"]["topics_with_message_count"]
        self.assertEqual(topics[0]["topic_metadata"]["type"], POINTCLOUD_TYPE)
        self.assertEqual(topics[0]["topic_metadata"]["type_description_hash"], STORE.hash_rihs01(POINTCLOUD_TYPE))
        self.assertEqual(topics[1], original["rosbag2_bagfile_information"]["topics_with_message_count"][1])
        self.assertEqual(original["rosbag2_bagfile_information"]["topics_with_message_count"][0]["topic_metadata"]["type"], COMPRESSED_TYPE)

    def test_missing_metadata_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaisesRegex(DecodeError, "metadata.yaml"):
                load_source(Path(tmp))

    def test_unconfined_metadata_path_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            bag = Path(tmp)
            (bag / "metadata.yaml").write_text(yaml.safe_dump({"rosbag2_bagfile_information": {
                "storage_identifier": "mcap", "relative_file_paths": ["../source.mcap"]
            }}))
            with self.assertRaisesRegex(DecodeError, "filename"):
                load_source(bag)


@unittest.skipUnless(CONVERTER, "set CLOUDINI_CONVERTER for native V6 integration")
class ConverterIntegrationTests(unittest.TestCase):
    def test_v6_roundtrip_and_reader_compatibility(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp); raw = root / "raw"; compressed = root / "compressed"; compressed.mkdir()
            types = STORE.types
            header = types["std_msgs/msg/Header"](types["builtin_interfaces/msg/Time"](1747902065, 123), "livox_frame")
            dtype = np.dtype({"names": ["x", "y", "z", "intensity", "ring", "offset_time"],
                              "formats": ["<f4", "<f4", "<f4", "<f4", "<u2", "<u4"],
                              "offsets": [0, 4, 8, 12, 16, 20], "itemsize": 24})
            data = np.zeros((2, 64), dtype=dtype)
            data["x"] = np.arange(128).reshape(2, 64) * .01
            data["y"] = 2.; data["z"] = -1.; data["intensity"] = 32.
            data["ring"] = np.arange(128).reshape(2, 64) % 16
            data["offset_time"] = np.arange(128).reshape(2, 64) * 1000
            fields = [types["sensor_msgs/msg/PointField"](n, o, t, 1) for n, o, t in
                      [("x", 0, 7), ("y", 4, 7), ("z", 8, 7), ("intensity", 12, 7), ("ring", 16, 4), ("offset_time", 20, 6)]]
            cloud = types[POINTCLOUD_TYPE](header, 2, 64, fields, False, 24, 64*24, np.frombuffer(data.tobytes(), dtype=np.uint8), True)
            image_type = "sensor_msgs/msg/CompressedImage"
            image = types[image_type](header, "jpeg", np.array([255, 216, 255, 1, 2, 255, 217], dtype=np.uint8))
            vector = types["geometry_msgs/msg/Vector3"]
            imu_type = "sensor_msgs/msg/Imu"
            imu = types[imu_type](header, types["geometry_msgs/msg/Quaternion"](0.,0.,0.,1.), np.zeros(9), vector(1.,2.,3.), np.zeros(9), vector(4.,5.,6.), np.zeros(9))
            with Writer(raw, version=8, storage_plugin=StoragePlugin.MCAP) as writer:
                for topic, kind, msg, timestamp in [
                    ("/livox/lidar", POINTCLOUD_TYPE, cloud, 1747902065000000000),
                    ("/VLP32/velodyne_points", POINTCLOUD_TYPE, cloud, 1747902065100000000),
                    ("/zed/zed_node/left/image_rect_color/compressed", image_type, image, 1747902065200000000),
                    ("/xsens/imu/data", imu_type, imu, 1747902065300000000),
                ]:
                    c = writer.add_connection(topic, kind, typestore=STORE)
                    writer.write(c, timestamp, STORE.serialize_cdr(msg, kind))
            subprocess.run([CONVERTER, "-f", str(raw), "-o", str(compressed / "raw.mcap"), "-c", "--encoding-version", "6"], check=True, capture_output=True)
            # Match release metadata: the upstream converter carries the old type hash.
            with Reader(compressed) as reader:
                for connection in reader.connections:
                    if connection.msgdef.data:
                        STORE.register(get_types_from_msg(connection.msgdef.data, connection.msgtype))
            metadata_path = compressed / "metadata.yaml"
            metadata = yaml.safe_load(metadata_path.read_text())
            for item in metadata["rosbag2_bagfile_information"]["topics_with_message_count"]:
                topic = item["topic_metadata"]
                topic["type_description_hash"] = STORE.hash_rihs01(topic["type"])
            metadata_path.write_text(yaml.safe_dump(metadata))
            source_hashes = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in compressed.iterdir()}
            self.assertEqual(inspect_bag(compressed).message_count, 4)
            # Selecting only IMU does not require decoding LiDAR.
            self.assertTrue(inspect_bag(compressed, requested_topics=["/xsens/imu/data"]).topics)
            with Reader(compressed) as reader:
                self.assertEqual(len(build_view_plan(reader).lidar_entities), 2)
            decoded = decode_bag(compressed, root / "decoded", CONVERTER, storage="mcap")
            self.assertEqual(source_hashes, {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in compressed.iterdir()})
            self.assertEqual({p.name for p in decoded.iterdir()}, {"raw.mcap", "metadata.yaml"})
            with Reader(raw) as a, Reader(decoded) as b:
                original = list(a.messages()); restored = list(b.messages())
                self.assertEqual(len(original), len(restored))
                for (ca, ta, ra), (cb, tb, rb) in zip(original, restored):
                    self.assertEqual((ca.topic, ca.msgtype, ta), (cb.topic, cb.msgtype, tb))
                    if ca.msgtype != POINTCLOUD_TYPE:
                        self.assertEqual(ra, rb)
                        continue
                    msg = STORE.deserialize_cdr(rb, cb.msgtype)
                    self.assertEqual((msg.width, msg.height, msg.point_step, msg.row_step), (64,2,24,64*24))
                    self.assertEqual(msg.header, header)
                    self.assertEqual([(f.name,f.offset,f.datatype,f.count) for f in msg.fields],[(f.name,f.offset,f.datatype,f.count) for f in fields])
                    restored_data = np.frombuffer(msg.data, dtype=dtype).reshape(2,64)
                    for name in ["ring", "offset_time"]:np.testing.assert_array_equal(data[name],restored_data[name])
                    for name in ["x", "y", "z", "intensity"]:np.testing.assert_allclose(data[name],restored_data[name],atol=.00051,rtol=0)
                    self.assertEqual(decode_pointcloud2(msg).points.shape, (128,3))
            inspection = inspect_bag(decoded)
            self.assertEqual(inspection.message_count, 4)
            with Reader(decoded) as reader:self.assertEqual(len(build_view_plan(reader).lidar_entities),2)
            with self.assertRaisesRegex(DecodeError, "already exists"):
                decode_bag(compressed, decoded, CONVERTER, storage="mcap")
            failed_output = root / "failed"
            with patch("tools.extraction.decode_cloudini.subprocess.run", side_effect=subprocess.CalledProcessError(1, "converter")):
                with self.assertRaises(subprocess.CalledProcessError):
                    decode_bag(compressed, failed_output, CONVERTER, storage="mcap")
            self.assertFalse(failed_output.exists())
            self.assertFalse(list(root.glob(".failed_decode_*")))
            # A split bag may have a part containing only non-cloud messages.
            plain = root / "plain"
            with Writer(plain, version=8, storage_plugin=StoragePlugin.MCAP) as writer:
                c = writer.add_connection("/extra/image", image_type, typestore=STORE)
                writer.write(c, 1747902065400000000, STORE.serialize_cdr(image, image_type))
            extra = yaml.safe_load((plain / "metadata.yaml").read_text())["rosbag2_bagfile_information"]
            meta = yaml.safe_load((compressed / "metadata.yaml").read_text())
            info = meta["rosbag2_bagfile_information"]
            shutil.copyfile(plain / "plain.mcap", compressed / "plain.mcap")
            info["relative_file_paths"].append("plain.mcap")
            info["files"].extend(extra["files"])
            info["topics_with_message_count"].extend(extra["topics_with_message_count"])
            info["message_count"] += 1
            info["duration"]["nanoseconds"] = 400000000
            (compressed / "metadata.yaml").write_text(yaml.safe_dump(meta))
            multi = decode_bag(compressed, root / "multipart", CONVERTER, storage="mcap")
            self.assertEqual((multi / "plain.mcap").read_bytes(), (plain / "plain.mcap").read_bytes())
            self.assertEqual(inspect_bag(multi).message_count, 5)


if __name__ == "__main__":
    unittest.main()
