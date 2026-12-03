# Copyright (c) 2026 IITGN Robotics. Apache-2.0.
"""
Bring up the Franka FR3 — real robot, Gazebo, or mock — with ONE command.

    ros2 launch franka_iitgn_bringup robot.launch.py               # real robot
    ros2 launch franka_iitgn_bringup robot.launch.py mode:=sim     # Gazebo
    ros2 launch franka_iitgn_bringup robot.launch.py mode:=mock    # no robot, no physics

(`franka up`, `franka up sim`, `franka up mock` do exactly this.)

Settings come from config/franka_iitgn.config.yaml; any of them can be overridden
on the command line, e.g. `controller:=spring_controller robot_ip:=192.168.1.12`.

Everything lives under one namespace (default /franka) in all three modes, so code
written against mock or sim runs unchanged on the real robot.
"""

import os
import xml.dom.minidom

import yaml
import xacro
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import (
    DeclareLaunchArgument,
    IncludeLaunchDescription,
    LogInfo,
    OpaqueFunction,
    RegisterEventHandler,
    SetEnvironmentVariable,
    Shutdown,
)
from launch.event_handlers import OnProcessExit
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node

PKG = 'franka_iitgn_bringup'

# Profile keys that may be overridden from the command line ("" = use profile value).
OVERRIDABLE = [
    'robot_ip', 'robot_type', 'namespace', 'load_gripper', 'joint_state_rate',
    'controller', 'gripper_controller', 'end_effector_pose', 'rviz',
]


def _share(pkg, *parts):
    return os.path.join(get_package_share_directory(pkg), *parts)


def _as_bool(value):
    return str(value).strip().lower() in ('true', '1', 'yes', 'on')


def _load_settings(context):
    """Profile YAML + command-line overrides -> one flat dict."""
    config_path = LaunchConfiguration('config').perform(context)
    with open(config_path, 'r') as f:
        cfg = yaml.safe_load(f) or {}

    s = {
        'robot_ip': str(cfg.get('robot_ip', '192.168.1.11')),
        'robot_type': str(cfg.get('robot_type', 'fr3')),
        'namespace': str(cfg.get('namespace', 'franka')).strip('/'),
        'load_gripper': _as_bool(cfg.get('load_gripper', True)),
        'joint_state_rate': int(cfg.get('joint_state_rate', 200)),
        'controller': str(cfg.get('default_controller', 'joint_velocity_controller')),
        'preload': [str(c) for c in (cfg.get('preload_controllers') or [])],
        'gripper_controller': _as_bool(cfg.get('gripper_controller', True)),
        'end_effector_pose': _as_bool(cfg.get('end_effector_pose', True)),
        'rviz': _as_bool(cfg.get('rviz', False)),
    }
    for key in OVERRIDABLE:
        value = LaunchConfiguration(key).perform(context)
        if value == '':
            continue
        if key in ('load_gripper', 'gripper_controller', 'end_effector_pose', 'rviz'):
            s[key] = _as_bool(value)
        elif key == 'joint_state_rate':
            s[key] = int(value)
        elif key == 'namespace':
            s[key] = value.strip('/')
        else:
            s[key] = value

    s['mode'] = LaunchConfiguration('mode').perform(context).strip().lower()
    if s['mode'] not in ('real', 'sim', 'mock'):
        raise RuntimeError(f"mode must be real, sim or mock (got '{s['mode']}')")
    s['controllers_yaml'] = LaunchConfiguration('controllers_file').perform(context)
    s['gazebo_yaml'] = LaunchConfiguration('gazebo_controllers_file').perform(context)
    s['headless'] = _as_bool(LaunchConfiguration('headless').perform(context))
    s['cm'] = f"/{s['namespace']}/controller_manager" if s['namespace'] else '/controller_manager'
    return s


def _ns_topic(ns, topic):
    return f'/{ns}/{topic}' if ns else f'/{topic}'


