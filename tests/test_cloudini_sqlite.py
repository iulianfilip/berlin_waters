"""SQLite decoding preserves timing, non-cloud messages, and cloud layouts."""
from contextlib import redirect_stdout
import hashlib
import io
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest.mock import patch

import numpy as np
import yaml
from rosbags.rosbag2 import Reader, Writer
from rosbags.rosbag2.enums import StoragePlugin
from rosbags.typesys import Stores, get_typestore, get_types_from_msg

from tools.cloudini import COMPRESSED_TYPE, POINTCLOUD_TYPE, RUNTIME
from tools.extraction.decode_cloudini import DecodeError, decode_bag, main
from tools.extraction.extract import decode_pointcloud2

FIXTURES = Path(__file__).parent / 'fixtures'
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


def write_source(path, *, extra_part=False):
    store = get_typestore(Stores.ROS2_HUMBLE)
    store.register(get_types_from_msg(MESSAGE, COMPRESSED_TYPE))
    cloud = (FIXTURES / 'cloudini_v6.cdr').read_bytes()
    text_type = 'std_msgs/msg/String'
    text = bytes(store.serialize_cdr(store.types[text_type]('unchanged sensor payload'), text_type))
    with Writer(path, version=8, storage_plugin=StoragePlugin.MCAP) as writer:
        lidar = writer.add_connection('/livox/lidar', COMPRESSED_TYPE, typestore=store)
        other = writer.add_connection('/sensor/text', text_type, typestore=store)
        if extra_part:
            writer.write(lidar, 700, cloud)
            writer.write(other, 600, text)
        else:
            writer.add_connection('/empty/text', text_type, typestore=store)
            # Include tied timestamps and messages written out of time order.
            writer.write(other, 400, text)
            writer.write(lidar, 100, cloud)
            writer.write(other, 100, text)
            writer.write(lidar, 300, cloud)
    return store


def hashes(path):
    return {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in path.iterdir()}


@unittest.skipUnless((RUNTIME / 'cloudini_wasm.wasm').exists(), 'run tools/setup.py for Cloudini integration')
class SqliteDecodingTests(unittest.TestCase):
    def test_default_cli_writes_db3_and_preserves_payloads_fields_and_times(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            bag = root / 'berlin_00'
            store = write_source(bag)
            before = hashes(bag)
            output = root / 'decoded' / 'berlin_00'
            with patch('subprocess.run', side_effect=AssertionError('SQLite must stream without a native converter')):
                with redirect_stdout(io.StringIO()):
                    self.assertEqual(main([str(bag), str(output)]), 0)
            self.assertEqual({p.name for p in output.iterdir()}, {'berlin_00.db3', 'metadata.yaml'})
            info = yaml.safe_load((output / 'metadata.yaml').read_text())['rosbag2_bagfile_information']
            self.assertEqual(info['storage_identifier'], 'sqlite3')
            self.assertEqual(info['relative_file_paths'], ['berlin_00.db3'])
            self.assertEqual(info['compression_mode'], '')
            expected = store.deserialize_cdr((FIXTURES / 'cloudini_v6_decoded.cdr').read_bytes(), POINTCLOUD_TYPE)
            with Reader(bag) as source, Reader(output) as decoded:
                originals = {(c.topic, t): bytes(raw) for c, t, raw in source.messages()}
                restored = {(c.topic, t): (c.msgtype, bytes(raw)) for c, t, raw in decoded.messages()}
                self.assertEqual(originals.keys(), restored.keys())
                self.assertEqual({c.topic for c in source.connections}, {c.topic for c in decoded.connections})
                self.assertEqual((source.start_time, source.end_time), (decoded.start_time, decoded.end_time))
                for c in decoded.connections:
                    source_connection = next(x for x in source.connections if x.topic == c.topic)
                    self.assertEqual(c.ext, source_connection.ext)
                for key, (kind, raw) in restored.items():
                    if kind != POINTCLOUD_TYPE:
                        self.assertEqual(raw, originals[key])
                        continue
                    cloud = store.deserialize_cdr(raw, kind)
                    self.assertEqual(cloud.header, expected.header)
                    self.assertEqual((cloud.width, cloud.height, cloud.point_step, cloud.row_step, cloud.is_bigendian, cloud.is_dense),
                                     (expected.width, expected.height, expected.point_step, expected.row_step, expected.is_bigendian, expected.is_dense))
                    self.assertEqual(cloud.fields, expected.fields)
                    # Padding bytes are unspecified; compare every declared field.
                    actual_fields = decode_pointcloud2(cloud).fields
                    expected_fields = decode_pointcloud2(expected).fields
                    for actual_field, expected_field in zip(actual_fields, expected_fields):
                        self.assertEqual(actual_field.name, expected_field.name)
                        np.testing.assert_array_equal(actual_field.values, expected_field.values)
            self.assertEqual(before, hashes(bag))
            with self.assertRaisesRegex(DecodeError, 'already exists'):
                decode_bag(bag, output)

    def test_multipart_input_including_repeated_topics_is_merged(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            bag = root / 'berlin_00'
            write_source(bag)
            extra = root / 'extra'
            write_source(extra, extra_part=True)
            doc = yaml.safe_load((bag / 'metadata.yaml').read_text())
            info = doc['rosbag2_bagfile_information']
            more = yaml.safe_load((extra / 'metadata.yaml').read_text())['rosbag2_bagfile_information']
            shutil.copyfile(extra / 'extra.mcap', bag / 'extra.mcap')
            info['relative_file_paths'].extend(more['relative_file_paths'])
            info['files'].extend(more['files'])
            for item in more['topics_with_message_count']:
                existing = next(x for x in info['topics_with_message_count'] if x['topic_metadata']['name'] == item['topic_metadata']['name'])
                existing['message_count'] += item['message_count']
            info['message_count'] += more['message_count']
            info['duration']['nanoseconds'] = 600
            (bag / 'metadata.yaml').write_text(yaml.safe_dump(doc))
            before = hashes(bag)
            output = decode_bag(bag / 'berlin_00.mcap', root / 'out')
            with Reader(output) as reader:
                self.assertEqual(reader.message_count, 6)
                self.assertEqual([t for _, t, _ in reader.messages()], [100, 100, 300, 400, 600, 700])
            self.assertEqual(before, hashes(bag))

    def test_failed_decode_does_not_publish_a_partial_bag(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            bag = root / 'berlin_00'
            write_source(bag)
            before = hashes(bag)
            output = root / 'failed'
            with patch('tools.cloudini.MessageDecoder.decode_points', side_effect=ValueError('invalid payload')):
                with self.assertRaisesRegex(ValueError, 'invalid payload'):
                    decode_bag(bag, output)
            self.assertFalse(output.exists())
            self.assertFalse(list(root.glob('.failed_decode_*')))
            self.assertEqual(before, hashes(bag))


if __name__ == '__main__':
    unittest.main()
