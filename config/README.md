# Sensor calibration

Use these files with all *Berlin Waters* scenes:

| File | Use |
| --- | --- |
| [extrinsics.yaml](extrinsics.yaml) | Positions and orientations between sensors, plus GNSS antenna offsets |
| [camera_intrinsics.yaml](camera_intrinsics.yaml) | Left and right rectified camera calibration at 1920 × 1080 |

## Sensor frames

The **body frame is the Xsens IMU**: x forward, y left, z up. Camera optical
frames use x right, y down, z forward. Translations are in meters.

In `extrinsics.yaml`, a name such as `vlp32_to_xsens` means **convert Velodyne
points into the Xsens body frame**. Each transform is a 4 × 4 matrix stored row
by row; its last column contains the translation. `frame_ids` maps sensor names
to their ROS frame IDs.

## Camera calibration

Choose `cameras.left` or `cameras.right` in `camera_intrinsics.yaml`.
`K` contains focal lengths and the image center in pixels; `D` contains
distortion coefficients. `R` and `P` are the rectification and projection
matrices. These values apply to the recorded rectified images; use `P` for
stereo projection.

## Ground truth for another sensor

The supplied GT tracks the Xsens body frame. Use the
[GT conversion tool](../tools/ground_truth/README.md) to obtain trajectories
for any calibrated sensor or GNSS antenna. The tool reads this calibration
directly and preserves the GT timestamps and world frame.
