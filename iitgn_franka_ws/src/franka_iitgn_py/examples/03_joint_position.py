#!/usr/bin/env python3
"""
SUMMARY: joint_position_controller - go to joint angles you choose, then come back
Works with: real robot, Gazebo   (not mock)

You send a target for all 7 joints [rad]. The controller moves there smoothly in
5 seconds and holds it. Here: joint 1 (base) +0.3 rad and joint 4 (elbow) +0.2 rad,
then back to where it started.

    python3 03_joint_position.py
"""
import time

import numpy as np

from franka_iitgn_py import Franka, confirm


def go_to(robot, target, timeout=10.0):
    robot.send_joint_target(target)
    end = time.time() + timeout
    while time.time() < end:
        error = np.max(np.abs(robot.q - target))
        if error < 0.02:
            break
        time.sleep(0.1)
    print(f'  reached within {np.max(np.abs(robot.q - target)):.3f} rad')


with Franka() as robot:
    if not robot.wait_until_ready(10):
        raise SystemExit('No robot found. Start it first: franka up')
    if robot.mode == 'mock':
        raise SystemExit('joint_position_controller needs the real robot or Gazebo (franka up sim)')
    previous = robot.active_controller()

    start = robot.q.copy()
    target = start + np.array([0.3, 0, 0, 0.2, 0, 0, 0])
    confirm('The base will turn about 17 degrees and the elbow will open a little.')

    robot.switch_controller('joint_position_controller')   # holds the current pose
    print('moving to target ...')
    go_to(robot, target)
    time.sleep(1)
    print('moving back ...')
    go_to(robot, start)

    robot.switch_controller(previous)
    print('done, back on', previous)
