#!/usr/bin/env python3
"""
SUMMARY: spring_controller - move the hand 5 cm down and back; push it, it springs back
Works with: real robot, Gazebo   (not mock)

The hand behaves like it is held by springs: you give a target position in space,
it moves there smoothly (5 s) and holds it. Push the arm and it springs back.

    python3 04_spring_cartesian.py

On the real robot check there are 5 cm free below the gripper.
"""
import time

from franka_iitgn_py import Franka, confirm


def show(robot, label):
    p = robot.franka_pose.pose.position
    print(f'{label:<12} x={p.x:+.3f}  y={p.y:+.3f}  z={p.z:+.3f}  [m]')


with Franka() as robot:
    if not robot.wait_until_ready(10):
        raise SystemExit('No robot found. Start it first: franka up')
    if robot.mode == 'mock':
        raise SystemExit('spring_controller needs the real robot or Gazebo (franka up sim)')

    previous = robot.active_controller()
    confirm('The hand will move 5 cm down, then back up.')
    robot.switch_controller('spring_controller')
    time.sleep(0.5)
    show(robot, 'start')

    robot.spring_move([0.0, 0.0, -0.05])      # x, y, z offset in metres
    time.sleep(7)
    show(robot, '5 cm down')

    robot.spring_move([0.0, 0.0, +0.05])
    time.sleep(7)
    show(robot, 'back up')

    robot.switch_controller(previous)
    print('done, back on', previous)
