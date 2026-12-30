"""pose_judge alone, with one robot's parameters.

    ros2 launch humanoid_perception pose_judge.launch.py robot:=<robot>
    ros2 launch humanoid_perception pose_judge.launch.py params:=<file>

robot:=<name> reads config/<name>/pose_judge.yaml of this package; params:=<file> names a file directly.
"""

import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, OpaqueFunction
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def _setup(context):
    params = LaunchConfiguration("params").perform(context)
    if not params:
        robot = LaunchConfiguration("robot").perform(context)
        if not robot:
            raise RuntimeError("pass robot:=<name> or params:=<file>")
        params = os.path.join(get_package_share_directory("humanoid_perception"), "config", robot, "pose_judge.yaml")
    return [Node(package="humanoid_perception", executable="pose_judge", name="pose_judge", parameters=[params],
                 output="screen")]


def generate_launch_description():
    return LaunchDescription([
        DeclareLaunchArgument("robot", default_value=""),
        DeclareLaunchArgument("params", default_value=""),
        OpaqueFunction(function=_setup),
    ])
