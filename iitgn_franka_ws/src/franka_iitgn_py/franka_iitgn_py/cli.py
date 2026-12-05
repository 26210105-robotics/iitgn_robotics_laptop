# Copyright (c) 2026 IITGN Robotics. Apache-2.0.
"""Robot-side commands behind the `franka` helper: list | switch <name> | home | status."""

from __future__ import annotations

import argparse
import os
import sys
import time

import numpy as np

from franka_iitgn_py.robot import READY_POSE, Franka, _NOT_ARM


def cmd_list(robot: Franka, _args):
    states = robot.controllers()
    width = max(len(n) for n in states) if states else 10
    for name, state in sorted(states.items(), key=lambda kv: (kv[1] != 'active', kv[0])):
        tag = '' if name in _NOT_ARM else '  <- arm controller' if state == 'active' else ''
        print(f'  {name:<{width}}  {state}{tag}')


def _is_mock(robot: Franka) -> bool:
    # Real robot and Gazebo run franka_robot_state_broadcaster; mock does not.
    return 'franka_robot_state_broadcaster' not in robot.controllers()


def cmd_switch(robot: Franka, args):
    if args.name not in robot.controllers():
        print(f'loading {args.name} ...')
    try:
        robot.switch_controller(args.name)
    except RuntimeError:
        if _is_mock(robot) and args.name != 'joint_velocity_controller':
            raise RuntimeError(f"'{args.name}' cannot run in mock mode (no torque control, no "
                               "robot model). Mock runs joint_velocity_controller only; "
                               "use `franka up sim` for the others.") from None
        raise
    print(f'active arm controller: {robot.active_controller()}')


def cmd_home(robot: Franka, _args):
    print('moving to the ready pose ...')
    try:
        ok = robot.home()
    except RuntimeError:
        if _is_mock(robot):
            raise RuntimeError('home needs torque control - not available in mock mode '
                               '(restart `franka up mock` to reset the pose).') from None
        raise
    err = float(np.max(np.abs(robot.q - np.array(READY_POSE)))) if robot.q is not None else float('nan')
    print(f'reached the ready pose (max joint error {err:.3f} rad)' if ok
          else f'did not reach the ready pose within the timeout ({err:.3f} rad away)')


def cmd_status(robot: Franka, _args):
    print(f'arm controller : {robot.active_controller()}')
    q = robot.q
    print('joints [rad]   : ' + ('-' if q is None else ' '.join(f'{v:+.3f}' for v in q)))
    p = robot.ee_position
    print('EE xyz [m]     : ' + ('-' if p is None else ' '.join(f'{v:+.3f}' for v in p)))
    w = robot.external_wrench
    print('ext. force [N] : ' + ('- (not in mock)' if w is None else ' '.join(f'{v:+.1f}' for v in w[:3])))


def cmd_record(robot: Franka, args):
    from franka_iitgn_py.recorder import Recorder
    if not robot.wait_until_ready(10.0):
        raise RuntimeError('no joint states - is the robot up?')
    rec = Recorder(robot, args.file, rate_hz=args.rate).start()
    print(f'recording {args.rate:g} rows/s to {os.path.abspath(args.file)} '
          + (f'for {args.seconds:g} s' if args.seconds else '- press Ctrl+C to stop'))
    try:
        end = time.time() + args.seconds if args.seconds else float('inf')
        while time.time() < end:
            time.sleep(0.2)
    except KeyboardInterrupt:
        pass
    rec.stop()
    print(f'saved {rec.rows} rows')


def main(argv=None):
    parser = argparse.ArgumentParser(prog='franka')
    parser.add_argument('--namespace', default=os.environ.get('FRANKA_NAMESPACE', 'franka'))
    sub = parser.add_subparsers(dest='cmd', required=True)
    sub.add_parser('list', help='show controllers and their state')
    sw = sub.add_parser('switch', help='make <name> the active arm controller')
    sw.add_argument('name')
    sub.add_parser('home', help='drive to the ready pose, then restore the controller')
    sub.add_parser('status', help='controller, joints, end-effector, external force')
    rec = sub.add_parser('record', help='save robot state to a CSV file')
    rec.add_argument('file', nargs='?', default=time.strftime('franka_%Y%m%d_%H%M%S.csv'))
    rec.add_argument('--seconds', type=float, default=0.0, help='stop after this long (default: Ctrl+C)')
    rec.add_argument('--rate', type=float, default=100.0, help='rows per second (default 100)')
    bag = sub.add_parser('bag', help='record all Franka topics at full rate (ros2 bag)')
    bag.add_argument('name', nargs='?', default=time.strftime('franka_bag_%Y%m%d_%H%M%S'))
    bag.add_argument('--all', action='store_true', help='record every topic, not just Franka ones')
    b2c = sub.add_parser('bag2csv', help='convert a recorded bag to one CSV per topic')
    b2c.add_argument('bag')
    b2c.add_argument('--out', default='', help='output folder (default: <bag>_csv)')
    args = parser.parse_args(argv)

    # These two do not need a connection to the robot.
    if args.cmd == 'bag':
        from franka_iitgn_py.bag_tools import record
        sys.exit(record(args.name, args.namespace.strip('/'), all_topics=args.all))
    if args.cmd == 'bag2csv':
        from franka_iitgn_py.bag_tools import bag_to_csv
        for path in bag_to_csv(args.bag, args.out):
            print('wrote', path)
        return

    robot = Franka(namespace=args.namespace)
    try:
        if args.cmd == 'status' and not robot.wait_until_ready(5.0):
            print('no joint states yet - is the robot up?')
        elif args.cmd == 'status':
            time.sleep(0.3)   # let pose / wrench topics arrive
        {'list': cmd_list, 'switch': cmd_switch, 'home': cmd_home, 'status': cmd_status,
         'record': cmd_record}[args.cmd](robot, args)
    except (RuntimeError, TimeoutError) as e:
        sys.exit(f'error: {e}')
    finally:
        robot.close()


if __name__ == '__main__':
    main()
