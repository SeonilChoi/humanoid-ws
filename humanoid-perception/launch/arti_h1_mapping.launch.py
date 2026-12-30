"""ARTI-H1 map making: the LiDAR driver and the LiDAR-inertial mapping program (external, own process).

    mkdir -p maps
    ros2 launch humanoid_perception arti_h1_mapping.launch.py            # carry the sensor around the area
    ros2 service call /map_save std_srvs/srv/Trigger                     # writes map_file_path of mapping.yaml

lidar:=false when the driver already runs (arti_h1_sensors.launch.py).
"""

import os
import sys

from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, OpaqueFunction
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import arti_h1_common as common  # noqa: E402


def _setup(context):
    actions = []
    if LaunchConfiguration("lidar").perform(context).strip().lower() in ("1", "true", "yes", "on"):
        actions.append(common.lidar_node())
    actions.append(Node(package="fast_lio", executable="fastlio_mapping", parameters=[common.config("mapping.yaml")],
                        output="screen"))
    return actions


def generate_launch_description():
    return LaunchDescription([
        DeclareLaunchArgument("lidar", default_value="true"),
        OpaqueFunction(function=_setup),
    ])
