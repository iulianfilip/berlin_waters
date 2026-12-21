"""Read sensor-to-body poses from the shared Berlin Waters calibration."""
from collections import deque
from pathlib import Path

import numpy as np
import yaml

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CALIBRATION = ROOT / "config/extrinsics.yaml"
ALIASES = {
    "body": "xsens_imu", "boat": "xsens_imu", "xsens": "xsens_imu",
    "velodyne": "vlp32", "velodyne_vlp32": "vlp32",
    "livox_avia": "livox", "left_camera": "left_camera_optical",
    "zed_left_camera": "left_camera_optical", "right_camera": "right_camera_optical",
    "zed_right_camera": "right_camera_optical",
}


def rigid_matrix(values) -> np.ndarray:
    matrix = np.asarray(values, dtype=float).reshape(4, 4).copy()
    if not np.isfinite(matrix).all() or not np.allclose(matrix[3], [0, 0, 0, 1], atol=1e-10):
        raise ValueError("calibration must contain finite homogeneous 4x4 matrices")
    rotation = matrix[:3, :3]
    if np.linalg.det(rotation) <= 0 or np.max(np.abs(rotation.T @ rotation - np.eye(3))) > 1e-4:
        raise ValueError("calibration rotation is not orthonormal")
    # The supplied matrix entries are rounded to six decimals.
    u, _, vt = np.linalg.svd(rotation)
    matrix[:3, :3] = u @ vt
    return matrix


def quaternion_to_matrix(quaternion) -> np.ndarray:
    q = np.asarray(quaternion, dtype=float)
    norm = np.linalg.norm(q)
    if q.shape != (4,) or not np.isfinite(q).all() or not np.isfinite(norm) or norm < 1e-12:
        raise ValueError("invalid XYZW quaternion")
    x, y, z, w = q / norm
    return np.array([
        [1-2*(y*y+z*z), 2*(x*y-z*w), 2*(x*z+y*w)],
        [2*(x*y+z*w), 1-2*(x*x+z*z), 2*(y*z-x*w)],
        [2*(x*z-y*w), 2*(y*z+x*w), 1-2*(x*x+y*y)],
    ])


def matrix_to_quaternion(rotation) -> np.ndarray:
    r = np.asarray(rotation, dtype=float)
    trace = np.trace(r)
    if trace > 0:
        scale = 2 * np.sqrt(trace + 1)
        q = np.array([(r[2,1]-r[1,2])/scale, (r[0,2]-r[2,0])/scale, (r[1,0]-r[0,1])/scale, scale/4])
    else:
        i = int(np.argmax(np.diag(r))); j = (i+1)%3; k = (i+2)%3
        scale = 2 * np.sqrt(max(0, 1+r[i,i]-r[j,j]-r[k,k]))
        q = np.zeros(4)
        q[i] = scale/4; q[j] = (r[j,i]+r[i,j])/scale; q[k] = (r[k,i]+r[i,k])/scale
        q[3] = (r[k,j]-r[j,k])/scale
    q /= np.linalg.norm(q)
    return q if q[3] >= 0 else -q


class Calibration:
    """Connected sensor frame graph, including antenna positions in body axes."""
    def __init__(self, path: Path = DEFAULT_CALIBRATION) -> None:
        self.path = Path(path)
        self.document = yaml.safe_load(self.path.read_text())
        self.body = self.document["body_frame"]
        self.frame_ids = self.document.get("frame_ids", {})
        self.aliases = ALIASES | {"body":self.body,"boat":self.body,"xsens":self.body} | {v:k for k,v in self.frame_ids.items()}
        graph = {}
        for name, values in self.document["transforms"].items():
            source, target = (self.canonical(x) for x in name.split("_to_", 1))
            matrix = rigid_matrix(values)
            graph.setdefault(target, []).append((source, matrix))
            graph.setdefault(source, []).append((target, np.linalg.inv(matrix)))
        for antenna, position in self.document.get("gnss_antenna_lever_arms", {}).items():
            matrix = np.eye(4); matrix[:3, 3] = position
            if not np.isfinite(matrix).all():raise ValueError(f"invalid antenna position: {antenna}")
            graph.setdefault(self.body, []).append((antenna, matrix))
            graph.setdefault(antenna, []).append((self.body, np.linalg.inv(matrix)))
        self.body_from = {self.body: np.eye(4)}
        queue = deque([self.body])
        while queue:
            target = queue.popleft()
            for source, transform in graph.get(target, []):
                candidate = self.body_from[target] @ transform
                if source in self.body_from:
                    if not np.allclose(self.body_from[source], candidate, atol=1e-5, rtol=0):
                        raise ValueError(f"inconsistent calibration paths for {source}")
                else:
                    self.body_from[source] = candidate
                    queue.append(source)
        disconnected = set(graph) - self.body_from.keys()
        if disconnected:raise ValueError(f"frames are not connected to the body: {sorted(disconnected)}")

    def canonical(self, frame: str) -> str:
        return self.aliases.get(frame, frame)

    @property
    def frames(self) -> tuple[str, ...]:
        return tuple(sorted(self.body_from))

    def transform(self, source: str, target: str) -> np.ndarray:
        """Return T_target_source, which maps source coordinates into target."""
        source, target = self.canonical(source), self.canonical(target)
        if source not in self.body_from or target not in self.body_from:
            raise ValueError(f"unknown sensor frame; choose from: {', '.join(self.frames)}")
        return np.linalg.inv(self.body_from[target]) @ self.body_from[source]
