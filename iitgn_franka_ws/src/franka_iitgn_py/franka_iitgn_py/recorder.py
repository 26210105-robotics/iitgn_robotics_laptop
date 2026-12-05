"""
Record the robot's state to a CSV file (opens in Excel, LibreOffice, Python, MATLAB).

    from franka_iitgn_py import Franka, Recorder

    with Franka() as robot, Recorder(robot, 'my_run.csv', rate_hz=100):
        ...  # move the robot; one row is written every 1/rate_hz seconds

Or from a terminal:  franka record --seconds 30 my_run.csv

Columns (units: metres, radians, newtons, seconds):
    time_s              seconds since the recording started
    ros_time            robot clock of the joint reading (sim time in Gazebo)
    q1..q7              joint angles [rad]
    dq1..dq7            joint speeds [rad/s]
    tau1..tau7          measured joint torques [Nm]
    ee_x..ee_qw         flange (fr3_link8) position [m] + orientation quaternion, from FK
    tcp_x..tcp_qw       Franka's end-effector pose O_T_EE (hand TCP on the real robot)
    fx fy fz tx ty tz   estimated external force [N] / torque [Nm] on the end effector,
                        in the base frame
    gripper_width       finger opening [m] (real robot)
Cells are empty when a value is not available (e.g. tcp_* and forces in mock mode).
"""
from __future__ import annotations

import csv
import threading
import time
from typing import Optional

_POSE = ['x', 'y', 'z', 'qx', 'qy', 'qz', 'qw']
COLUMNS = (['time_s', 'ros_time']
           + [f'q{i}' for i in range(1, 8)]
           + [f'dq{i}' for i in range(1, 8)]
           + [f'tau{i}' for i in range(1, 8)]
           + [f'ee_{k}' for k in _POSE]
           + [f'tcp_{k}' for k in _POSE]
           + ['fx', 'fy', 'fz', 'tx', 'ty', 'tz']
           + ['gripper_width'])

_SIZES = [('q', 7), ('dq', 7), ('tau', 7), ('ee_pose', 7), ('franka_pose', 7), ('wrench', 6)]


def _row(t: float, snap: dict) -> list:
    row = [f'{t:.4f}', '' if snap['ros_time'] is None else f"{snap['ros_time']:.4f}"]
    for key, n in _SIZES:
        values = snap[key]
        row += [''] * n if values is None else [f'{v:.6g}' for v in values]
    row.append('' if snap['gripper_width'] is None else f"{snap['gripper_width']:.5f}")
    return row


class Recorder:
    """Writes one CSV row every 1/rate_hz seconds in a background thread."""

    def __init__(self, robot, path: str, rate_hz: float = 100.0):
        self.robot = robot
        self.path = path
        self.period = 1.0 / float(rate_hz)
        self.rows = 0
        self._stop = threading.Event()
        self._thread: Optional[threading.Thread] = None

    def start(self):
        self._file = open(self.path, 'w', newline='')
        self._writer = csv.writer(self._file)
        self._writer.writerow(COLUMNS)
        self._stop.clear()
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()
        return self

    def _run(self):
        t0 = time.monotonic()
        next_t = t0
        while not self._stop.is_set():
            snap = self.robot.snapshot()
            if snap['q'] is not None:
                self._writer.writerow(_row(time.monotonic() - t0, snap))
                self.rows += 1
            next_t += self.period
            delay = next_t - time.monotonic()
            if delay > 0:
                self._stop.wait(delay)
            else:
                next_t = time.monotonic()     # running late: don't try to catch up

    def stop(self):
        self._stop.set()
        if self._thread is not None:
            self._thread.join(timeout=2.0)
        self._file.close()

    def __enter__(self):
        return self.start()

    def __exit__(self, *exc):
        self.stop()
