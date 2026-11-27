# Calibration

Sensor mounting geometry and rectified stereo camera parameters are shared across all *Berlin Waters* scenes. These YAML files transcribe the dataset's `Extrinsics.txt` and `Intrinsics.txt`.

| File | Contents |
| --- | --- |
| [extrinsics.yaml](extrinsics.yaml) | Sensor mounting positions, GNSS antenna lever arms, nominal LiDAR-camera transforms, and the ZED IMU-camera transform |
| [camera_intrinsics.yaml](camera_intrinsics.yaml) | Left and right rectified camera parameters at 1920 × 1080 pixels |

## Extrinsics

The **boat frame** originates at the Xsens IMU, at the center of the P-PNT sensor housing: **x forward, y left, z up**. Translations and lever arms are in **meters**.

Each entry in `transforms` maps points from `source_frame` to `target_frame`:

```text
p_target = R_target_source * p_source + t_target_source
```

- `translation_m`: the source origin expressed in the target frame.
- `quaternion_xyzw`: rotation in **[x, y, z, w]** order.
- `mounting_positions` and `gnss_antenna_lever_arms`: positions in the boat frame; these entries do not specify rotations. The `javad_*` entries correspond to the three “Big” antennas in the source document.
- `velodyne_vlp32`, `ouster_os0`, and `livox_avia` identify sensor frames in this calibration; applications should associate them with the corresponding recorded ROS frame IDs.

The LiDAR-camera transforms target the **left optical frame**: **x right, y down, z forward**. The ZED IMU-camera transform instead targets **`zed_left_camera_frame`**, the camera housing frame. These are distinct frames.

## Camera Intrinsics

The `left` and `right` entries contain:

- `width`, `height`: image dimensions in pixels.
- `K`: 3 × 3 intrinsic matrix; focal lengths and principal point are in pixels.
- `D`, `distortion_model`: distortion coefficients and model.
- `R`: 3 × 3 rectification matrix.
- `P`: 3 × 4 projection matrix, including the right camera's stereo translation term.
- `binning_x`, `binning_y`, `roi`: the supplied camera-info settings.

Matrices are stored **row by row**. These parameters describe the recorded **rectified** images; the zero distortion coefficients belong to that rectified image model. Use the full supplied `P` matrices for stereo projection.
