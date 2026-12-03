# Copyright (c) 2026 IITGN Robotics. Apache-2.0.
"""
Open RViz on an already-running robot (real, sim or mock):

    ros2 launch franka_iitgn_bringup display.launch.py        # or: franka rviz

The robot launch already publishes the robot model and TF, so this only opens RViz
and points it at /<namespace>/robot_description.
"""

import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, OpaqueFunction
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def _rviz(context):
    ns = LaunchConfiguration('namespace').perform(context).strip('/')
    robot_type = LaunchConfiguration('robot_type').perform(context)
    topic = f'/{ns}/robot_description' if ns else '/robot_description'
    return [Node(
        package='rviz2',
        executable='rviz2',
        name='rviz2',
        arguments=['--display-config',
                   os.path.join(get_package_share_directory('franka_description'),
                                'rviz', 'visualize_franka.rviz'),
                   '-f', f'{robot_type}_link0'],
        remappings=[('/robot_description', topic)],
        output='log',
    )]


def generate_launch_description():
    return LaunchDescription([
        DeclareLaunchArgument('namespace', default_value='franka'),
        DeclareLaunchArgument('robot_type', default_value='fr3'),
        OpaqueFunction(function=_rviz),
    ])