# ---------------------------------------------------------------------------
# Pieces shared by all modes
# ---------------------------------------------------------------------------
def _controller_spawners(s, use_sim_time):
    """Start the default controller; preload the others (inactive) for instant switching."""
    active = [s['controller']]
    if s['mode'] == 'real' and s['load_gripper'] and s['gripper_controller']:
        active.append('gripper_topic_controller')
    preload = [c for c in s['preload'] if c not in active]

    # Each controller reads its parameters from our files (sim: + overrides).
    param_files = ['--param-file', s['controllers_yaml']]
    if s['mode'] == 'sim':
        param_files += ['--param-file', s['gazebo_yaml']]
    cm_args = ['--controller-manager', s['cm'], '--controller-manager-timeout', '60'] + param_files

    common = dict(
        package='controller_manager',
        executable='spawner',
        namespace=s['namespace'],
        output='screen',
        parameters=[{'use_sim_time': use_sim_time}],
    )
    nodes = [Node(arguments=active + cm_args, **common)]
    if preload:
        nodes.append(Node(arguments=preload + ['--inactive'] + cm_args, **common))
    return nodes


def _extras(s, use_sim_time):
    nodes = []
    ns = s['namespace']
    if s['end_effector_pose']:
        nodes.append(Node(
            package='franka_kdl_broadcaster',
            executable='franka_kdl_fk_node',
            name='franka_kdl_fk_node',
            namespace=ns,
            output='screen',
            parameters=[{
                'use_sim_time': use_sim_time,
                'base_link': f"{s['robot_type']}_link0",
                'tip_link': f"{s['robot_type']}_link8",
                'tool_link': f"{s['robot_type']}_hand_tcp",
                'joint_states_topic': _ns_topic(ns, 'franka/joint_states'),
                'robot_description_topic': _ns_topic(ns, 'robot_description'),
                'pose_topic': _ns_topic(ns, 'end_effector_pose'),
                'tool_pose_topic': _ns_topic(ns, 'tool_end_effector_pose'),
            }],
        ))
    if s['rviz']:
        nodes.append(Node(
            package='rviz2',
            executable='rviz2',
            name='rviz2',
            arguments=['--display-config', _share('franka_description', 'rviz', 'visualize_franka.rviz'),
                       '-f', f"{s['robot_type']}_link0"],
            remappings=[('/robot_description', _ns_topic(ns, 'robot_description'))],
            parameters=[{'use_sim_time': use_sim_time}],
            output='log',
        ))
    return nodes


# ---------------------------------------------------------------------------
# real: Franka's own franka.launch.py, unchanged, with OUR controllers.yaml
# ---------------------------------------------------------------------------
def _real(s):
    bringup = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(_share('franka_bringup', 'launch', 'franka.launch.py')),
        launch_arguments={
            'robot_type': s['robot_type'],
            'namespace': s['namespace'],
            'robot_ip': s['robot_ip'],
            'load_gripper': str(s['load_gripper']).lower(),
            'use_fake_hardware': 'false',
            'joint_state_rate': str(s['joint_state_rate']),
            'controllers_yaml': s['controllers_yaml'],
        }.items(),
    )
    msg = (f"[franka] mode=real  ns=/{s['namespace']}  controller={s['controller']}"
           f"  robot_ip={s['robot_ip']}")
    return [LogInfo(msg=msg), bringup] + _controller_spawners(s, False) + _extras(s, False)


