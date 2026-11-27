# Sensor Calibration

These parameters apply to all *Berlin Waters* scenes.

| File | Contents |
| --- | --- |
| [extrinsics.yaml](extrinsics.yaml) | Sensor positions, GNSS antenna offsets, and frame transformations |
| [camera_intrinsics.yaml](camera_intrinsics.yaml) | Left and right rectified camera parameters at 1920 × 1080 pixels |

## Extrinsics

The **boat frame** originates at the Xsens IMU: **x forward, y left, z up**. All positions and translations are in **meters**.

- `mounting_positions`: sensor origins in the boat frame.
- `gnss_antenna_lever_arms`: antenna origins in the boat frame.
- `transforms`: rotations and translations from `source_frame` to `target_frame`, using:

  ```text
  p_target = R_target_source * p_source + t_target_source
  ```

`translation_m` is expressed in the target frame; `quaternion_xyzw` uses **[x, y, z, w]** order. Position entries do not specify rotations. Match sensor identifiers to the corresponding ROS `frame_id` in your bag.

The **camera optical frame** uses **x right, y down, z forward**. LiDAR-camera transforms use the left optical frame; the ZED IMU-camera transform uses the distinct **`zed_left_camera_frame`** housing frame.

## Camera Intrinsics

Select the `left` or `right` camera entry. `K` is the 3 × 3 intrinsic matrix, `D` contains distortion coefficients, `R` is the 3 × 3 rectification matrix, and `P` is the 3 × 4 projection matrix. Matrices are stored **row by row**.

These parameters apply to the recorded **rectified** images. Focal lengths and principal point are in pixels; distortion coefficients are zero for this image model. Use each camera's `P` matrix for stereo projection, including the right camera's translation term.
