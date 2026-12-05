# Copyright (c) 2026 IITGN Robotics. Apache-2.0.
"""
Franka — a small Python handle on the running robot (real, Gazebo or mock).

    from franka_iitgn_py import Franka

    robot = Franka()                    # connects to /franka/...
    robot.wait_until_ready()
    print(robot.q, robot.ee_position)
    robot.send_joint_velocity([0, 0, 0, 0, 0, 0, 0.1])
    robot.stop()
    robot.gripper.open()
    robot.close()

All ROS 2 details (node, executor, QoS) are handled inside. Topic and controller
names are the ones in controllers.yaml, so this works with every IITGN controller.
"""

from __future__ import annotations

import os
import subprocess
import threading
import time
from typing import Optional, Sequence

import numpy as np
import rclpy
from builtin_interfaces.msg import Duration
from controller_manager_msgs.srv import ListControllers, SwitchController
from geometry_msgs.msg import PoseStamped, Twist, WrenchStamped
from rclpy.executors import SingleThreadedExecutor
from rclpy.node import Node
from rclpy.qos import QoSProfile, ReliabilityPolicy, HistoryPolicy, qos_profile_sensor_data
from sensor_msgs.msg import JointState
from std_msgs.msg import Float64MultiArray, String

READY_POSE = [0.0, -0.785, 0.0, -2.356, 0.0, 1.571, 0.785]   # FR3 "ready" joint angles [rad]

# Controllers that are not "the arm controller" (they can run alongside one).
_NOT_ARM = {'joint_state_broadcaster', 'franka_robot_state_broadcaster', 'gripper_topic_controller'}

_BEST_EFFORT = QoSProfile(reliability=ReliabilityPolicy.BEST_EFFORT,
                          history=HistoryPolicy.KEEP_LAST, depth=1)


# Text commands accepted by each IITGN controller (see README_franka.md).
_CONFIG_TOPICS = {
    'spring_controller': '/spring_command_config',
    'impedance_controller': '/impedance_command_config',
    'joint_position_controller': '/joint_position_command_config',
}


def confirm(message: str = 'The robot will move.'):
    """Ask the person at the keyboard before moving the robot.

    Skipped when the script is not run from a terminal, or with FRANKA_YES=1.
    """
    import sys
    if os.environ.get('FRANKA_YES') == '1' or not sys.stdin.isatty():
        return
    try:
        input(f'{message} Keep a hand on the emergency stop. Press Enter to start (Ctrl+C to cancel) ')
    except (KeyboardInterrupt, EOFError):
        raise SystemExit('cancelled')


class _Gripper:
    """Franka Hand via gripper_topic_controller (real robot)."""

    def __init__(self, robot: 'Franka'):
        self._robot = robot
        node = robot.node
        ns = robot.namespace
        self._pub = node.create_publisher(String, f'{ns}/gripper_topic_controller/gripper_command', 10)
        self.status: Optional[str] = None
        self.width: Optional[float] = None
        node.create_subscription(String, f'{ns}/gripper_topic_controller/gripper_status',
                                 lambda m: setattr(self, 'status', m.data), 10)
        node.create_subscription(JointState, f'{ns}/franka_gripper/joint_states',
                                 self._on_joints, qos_profile_sensor_data)

    def _on_joints(self, msg: JointState):
        if msg.position:
            self.width = float(sum(msg.position[:2]))   # two fingers -> opening width [m]

    def command(self, text: str):
        """Raw command: open | close | stop | grasp_force:<N> | smart_grasp:<N> | force_control_on/off"""
        self._pub.publish(String(data=text))

    def open(self):
        self.command('open')

    def close(self):
        self.command('close')

    def grasp(self, force_newton: float = 10.0):
        self.command(f'grasp_force:{force_newton:g}')

    def stop(self):
        self.command('stop')


