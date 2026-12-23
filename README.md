# Berlin Waters tools

**[Dataset website](https://iulianfilip.github.io/berlin_waters/)** · [Tool guides](tools/README.md)

Tools for extracting and visualizing Berlin Waters recordings, using the sensor calibrations, and converting ground-truth trajectories. Dataset descriptions, scenes, sensor setup, downloads, and benchmarks are on the [website](https://iulianfilip.github.io/berlin_waters/).

## Installation

Requires **Python 3.10 or newer** and an internet connection. On Ubuntu:

```bash
sudo apt install git python3-venv
git clone https://github.com/iulianfilip/berlin_waters.git
cd berlin_waters
python3 tools/setup.py
```

Setup creates `.venv` and installs the dependencies for extraction, Rerun visualization, and GT conversion, including the Cloudini decoder.

## Available tools

| Task | Guide |
| --- | --- |
| Extract images, LiDAR scans, IMU, and GNSS from compressed `.mcap` or decompressed `.db3` bags | [Extraction](tools/extraction/README.md) |
| View recordings without ROS 2 | [Rerun](tools/visualization/rerun/README.md) |
| Play recordings with ROS 2 | [RViz](tools/visualization/ros2/README.md) · [Foxglove](tools/visualization/foxglove/README.md) |
| Convert GT to any calibrated sensor frame | [GT conversion](tools/ground_truth/README.md) |
| Use sensor extrinsics, stereo intrinsics, and frame conventions | [Calibration](config/README.md) |

See the [tools overview](tools/README.md) for commands. RViz and Foxglove require a separate ROS 2 installation; their guides list the required packages and bag preparation.
