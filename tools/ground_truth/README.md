# Ground-truth frame conversion

The supplied GT tracks the **Xsens IMU body frame**. This tool changes the
tracked sensor using [extrinsics.yaml](../../config/extrinsics.yaml), preserving
the world frame, timestamps, and number of poses.

Complete the [tools setup](../../README.md#installation), then run from the
repository root. Input must be **TUM poses**: `timestamp x y z qx qy qz qw`,
with positions in meters and XYZW quaternions. Space- and comma-separated
files are accepted.

## Convert a trajectory

Velodyne:

```bash
.venv/bin/python tools/ground_truth/transform_gt.py \
  /path/to/berlin_00_gt_tum.txt /path/to/berlin_00_velodyne_gt_tum.txt \
  --frame velodyne
```

Left camera optical frame:

```bash
.venv/bin/python tools/ground_truth/transform_gt.py \
  /path/to/berlin_00_gt_tum.txt /path/to/berlin_00_left_camera_gt_tum.txt \
  --frame left_camera
```

## Choose any sensor

Available targets include `body`, `velodyne`, `livox`, `left_camera`,
`right_camera`, `zed_imu`, and every GNSS antenna in the calibration.
ROS frame IDs such as `velodyne_VLP32` are also accepted.

List the exact frame names:

```bash
.venv/bin/python tools/ground_truth/transform_gt.py --list-frames
```

Generate a separate TUM file for every frame in a new directory:

```bash
.venv/bin/python tools/ground_truth/transform_gt.py \
  /path/to/berlin_00_gt_tum.txt /path/to/berlin_00_gt_by_sensor \
  --frame all
```

The source is unchanged and existing outputs are not overwritten. GNSS antenna
trajectories track the antenna position and retain body orientation. Use
`--input-frame` when the input already tracks a different sensor, or
`--calibration` to supply another calibration file. Run `--help` for all options.
