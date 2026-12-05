#!/usr/bin/env python3
"""
SUMMARY: read the robot's state (no motion) - start here
Works with: real robot, Gazebo (franka up sim), mock (franka up mock)

Prints the joint angles, the end-effector position and the external force
twice a second for 10 seconds. The robot does not move.

    franka up            # terminal 1 (or: franka up sim / franka up mock)
    python3 01_read_state.py
"""
import time

from franka_iitgn_py import Franka

with Franka() as robot:
    if not robot.wait_until_ready(10):
        raise SystemExit('No robot found. Start it first in another terminal: franka up')

    print('running in      :', robot.mode)
    print('active controller:', robot.active_controller())
    for _ in range(20):
        q = robot.q                      # 7 joint angles [rad]
        ee = robot.ee_position           # flange position x, y, z [m] in the base frame
        force = robot.external_wrench    # [Fx, Fy, Fz, Tx, Ty, Tz] or None (mock)
        line = 'joints [rad] ' + ' '.join(f'{v:+.3f}' for v in q)
        if ee is not None:
            line += '   EE [m] ' + ' '.join(f'{v:+.3f}' for v in ee)
        if force is not None:
            line += '   force [N] ' + ' '.join(f'{v:+.1f}' for v in force[:3])
        print(line)
        time.sleep(0.5)
