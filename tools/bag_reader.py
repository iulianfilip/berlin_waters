"""ROS 2 reader with indexed MCAP streaming and the standard rosbags deserializer."""
from __future__ import annotations

from contextlib import ExitStack
from heapq import merge
from pathlib import Path

import yaml


class BagReader:
    """Read MCAP chunks lazily instead of loading all chunks into a merge heap."""
    def __init__(self, bag: Path, **kwargs) -> None:
        from rosbags.highlevel import AnyReader
        self.path = bag
        self.reader = AnyReader([bag], **kwargs)

    def __getattr__(self, name):
        return getattr(self.reader, name)

    def __enter__(self):
        self.reader.__enter__()
        return self

    def __exit__(self, *args):
        return self.reader.__exit__(*args)

    def messages(self, connections=(), start=None, stop=None):
        info = yaml.safe_load((self.path / "metadata.yaml").read_text())["rosbag2_bagfile_information"]
        if info["storage_identifier"] != "mcap":
            yield from self.reader.messages(connections=connections, start=start, stop=stop)
            return
        from mcap.reader import make_reader
        selected = list(connections) if connections else self.connections
        mapping = {(c.topic, c.msgtype): c for c in selected}
        topics = sorted({c.topic for c in selected})

        def messages_from_file(reader):
            for schema, channel, message in reader.iter_messages(topics=topics, start_time=start, end_time=stop):
                if schema is None:
                    raise ValueError(f"MCAP topic has no ROS schema: {channel.topic}")
                parts = schema.name.split("/")
                msgtype = "/msg/".join(parts) if len(parts) == 2 else schema.name
                if connection := mapping.get((channel.topic, msgtype)):
                    yield connection, message.log_time, message.data

        with ExitStack() as stack:
            generators = []
            for name in info["relative_file_paths"]:
                relative = Path(name)
                if relative.is_absolute() or ".." in relative.parts:
                    raise ValueError("MCAP metadata paths must stay within the bag directory")
                stream = stack.enter_context((self.path / relative).open("rb"))
                generators.append(messages_from_file(make_reader(stream)))
            yield from merge(*generators, key=lambda row: row[1])