# ---------------------------------------------------------------------------
# mock: same nodes as franka.launch.py, but the mock hardware integrates
# velocity commands into positions (calculate_dynamics), so the arm moves on
# screen and your code can be tested at your desk.
# ---------------------------------------------------------------------------
def _mock(s):
    ns = s['namespace']
    doc = xacro.process_file(
        _share('franka_bringup', 'urdf', 'franka_arm.urdf.xacro'),
        mappings={
            'robot_type': s['robot_type'],
            'arm_prefix': '',
            'robot_ip': '',
            'hand': str(s['load_gripper']).lower(),
            'use_fake_hardware': 'true',
            'fake_sensor_commands': 'false',
        },
    )
    for hardware in doc.getElementsByTagName('hardware'):
        plugin = hardware.getElementsByTagName('plugin')
        if plugin and plugin[0].firstChild.data.strip() == 'mock_components/GenericSystem':
            param = doc.createElement('param')
            param.setAttribute('name', 'calculate_dynamics')
            param.appendChild(doc.createTextNode('true'))
            hardware.appendChild(param)
    robot_description = doc.toprettyxml(indent='  ')

    sources = ['franka/joint_states', 'franka_gripper/joint_states']
    nodes = [
        LogInfo(msg=f"[franka] mode=mock  ns=/{ns}  controller={s['controller']}"),
        Node(package='robot_state_publisher', executable='robot_state_publisher', namespace=ns,
             parameters=[{'robot_description': robot_description}], output='screen'),
        Node(package='controller_manager', executable='ros2_control_node', namespace=ns,
             parameters=[s['controllers_yaml'], {'robot_type': s['robot_type']},
                         {'load_gripper': s['load_gripper']}, {'arm_prefix': ''}],
             output='screen', on_exit=Shutdown()),
        Node(package='joint_state_publisher', executable='joint_state_publisher',
             name='joint_state_publisher', namespace=ns, output='screen',
             parameters=[{'source_list': sources, 'rate': s['joint_state_rate']}]),
        Node(package='controller_manager', executable='spawner', namespace=ns, output='screen',
             arguments=['joint_state_broadcaster', '--controller-manager', s['cm'],
                        '--controller-ros-args', f'--remap joint_states:={sources[0]}']),
    ]
    if s['load_gripper']:
        nodes.append(IncludeLaunchDescription(
            PythonLaunchDescriptionSource(_share('franka_gripper', 'launch', 'gripper.launch.py')),
            launch_arguments={'namespace': ns, 'robot_ip': '', 'use_fake_hardware': 'true'}.items(),
        ))
    return nodes + _controller_spawners(s, False) + _extras(s, False)


# ---------------------------------------------------------------------------
# sim: Gazebo with Franka's gazebo URDF, pointed at OUR controller files
# ---------------------------------------------------------------------------
def _sim_robot_description(s):
    doc = xacro.process_file(
        _share('franka_gazebo_bringup', 'urdf', 'franka_arm.gazebo.xacro'),
        mappings={
            'robot_type': s['robot_type'],
            'hand': str(s['load_gripper']).lower(),
            'ee_id': 'franka_hand',
            # Franka's Gazebo hardware: velocity + effort commands, gravity
            # compensation, robot model -> all model-based controllers work.
            'gazebo_effort': 'true',
        },
    )
    if not isinstance(doc, xml.dom.minidom.Document):
        raise RuntimeError('franka_arm.gazebo.xacro did not produce valid XML')

    # Point gz_ros2_control at our controllers (+ sim overrides) and our namespace.
    plugins = [p for p in doc.getElementsByTagName('plugin')
               if p.getAttribute('filename') == 'gz_ros2_control-system']
    if len(plugins) != 1:
        raise RuntimeError('expected exactly one gz_ros2_control plugin in the gazebo URDF')
    plugin = plugins[0]
    for old in list(plugin.getElementsByTagName('parameters')):
        plugin.removeChild(old)
    for path in (s['controllers_yaml'], s['gazebo_yaml']):
        el = doc.createElement('parameters')
        el.appendChild(doc.createTextNode(path))
        plugin.appendChild(el)
    if s['namespace']:
        ros = doc.createElement('ros')
        ns_el = doc.createElement('namespace')
        ns_el.appendChild(doc.createTextNode('/' + s['namespace']))
        ros.appendChild(ns_el)
        plugin.appendChild(ros)
    return doc.toxml()


