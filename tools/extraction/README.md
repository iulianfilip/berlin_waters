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

Files are grouped by topic inside the output directory. In the paths below,
`<topic>` is the ROS topic with its leading slash removed and remaining
slashes replaced by underscores; for example, `/livox/lidar` becomes
`livox_lidar`.

| Data | Output path | Contents |
| --- | --- | --- |
| Camera | `images/<topic>/` | Original JPEG/PNG frames and `index.csv` |
| LiDAR | `pointclouds/<topic>/` | One binary PCD file per scan and `index.csv` |
| IMU | `tables/<topic>.csv` | Orientation quaternion (XYZW), acceleration (m/s²), and angular velocity (rad/s) |
| GNSS | `tables/<topic>.csv` | Latitude and longitude (degrees), and altitude (meters) |
| Export summary | `manifest.json` | Exported topics, file paths, message counts, and errors |

Camera images are copied without re-encoding. LiDAR files retain the recorded
point fields, including intensity, ring, and point time when present. Points
with non-finite XYZ or intensity are omitted. Add `--pointcloud-format ply`
to save PLY files instead of PCD.

### Timestamps and frames

Each camera and LiDAR `index.csv` maps filenames to timestamps. Standard IMU
and GNSS CSVs include the same timing columns:

- `timestamp_unix`: bag recording time, in Unix seconds.
- `header_timestamp_unix`: sensor message-header time, in Unix seconds.
- `frame_id`: the sensor frame recorded in the message header.

### Optional: compact IMU CSV

To export only acceleration and angular velocity, select one IMU topic and
add `--imu-format compact`:

```bash
.venv/bin/python tools/extraction/extract.py /path/to/berlin_00 \
  --topic /xsens/imu/data --imu-format compact
```

This writes two files in `extracted/berlin_00/` by default:

- `berlin_00_imu.csv`: seven columns, shown below.
- `berlin_00_info.txt`: scene name, bag start/finish times, and column units.

```text
timestamp_unix,acc_x,acc_y,acc_z,gyro_x,gyro_y,gyro_z
```

Time is Unix bag time in seconds; acceleration is in m/s² and angular velocity
in rad/s. Supply an output directory after the bag path to change the location.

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
