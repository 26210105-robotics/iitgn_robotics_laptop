#!/usr/bin/env python3
"""
SUMMARY: cartesian_velocity_controller - move the hand straight up 3 cm and back
Works with: real robot only

You send the speed of the hand in space (x, y, z in m/s and rotation in rad/s).
The speed must change smoothly, so this script ramps it up and down. If your
script stops sending, the controller ramps to zero within ~0.3 s by itself.

    python3 06_cartesian_velocity.py
"""
import math
import time

from franka_iitgn_py import Franka, confirm


def move_z(robot, distance_m, duration_s=3.0):
    """Smooth speed profile (starts and ends at zero) that travels distance_m up."""
    v_peak = 2 * distance_m / duration_s
    t0 = time.time()
    while (t := time.time() - t0) < duration_s:
        v = v_peak * 0.5 * (1 - math.cos(2 * math.pi * t / duration_s))
        robot.send_cartesian_velocity([0.0, 0.0, v], [0.0, 0.0, 0.0])
        time.sleep(0.01)
    robot.send_cartesian_velocity([0.0, 0.0, 0.0])


with Franka() as robot:
    if not robot.wait_until_ready(10):
        raise SystemExit('No robot found. Start it first: franka up')
    if robot.mode != 'real':
        raise SystemExit('cartesian_velocity_controller exists on the real robot only')

    previous = robot.active_controller()
    confirm('The hand will move 3 cm straight up, then back down.')
    robot.switch_controller('cartesian_velocity_controller')
    z0 = robot.franka_pose.pose.position.z
    move_z(robot, +0.03)
    print(f'up   : z moved {robot.franka_pose.pose.position.z - z0:+.3f} m')
    time.sleep(0.5)
    move_z(robot, -0.03)
    print(f'down : z moved {robot.franka_pose.pose.position.z - z0:+.3f} m')

    robot.switch_controller(previous)
    print('done, back on', previous)
