"""Compare direct compressed extraction with a native Cloudini reference."""
from contextlib import redirect_stdout
import hashlib
import io
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import numpy as np
from rosbags.rosbag2 import Writer
from rosbags.rosbag2.enums import StoragePlugin
from rosbags.typesys import Stores, get_typestore, get_types_from_msg

from tools.cloudini import COMPRESSED_TYPE, POINTCLOUD_TYPE, RUNTIME, MessageDecoder, deserialize_message, install_runtime
from tools.extraction.extract import create_bag_reader, inspect_bag, main, decode_pointcloud2
from tools.visualization.rerun.view_bag import build_view_plan

FIXTURES = Path(__file__).parent / "fixtures"
MESSAGE = '''std_msgs/Header header
uint32 height
uint32 width
sensor_msgs/PointField[] fields
bool is_bigendian
uint32 point_step
uint32 row_step
uint8[] compressed_data
bool is_dense
string format
'''


def make_bag(path, storage=StoragePlugin.MCAP, compression_format="cloudini"):
    store = get_typestore(Stores.ROS2_HUMBLE)
    store.register(get_types_from_msg(MESSAGE, COMPRESSED_TYPE))
    compressed = (FIXTURES / "cloudini_v6.cdr").read_bytes()
    if compression_format != "cloudini":
        msg = store.deserialize_cdr(compressed, COMPRESSED_TYPE)
        msg.format = compression_format
        compressed = store.serialize_cdr(msg, COMPRESSED_TYPE)
    with Writer(path, version=8, storage_plugin=storage) as writer:
        cloud = writer.add_connection("/livox/lidar", COMPRESSED_TYPE, typestore=store)
        # Deliberately write out of timestamp order: the reader must order playback.
        for timestamp in [300, 100, 200]:
            writer.write(cloud, timestamp, compressed)
    return store


class StreamingReaderTests(unittest.TestCase):
    def test_mcap_sorts_and_bounds_without_rosbags_chunk_merge(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/"bag"; make_bag(path)
            with create_bag_reader(path) as reader:
                with patch.object(reader.reader, "messages", side_effect=AssertionError("must stream MCAP directly")):
                    self.assertEqual([t for _,t,_ in reader.messages()], [100,200,300])
                    self.assertEqual([t for _,t,_ in reader.messages(start=100,stop=300)], [100,200])
                    self.assertEqual(list(reader.messages(start=400)), [])
            plan = inspect_bag(path)
            self.assertTrue(plan.topics[0].supported)
            self.assertEqual(plan.topics[0].message_type, COMPRESSED_TYPE)
            self.assertEqual(inspect_bag(path/"bag.mcap").message_count, 3)

    def test_sqlite_remains_supported(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"bag";make_bag(path,StoragePlugin.SQLITE3)
            with create_bag_reader(path) as reader:
                self.assertEqual([t for _,t,_ in reader.messages()], [100,200,300])


@unittest.skipUnless((RUNTIME/"cloudini_wasm.wasm").exists(), "run python3 tools/setup.py for Cloudini integration")
class DirectCloudiniTests(unittest.TestCase):
    def test_python_decoder_matches_native_reference_and_retains_layout(self):
        store=get_typestore(Stores.ROS2_HUMBLE)
        expected=store.deserialize_cdr((FIXTURES/"cloudini_v6_decoded.cdr").read_bytes(),POINTCLOUD_TYPE)
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"bag";make_bag(path)
            with create_bag_reader(path) as reader:
                decoder=MessageDecoder()
                for c,_,raw in reader.messages():
                    actual=deserialize_message(reader,raw,c.msgtype,decoder)
                    self.assertEqual((actual.header.frame_id, actual.header.stamp.sec, actual.header.stamp.nanosec), (expected.header.frame_id, expected.header.stamp.sec, expected.header.stamp.nanosec))
                    self.assertEqual((actual.width,actual.height,actual.point_step,actual.row_step), (expected.width,expected.height,expected.point_step,expected.row_step))
                    self.assertEqual([(f.name,f.offset,f.datatype,f.count) for f in actual.fields], [(f.name,f.offset,f.datatype,f.count) for f in expected.fields])
                    actual_fields=decode_pointcloud2(actual).fields
                    expected_fields=decode_pointcloud2(expected).fields
                    for a,b in zip(actual_fields,expected_fields):
                        np.testing.assert_array_equal(a.values,b.values)
                self.assertEqual(len(build_view_plan(reader).lidar_entities),1)

    def test_extractor_never_stages_a_decoded_bag_or_calls_native_converter(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"bag";make_bag(path);out=Path(tmp)/"out"
            before={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in path.iterdir()}
            with patch("subprocess.run", side_effect=AssertionError("direct extraction must not invoke a converter")), redirect_stdout(io.StringIO()):
                status=main([str(path),str(out),"--sensor","livox"])
            self.assertEqual(status,0)
            scans=list(out.rglob("*.pcd"));self.assertEqual(len(scans),3)
            self.assertTrue(all(b"FIELDS x y z intensity ring offset_time" in p.read_bytes() for p in scans))
            self.assertFalse(list(out.rglob("*.mcap")))
            self.assertFalse(list(out.rglob("*.db3")))
            self.assertEqual(before,{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in path.iterdir()})

    def test_non_cloudini_payload_is_reported_as_failed_with_nonzero_exit(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"bag";make_bag(path,compression_format="draco")
            with redirect_stdout(io.StringIO()):
                status=main([str(path),str(Path(tmp)/"out")])
            self.assertEqual(status,1)

    def test_installed_runtime_does_not_download_again(self):
        with patch("urllib.request.urlopen", side_effect=AssertionError("installation must be reused")):
            self.assertEqual(install_runtime(),RUNTIME)


if __name__ == "__main__":unittest.main()
