# Berlin Waters tools

Run from the repository root. First install the tools once:

```bash
python3 tools/setup.py
```

This creates `.venv`, installs the Python dependencies and Cloudini decoder,
and needs an internet connection. Extraction, Rerun, and GT conversion do not
require ROS 2.

| Task | Guide |
| --- | --- |
| Extract images, LiDAR scans, IMU, or GNSS directly from a bag | [Data extraction](extraction/README.md) |
| View a bag or extracted data without ROS 2 | [Rerun](visualization/rerun/README.md) |
| View a bag using ROS 2 | [RViz](visualization/ros2/README.md) or [Foxglove](visualization/foxglove/README.md) |
| Change the sensor tracked by ground truth | [GT frame conversion](ground_truth/README.md) |
| Create a standard MCAP bag for ROS 2 playback | [Bag decoding](extraction/README.md#optional-create-a-standard-mcap-bag) |

The extractor and Rerun read **Cloudini-compressed MCAP directly**. Pass the
scene directory containing `metadata.yaml` and `.mcap` files. SQLite `.db3`
bags are also supported. Each guide provides commands; pass `--help` to a
script for its full options.

Point-cloud decoding uses [Cloudini](https://github.com/facontidavide/cloudini).
