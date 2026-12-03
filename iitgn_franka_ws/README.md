# IITGN Franka workspace (FR3 · ROS 2 Jazzy · Ubuntu 24.04)

One terminal runs the robot, one runs your code, and your project can live in any folder.

```bash
# Terminal 1: the robot
franka up                  # real FR3 (or: franka up sim  /  franka up mock)

# Terminal 2: your code, from any folder
iitgn use franka
python3 my_script.py
```

```python
from franka_iitgn_py import Franka

with Franka() as robot:                     # connects to /franka/...
    robot.wait_until_ready()
    print(robot.q, robot.ee_position)       # joint angles, flange position
    robot.send_joint_velocity([0, 0, 0, 0, 0, 0, 0.1])   # stream this at 100+ Hz
    robot.stop()
```

Built from Debojit's `franka_ros2_ws`: same controllers, same names, same topics. The only
renamed thing is the namespace, `NS_1` → `franka`. Everything else from Franka is fetched
at pinned versions, so this repo only holds what IITGN wrote.

---

## Contents

```
iitgn_franka_ws/
├── franka.repos            pinned upstream: franka_ros2 v3.6.1, libfranka 0.20.5, ros2_control, gz_ros2_control …
├── setup.sh                fetch + install deps + build   (= franka setup)
├── env.sh                  source this to use the workspace (= iitgn use franka)
├── colcon_defaults.yaml    Release build, symlink-install
├── patches/                small fixes applied to upstream by setup.sh
├── tools/franka            the `franka` command
└── src/
    ├── iitgn_controllers/        Debojit's 7 controllers (C++)
    ├── franka_iitgn_bringup/     launch + config: ONE launch file for real / sim / mock
    │   └── config/
    │       ├── franka_iitgn.config.yaml   robot IP, default controller, gripper, rviz …
    │       ├── controllers.yaml           every controller and its gains
    │       └── gazebo_controllers.yaml    the few values that differ in simulation
    ├── franka_kdl_broadcaster/   end-effector pose from joint states (KDL)
    ├── franka_iitgn_py/          Python API (Franka class), CLI, teleop scripts, examples
    └── upstream/                 fetched by setup.sh, not in git
```

---

## First-time setup (once per PC)

1. **Ubuntu 24.04 + ROS 2 Jazzy:** `../common/setup/setup_ubuntu2404.sh`
2. **Real-time kernel** (real robot only). Ubuntu Pro is free for personal use:
   ```bash
   sudo pro attach              # token from ubuntu.com/pro/dashboard
   sudo pro enable realtime-kernel
   sudo reboot
   ```
3. **Workspace.** Takes 20–40 min the first time, since ros2_control and libfranka build from source:
   ```bash
   ~/iitgn_robotics/iitgn_franka_ws/setup.sh
   ```
   It also adds `source ~/iitgn_robotics/iitgn.sh` to `~/.bashrc`. **Open a new terminal afterwards.**
4. **Network.** Plug the PC into the **LAN port of the Control box**, not the arm base. Then
   set that Ethernet port to manual IPv4: address `192.168.1.2`, netmask `255.255.255.0`, no gateway.
5. **Check:** `franka doctor` reports RT kernel, permissions, network, and whether the robot answers.

## Every day

1. Robot on. In Desk (`https://192.168.1.11`): **unlock the joints** and **activate FCI**.
2. Terminal 1: `franka up`
3. Terminal 2: `iitgn use franka`, then run your code from anywhere.

| Command | What it does |
|---|---|
| `franka up` / `up sim` / `up mock` | start the real robot, Gazebo, or a mock with no physics |
| `franka up controller:=spring_controller` | start with another controller. Any profile key works: `robot_ip:=…`, `rviz:=true`, `load_gripper:=false`, `headless:=true` (sim) |
| `franka status` | active controller, joints, end-effector, external force |
| `franka list` | loaded controllers and their state |
| `franka switch <name>` | make `<name>` the active arm controller (loads it if needed) |
| `franka home` | go to the ready pose with `move_to_start_controller`, then switch back |
| `franka rviz` · `franka topics` | look at the running robot |
| `franka teleop joint` / `cartesian` | Debojit's keyboard / gamepad teleop |
| `franka build` (`build all`) | rebuild IITGN packages (or everything) after editing C++ |

