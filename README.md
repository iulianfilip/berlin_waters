# *Berlin Waters*: An Inland Waterway Dataset for Multi-Sensor SLAM and Semantic Segmentation

<p align="center">
  | <a href="https://iulianfilip.github.io/berlin_waters/"><strong>Dataset Website</strong></a> | <a href="#publication-and-citation" title="Paper link coming soon">Paper</a> | <a href="https://iulianfilip.github.io/berlin_waters/#access" title="Download links will be added with the dataset release">Dataset Download</a> |
</p>

![Overview image](figures/DatasetOverview.png)

## Overview

*Berlin Waters* is a multimodal dataset collected on inland waterways in Berlin to support research in SLAM, perception, and semantic understanding.

## Dataset Highlights

- **8 scenes** covering **19.70 km** on Berlin’s inland waterways
- **Diverse environments**: urban canals, ports, water locks, bridges, vegetation, and dynamic vessel traffic
- **Multi-sensor data** from Velodyne and Livox LiDARs, a stereo camera, IMU, and multi-antenna GNSS, stored as **ROS 2 bags**
- **Post-processed RTK-GNSS reference trajectories** together with raw GNSS observations in **RINEX format**
- **2,900** semantically annotated images across **seven classes**: sky, water, vegetation, bridge, vessel, river bank, and other

## Publication and Citation

$\color{#FF0000}{\textsf{Citation information will be provided soon.}}$

## Contact

For questions, collaboration requests, or dataset access inquiries, please contact the authors at iulian.filip@dlr.de

## Sensor Setup

The data-collection platform "Aurora" measures 6.5 m long × 2.6 m wide × 2.8 m high and is equipped with the following sensors:
- **LiDAR 1 (main LiDAR)** (Velodyne VLP32C, 10 Hz, HFOV 360°, VFOV 40°)
  - ROS 2 topic: `/VLP32/velodyne_points`
- **LiDAR 2** (Livox Avia, 10 Hz, HFOV 70.4°, VFOV 77.2°)
  - ROS 2 topic: `/livox/lidar`
- **LiDAR 3** (Ouster OS0-128, 10 Hz, HFOV 360°, VFOV 90°; data not included by default, available on request)
  - ROS 2 topic: `/ouster/points`
- **Stereo camera × 1** (StereoLabs ZED 2i, 1920×1080, 10 Hz, with IMU recorded at 400 Hz)
  - ROS 2 topics: `/zed/zed_node/left/image_rect_color/compressed`, `/zed/zed_node/right/image_rect_color/compressed`, `/zed/zed_node/imu/data`
- **IMU × 1** (xsens MTi-680G, 400 Hz, and 1 u-blox GNSS antenna connected to the xsens IMU (4 Hz))
  - ROS 2 topics: `/xsens/imu/data`, `/xsens/gnss`
- **u-blox GNSS antennas × 3** (connected to u-blox M8T EVK receivers (5 Hz))
  - ROS 2 topics: `/ublox_1/fix`, `/ublox_2/fix`, `/ublox_3/fix`
- **JAVAD GNSS receivers with roof-mounted geodetic antennas × 3** (raw GNSS observables, 2 Hz)
  - No ROS 2 topics; RINEX files (`.rnx` and `.obs`) are provided for each antenna

![Sensor setup](figures/AuroraSetup_1.png)

![Sensor setup, additional view](figures/AuroraSetup_2.png)

## Tools

### Installation

Requires **Python 3.10 or newer** and an internet connection. On Ubuntu:

```bash
sudo apt install git python3-venv
git clone https://github.com/iulianfilip/berlin_waters.git berlin_waters
cd berlin_waters
python3 tools/setup.py
```

Setup creates `.venv` and installs all dependencies for **extraction, Rerun visualization, and GT conversion**, including the Cloudini decoder.

### Available Tools

- **Extract data:** export images, LiDAR scans, IMU, and GNSS directly from compressed `.mcap` or decompressed `.db3` bags with the [extractor](tools/extraction/README.md).
- **Visualize:** use the [Rerun viewer](tools/visualization/rerun/README.md) without ROS 2, or follow the [RViz guide](tools/visualization/ros2/README.md) or [Foxglove guide](tools/visualization/foxglove/README.md) for ROS 2 bag playback.
- **Convert GT:** generate a trajectory for any calibrated sensor frame with the [GT conversion tool](tools/ground_truth/README.md).

See the [tools overview](tools/README.md) for commands. RViz and Foxglove require a separate ROS 2 installation; their guides list the required packages and bag preparation.

## Sensor Calibration

All scenes share the same [sensor extrinsics](config/extrinsics.yaml) and [stereo camera intrinsics](config/camera_intrinsics.yaml). GT tracks the body frame, defined by the Xsens IMU. To convert GT to another sensor frame, see the [GT conversion guide](tools/ground_truth/README.md).

See the [dataset website](https://iulianfilip.github.io/berlin_waters/#scenes) for scene details.

## Benchmarks

- [SLAM](https://iulianfilip.github.io/berlin_waters/benchmarks.html#slam): LiDAR and stereo-camera trajectory results.
- [Segmentation](https://iulianfilip.github.io/berlin_waters/benchmarks.html#segmentation): Training parameters, learning curves, test metrics, and qualitative results.
- [GNSS](https://iulianfilip.github.io/berlin_waters/benchmarks.html#gnss): SPP, PPP float, and PPP-HAS results.

## Acknowledgements

We thank all our colleagues who contributed during data collection campaign and for preparation of this dataset.

## License

This work is licensed under a Creative Commons Attribution-NonCommercial-ShareAlike 4.0 International License and is provided for non-commercial but academic use. If you are interested in using this dataset for commercial purposes, please contact us.

[See Licence](LICENSE).
