"""ARTI-H1 sensors: the LiDAR driver and the depth camera driver, nothing else.

    ros2 launch humanoid_perception arti_h1_sensors.launch.py
    ros2 launch humanoid_perception arti_h1_sensors.launch.py camera:=false

Both drivers are external packages (docs/external.md). They only read sensors: nothing here moves the robot.
"""

import os
import sys

from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, OpaqueFunction
from launch.substitutions import LaunchConfiguration

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import arti_h1_common as common  # noqa: E402


def _setup(context):
    on = lambda name: LaunchConfiguration(name).perform(context).strip().lower() in ("1", "true", "yes", "on")  # noqa: E731
    actions = []
    if on("lidar"):
        actions.append(common.lidar_node())
    if on("camera"):
        actions.append(common.camera_launch())
    return actions


def generate_launch_description():
    return LaunchDescription([
        DeclareLaunchArgument("lidar", default_value="true"),
        DeclareLaunchArgument("camera", default_value="true"),
        OpaqueFunction(function=_setup),
    ])
