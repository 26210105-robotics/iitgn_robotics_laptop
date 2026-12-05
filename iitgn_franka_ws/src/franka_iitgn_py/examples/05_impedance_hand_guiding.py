#!/usr/bin/env python3
"""
SUMMARY: impedance_controller - soft arm you can guide by hand for 20 s
Works with: real robot (Gazebo runs it too, but nobody can push the arm there)

With the IITGN settings (k_gains = 0) the arm has no "home" position: gravity is
compensated and the joints are only damped, so you can move it gently by hand.
It still follows joint-velocity commands, softly.
This script prints the joint angles while you guide the arm, so you can see the
numbers change (or record them: see 08_record_while_moving.py).

    python3 05_impedance_hand_guiding.py
"""
import time

from franka_iitgn_py import Franka, confirm

with Franka() as robot:
    if not robot.wait_until_ready(10):
        raise SystemExit('No robot found. Start it first: franka up')
    if robot.mode == 'mock':
        raise SystemExit('impedance_controller needs the real robot or Gazebo (franka up sim)')

    previous = robot.active_controller()
    confirm('The arm will become soft. Hold it lightly before pressing Enter.')
    robot.switch_controller('impedance_controller')
    print('Soft mode for 20 s - guide the arm gently by hand.')

    t_end = time.time() + 20
    while time.time() < t_end:
        print('joints [rad]', ' '.join(f'{v:+.2f}' for v in robot.q), end='\r', flush=True)
        time.sleep(0.2)
    print()

    robot.switch_controller(previous)       # stiff again, holds where it is
    print('done, back on', previous)
