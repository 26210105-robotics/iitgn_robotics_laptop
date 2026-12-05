"""
ROS bag helpers: record every Franka topic at full rate, and turn a bag into CSV files.

    franka bag my_run                 # record until Ctrl+C -> folder my_run/
    franka bag2csv my_run             # -> my_run_csv/<topic>.csv, one file per topic
"""
from __future__ import annotations

import csv
import os
import subprocess
from typing import Iterable

# What `franka bag` records. Topics that do not exist in the current mode are
# simply skipped by ros2 bag.
DEFAULT_TOPICS = [
    '/{ns}/franka/joint_states',                                  # 1 kHz: angles, speeds, torques
    '/{ns}/joint_states',                                         # arm + fingers, merged
    '/{ns}/end_effector_pose',                                    # flange pose (FK)
    '/{ns}/tool_end_effector_pose',                               # hand TCP pose (FK)
    '/{ns}/franka_robot_state_broadcaster/current_pose',          # O_T_EE from Franka
    '/{ns}/franka_robot_state_broadcaster/external_wrench_in_base_frame',
    '/{ns}/franka_robot_state_broadcaster/external_joint_torques',
    '/{ns}/franka_robot_state_broadcaster/robot_state',           # everything (large)
    '/{ns}/franka_gripper/joint_states',
    '/{ns}/joint_velocity_controller/commands',                   # what your code sent
    '/{ns}/cartesian_velocity_command',
    '/spring_command',
    '/impedance_command_joint',
    '/joint_position_command',
    '/tf', '/tf_static',
]


def record(name: str, namespace: str = 'franka', all_topics: bool = False,
           extra: Iterable[str] = ()) -> int:
    """Run `ros2 bag record` (blocks until Ctrl+C). Returns its exit code."""
    cmd = ['ros2', 'bag', 'record', '-o', name]
    if all_topics:
        cmd.append('--all')
    else:
        cmd += ['--topics'] + [t.format(ns=namespace) for t in DEFAULT_TOPICS] + list(extra)
    print('recording to', os.path.abspath(name), '- press Ctrl+C to stop')
    try:
        return subprocess.call(cmd)
    except KeyboardInterrupt:
        return 0


def _flatten(prefix: str, value, out: dict):
    """Nested ROS message (as dict) -> flat {'pose.position.x': 1.0, 'position.0': ...}."""
    if isinstance(value, dict):
        for k, v in value.items():
            _flatten(f'{prefix}.{k}' if prefix else k, v, out)
    elif isinstance(value, (list, tuple)):
        for i, v in enumerate(value):
            _flatten(f'{prefix}.{i}', v, out)
    else:
        out[prefix] = value


def bag_to_csv(bag_path: str, out_dir: str = '') -> list:
    """Write one CSV per topic. Returns the list of files written."""
    import rosbag2_py
    from rclpy.serialization import deserialize_message
    from rosidl_runtime_py.convert import message_to_ordereddict
    from rosidl_runtime_py.utilities import get_message

    bag_path = bag_path.rstrip('/')
    out_dir = out_dir or bag_path + '_csv'
    os.makedirs(out_dir, exist_ok=True)

    reader = rosbag2_py.SequentialReader()
    reader.open(rosbag2_py.StorageOptions(uri=bag_path, storage_id=''),
                rosbag2_py.ConverterOptions('', ''))
    types = {t.name: get_message(t.type) for t in reader.get_all_topics_and_types()}

    files, writers, headers = {}, {}, {}
    try:
        while reader.has_next():
            topic, data, t_ns = reader.read_next()
            row = {'bag_time': t_ns * 1e-9}
            _flatten('', message_to_ordereddict(deserialize_message(data, types[topic])), row)
            if topic not in writers:
                path = os.path.join(out_dir, topic.strip('/').replace('/', '__') + '.csv')
                files[topic] = open(path, 'w', newline='')
                headers[topic] = list(row.keys())
                writers[topic] = csv.DictWriter(files[topic], fieldnames=headers[topic],
                                                extrasaction='ignore')
                writers[topic].writeheader()
            writers[topic].writerow(row)
    finally:
        for f in files.values():
            f.close()
    return sorted(f.name for f in files.values())
