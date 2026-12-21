"""GT frame conversion tests for composition direction, offsets, and timestamps."""
from contextlib import redirect_stdout
from decimal import Decimal
import io
from pathlib import Path
import tempfile
import unittest

import numpy as np

from tools.calibration import Calibration, DEFAULT_CALIBRATION, quaternion_to_matrix, matrix_to_quaternion
from tools.ground_truth.transform_gt import read_tum, write_tum, transform_poses, main
from tools.visualization.ros2.run_rviz import load_static_transforms
from tools.visualization.ros2.publish_static_tf import quaternion_from_rpy


class CalibrationTests(unittest.TestCase):
    def test_updated_calibration_all_sensor_frames_are_connected(self):
        c=Calibration()
        self.assertEqual(len(c.frames),13)
        self.assertEqual(c.canonical("velodyne_VLP32"),"vlp32")
        self.assertEqual(c.canonical("left_camera"),"left_camera_optical")
        np.testing.assert_allclose(c.transform("velodyne","body")[:3,3],[0,0,.1908])
        np.testing.assert_allclose(c.transform("left_camera","body")[:3,3],[.165696,.059855,.105664])
        self.assertGreater(abs(c.transform("velodyne","body")[0,2]),.009)
        for target in c.frames:
            np.testing.assert_allclose(c.transform("body",target)@c.transform(target,"body"),np.eye(4),atol=1e-12)

    def test_ros_static_tree_matches_the_shared_updated_matrices(self):
        c=Calibration();path=DEFAULT_CALIBRATION.parents[1]/"tools/visualization/ros2/static_transforms.yaml"
        for tf in load_static_transforms(path):
            expected=c.transform(tf.child_frame,"body")
            np.testing.assert_allclose(tf.translation,expected[:3,3],atol=1e-12)
            np.testing.assert_allclose(quaternion_to_matrix(quaternion_from_rpy(*tf.rotation_rpy)),expected[:3,:3],atol=1e-12)

    def test_quaternion_conversion_handles_half_turns_and_non_axis_rotations(self):
        for q in [[1,0,0,0],[0,1,0,0],[0,0,1,0],[.1,.2,.3,.4],[0,0,0,1]]:
            r=quaternion_to_matrix(q)
            np.testing.assert_allclose(quaternion_to_matrix(matrix_to_quaternion(r)),r,atol=1e-12)


class TrajectoryTests(unittest.TestCase):
    def test_lever_arm_rotates_with_body_and_rotations_compose_on_the_right(self):
        c=Calibration();poses=np.array([np.eye(4),np.eye(4)])
        poses[1,:3,:3]=np.array([[0,-1,0],[1,0,0],[0,0,1]])
        poses[:, :3,3]=[10,20,30]
        actual=transform_poses(poses,c,"left_camera")
        t=c.transform("left_camera","body")[:3,3]
        np.testing.assert_allclose(actual[0,:3,3],[10+t[0],20+t[1],30+t[2]])
        np.testing.assert_allclose(actual[1,:3,3],[10-t[1],20+t[0],30+t[2]])
        for i in range(2):
            sensor_point=np.array([1,2,3,1.])
            np.testing.assert_allclose(actual[i]@sensor_point,poses[i]@(c.transform("left_camera","body")@sensor_point))
        for frame in c.frames:
            shifted=transform_poses(poses,c,frame)
            np.testing.assert_allclose(transform_poses(shifted,c,"body",frame),poses,atol=1e-12)

    def test_antenna_positions_retain_body_axes(self):
        c=Calibration();pose=np.eye(4);pose[:3,:3]=quaternion_to_matrix([.2,.1,.3,.9])
        for frame in c.document['gnss_antenna_lever_arms']:
            result=transform_poses(np.array([pose]),c,frame)[0]
            np.testing.assert_allclose(result[:3,:3],pose[:3,:3],atol=1e-12)

    def test_csv_and_whitespace_preserve_nanosecond_timestamp_text(self):
        with tempfile.TemporaryDirectory() as tmp:
            source=Path(tmp)/"in.txt";output=Path(tmp)/"out.txt"
            source.write_text("# TUM\n1747902065.000000001,1,2,3,0,0,0,1\n1747902065.000000002 4 5 6 0 0 0 1\n")
            times,poses=read_tum(source)
            write_tum(output,times,poses,"xsens_imu","xsens_imu")
            actual,restored=read_tum(output)
            self.assertEqual(times,actual)
            np.testing.assert_allclose(restored,poses)
            with self.assertRaisesRegex(ValueError,"already exists"):
                write_tum(output,times,poses,"body","body")
            source.write_text("1 0 0 0 0 0 0 0\n")
            with self.assertRaisesRegex(ValueError,"quaternion"):read_tum(source)

    def test_all_targets_write_separate_trajectories_and_keep_source_unchanged(self):
        with tempfile.TemporaryDirectory() as tmp:
            source=Path(tmp)/"gt.txt";output=Path(tmp)/"all"
            text="1 0 0 0 0 0 0 1\n2 1 2 3 0 0 1 0\n";source.write_text(text)
            with redirect_stdout(io.StringIO()):self.assertEqual(main([str(source),str(output),"--frame","all"]),0)
            self.assertEqual(source.read_text(),text)
            self.assertEqual(len(list(output.glob('*.txt'))),13)
            for target in Calibration().frames:
                times,poses=read_tum(output/f'gt_{target}.txt')
                self.assertEqual(times,['1','2'])
                self.assertTrue(np.isfinite(poses).all())


if __name__ == "__main__":unittest.main()