def _sim(s):
    ns = s['namespace']
    robot_description = _sim_robot_description(s)

    gz_args = '-r empty.sdf' + (' -s' if s['headless'] else '')
    gazebo = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(_share('ros_gz_sim', 'launch', 'gz_sim.launch.py')),
        launch_arguments={'gz_args': gz_args}.items(),
    )
    robot_state_publisher = Node(
        package='robot_state_publisher',
        executable='robot_state_publisher',
        namespace=ns,
        output='screen',
        parameters=[{'robot_description': robot_description, 'use_sim_time': True}],
    )
    # Same topic layout as the real robot: broadcaster -> <ns>/franka/joint_states,
    # merged -> <ns>/joint_states (what robot_state_publisher listens to).
    joint_state_publisher = Node(
        package='joint_state_publisher',
        executable='joint_state_publisher',
        name='joint_state_publisher',
        namespace=ns,
        output='screen',
        parameters=[{'source_list': ['franka/joint_states'],
                     'rate': s['joint_state_rate'],
                     'use_sim_time': True}],
    )
    spawn = Node(
        package='ros_gz_sim',
        executable='create',
        arguments=['-topic', _ns_topic(ns, 'robot_description'), '-name', s['robot_type']],
        output='screen',
    )
    clock_bridge = Node(
        package='ros_gz_bridge',
        executable='parameter_bridge',
        arguments=['/clock@rosgraph_msgs/msg/Clock[gz.msgs.Clock'],
        output='screen',
    )
    broadcasters = Node(
        package='controller_manager',
        executable='spawner',
        namespace=ns,
        output='screen',
        parameters=[{'use_sim_time': True}],
        arguments=['joint_state_broadcaster',
                   '--controller-manager', s['cm'],
                   '--controller-manager-timeout', '60',
                   '--controller-ros-args', '--remap joint_states:=franka/joint_states'],
    )
    # Same as on the real robot: current_pose (O_T_EE), external wrench, robot_state.
    state_broadcaster = Node(
        package='controller_manager',
        executable='spawner',
        namespace=ns,
        output='screen',
        parameters=[{'use_sim_time': True}],
        arguments=['franka_robot_state_broadcaster',
                   '--controller-manager', s['cm'],
                   '--controller-manager-timeout', '60',
                   '--param-file', s['controllers_yaml']],
    )
    after_spawn = RegisterEventHandler(OnProcessExit(
        target_action=spawn,
        on_exit=[broadcasters, state_broadcaster] + _controller_spawners(s, True),
    ))
    return [
        LogInfo(msg=f"[franka] mode=sim  ns=/{ns}  controller={s['controller']}"),
        SetEnvironmentVariable('GZ_SIM_RESOURCE_PATH',
                               os.path.dirname(get_package_share_directory('franka_description'))),
        gazebo, robot_state_publisher, joint_state_publisher, clock_bridge, spawn, after_spawn,
    ] + _extras(s, True)


def _launch(context):
    s = _load_settings(context)
    return {'real': _real, 'sim': _sim, 'mock': _mock}[s['mode']](s)


def generate_launch_description():
    args = [
        DeclareLaunchArgument('mode', default_value='real',
                              description='real | sim (Gazebo) | mock (no robot, no physics)'),
        DeclareLaunchArgument('config', default_value=_share(PKG, 'config', 'franka_iitgn.config.yaml'),
                              description='Robot profile YAML'),
        DeclareLaunchArgument('controllers_file', default_value=_share(PKG, 'config', 'controllers.yaml'),
                              description='Controller definitions'),
        DeclareLaunchArgument('gazebo_controllers_file',
                              default_value=_share(PKG, 'config', 'gazebo_controllers.yaml'),
                              description='Simulation-only controller overrides'),
        DeclareLaunchArgument('headless', default_value='false',
                              description='sim only: run Gazebo without its window'),
    ]
    args += [DeclareLaunchArgument(k, default_value='', description=f'Override profile value "{k}"')
             for k in OVERRIDABLE]
    return LaunchDescription(args + [OpaqueFunction(function=_launch)])
