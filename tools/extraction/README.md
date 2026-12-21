# Data extraction

Export camera images, LiDAR scans, IMU, and GNSS from *Berlin Waters* bags.
Run the [tools setup](../../README.md#installation) once. **ROS 2 and an
intermediate decoded bag are not required**: the extractor reads
Cloudini-compressed MCAP and standard MCAP/SQLite bags directly.

## Extract data

Run from the repository root. Pass the scene directory containing
`metadata.yaml` and its `.mcap` or `.db3` files:

```bash
.venv/bin/python tools/extraction/extract.py \
  /path/to/berlin_00 /path/to/berlin_00_extracted
```

Select a sensor or an exact topic:

```bash
.venv/bin/python tools/extraction/extract.py \
  /path/to/berlin_00 /path/to/berlin_00_livox --sensor livox

.venv/bin/python tools/extraction/extract.py \
  /path/to/berlin_00 /path/to/berlin_00_left_camera \
  --topic /zed/zed_node/left/image_rect_color/compressed
```

Sensor names are `velodyne`, `livox`, `zed2i`, `xsens`, and `ublox`.
Repeat `--sensor` or `--topic` to combine streams. With no selectors, all
supported topics are exported. A `.mcap` filename with a sibling
`metadata.yaml` is also accepted; all parts listed in that metadata are read.

## Output

| Data | Files |
| --- | --- |
| Camera images | `images/<topic>/`: original JPEG/PNG files and `index.csv` |
| LiDAR scans | `pointclouds/<topic>/`: binary PCD files and `index.csv` |
| IMU and GNSS | One CSV per topic under `tables/` |
| Extraction report | `manifest.json`: exported counts, paths, and any errors |

Use `--pointcloud-format ply` for PLY scans. Point fields such as intensity,
ring, and point time are retained; points with non-finite XYZ or intensity
are omitted. Image bytes are copied without re-encoding. Index files include
bag and message-header timestamps. Use a new output directory for each run.

## Seven-column IMU CSV

```bash
.venv/bin/python tools/extraction/extract.py /path/to/berlin_00 \
  --topic /xsens/imu/data --imu-format compact
```

This writes `berlin_00_imu.csv` and `berlin_00_info.txt` in
`extracted/berlin_00/`. The CSV columns are:

```text
timestamp_unix,acc_x,acc_y,acc_z,gyro_x,gyro_y,gyro_z
```

Time is Unix bag time in seconds; acceleration is in m/s² and angular velocity
in rad/s. The information file lists the bag start/finish timestamps and column
units. An explicit output path overrides the default directory.

## Optional: create a standard MCAP bag

Use this only when you need standard `PointCloud2` messages for ROS 2 playback
or another application:

```bash
.venv/bin/python tools/extraction/decode_cloudini.py \
  /path/to/berlin_00 /path/to/decoded/berlin_00
```

The Cloudini converter is installed automatically on Linux x86_64 and runs
without ROS 2 or FUSE. On other platforms, pass
`--converter /path/to/cloudini_rosbag_converter`. Filenames, topic names, and
recording times are retained. The source is unchanged; the output directory
must be new. The output remains MCAP; no DB3 conversion is needed.

Pass `--help` to either script for all options.