class Franka:
    """Handle on the robot started with `franka up` (any mode)."""

    def __init__(self, namespace: str = 'franka', node: Optional[Node] = None):
        self.namespace = '/' + namespace.strip('/') if namespace.strip('/') else ''
        self._own_rclpy = False
        if node is None:
            if not rclpy.ok():
                rclpy.init()
                self._own_rclpy = True
            node = Node('franka_py_client', namespace=None)
        self.node = node
        ns = self.namespace

        self._lock = threading.Lock()
        self._q = None
        self._dq = None
        self._tau = None
        self._stamp = None          # ROS time of the last joint state [s]
        self._joint_names = [f'fr3_joint{i}' for i in range(1, 8)]
        self._ee_pose: Optional[PoseStamped] = None
        self._franka_pose: Optional[PoseStamped] = None
        self._wrench: Optional[WrenchStamped] = None

        # --- state -------------------------------------------------------------
        node.create_subscription(JointState, f'{ns}/franka/joint_states',
                                 self._on_joints, qos_profile_sensor_data)
        node.create_subscription(PoseStamped, f'{ns}/end_effector_pose',
                                 lambda m: self._set('_ee_pose', m), 10)
        node.create_subscription(PoseStamped, f'{ns}/franka_robot_state_broadcaster/current_pose',
                                 lambda m: self._set('_franka_pose', m), _BEST_EFFORT)
        node.create_subscription(WrenchStamped,
                                 f'{ns}/franka_robot_state_broadcaster/external_wrench_in_base_frame',
                                 lambda m: self._set('_wrench', m), _BEST_EFFORT)

        # --- commands ----------------------------------------------------------
        self._jvel_pub = node.create_publisher(Float64MultiArray,
                                               f'{ns}/joint_velocity_controller/commands', 10)
        self._cvel_pub = node.create_publisher(Twist, f'{ns}/cartesian_velocity_command', 10)
        self._spring_pub = node.create_publisher(PoseStamped, '/spring_command', 10)
        self._jpos_pub = node.create_publisher(JointState, '/joint_position_command', 10)
        self._config_pubs = {
            name: node.create_publisher(String, topic, 10) for name, topic in _CONFIG_TOPICS.items()
        }

        # --- controller manager -------------------------------------------------
        self._list_cli = node.create_client(ListControllers, f'{ns}/controller_manager/list_controllers')
        self._switch_cli = node.create_client(SwitchController,
                                              f'{ns}/controller_manager/switch_controller')

        self.gripper = _Gripper(self)

        # One background thread runs every callback; joining it on close() means
        # nothing is still running when the node is destroyed.
        self._executor = SingleThreadedExecutor()
        self._executor.add_node(node)
        self._spin_thread = threading.Thread(target=self._executor.spin, daemon=True)
        self._spin_thread.start()

    # ------------------------------------------------------------------ state
    def _set(self, attr, value):
        with self._lock:
            setattr(self, attr, value)

    def _on_joints(self, msg: JointState):
        idx = {n: i for i, n in enumerate(msg.name)}
        if not all(n in idx for n in self._joint_names):
            return
        order = [idx[n] for n in self._joint_names]
        with self._lock:
            self._stamp = msg.header.stamp.sec + msg.header.stamp.nanosec * 1e-9
            self._q = np.array([msg.position[i] for i in order])
            self._dq = np.array([msg.velocity[i] for i in order]) if msg.velocity else np.zeros(7)
            self._tau = np.array([msg.effort[i] for i in order]) if msg.effort else np.zeros(7)

    def wait_until_ready(self, timeout: float = 30.0) -> bool:
        """Block until joint states arrive (robot is up). Returns False on timeout.

        Also waits up to 3 s more for the end-effector pose, so ee_pose is usually
        filled as soon as this returns.
        """
        end = time.time() + timeout
        while time.time() < end:
            with self._lock:
                if self._q is not None:
                    break
            time.sleep(0.05)
        else:
            return False
        pose_end = time.time() + 3.0
        while time.time() < pose_end and self.ee_pose is None:
            time.sleep(0.02)
        return True

    @property
    def q(self) -> Optional[np.ndarray]:
        """Joint positions [rad] (7,)."""
        with self._lock:
            return None if self._q is None else self._q.copy()

    @property
    def dq(self) -> Optional[np.ndarray]:
        """Joint velocities [rad/s] (7,)."""
        with self._lock:
            return None if self._dq is None else self._dq.copy()

    @property
    def tau(self) -> Optional[np.ndarray]:
        """Measured joint torques [Nm] (7,)."""
        with self._lock:
            return None if self._tau is None else self._tau.copy()

    @property
    def ee_pose(self) -> Optional[PoseStamped]:
        """End-effector (fr3_link8) pose in fr3_link0, from the FK node."""
        with self._lock:
            return self._ee_pose

    @property
    def ee_position(self) -> Optional[np.ndarray]:
        p = self.ee_pose
        return None if p is None else np.array([p.pose.position.x, p.pose.position.y, p.pose.position.z])

    @property
    def franka_pose(self) -> Optional[PoseStamped]:
        """Franka's own end-effector pose O_T_EE (real robot and Gazebo, not mock).

        This is the frame spring_controller works in: the hand TCP on the real robot
        (as set in Desk), the flange (= ee_pose) in Gazebo.
        """
        with self._lock:
            return self._franka_pose

    @property
    def external_wrench(self) -> Optional[np.ndarray]:
        """Estimated external wrench in the base frame [Fx,Fy,Fz,Tx,Ty,Tz] (real robot and Gazebo)."""
        with self._lock:
            w = self._wrench
        if w is None:
            return None
        f, t = w.wrench.force, w.wrench.torque
        return np.array([f.x, f.y, f.z, t.x, t.y, t.z])

    # --------------------------------------------------------------- commands
    def send_joint_velocity(self, dq: Sequence[float]):
        """7 joint velocities [rad/s] -> joint_velocity_controller (and impedance/spring bridges)."""
        if len(dq) != 7:
            raise ValueError('need 7 joint velocities')
        self._jvel_pub.publish(Float64MultiArray(data=[float(v) for v in dq]))

    def send_cartesian_velocity(self, linear: Sequence[float], angular: Sequence[float] = (0, 0, 0)):
        """End-effector twist [m/s, rad/s] -> cartesian_velocity_controller (real robot)."""
        msg = Twist()
        msg.linear.x, msg.linear.y, msg.linear.z = map(float, linear)
        msg.angular.x, msg.angular.y, msg.angular.z = map(float, angular)
        self._cvel_pub.publish(msg)

    def stop(self):
        """Stop now: joint and Cartesian velocity targets -> 0.

        joint_velocity_controller smooths incoming commands (each message moves the
        target 10%), so stream send_joint_velocity() at 100+ Hz while moving. An EMPTY
        message is its explicit stop: the target drops to zero at once and the arm
        ramps down within the controller's acceleration/jerk limits.
        """
        self._jvel_pub.publish(Float64MultiArray(data=[]))
        self.send_cartesian_velocity([0, 0, 0], [0, 0, 0])
        for _ in range(10):                      # belt and braces: 50 ms of zeros
            time.sleep(0.005)
            self.send_joint_velocity([0.0] * 7)

    def send_spring_target(self, position: Sequence[float], quaternion_xyzw: Sequence[float],
                           frame_id: str = 'fr3_link0'):
        """Absolute target for spring_controller, in Franka's end-effector frame (see franka_pose).

        The controller moves there smoothly over trajectory_duration (5 s) and then holds.
        For a relative move use spring_move().
        """
        msg = PoseStamped()
        msg.header.frame_id = frame_id
        msg.header.stamp = self.node.get_clock().now().to_msg()
        msg.pose.position.x, msg.pose.position.y, msg.pose.position.z = map(float, position)
        (msg.pose.orientation.x, msg.pose.orientation.y,
         msg.pose.orientation.z, msg.pose.orientation.w) = map(float, quaternion_xyzw)
        self._spring_pub.publish(msg)

    def spring_move(self, offset_xyz: Sequence[float], timeout: float = 3.0):
        """Move the spring_controller target by offset_xyz [m] (base frame), same orientation."""
        end = time.time() + timeout
        while self.franka_pose is None and time.time() < end:
            time.sleep(0.02)
        pose = self.franka_pose
        if pose is None:
            raise RuntimeError('no franka_robot_state_broadcaster/current_pose (mock has none)')
        p, o = pose.pose.position, pose.pose.orientation
        target = np.array([p.x, p.y, p.z]) + np.asarray(offset_xyz, dtype=float)
        self.send_spring_target(target, [o.x, o.y, o.z, o.w])

    def send_joint_target(self, q: Sequence[float]):
        """Joint-space target for joint_position_controller [rad]."""
        msg = JointState()
        msg.name = list(self._joint_names)
        msg.position = [float(v) for v in q]
        self._jpos_pub.publish(msg)

    # ------------------------------------------------------------ controllers
    def _call(self, client, request, timeout=10.0):
        if not client.wait_for_service(timeout_sec=timeout):
            raise RuntimeError(f'{client.srv_name} not available - is the robot up (`franka up`)?')
        future = client.call_async(request)
        end = time.time() + timeout
        while not future.done():
            if time.time() > end:
                raise TimeoutError(f'{client.srv_name} did not answer')
            time.sleep(0.01)
        return future.result()

    def config(self, controller: str, command: str):
        """Send a text command to an IITGN controller, e.g.
        config('spring_controller', 'stop')  or  config('joint_position_controller', 'home').
        """
        if controller not in self._config_pubs:
            raise ValueError(f'no config topic for {controller}; choose from {list(self._config_pubs)}')
        self._config_pubs[controller].publish(String(data=command))

    @property
    def mode(self) -> str:
        """'sim' (Gazebo), 'mock' or 'real' - worked out from what is running."""
        topics = dict(self.node.get_topic_names_and_types())
        if '/clock' in topics:
            return 'sim'
        if 'franka_robot_state_broadcaster' not in self.controllers():
            return 'mock'
        return 'real'

    def snapshot(self) -> dict:
        """Everything the robot reports right now, as plain numbers (None if not available)."""
        def pose(msg):
            if msg is None:
                return None
            p, o = msg.pose.position, msg.pose.orientation
            return [p.x, p.y, p.z, o.x, o.y, o.z, o.w]
        with self._lock:
            out = {
                'ros_time': self._stamp,
                'q': None if self._q is None else self._q.tolist(),
                'dq': None if self._dq is None else self._dq.tolist(),
                'tau': None if self._tau is None else self._tau.tolist(),
                'ee_pose': pose(self._ee_pose),
                'franka_pose': pose(self._franka_pose),
            }
            wrench = self._wrench
        out['wrench'] = None if wrench is None else [
            wrench.wrench.force.x, wrench.wrench.force.y, wrench.wrench.force.z,
            wrench.wrench.torque.x, wrench.wrench.torque.y, wrench.wrench.torque.z]
        out['gripper_width'] = self.gripper.width
        return out

    def controllers(self) -> dict:
        """{name: state} for every loaded controller."""
        res = self._call(self._list_cli, ListControllers.Request())
        return {c.name: c.state for c in res.controller}

    def active_controller(self) -> Optional[str]:
        """The active arm controller (ignores broadcasters and the gripper controller)."""
        for name, state in self.controllers().items():
            if state == 'active' and name not in _NOT_ARM:
                return name
        return None

    def load_controller(self, name: str):
        """Load `name` (inactive) with its parameters from controllers.yaml."""
        from ament_index_python.packages import get_package_share_directory
        cfg = os.path.join(get_package_share_directory('franka_iitgn_bringup'), 'config')
        cmd = ['ros2', 'run', 'controller_manager', 'spawner', name, '--inactive',
               '--controller-manager', f'{self.namespace}/controller_manager',
               '--param-file', os.path.join(cfg, 'controllers.yaml')]
        if '/clock' in dict(self.node.get_topic_names_and_types()):   # Gazebo is running
            cmd += ['--param-file', os.path.join(cfg, 'gazebo_controllers.yaml')]
        result = subprocess.run(cmd, capture_output=True, text=True)
        if result.returncode != 0:
            raise RuntimeError(f"could not load '{name}' - is it in controllers.yaml?\n"
                               + result.stderr.strip()[-600:])

    def switch_controller(self, name: str, timeout: float = 5.0):
        """Stop the current arm controller and start `name` (loads it first if needed)."""
        states = self.controllers()
        if name not in states:
            self.load_controller(name)
            states = self.controllers()
        req = SwitchController.Request()
        req.activate_controllers = [name] if states[name] != 'active' else []
        req.deactivate_controllers = [n for n, s in states.items()
                                      if s == 'active' and n not in _NOT_ARM and n != name]
        req.strictness = SwitchController.Request.STRICT
        req.activate_asap = True
        req.timeout = Duration(sec=int(timeout))
        if not self._call(self._switch_cli, req, timeout + 2).ok:
            raise RuntimeError(f"switch to '{name}' failed - see the robot terminal")

    def home(self, timeout: float = 15.0, tolerance: float = 0.05) -> bool:
        """Drive to READY_POSE with move_to_start_controller, then restore the previous controller.

        True once every joint is within `tolerance` rad of READY_POSE and the arm has settled.
        For very small moves the controller's trajectory ends almost at once, so a few
        hundredths of a radian of error can remain - that is normal.
        """
        previous = self.active_controller()
        self.switch_controller('move_to_start_controller')
        target = np.array(READY_POSE)
        reached = False
        time.sleep(0.5)                               # let the motion start
        end = time.time() + timeout
        while time.time() < end:
            q, dq = self.q, self.dq
            if (q is not None and dq is not None
                    and np.max(np.abs(q - target)) < tolerance and np.max(np.abs(dq)) < 0.02):
                reached = True
                break
            time.sleep(0.05)
        if previous and previous != 'move_to_start_controller':
            self.switch_controller(previous)
        return reached

    # ---------------------------------------------------------------- cleanup
    def close(self):
        try:
            self.stop()
            time.sleep(0.05)          # let the stop message go out
        except Exception:
            pass
        self._executor.shutdown(timeout_sec=1.0)
        self._spin_thread.join(timeout=1.0)
        self._executor.remove_node(self.node)
        self.node.destroy_node()
        if self._own_rclpy and rclpy.ok():
            rclpy.shutdown()

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()
