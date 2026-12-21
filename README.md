# *Berlin Waters*: An Inland Waterway Dataset for Multi-Sensor SLAM and Semantic Segmentation

![Overview image](figures/DatasetOverview.png)

## Overview

*Berlin Waters* is a multimodal dataset collected on inland waterways in Berlin to support research in SLAM, perception, and semantic understanding.

## Dataset Highlights

- **8 scenes** covering **19.70 km** on Berlin’s inland waterways
- **Diverse environments**: urban canals, ports, water locks, bridges, vegetation, and dynamic vessel traffic
- **Multi-sensor data** from Velodyne and Livox LiDARs, a stereo camera, IMU, and multi-antenna GNSS, stored as **ROS 2 bags** (MCAP `.mcap` files with Cloudini-compressed point clouds)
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

## Intrinsic and Extrinsic Parameters

Calibration parameters are shared across all scenes:

- [Sensor extrinsics and GNSS antenna offsets](config/extrinsics.yaml)
- [Rectified stereo camera intrinsics](config/camera_intrinsics.yaml)

See the [calibration guide](config/README.md) for coordinate frames and usage.

## Scene Overview

$\color{#FF0000}{\textsf{Access the dataset here. Link will be available soon.}}$

The following table summarizes date of collection, file size, the duration and traveled distance. File sizes refer to the compressed MCAP bags in decimal GB. Distances are measured along the reference trajectories.
<!--
| Scene | Date of Collection | File Size | Duration [min] | Distance [km] | Velodyne LiDAR | Livox LiDAR | ZED 2i Camera | Xsens IMU | 3× u-blox | Xsens GNSS | 3× RINEX | Sonar | Description |
|:---|:---|:---|---:|---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---|
| `berlin_00` | May 22, 2025 | 9.02 GB | 10.3 | 1.42 | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | Port area, bridge passage, loop closure |
| `berlin_01` | May 22, 2025 | 14.33 GB | 17.0 | 2.26 | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | Port area, loop closure, vessel traffic |
| `berlin_02` | May 22, 2025 | 17.62 GB | 19.7 | 2.67 | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | Port and vegetation-dominated areas, loop closure, bridges |
| `berlin_03` | May 22, 2025 | 21.75 GB | 21.9 | 3.53 | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | Vegetation-dominated area, loop closure |
| `berlin_04` | May 21, 2025 | 17.44 GB | 18.6 | 2.65 | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | Urban area, bridge passage |
| `berlin_05` | May 20, 2025 | 27.78 GB | 28.8 | 1.00 | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✗ | Water lock entry and exit |
| `berlin_06` | May 22, 2025 | 12.33 GB | 12.3 | 0.42 | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | Water lock entry and exit |
| `berlin_07` | May 20, 2025 | 40.26 GB | 43.7 | 5.75 | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | Large canal and river circuit |

**Legend:** ✓ available; ✗ unavailable.

-->

<!-- Scene summary table -->
<table>
  <thead>
    <tr><th>Scene</th><th>Date of Collection</th><th>File Size</th><th>Duration [min]</th><th>Distance [km]</th></tr>
  </thead>
  <tbody>
    <tr><td><code>berlin_00</code></td><td>May 22, 2025</td><td>9.02 GB</td><td>10.3</td><td>1.42</td></tr>
    <tr><td><code>berlin_01</code></td><td>May 22, 2025</td><td>14.33 GB</td><td>17.0</td><td>2.26</td></tr>
    <tr><td><code>berlin_02</code></td><td>May 22, 2025</td><td>17.62 GB</td><td>19.7</td><td>2.67</td></tr>
    <tr><td><code>berlin_03</code></td><td>May 22, 2025</td><td>21.75 GB</td><td>21.9</td><td>3.53</td></tr>
    <tr><td><code>berlin_04</code></td><td>May 21, 2025</td><td>17.44 GB</td><td>18.6</td><td>2.65</td></tr>
    <tr><td><code>berlin_05</code></td><td>May 20, 2025</td><td>27.78 GB</td><td>28.8</td><td>1.00</td></tr>
    <tr><td><code>berlin_06</code></td><td>May 22, 2025</td><td>12.33 GB</td><td>12.3</td><td>0.42</td></tr>
    <tr><td><code>berlin_07</code></td><td>May 20, 2025</td><td>40.26 GB</td><td>43.7</td><td>5.75</td></tr>
  </tbody>
</table>

## Tools

Visualize *Berlin Waters* bags with `ros2 bag play` and our
[RViz visualizer](tools/visualization/ros2/README.md), which provides a sensor
layout and static transforms. A [Foxglove viewer](tools/visualization/foxglove/README.md)
is also available. Users without ROS 2 can inspect bags and extracted files
with [Rerun](tools/visualization/rerun/README.md). Use the
[data extractor](tools/extraction/README.md) to export camera images, LiDAR
point clouds, and IMU and GNSS data. The linked guides provide examples.

For Cloudini-compressed MCAP bags, [decode the point clouds](tools/extraction/README.md#decode-cloudini-mcap) before using the extractor, Rerun, or ROS 2 playback.

### Installation

Install Git, clone the repository, and run commands from its root directory:

```bash
sudo apt install git
git clone https://github.com/DLR-KN/BerlinWaters.git berlin_waters
cd berlin_waters
```

**ROS 2 visualization:** ROS 2 Humble on Ubuntu 22.04, with `rosbag2`, `rviz2`,
`tf2_ros`, `compressed_image_transport`, and `python3-yaml`. Follow the
[RViz guide](tools/visualization/ros2/README.md) for installation and playback.
Foxglove additionally requires `foxglove_bridge` and Foxglove Desktop; see its
[guide](tools/visualization/foxglove/README.md).

**Rerun and extraction:** Python 3.10 and `python3-venv`. Install the Python
dependencies:

```bash
sudo apt install python3-venv
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements-tools.txt
```

Use `.venv/bin/python` for Rerun and extraction. Pass the scene's bag directory
containing `metadata.yaml` and `.mcap` or `.db3` files. See the [tools overview](tools/README.md)
for all scripts.

## Scene Details

**Available data:** LiDAR, stereo camera, IMU, and GNSS.

Trajectories use the LLA ground truth and are shown on north-up aerial imagery. Colour indicates progression from start to finish.

#### `berlin_00`

**Note:** This scene covers a port area with a bridge passing and a clear loop-closure opportunity.

<p align="center">
  <img src="figures/berlin_00_path.png"
       alt="berlin_00 trajectory"
       width="48%" />
  &nbsp;
  <img src="figures/berlin_00_gif.gif"
       alt="berlin_00 gif"
       width="48%" />
</p>

---

#### `berlin_01`

**Note:** This scene covers a port area with a loop-closure opportunity.

<p align="center">
  <img src="figures/berlin_01_path.png"
       alt="berlin_01 trajectory"
       width="48%" />
  &nbsp;
  <img src="figures/berlin_01_gif.gif"
       alt="berlin_01 gif"
       width="48%" />
</p>

---

#### `berlin_02`

**Note:** This scene covers port and vegetation-dominated areas with a loop-closure opportunity, bridge passings, and vessel encounters.

<p align="center">
  <img src="figures/berlin_02_path.png"
       alt="berlin_02 trajectory"
       width="48%" />
  &nbsp;
  <img src="figures/berlin_02_gif.gif"
       alt="berlin_02 gif"
       width="48%" />
</p>

---

#### `berlin_03`

**Note:** This scene covers a forward and backward vegetation-dominated canal trajectory.

<p align="center">
  <img src="figures/berlin_03_path.png"
       alt="berlin_03 trajectory"
       width="48%" />
  &nbsp;
  <img src="figures/berlin_03_gif.gif"
       alt="berlin_03 gif"
       width="48%" />
</p>

---

#### `berlin_04`

**Note:** This scene covers an urban area with bridge passings and vessel encounters.

<p align="center">
  <img src="figures/berlin_04_path.png"
       alt="berlin_04 trajectory"
       width="48%" />
  &nbsp;
  <img src="figures/berlin_04_gif.gif"
       alt="berlin_04 gif"
       width="48%" />
</p>

---

#### `berlin_05`

**Note:** This scene covers entry into and exit from a water lock, including a vessel encounter.

<p align="center">
  <img src="figures/berlin_05_path.png"
       alt="berlin_05 trajectory"
       width="48%" />
  &nbsp;
  <img src="figures/berlin_05_gif.gif"
       alt="berlin_05 gif"
       width="48%" />
</p>

---

#### `berlin_06`

**Note:** This scene covers entry into and exit from a water lock.

<p align="center">
  <img src="figures/berlin_06_path.png"
       alt="berlin_06 trajectory"
       width="48%" />
  &nbsp;
  <img src="figures/berlin_06_gif.gif"
       alt="berlin_06 gif"
       width="48%" />
</p>

---

#### `berlin_07`

**Note:** This scene follows a large circuit through canals and river sections.

<p align="center">
  <img src="figures/berlin_07_path.png"
       alt="berlin_07 trajectory"
       width="48%" />
  &nbsp;
  <img src="figures/berlin_07_gif.gif"
       alt="berlin_07 gif"
       width="48%" />
</p>

---

## Benchmarks

- [SLAM](benchmarks/slam.md): LiDAR and stereo-camera trajectory results.
- [Segmentation](benchmarks/segmentation.md): Training parameters, learning curves, test metrics, and qualitative results.
- [GNSS](benchmarks/gnss.md): SPP, PPP float, and PPP-HAS results.

## Acknowledgements

We thank all our colleagues who contributed during data collection campaign and for preparation of this dataset.

## License

This work is licensed under a Creative Commons Attribution-NonCommercial-ShareAlike 4.0 International License and is provided for non-commercial but academic use. If you are interested in using this dataset for commercial purposes, please contact us.