Python changes need no rebuild (symlink install).

### A new project

```bash
mkdir -p ~/projects/peg_in_hole && cd ~/projects/peg_in_hole
cp $(franka cd)/src/franka_iitgn_py/examples/hello_franka.py .
iitgn use franka && python3 hello_franka.py
```

Nothing has to be inside the workspace. Use your own git repo for your project.

---

## Real, sim, mock

| | `franka up` (real) | `franka up sim` (Gazebo) | `franka up mock` |
|---|---|---|---|
| joint_velocity_controller | ✓ | ✓ | ✓ (joints move, no physics) |
| impedance / spring / joint_position / move_to_start | ✓ | ✓ | ✗ (no torque control) |
| cartesian_velocity_controller | ✓ | ✗ | ✗ |
| gripper (gripper_topic_controller) | ✓ | ✗ | ✗ |
| `franka_pose`, external wrench | ✓ | ✓ (≈7 N in z at rest: the hand's weight isn't in the sim model) | ✗ |
| End-effector pose (`ee_pose`) | ✓ | ✓ | ✓ |

The same topics and controller names everywhere, so code tested in Gazebo runs unchanged on the FR3.

## Controllers

Only **one arm controller** is active at a time. `franka switch` handles that.
Broadcasters and `gripper_topic_controller` run alongside it.

