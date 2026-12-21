# Data extraction

Export camera images, LiDAR scans, IMU, and GNSS directly from compressed
`.mcap` or decompressed `.db3` bags. Cloudini point clouds are decoded
automatically during extraction.

## Installation

Complete the [tools installation](../../README.md#installation) once.
`setup.py` installs the extraction dependencies and Cloudini decoder.
ROS 2 is not required.

## Extract data

Run from the repository root. Pass the scene directory containing
`metadata.yaml` and its `.mcap` or `.db3` files, followed by a new output
directory:

```bash
.venv/bin/python tools/extraction/extract.py \
  /path/to/berlin_00 /path/to/berlin_00_extracted
```

### Select data

Extract one sensor or an exact topic:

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

## Optional: decode to a standard .db3 bag

For ROS 2 playback or applications that require standard `PointCloud2`
messages, decode the compressed `.mcap` bag to standard `.db3` storage:

```bash
.venv/bin/python tools/extraction/decode_cloudini.py \
  /path/to/berlin_00 /path/to/decoded/berlin_00
```

This writes `berlin_00.db3` and `metadata.yaml`, using the Cloudini decoder
installed by `setup.py`. Topics, timestamps, and non-LiDAR message data are
retained. Source bags are unchanged; use a new output directory.

For standard `.mcap` output instead, add `--storage mcap`.

Pass `--help` to either script for all options.
