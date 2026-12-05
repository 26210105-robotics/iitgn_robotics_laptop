#!/usr/bin/env python3
"""
SUMMARY: gripper - open, grasp with 10 N, open again
Works with: real robot with the Franka Hand

Put an object between the fingers (or nothing - it will close fully).
gripper_topic_controller is started automatically by `franka up` on the real robot.

    python3 07_gripper.py
"""
import time

from franka_iitgn_py import Franka, confirm

with Franka() as robot:
    if not robot.wait_until_ready(10):
        raise SystemExit('No robot found. Start it first: franka up')
    if robot.mode != 'real':
        raise SystemExit('the gripper is only available on the real robot')

    confirm('The gripper will open and close. Keep fingers clear.')
    robot.gripper.open()
    time.sleep(2)
    print('open    : width', robot.gripper.width, 'm')

    robot.gripper.grasp(10)            # squeeze with 10 N
    time.sleep(3)
    print('grasped : width', robot.gripper.width, 'm  status:', robot.gripper.status)

    robot.gripper.open()
    time.sleep(2)
    print('open    : width', robot.gripper.width, 'm')
