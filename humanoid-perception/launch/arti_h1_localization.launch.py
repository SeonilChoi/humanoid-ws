"""ARTI-H1 localization in the saved map: LiDAR driver, map-based localizer (external, own process), pose_judge.

    ros2 launch humanoid_perception arti_h1_localization.launch.py

Start it from the folder that holds maps/ (map_path of localization.yaml is relative), with the sensor where map
making started, or send /initialpose afterwards. lidar:=false when the driver already runs.
Outputs: /pcl_pose (pose in the map), perception/pose_known and perception/pose_state (may the pose be used).
"""

import os
import sys

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription, OpaqueFunction
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import arti_h1_common as common  # noqa: E402


def _setup(context):
    actions = []
    if LaunchConfiguration("lidar").perform(context).strip().lower() in ("1", "true", "yes", "on"):
        actions.append(common.lidar_node())

    mount = common.load("mount.yaml")
    lidar = mount["lidar"]
    driver = common.load("lidar.yaml")["unitree_lidar_ros2_node"]["ros__parameters"]
    localizer = os.path.join(get_package_share_directory("lidar_localization_ros2"), "launch",
                             "lidar_localization.launch.py")
    arguments = {
        "localization_param_dir": common.config("localization.yaml"),
        "cloud_topic": "/" + driver["cloud_topic"].lstrip("/"),
        "imu_topic": "/" + driver["imu_topic"].lstrip("/"),
        "base_frame_id": str(mount["base_frame"]),
        "publish_lidar_tf": "true",
        "lidar_frame_id": str(lidar["frame"]),
    }
    for axis in ("x", "y", "z", "roll", "pitch", "yaw"):
        arguments["lidar_tf_" + axis] = str(lidar[axis])
    actions.append(IncludeLaunchDescription(PythonLaunchDescriptionSource(localizer),
                                            launch_arguments=arguments.items()))

    actions.append(Node(package="humanoid_perception", executable="pose_judge", name="pose_judge",
                        parameters=[common.config("pose_judge.yaml")], output="screen"))
    return actions


def generate_launch_description():
    return LaunchDescription([
        DeclareLaunchArgument("lidar", default_value="true"),
        OpaqueFunction(function=_setup),
    ])
