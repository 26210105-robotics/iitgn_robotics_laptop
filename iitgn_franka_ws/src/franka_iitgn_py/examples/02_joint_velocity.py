#!/usr/bin/env python3
"""
SUMMARY: joint_velocity_controller - turn the last joint (wrist) back and forth
Works with: real robot, Gazebo, mock

The default controller. You send 7 joint speeds [rad/s] many times per second;
the controller smooths them and limits acceleration. If you stop sending, the
arm slows down to zero by itself within about half a second.

Motion here: joint 7 turns +0.2 rad/s for 2 s, then -0.2 rad/s for 2 s (about 20 degrees).

    python3 02_joint_velocity.py
"""
import time

from franka_iitgn_py import Franka, confirm

with Franka() as robot:
    if not robot.wait_until_ready(10):
        raise SystemExit('No robot found. Start it first: franka up')
    if robot.active_controller() != 'joint_velocity_controller':
        robot.switch_controller('joint_velocity_controller')

    print('joint 7 now:', round(robot.q[6], 3), 'rad')
    confirm('Joint 7 (the wrist) will turn about 20 degrees each way.')

    for direction in (+1, -1):
        t_end = time.time() + 2.0
        while time.time() < t_end:
            robot.send_joint_velocity([0, 0, 0, 0, 0, 0, 0.2 * direction])
            time.sleep(0.01)          # send 100 times per second
        robot.stop()                  # explicit stop, then pause
        time.sleep(0.5)
        print('joint 7 now:', round(robot.q[6], 3), 'rad')