| Controller | Send commands to | What it does |
|---|---|---|
| **joint_velocity_controller** (default) | `/franka/joint_velocity_controller/commands`, `Float64MultiArray` (7 rad/s) | Joint velocities, smoothed with accel/jerk limits. **Stream at ≥100 Hz.** After 0.5 s without commands it ramps to zero. An *empty* message is an immediate stop. |
| **impedance_controller** | `/impedance_command` `PoseStamped`, `/impedance_command_joint` `JointState`, `/impedance_command_config` `String`. Also follows the joint-velocity topic. | Joint impedance (mode `compliant_motion`). |
| **spring_controller** | `/spring_command` `PoseStamped`, `/spring_command_joint` `JointState`, `/spring_command_config` `String`. Also follows the joint-velocity topic. | Cartesian impedance ("spring"). A pose target is reached smoothly over 5 s, then held. Targets are in Franka's EE frame, see below. |
| **joint_position_controller** | `/joint_position_command` `JointState` (+ `_pose`, `_config`) | Joint position targets. |
| **cartesian_velocity_controller** | `/franka/cartesian_velocity_command` `Twist` | Cartesian velocity (Franka's motion generator). Real robot only. |
| **move_to_start_controller** | none | Goes to the ready pose. Used by `franka home`. |
| **gripper_topic_controller** | `/franka/gripper_topic_controller/gripper_command` `String`: `open`, `close`, `stop`, `grasp_force:<N>` | Franka Hand. Real robot only. |
| Franka examples | none | `gravity_compensation_example_controller`, `joint_impedance_example_controller`, `cartesian_pose_example_controller`, `elbow_example_controller` … (14, all in `controllers.yaml`). Load with `franka switch <name>`. |

Gains and limits live in `src/franka_iitgn_bringup/config/controllers.yaml`.
Many can be changed live, e.g. `ros2 param set /franka/spring_controller filter_gain 0.05`.

### Spring targets and frames

`spring_controller` works in Franka's own end-effector frame (`O_T_EE`). That's the **hand TCP**
on the real robot (as configured in Desk) and the **flange** in Gazebo. `robot.ee_pose` is always
the flange (`fr3_link8`), so it doesn't match on the real robot. Use either:

```python
robot.spring_move([0.0, 0.0, -0.05])          # 5 cm down from where it is now
p = robot.franka_pose                         # O_T_EE, the frame spring targets use
```

## Python API (`franka_iitgn_py.Franka`)

| State | Commands | Controllers |
|---|---|---|
| `q`, `dq`, `tau` (np arrays) | `send_joint_velocity(dq7)` | `controllers()` → `{name: state}` |
| `ee_pose`, `ee_position` (flange, FK) | `stop()` | `active_controller()` |
| `franka_pose` (O_T_EE) | `send_cartesian_velocity(v, w)` | `switch_controller(name)` |
| `external_wrench` (base frame) | `send_joint_target(q7)` | `load_controller(name)` |
| `wait_until_ready()` | `send_spring_target(xyz, quat_xyzw)`, `spring_move(dxyz)` | `home()` |
| | `gripper.open()`, `.close()`, `.grasp(force)`, `.stop()`, `.width`, `.status` | |

Topics for other languages or tools: `franka topics`. The main ones:
`/franka/joint_states`, `/franka/end_effector_pose`, `/franka/tool_end_effector_pose` (hand TCP),
and `/franka/franka_robot_state_broadcaster/{current_pose, external_wrench_in_base_frame, robot_state}`.
The broadcaster topics are best-effort QoS.

## Configuration

`src/franka_iitgn_bringup/config/franka_iitgn.config.yaml` is the robot profile:

```yaml
robot_ip: "192.168.1.11"
namespace: "franka"
load_gripper: true
default_controller: "joint_velocity_controller"
preload_controllers: [spring_controller, impedance_controller, move_to_start_controller]
rviz: false
```

Override anything for one run: `franka up robot_ip:=192.168.1.12 rviz:=true`.
For a second robot, copy the profile and run `franka up config:=/path/to/other.yaml`.

`env.sh` sets `ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST`, so two people on the lab network
never see (or command) each other's robot. If you really need to reach another PC, set
`ROS_AUTOMATIC_DISCOVERY_RANGE=SUBNET` and a shared `ROS_DOMAIN_ID` before `iitgn use franka`.

---

## Changes from Debojit's workspace

Kept: controller names, package names, topic names, gains, and all of Debojit's controller logic,
except for the fixes listed below.

- **Namespace** `NS_1` → `franka` everywhere.
- **Humble → Jazzy, franka_ros2 v3.6.1.** `iitgn_controllers` builds against it. The build shows
  deprecation warnings (`get_value`, `set_value`). They're harmless and left as they are.
- **One launch file** (`robot.launch.py`, `mode:=real|sim|mock`) replaces `franka_iitgn.launch.py`
  and `franka_gazebo.launch.py`. `example_iitgn.launch.py` still works with its old arguments.
- **FK node:** `kdl_parser_py` doesn't exist for Jazzy, so a small URDF→KDL converter was added
  (checked against Pinocchio: 4e-16 error). Fixed the tool-link parameter name.
- **joint_velocity_controller:** "RT diag" warning now only prints when there are real timing problems
  (it used to print every second).
- **impedance / spring:** an empty message on the joint-velocity topic now means stop, as it already
  did for joint_velocity_controller. Before, they ignored it with a warning.
- **spring_controller:**
  - **Bug fix.** After reaching a pose target, the controller fell back to the pose where it
    was *activated* and drove the arm back there. It now holds the reached target.
  - New `gazebo: true` parameter (set in `gazebo_controllers.yaml`), because Gazebo has no `robot_time`.
- **Removed** `GripperWidthController` from the plugin list (its source wasn't in the workspace).
- **Patch to gz_ros2_control** (`patches/`): in Gazebo, velocity control stopped working after any
  effort controller had run. Not a Franka/IITGN bug; not fixed upstream yet.
- **Mock mode** uses ros2_control's mock with dynamics, so velocity commands actually move the joints.
- **New:** `franka` command, Python API, `franka_robot_state_broadcaster` in Gazebo too.

## Troubleshooting

| Symptom | Fix |
|---|---|
| `communication_constraints_violation`, robot stops randomly | RT kernel (`franka doctor`), direct cable (no switch), `powerprofilesctl set performance`, no heavy GUI on the robot PC |
| `franka up` exits with "FCI not active" or can't connect | Desk: unlock joints, activate FCI. `franka doctor` for network. |
| Reflex / safety error | Clear it in Desk (or press and release the user stop), then `franka up` again |
| `switch ... failed` | Terminal 1 shows the reason. In mock, only joint_velocity_controller runs. |
| "RT diag … dt_spikes" warnings | Control loop timing problems: same fixes as the first row |
| No topics in terminal 2 | Run `iitgn use franka` in that terminal |

## Updating Franka's versions

Edit the pins in `franka.repos`, then
`vcs import --recursive --force src/upstream < franka.repos && ./setup.sh`.
Test in `franka up sim` before using the real robot.
