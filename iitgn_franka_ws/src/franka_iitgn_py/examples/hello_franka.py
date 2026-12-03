#!/usr/bin/env python3
"""
First test of a new project: read the robot state, then wiggle joint 7 slowly.

    franka up mock          # terminal 1 (or: franka up sim / franka up)
    python3 hello_franka.py # terminal 2, from any folder

Uses joint_velocity_controller (the default). Motion: +/-0.2 rad/s on joint 7
for 2 s each way. On the real robot keep a hand on the emergency stop.
"""
import time

from franka_iitgn_py import Franka

with Franka() as robot:
    if not robot.wait_until_ready(10):
        raise SystemExit('no robot - start it with `franka up` (or `franka up mock`)')

    if robot.active_controller() != 'joint_velocity_controller':
        robot.switch_controller('joint_velocity_controller')

    print('arm controller :', robot.active_controller())
    print('joints [rad]   :', robot.q.round(3))
    print('EE xyz [m]     :', None if robot.ee_position is None else robot.ee_position.round(3))

    for direction in (+1, -1):
        t_end = time.time() + 2.0
        while time.time() < t_end:
            robot.send_joint_velocity([0, 0, 0, 0, 0, 0, 0.2 * direction])
            time.sleep(0.01)          # 100 Hz command stream
        robot.stop()
        time.sleep(0.5)

    print('joints after   :', robot.q.round(3))
