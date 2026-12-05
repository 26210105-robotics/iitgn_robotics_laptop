#!/usr/bin/env python3
"""
SUMMARY: record data to CSV while the robot moves (joints, poses, forces)
Works with: real robot, Gazebo, mock

Writes my_run.csv with 100 rows per second while joint 7 turns back and forth.
Open the file in Excel / LibreOffice, or plot it with 09_plot_csv.py.
Column list: see README_franka.md, "Collecting data".

    python3 08_record_while_moving.py
"""
import time

from franka_iitgn_py import Franka, Recorder, confirm

with Franka() as robot:
    if not robot.wait_until_ready(10):
        raise SystemExit('No robot found. Start it first: franka up')
    if robot.active_controller() != 'joint_velocity_controller':
        robot.switch_controller('joint_velocity_controller')
    confirm('Joint 7 will turn back and forth while recording.')

    with Recorder(robot, 'my_run.csv', rate_hz=100) as rec:
        for direction in (+1, -1):
            t_end = time.time() + 2.0
            while time.time() < t_end:
                robot.send_joint_velocity([0, 0, 0, 0, 0, 0, 0.2 * direction])
                time.sleep(0.01)
            robot.stop()
            time.sleep(0.5)

    print(f'saved {rec.rows} rows to my_run.csv')
