# Copyright (c) 2026 IITGN Robotics. Apache-2.0.
"""
Backwards-compatible entry point (Debojit's original command still works):

    ros2 launch franka_iitgn_bringup example_iitgn.launch.py \
        controller_name:=joint_velocity_controller use_fake_hardware:=false

use_fake_hardware:=true starts Gazebo, exactly as before. New code should use
robot.launch.py (or simply `franka up`), which also offers mode:=mock.
"""

import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription, OpaqueFunction
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration


def _include(context):
    fake = LaunchConfiguration('use_fake_hardware').perform(context).strip().lower() == 'true'
    return [IncludeLaunchDescription(
        PythonLaunchDescriptionSource(os.path.join(
            get_package_share_directory('franka_iitgn_bringup'), 'launch', 'robot.launch.py')),
        launch_arguments={
            'mode': 'sim' if fake else 'real',
            'controller': LaunchConfiguration('controller_name').perform(context),
            'config': LaunchConfiguration('robot_config_file').perform(context),
            'controllers_file': LaunchConfiguration('controllers_file').perform(context),
        }.items(),
    )]


def generate_launch_description():
    share = get_package_share_directory('franka_iitgn_bringup')
    return LaunchDescription([
        DeclareLaunchArgument('controller_name', default_value='',
                              description='Controller to start (default: from the robot profile)'),
        DeclareLaunchArgument('use_fake_hardware', default_value='false',
                              description='true = Gazebo simulation'),
        DeclareLaunchArgument('robot_config_file',
                              default_value=os.path.join(share, 'config', 'franka_iitgn.config.yaml')),
        DeclareLaunchArgument('controllers_file',
                              default_value=os.path.join(share, 'config', 'controllers.yaml')),
        OpaqueFunction(function=_include),
    ])
