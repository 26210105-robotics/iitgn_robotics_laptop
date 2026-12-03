#!/usr/bin/env python3
"""
spring_controller demo: 5 cm down, then back up. While it holds, push the arm and
feel it spring back.

    franka up sim           # terminal 1 (or the real robot - not mock)
    python3 spring_demo.py  # terminal 2, from any folder

Afterwards the previous controller is restored. On the real robot keep a hand on the
emergency stop and check there is 5 cm free below the gripper.
"""
import time

from franka_iitgn_py import Franka


def show(robot, label):
    p = robot.franka_pose.pose.position
    print(f'{label:<12} x={p.x:+.3f}  y={p.y:+.3f}  z={p.z:+.3f}')


with Franka() as robot:
    if not robot.wait_until_ready(10):
        raise SystemExit('no robot - start it with `franka up` (or `franka up sim`)')

    previous = robot.active_controller()
    robot.switch_controller('spring_controller')
    time.sleep(0.5)
    show(robot, 'start')

    robot.spring_move([0.0, 0.0, -0.05])      # smooth 5 s move, then holds
    time.sleep(7)
    show(robot, '5 cm down')

    robot.spring_move([0.0, 0.0, +0.05])
    time.sleep(7)
    show(robot, 'back up')

    if previous and previous != 'spring_controller':
        robot.switch_controller(previous)
        print('restored     ', previous)
