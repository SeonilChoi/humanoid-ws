"""Shared pieces of the ARTI-H1 launch files (not a launch file itself)."""

import os

import yaml
from ament_index_python.packages import get_package_share_directory
from launch.actions import IncludeLaunchDescription
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch_ros.actions import Node

ROBOT = "arti_h1"


def config(name):
    return os.path.join(get_package_share_directory("humanoid_perception"), "config", ROBOT, name)


def load(name):
    with open(config(name), encoding="utf-8") as f:
        return yaml.safe_load(f)


def lidar_node():
    """The LiDAR driver alone (its own launch file also starts a viewer)."""
    return Node(package="unitree_lidar_ros2", executable="unitree_lidar_ros2_node", name="unitree_lidar_ros2_node",
                parameters=[config("lidar.yaml")], output="screen")


def camera_launch():
    arguments = {str(k): str(v) for k, v in load("depth_camera.yaml").items()}
    launch_file = os.path.join(get_package_share_directory("orbbec_camera"), "launch", "gemini_330_series.launch.py")
    return IncludeLaunchDescription(PythonLaunchDescriptionSource(launch_file), launch_arguments=arguments.items())
