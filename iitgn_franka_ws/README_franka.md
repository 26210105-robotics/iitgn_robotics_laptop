# IITGN Franka FR3: Reference Manual

This is the reference for the IITGN Franka workspace. It explains how to set up a computer, which
controllers exist and what they do, how to run the example programs, and how to collect data.
You don't need to know robotics to use it.

For a step-by-step checklist to follow at the robot, see **[WI_franka.md](WI_franka.md)** (Work Instruction).

**Contents**

1. [Words you will see](#1-words-you-will-see)
2. [Safety first](#2-safety-first)
3. [Setting up a computer (once)](#3-setting-up-a-computer-once)
4. [What `setup.sh` does, in detail](#4-what-setupsh-does-in-detail)
5. [Starting and stopping the robot](#5-starting-and-stopping-the-robot)
6. [The `franka` command](#6-the-franka-command)
7. [Real robot, simulation and mock](#7-real-robot-simulation-and-mock)
8. [Controllers: what each one does and how to use it](#8-controllers-what-each-one-does-and-how-to-use-it)
9. [Example programs](#9-example-programs)
10. [Writing your own program](#10-writing-your-own-program)
11. [Collecting data](#11-collecting-data)
12. [Topics, services and actions](#12-topics-services-and-actions)
13. [Configuration files](#13-configuration-files)
14. [Troubleshooting](#14-troubleshooting)
15. [What is in this folder](#15-what-is-in-this-folder)
16. [Changes from Debojit's workspace](#16-changes-from-debojits-workspace)

---

## 1. Words you will see

| Word | Meaning |
|---|---|
| **FR3** | Franka Research 3, the robot arm. It has 7 joints, numbered 1 (at the base) to 7 (at the wrist). |
| **Control box** | The grey box the arm is cabled to. Your PC connects to its LAN port. |
| **Desk** | The robot's web page, at `https://192.168.1.11`. Used to unlock the joints, switch on FCI, and shut the robot down. Runs on the robot, not on your PC. |
| **FCI** | Franka Control Interface. Must be switched on in Desk before a program can move the robot. |
| **ROS 2** | The software that connects programs to the robot. We use version **Jazzy** on **Ubuntu 24.04**. |
| **Workspace** | This folder (`iitgn_franka_ws`). It holds the code that runs the robot. |
| **Controller** | A small program inside the robot software that decides how the arm moves: by speed, by position, like a spring, and so on. Only one arm controller is active at a time. |
| **Topic** | A named channel where data is published, for example `/franka/joint_states`. Programs read from and write to topics. |
| **End effector (EE), hand, TCP** | The end of the arm. **Flange** = the metal plate at the wrist. **TCP** (tool centre point) = between the gripper fingers. |
| **Base frame** | The coordinate system all positions use. Origin at the robot's base, **x** forward, **y** to the robot's left, **z** up. Metres. |
| **rad** | Radians, the unit for joint angles. 1 rad ≈ 57.3°, and 0.1 rad ≈ 5.7°. |
| **Ready pose** | The standard starting position: joints `[0, -45°, 0, -135°, 0, 90°, 45°]`. `franka home` goes there. |
| **Real-time kernel** | A version of Linux that runs the 1000-times-per-second control loop on time. Needed for the real robot only. |
| **Gazebo / sim** | A physics simulator. The robot appears on screen and behaves like the real one. |
| **Mock** | A pretend robot with no physics: joints move only when you send speeds. Good for checking code quickly. |

## 2. Safety first

- **Know where the emergency stop is.** It's the red button connected to the Control box. Pressing it
  stops the robot at once. To release it, twist it. You then have to unlock the joints in Desk again.
- **Try every new program in simulation first** (`franka up sim`). The same program runs unchanged on
  the real robot.
- **Keep the workspace clear.** No people, cables or objects inside the arm's reach unless your task needs them.
- **Stay at the robot while it is moving.** Keep one hand near the emergency stop.
- **Start slow.** Use small speeds (≤ 0.2 rad/s, ≤ 2 cm/s) and small distances until you trust the program.
- **Tool mass.** If you mount anything other than the standard Franka Hand, enter its mass in Desk
  (end-effector settings). Otherwise the arm will drift up or down when it's soft.
- The example programs ask you to press **Enter** before they move the real robot.

## 3. Setting up a computer (once)

You need: a PC with **Ubuntu 24.04**, internet, your password (for `sudo`), and about 15 GB of free disk space.

**Step 1. Ubuntu packages and ROS 2** (about 20 min):

```bash
~/iitgn_robotics/common/setup/setup_ubuntu2404.sh
```

This installs ROS 2 Jazzy, Gazebo, ros2_control and developer tools. It also gives your user permission
to run real-time programs and adds ROS to every terminal. Log out and back in when it finishes.

**Step 2. Real-time kernel** (real robot only; skip it on a simulation-only PC). Ubuntu Pro is free for
personal use. Get your token at <https://ubuntu.com/pro/dashboard>, then:

```bash
sudo pro attach <your-token>
sudo pro enable realtime-kernel
sudo reboot
```

Check after the reboot: `uname -v` must contain `PREEMPT_RT`.

**Step 3. The Franka workspace** (20–40 min the first time). Section 4 explains each step.

```bash
~/iitgn_robotics/iitgn_franka_ws/setup.sh
```

**Step 4. The network cable** (once per PC):

1. Plug the Ethernet cable into the **LAN port of the Control box** (not the port on the arm's base)
   and into your PC. Use no switch or hub in between.
2. Find the name of your Ethernet port with `nmcli device`. It's the line whose TYPE is `ethernet`,
   for example `enp3s0`.
3. Give it a fixed address. Replace `enp3s0` with your port's name:
   ```bash
   nmcli con add type ethernet ifname enp3s0 con-name franka \
     ipv4.method manual ipv4.addresses 192.168.1.2/24 ipv6.method disabled
   nmcli con mod franka connection.autoconnect-priority 10
   nmcli con up franka
   ```
4. Test it with `ping -c 3 192.168.1.11`. You should get 3 replies, each well under 1 ms.

There's no gateway on this connection, so Wi-Fi internet keeps working. If you later plug this port
into an ordinary wired network, run `nmcli con up "Wired connection 1"`. To come back, run `nmcli con up franka`.

**Step 5. Check everything.** Open a new terminal and run:

```bash
franka doctor
```

Every line should be `[ok]`. Each `[fix]` line tells you what to do.

## 4. What `setup.sh` does, in detail

`~/iitgn_robotics/iitgn_franka_ws/setup.sh` (or `franka setup`) prepares the workspace. It's safe to
run again at any time. It never deletes your own work, and steps that are already done are skipped.
It runs in four steps:

**Before it starts**, it checks that ROS 2 Jazzy is installed, along with the tools `vcs`, `rosdep`
and `colcon`. If one is missing, it stops and tells you what to install.

**Step 1/4: Download Franka's software (pinned versions).**
The file `franka.repos` lists the exact versions of the software this workspace builds on:

| Package | Version | What it is |
|---|---|---|
| franka_ros2 | v3.6.1 | Franka's official ROS 2 software: robot driver, launch files, example controllers, Gazebo support |
| libfranka | 0.20.5 | Franka's C++ library that talks to the robot 1000 times per second |
| franka_description | 2.9.0 | 3D model of the robot (URDF) |
| ros2_control | pinned commit (jazzy branch) | The framework that runs controllers. Built from source because franka_ros2 v3 needs a newer version than Ubuntu ships. |
| gz_ros2_control | pinned commit | Connects ros2_control to the Gazebo simulator |
| others | pinned | Support packages franka_ros2 depends on (descriptions, a serial library, a gripper driver) |

The command `vcs import` downloads these from GitHub into `src/upstream/`. Repositories that are
already there are left as they are, so a second run won't overwrite anything. `src/upstream/` isn't
stored in our git repo, because it's always re-created from `franka.repos`. "Pinned" means a fixed
version: everyone in the lab gets exactly the same code, and a new Franka release can't break things
without warning.

**Step 2/4: Apply small fixes to the downloaded code.**
Every file in `patches/<repository>/` is applied to that repository with `git apply`. There's one
today: a fix in gz_ros2_control. Without it, Gazebo ignored speed commands after any torque controller
(spring, impedance, joint position) had run. The script checks first whether a patch is already
applied, so running it twice is harmless. If a patch no longer fits (after a version update), it
prints a warning and continues.

**Step 3/4: Install system packages** (asks for your password).
- `rosdep update` refreshes the list that maps package names to Ubuntu packages.
- `rosdep install --from-paths src --ignore-src` reads every `package.xml` in `src/` and installs the
  Ubuntu packages they need with `apt`. Examples: Pinocchio (robot dynamics), Eigen (maths), Gazebo
  plugins, the KDL kinematics library. `zed_wrapper` is skipped: only Franka's camera kit uses it,
  and we don't.
- It also installs three optional extras: `python3-pygame` and `python3-pynput` (keyboard and
  gamepad teleoperation) and `python3-matplotlib` (plotting). If they fail, you get a warning and
  setup continues.

**Step 4/4: Build** (the long part).
- It works out how many compile jobs your PC can run at once from its memory (about 1.5 GB per job),
  so a laptop doesn't run out of RAM and freeze.
- It deletes and rebuilds the small Python package `franka_iitgn_py` (2 seconds). This avoids a
  `colcon` error when files have been renamed.
- `colcon build --packages-up-to franka_iitgn_bringup franka_iitgn_py` compiles everything those two
  packages need: libfranka, ros2_control, franka_ros2, Debojit's controllers and our tools. Settings
  come from `colcon_defaults.yaml`: optimised (Release) build, no tests, symlink install (Python
  changes apply without rebuilding). The results go to `build/` (temporary files), `install/` (what
  actually runs) and `log/` (build logs, useful when something fails).
- It adds one line to your `~/.bashrc`: `source ~/iitgn_robotics/iitgn.sh`. That makes the `franka`
  and `iitgn` commands available in every new terminal. It's added once only.

**What it changes on your PC:** Ubuntu packages (via apt), one line in `~/.bashrc`, and the folders
`src/upstream`, `build`, `install` and `log` inside this workspace. Nothing else.

**When to run it again:** after pulling a change to `franka.repos` or `patches/`, after a failed
build, or on a new PC. After editing IITGN code only, `franka build` is faster.

`common/setup/setup_ubuntu2404.sh` (Section 3, Step 1) is the PC-level script. It sets a UTF-8
locale, adds the ROS 2 apt repository, and installs ROS 2 Jazzy desktop, ros2_control, Gazebo
Harmonic and tools. It also creates the `realtime` group (real-time priority 99, memory locking),
adds ROS to `~/.bashrc`, and stops Ubuntu from offering release upgrades.

## 5. Starting and stopping the robot

See [WI_franka.md](WI_franka.md) for the full checklist. In short:

1. Switch on the Control box and wait about 1 minute.
2. Open `https://192.168.1.11` in a browser. Log in, **unlock the joints**, then **activate FCI**
   from the menu.
3. **Terminal 1:** `franka up`. Leave it running; it's the robot. Stop it with `Ctrl+C`.
4. **Terminal 2:** `iitgn use franka`, then run your program from any folder.
5. When you're done: `Ctrl+C` in both terminals, lock the joints in Desk, and use **Shut down**
   in Desk before switching the power off.

## 6. The `franka` command

Works in every terminal after setup. Run `franka help` for this list.

| Command | What it does |
|---|---|
| `franka up` | Start the real robot. Needs FCI active in Desk. |
| `franka up sim` | Start the Gazebo simulation instead (no robot needed). |
| `franka up mock` | Start a pretend robot with no physics (fast, for checking code). |
| `franka up controller:=spring_controller` | Start with a different controller. Other options: `rviz:=true`, `load_gripper:=false`, `robot_ip:=…`, `headless:=true` (sim without a window). |
| `franka status` | Active controller, joint angles, hand position, external force. |
| `franka list` | All loaded controllers and whether each is active. |
| `franka switch <name>` | Make `<name>` the active arm controller (loads it if needed). |
| `franka home` | Move to the ready pose, then go back to the previous controller. |
| `franka recover` | Clear a robot error (reflex/safety stop) without restarting `franka up`. |
| `franka record [file.csv]` | Save the robot's state to a CSV file. Options: `--seconds 30`, `--rate 100`. |
| `franka bag [name]` | Record all Franka topics at full speed (ROS bag). Stop with `Ctrl+C`. |
| `franka bag2csv <name>` | Convert a recorded bag into CSV files, one per topic. |
| `franka topics` | List the Franka topics that exist right now. |
| `franka rviz` | Show the running robot in RViz (3D viewer). |
| `franka examples` | List the example programs. |
| `franka teleop joint` / `cartesian` | Drive the robot from the keyboard or a gamepad (Debojit's scripts). |
| `franka kill` | Stop every leftover Franka process (after a crash or a closed terminal). |
| `franka doctor` | Check real-time kernel, permissions, network, proxy and robot connection. |
| `franka build` / `franka build all` | Rebuild after editing IITGN code / everything. |
| `franka setup` | Run `setup.sh` (Section 4). |
| `franka cd` | Print the workspace folder: `cd $(franka cd)`. |

And `iitgn use franka` loads the workspace into the current terminal. You need it before running
your own Python programs or `ros2` commands in that terminal.

## 7. Real robot, simulation and mock

| | Real (`franka up`) | Simulation (`franka up sim`) | Mock (`franka up mock`) |
|---|---|---|---|
| Needs the robot | yes | no | no |
| Physics, gravity, contact | real | simulated | none |
| joint_velocity_controller | ✓ | ✓ | ✓ |
| spring, impedance, joint_position, move_to_start | ✓ | ✓ | ✗ |
| cartesian_velocity_controller | ✓ | ✗ | ✗ |
| Gripper | ✓ | ✗ | ✗ |
| Hand pose (`/franka/end_effector_pose`) | ✓ | ✓ | ✓ |
| Franka pose and external force (`franka_robot_state_broadcaster`) | ✓ | ✓ | ✗ |

Topic names and controller names are the same in all three, so a program that works in simulation
works on the real robot without changes. Two differences in simulation:
- The external force reads about 7 N in z at rest, because the hand's weight isn't in the simulated model.
- In Franka's own end-effector frame (`franka_pose`), the "hand" is the flange in simulation but the
  TCP on the real robot. See Section 8.3.

## 8. Controllers: what each one does and how to use it

A controller is how the arm is driven. **Only one arm controller runs at a time.** Switching is safe
while the arm is still:

```bash
franka switch spring_controller        # from a terminal
```
```python
robot.switch_controller('spring_controller')   # from Python
```

`franka up` starts **joint_velocity_controller**. It also loads `spring_controller`,
`impedance_controller` and `move_to_start_controller` (inactive), so switching to them is instant.
On the real robot, `gripper_topic_controller` runs alongside the arm controller.

Each controller below lists: what it does, when to use it, what to send it, and where it works.
Topic names starting with `/franka/` are inside the robot's namespace. Gains and limits are in
`src/franka_iitgn_bringup/config/controllers.yaml` (Section 13).

### 8.1 joint_velocity_controller (default)

**What it does:** you send a speed for each of the 7 joints, and the arm turns its joints at those speeds.
**When to use:** teleoperation, visual servoing, any program that decides a speed every few milliseconds.
**Works in:** real, sim, mock.

| | |
|---|---|
| Send to | `/franka/joint_velocity_controller/commands` |
| Message | `std_msgs/Float64MultiArray`, 7 numbers in rad/s |
| How often | Continuously, at **100 Hz or more**. |
| If you stop sending | After 0.5 s the arm slows to zero on its own. |
| To stop at once | Send an **empty** message (`robot.stop()` does this). |
| Built-in limits | Speed ≤ 2 rad/s, acceleration ≤ 4 rad/s², jerk ≤ 150 rad/s³, plus smoothing of incoming commands. |

```python
robot.send_joint_velocity([0, 0, 0, 0, 0, 0, 0.1])   # in a loop, 100 times per second
robot.stop()
```
From a terminal (runs until `Ctrl+C`, then the arm slows to zero):
```bash
ros2 topic pub -r 100 /franka/joint_velocity_controller/commands std_msgs/msg/Float64MultiArray "{data: [0,0,0,0,0,0,0.1]}"
```
Example program: `02_joint_velocity.py`.

### 8.2 joint_position_controller

**What it does:** you send 7 target joint angles. The arm moves there smoothly in 5 s and holds them.
When switched on, it holds the pose the arm is in.
**When to use:** go to known poses, repeat a list of poses, pick-and-place waypoints.
**Works in:** real, sim.

| | |
|---|---|
| Send to | `/joint_position_command` |
| Message | `sensor_msgs/JointState`, `position` = 7 angles in rad |
| Text commands | `/joint_position_command_config` (`std_msgs/String`), see below |

```python
robot.switch_controller('joint_position_controller')
robot.send_joint_target([0, -0.785, 0, -2.356, 0, 1.571, 0.785])   # the ready pose
```
```bash
ros2 topic pub --once /joint_position_command sensor_msgs/msg/JointState "{position: [0, -0.785, 0, -2.356, 0, 1.571, 0.785]}"
```

Text commands (`robot.config('joint_position_controller', '<text>')`):

| Text | Effect |
|---|---|
| `stop` | Hold where the arm is now. |
| `home` | Go back to the pose where the controller was switched on. |
| `trajectory_duration:3` | Make moves take 3 s instead of 5. |
| `direct_tracking_on` / `direct_tracking_off` | Follow targets directly, without the smooth 5 s move (advanced; send targets continuously). |
| `mode:position_control` | Default: hold the current or last target. |
| `mode:hold_position` | Only damping, no position holding (advanced). |
| `mode:trajectory_tracking` | Move to `target_position` from controllers.yaml (advanced). |
| `mode:sinusoidal_motion` | ⚠ Moves joint 4 back and forth by 0.5 rad continuously. Demo only. |
| `reset_integral` | Reset the controller's integral term. |

Example program: `03_joint_position.py`.

### 8.3 spring_controller (Cartesian impedance)

**What it does:** the hand behaves as if it's held in place by springs. You give a target position in
space; it moves there smoothly (5 s) and holds it. Push the arm and it gives way, then springs back.
**When to use:** contact tasks (insertion, wiping, pressing), safe interaction with people, moving the
hand in straight lines.
**Works in:** real, sim.

| | |
|---|---|
| Send to | `/spring_command` |
| Message | `geometry_msgs/PoseStamped`: position in m, orientation as a quaternion, base frame |
| Also follows | Joint speeds on `/franka/joint_velocity_controller/commands`, so velocity programs work while it's soft. Send at ≥ 40 Hz. |
| Text commands | `/spring_command_config` (`std_msgs/String`) |
| Stiffness | 270 N/m in x/y, 280 N/m in z, 15 Nm/rad for rotation. Lower = softer. |

**Which "hand" frame?** Spring targets use Franka's own end-effector frame. That's the **TCP** on the
real robot (between the fingers, as set in Desk) and the **flange** in simulation. Always build
targets from `robot.franka_pose`, which is in that same frame. Easiest is a relative move:

```python
robot.switch_controller('spring_controller')
robot.spring_move([0.0, 0.0, -0.05])      # 5 cm down from where it is now, same orientation
p = robot.franka_pose.pose                 # current pose in the spring's frame
robot.send_spring_target([p.position.x + 0.02, p.position.y, p.position.z],
                         [p.orientation.x, p.orientation.y, p.orientation.z, p.orientation.w])
```

Text commands (`robot.config('spring_controller', '<text>')`):

| Text | Effect |
|---|---|
| `stop` | Hold the current hand pose. |
| `home` | Go back to the pose where the spring was switched on. |
| `trajectory_duration:3` | Make moves take 3 s. |
| `compliance:0.5` | Stiffness scale in `compliant_motion` mode (0–2). |
| `mode:position_impedance` | Default: hold the current or last target. |
| `mode:compliant_motion` | Very soft; follows where you push it. |
| `mode:trajectory_impedance` | Smooth moves between targets. |

Change stiffness while it runs (example: softer in z):
```bash
ros2 param set /franka/spring_controller cartesian_stiffness "[270.0, 270.0, 100.0, 15.0, 15.0, 15.0]"
```
Example program: `04_spring_cartesian.py`.

### 8.4 impedance_controller (soft joints / hand guiding)

**What it does:** with the IITGN settings (`k_gains` all 0), the arm has no position it tries to hold.
Gravity is compensated and the joints are only damped, so you can **move the arm by hand** and it
stays where you leave it. It also follows joint speeds gently.
**When to use:** teach by demonstration (guide the arm while recording, Section 11), soft
velocity control.
**Works in:** real, and sim (where nobody can push it).

| | |
|---|---|
| Also follows | `/franka/joint_velocity_controller/commands` (same as 8.1) |
| Joint commands | `/impedance_command_joint` (`sensor_msgs/JointState`): positions, velocities, or both |
| Text commands | `/impedance_command_config`: `stop`, `home`, `trajectory_duration:<s>`, `direct_tracking_on/off`, `mode:<position_impedance, trajectory_impedance, sinusoidal_impedance, compliant_motion>`, `compliance:<x>` |
| Pose commands | `/impedance_command` is **not implemented** (no inverse kinematics). Messages there are ignored with a warning. |

To make it hold positions, give it stiffness, for example `k_gains: [200, 200, 200, 200, 50, 50, 20]`
in controllers.yaml. Test that in simulation first.
Example program: `05_impedance_hand_guiding.py`.

### 8.5 cartesian_velocity_controller

**What it does:** you send the hand's speed in space, and the hand moves at that speed.
**When to use:** moving the hand in straight lines at a set speed, servoing in Cartesian space.
**Works in:** real only.

| | |
|---|---|
| Send to | `/franka/cartesian_velocity_command` |
| Message | `geometry_msgs/Twist`: `linear` in m/s, `angular` in rad/s, base frame |
| How often | Continuously, at 100 Hz. **The speed must change smoothly.** A sudden jump makes the robot stop with an error; ramp up and down as in the example. |
| If you stop sending | After 0.1 s the speed ramps to zero by itself (about 0.3 s). |

```python
robot.send_cartesian_velocity([0.0, 0.0, 0.01], [0.0, 0.0, 0.0])   # 1 cm/s up, in a loop
```
Example program: `06_cartesian_velocity.py`.

### 8.6 move_to_start_controller

**What it does:** drives the arm to the ready pose. `franka home` uses it, then switches back.
**Works in:** real, sim. You never send it anything.

### 8.7 gripper_topic_controller (Franka Hand)

**What it does:** opens, closes and grasps with the gripper, using simple text commands.
It runs alongside the arm controller.
**Works in:** real only (it's started automatically by `franka up`).

| | |
|---|---|
| Send to | `/franka/gripper_topic_controller/gripper_command` (`std_msgs/String`) |
| `open` | Open to 8 cm. |
| `close` | Move to 4 cm. This isn't fully closed; to hold an object, use `grasp_force`. |
| `grasp_force:10` | Close and squeeze with 10 N. |
| `smart_grasp:10` | Close slowly until the fingers touch, then squeeze with 10 N. |
| `stop` | Stop the fingers. |
| `force_control_on` / `off` | Hold a target force using an external force sensor (advanced). |
| Status | `/franka/gripper_topic_controller/gripper_status` (text), `…/jaw_width` (m), `/franka/franka_gripper/joint_states` |

```python
robot.gripper.open();  robot.gripper.grasp(10);  print(robot.gripper.width)
```
```bash
ros2 topic pub --once /franka/gripper_topic_controller/gripper_command std_msgs/msg/String "{data: open}"
```
Example program: `07_gripper.py`.

### 8.8 Franka's demo controllers

These come with franka_ros2 and are listed in `controllers.yaml`; start one with `franka switch <name>`.
**Most start moving in a repeating pattern as soon as they're switched on.** Use them in simulation
first, and read their source before using one on the real robot.

| Controller | What it does | Works in |
|---|---|---|
| `gravity_compensation_example_controller` | Arm floats; push it around freely | real, sim |
| `move_to_start_example_controller` | Franka's own "go to ready pose" | real, sim |
| `joint_impedance_example_controller` | Moves some joints back and forth, softly | real, sim |
| `joint_position_example_controller` | Moves joints back and forth by position | real, sim |
| `joint_velocity_example_controller` | Moves joints back and forth by speed | real, sim |
| `cartesian_pose_example_controller` | Moves the hand in a small pattern | real |
| `cartesian_velocity_example_controller` | Moves the hand back and forth by speed | real |
| `cartesian_orientation_example_controller` | Tilts the hand | real |
| `elbow_example_controller`, `cartesian_elbow_example_controller`, `cartesian_pose_elbow_example_controller` | Move the elbow while the hand stays still | real |
| `joint_impedance_with_ik_example_controller` | Moves the hand using inverse kinematics; needs MoveIt, which isn't set up here | – |
| `model_example_controller` | Prints the robot's dynamic model; no motion | real |
| `gripper_example_controller` | Gripper demo | real |

### 8.9 Two extra programs (gripper force feedback)

- `ros2 run iitgn_controllers wrist_torque_publisher --ros-args -r __ns:=/franka` turns the wrist
  torque into a gripper force estimate on `/franka/gripper_topic_controller/force_feedback`.
- `ros2 run iitgn_controllers loadcell_publisher --ros-args -r __ns:=/franka` reads force values
  (one number per line) from the keyboard or from a pipe, and publishes them for `force_control_on`.

## 9. Example programs

They're in `src/franka_iitgn_py/examples/`. List them with `franka examples`.

| File | What it does | Works in |
|---|---|---|
| `01_read_state.py` | Prints joints, hand position and force for 10 s. **No motion.** Start here. | real, sim, mock |
| `02_joint_velocity.py` | Turns the wrist (joint 7) about 20° each way | real, sim, mock |
| `03_joint_position.py` | Moves the base 17° and the elbow a little, then back | real, sim |
| `04_spring_cartesian.py` | Moves the hand 5 cm down and back with the spring controller | real, sim |
| `05_impedance_hand_guiding.py` | Makes the arm soft for 20 s so you can guide it by hand | real (sim runs) |
| `06_cartesian_velocity.py` | Moves the hand 3 cm straight up and back | real |
| `07_gripper.py` | Opens, grasps with 10 N, opens | real |
| `08_record_while_moving.py` | Records a CSV while the wrist moves | real, sim, mock |
| `09_plot_csv.py` | Plots a recorded CSV (joint angles and hand position) into a PNG | no robot needed |

**How to run one:**

```bash
# Terminal 1
franka up sim                 # or franka up (real robot) / franka up mock

# Terminal 2
mkdir -p ~/projects/test && cd ~/projects/test
cp $(franka cd)/src/franka_iitgn_py/examples/01_read_state.py .
iitgn use franka
python3 01_read_state.py
```

Programs that move the arm ask you to press **Enter** first. That prompt is skipped when you run them
without a terminal or with `FRANKA_YES=1`.
Each program ends by switching back to the controller that was active before.

## 10. Writing your own program

Copy an example into a folder of your own (it doesn't have to be inside the workspace), then change it.
A minimal template:

```python
import time
from franka_iitgn_py import Franka, Recorder, confirm

with Franka() as robot:                       # connects; disconnects cleanly at the end
    if not robot.wait_until_ready(10):
        raise SystemExit('Start the robot first: franka up')
    print(robot.mode, robot.active_controller())
    confirm('The robot will move.')
    with Recorder(robot, 'run.csv'):          # optional: record while you work
        for _ in range(200):                  # 2 s at 100 Hz
            robot.send_joint_velocity([0, 0, 0, 0, 0, 0, 0.1])
            time.sleep(0.01)
        robot.stop()
```

**Reading the robot:**

| Python | Meaning | Unit |
|---|---|---|
| `robot.q`, `robot.dq` | Joint angles, joint speeds (7 numbers each) | rad, rad/s |
| `robot.tau` | Measured joint torques | Nm |
| `robot.ee_position`, `robot.ee_pose` | Flange position / pose from the joint angles | m |
| `robot.franka_pose` | Franka's end-effector pose (TCP on the real robot), the spring's frame | m |
| `robot.external_wrench` | Estimated force and torque pushing on the hand: `[Fx, Fy, Fz, Tx, Ty, Tz]` | N, Nm |
| `robot.gripper.width` | Gripper opening | m |
| `robot.snapshot()` | All of the above in one dictionary | |
| `robot.mode` | `'real'`, `'sim'` or `'mock'` | |

**Commanding the robot:**

| Python | Controller it needs |
|---|---|
| `send_joint_velocity(dq7)`, `stop()` | joint_velocity (also followed by spring and impedance) |
| `send_joint_target(q7)` | joint_position |
| `send_spring_target(xyz, quat_xyzw)`, `spring_move(dxyz)` | spring |
| `send_cartesian_velocity(v_xyz, w_xyz)` | cartesian_velocity |
| `config(controller, text)` | spring / impedance / joint_position text commands |
| `gripper.open()`, `.close()`, `.grasp(N)`, `.stop()`, `.command(text)` | gripper_topic_controller |
| `switch_controller(name)`, `active_controller()`, `controllers()`, `home()` | any |

**Other languages:** any program that can publish and subscribe to ROS 2 topics can drive the robot,
including C++ (rclcpp), MATLAB (ROS Toolbox) and the `ros2` command line. Use the topics in
Sections 8 and 12. Remember `iitgn use franka` in that terminal.

## 11. Collecting data

There are three ways. Pick the simplest one that's fast enough for you.

| Method | Best for | Speed | Output |
|---|---|---|---|
| **A. `franka record`** | Quick recordings, no programming | up to ~200 rows/s | one CSV file |
| **B. `Recorder` in your program** | Recording exactly while your program runs | up to ~200 rows/s | one CSV file |
| **C. `franka bag` + `franka bag2csv`** | Everything, at the robot's full 1000 Hz | full rate | ROS bag → one CSV per topic |

**A. From a terminal** (while `franka up` runs in another one):
```bash
franka record --seconds 30 trial1.csv          # 30 s, 100 rows per second
franka record --rate 200 trial2.csv            # until Ctrl+C, 200 rows per second
```
To record a hand-guided demonstration: `franka switch impedance_controller`, start
`franka record demo.csv`, guide the arm, press `Ctrl+C`, then run `franka switch joint_velocity_controller`.

**B. Inside your Python program:**
```python
from franka_iitgn_py import Franka, Recorder
with Franka() as robot, Recorder(robot, 'trial.csv', rate_hz=100):
    ...  # your motion; a row is written every 10 ms
```

**CSV columns (A and B):**

| Column | Meaning | Unit |
|---|---|---|
| `time_s` | Time since the recording started | s |
| `ros_time` | Robot clock of the joint reading (simulation time in Gazebo) | s |
| `q1`…`q7` | Joint angles | rad |
| `dq1`…`dq7` | Joint speeds | rad/s |
| `tau1`…`tau7` | Measured joint torques | Nm |
| `ee_x, ee_y, ee_z, ee_qx, ee_qy, ee_qz, ee_qw` | Flange position and orientation (quaternion), base frame | m |
| `tcp_x … tcp_qw` | Franka's end-effector pose (TCP on the real robot) | m |
| `fx, fy, fz, tx, ty, tz` | External force and torque on the hand, base frame | N, Nm |
| `gripper_width` | Finger opening | m |

Cells are empty when a value doesn't exist in the current mode (for example `tcp_*` and forces in mock).
Plot a file with `python3 09_plot_csv.py trial.csv`, or open it in Excel or LibreOffice.

**C. Full rate, every topic:**
```bash
franka bag trial3                 # records until Ctrl+C into the folder trial3/
franka bag2csv trial3             # writes trial3_csv/<topic>.csv
ros2 bag info trial3              # what is inside, duration, message counts
```
`franka bag` records the topics in the table below. To record every topic, use `franka bag --all`.
Bags use the MCAP format and can also be opened in Foxglove Studio or replayed with `ros2 bag play`.
A bag of the full `robot_state` grows by a few MB per second, so check your free disk space for long
recordings.

**Tips**
- To compare a command with what happened: bags also record the command topics
  (`joint_velocity_controller/commands`, `/spring_command` …).
- Run the real robot on the real-time kernel while recording, or the timing in your data will be uneven.
- Forces (`fx`…`tz`) are *estimated* from joint torques, not measured by a force sensor. Expect a few
  newtons of offset; subtract the reading at rest.

## 12. Topics, services and actions

Rates are for the real robot. In simulation they depend on how fast your PC runs Gazebo.

**Robot state**

| Topic | Message type | Rate | Content | Modes |
|---|---|---|---|---|
| `/franka/franka/joint_states` | `sensor_msgs/JointState` | 1000 Hz | Arm joints: angle, speed, measured torque | all |
| `/franka/joint_states` | `sensor_msgs/JointState` | 200 Hz | Arm and finger joints together (used by RViz) | all |
| `/franka/end_effector_pose` | `geometry_msgs/PoseStamped` | 1000 Hz | Flange pose, computed from joint angles | all |
| `/franka/tool_end_effector_pose` | `geometry_msgs/PoseStamped` | 1000 Hz | Hand TCP pose, computed from joint angles | all |
| `/franka/franka_robot_state_broadcaster/current_pose` | `geometry_msgs/PoseStamped` | 1000 Hz | Franka's end-effector pose (O_T_EE) | real, sim |
| `…/external_wrench_in_base_frame` | `geometry_msgs/WrenchStamped` | 1000 Hz | Estimated external force/torque on the hand, base frame | real, sim |
| `…/external_wrench_in_stiffness_frame` | `geometry_msgs/WrenchStamped` | 1000 Hz | Same, in the hand's frame | real, sim |
| `…/external_joint_torques` | `sensor_msgs/JointState` | 1000 Hz | Estimated external torque per joint | real, sim |
| `…/measured_joint_states` | `sensor_msgs/JointState` | 1000 Hz | Joint states as Franka reports them | real, sim |
| `…/desired_joint_states`, `…/last_desired_pose`, `…/desired_end_effector_twist` | | 1000 Hz | What the controller is asking for | real, sim |
| `…/robot_state` | `franka_msgs/FrankaRobotState` | 1000 Hz | Everything: poses, torques, collision flags, errors, robot mode | real, sim |
| `/franka/franka_gripper/joint_states` | `sensor_msgs/JointState` | 15 Hz | Finger positions (width = sum of both) | real |
| `/franka/gripper_topic_controller/gripper_status`, `…/jaw_width` | `String`, `Float64` | on change | Gripper state | real |
| `/tf`, `/tf_static` | `tf2_msgs/TFMessage` | | Positions of all robot links | all |
| `/franka/robot_description` | `std_msgs/String` | once | The robot model (URDF) | all |

`…` = `/franka/franka_robot_state_broadcaster`. The broadcaster's 1000 Hz convenience topics use
**best-effort** delivery. To read them with `ros2 topic echo`, add `--qos-reliability best_effort`.
`franka record` and `franka bag` handle this automatically.

**Commands** are listed with each controller in Section 8:
`/franka/joint_velocity_controller/commands`, `/joint_position_command`, `/spring_command`,
`/impedance_command_joint`, `/franka/cartesian_velocity_command`, `/franka/gripper_topic_controller/gripper_command`,
and the `…_config` text topics.

**Services and actions** (advanced)

| Name | Type | What for |
|---|---|---|
| `/franka/controller_manager/list_controllers`, `…/switch_controller`, `…/load_controller` | services | What `franka list` / `switch` use |
| `/franka/action_server/error_recovery` | action `franka_msgs/action/ErrorRecovery` | Clear a robot error (`franka recover`) — real |
| `/franka/service_server/set_load` | service | Tell the robot about a tool or payload mass — real |
| `/franka/service_server/set_tcp_frame` | service | Change where the TCP is — real |
| `/franka/service_server/set_full_collision_behavior`, `set_force_torque_collision_behavior` | services | How hard the robot may be pushed before it stops — real |
| `/franka/service_server/set_joint_stiffness`, `set_cartesian_stiffness`, `set_stiffness_frame` | services | Franka's internal impedance settings — real |
| `/franka/franka_gripper/homing`, `move`, `grasp`, `gripper_action` | actions | Direct gripper control — real |

## 13. Configuration files

All in `src/franka_iitgn_bringup/config/`. After editing one, restart `franka up` (no rebuild needed).

| File | What's in it |
|---|---|
| `franka_iitgn.config.yaml` | The robot profile: `robot_ip` (192.168.1.11), `namespace` (franka), `load_gripper`, `default_controller`, `preload_controllers`, `rviz` |
| `controllers.yaml` | Every controller with its gains, limits and topics |
| `gazebo_controllers.yaml` | The few values that differ in simulation |

To change a value for one run only: `franka up robot_ip:=192.168.1.12 rviz:=true`.
For a second robot: copy the profile and run `franka up config:=/path/to/robot2.yaml`.

`env.sh` keeps ROS traffic on this PC (`ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST`), so nobody else on
the lab network can see or command your robot. To work across two PCs, set
`ROS_AUTOMATIC_DISCOVERY_RANGE=SUBNET` and the same `ROS_DOMAIN_ID` on both, before `iitgn use franka`.

## 14. Troubleshooting

| Problem | What to do |
|---|---|
| `franka: command not found` | Open a new terminal. If it still fails, run `setup.sh` (Section 3, Step 3). |
| `ping 192.168.1.11` gets no reply | Robot switched on and booted (1 min)? Cable in the **Control box** LAN port? Run `nmcli con up franka`. `nmcli device` should show `enp…  connected  franka`. |
| Desk is slow or doesn't load | Desk runs on the robot; the real-time kernel doesn't affect it. Check the campus proxy: add `192.168.1.0/24` to "Ignore hosts" in Settings → Network → Proxy (`franka doctor` checks this). Try another browser (Chromium/Chrome) and close other tabs. |
| `franka up` fails: cannot connect, or FCI not active | In Desk: joints unlocked? FCI activated? Then run `franka doctor`. |
| Robot stops with a red error (reflex, collision, limit) | Make the area safe, then run `franka recover` (or acknowledge the error in Desk). If it keeps happening: slower motion, check the tool mass in Desk. |
| `communication_constraints_violation`, robot stops at random | Not on the real-time kernel (`franka doctor`). Use a direct cable with no switch, close heavy programs, run `powerprofilesctl set performance`. |
| "RT diag … spikes / stalls" warnings in terminal 1 | Same as above: the 1 kHz loop is being delayed. |
| "Franka processes from an earlier run are still alive" | `franka kill`, then `franka up` again. |
| `switch ... failed` | Terminal 1 shows the reason. In mock mode, only `joint_velocity_controller` works. |
| Your program finds no robot | Run `iitgn use franka` in that terminal, and check `franka up` is running in another. |
| Build fails | Read the first `error:` in the output. Run `franka setup` again. Logs are in `log/latest_build/`. |
| No graphics or slow Gazebo after enabling the real-time kernel | The NVIDIA driver may not support the real-time kernel. For simulation work, choose the normal kernel at boot (GRUB → Advanced options). |

## 15. What is in this folder

```
iitgn_franka_ws/
├── README_franka.md          this manual
├── WI_franka.md              step-by-step work instruction
├── franka.repos              pinned versions of Franka's software (Section 4)
├── setup.sh                  install + build (Section 4)
├── env.sh                    loads the workspace into a terminal (iitgn use franka)
├── colcon_defaults.yaml      build settings
├── patches/                  small fixes applied to downloaded code
├── tools/franka              the franka command
└── src/
    ├── iitgn_controllers/          Debojit's controllers (C++)
    ├── franka_iitgn_bringup/       launch file (real/sim/mock) and configuration
    ├── franka_kdl_broadcaster/     computes the hand pose from joint angles
    ├── franka_iitgn_py/            Python library, franka CLI, examples, teleop scripts
    │   └── examples/               01_read_state.py … 09_plot_csv.py
    └── upstream/                   downloaded by setup.sh (not in git)
```

## 16. Changes from Debojit's workspace

Kept unchanged: controller names, package names, topic names, gains, and Debojit's control logic,
apart from the fixes below.

- **Namespace** `NS_1` → `franka`. **ROS 2 Humble → Jazzy**, franka_ros2 v3.6.1.
- **One launch file** (`robot.launch.py`, `mode:=real|sim|mock`). The old `example_iitgn.launch.py`
  arguments still work.
- **Safety fixes:**
  - **spring_controller.** After reaching a target, it drove the arm back to the pose where it was
    switched on. It now holds the target. `home` still returns to the switch-on pose.
  - **joint_position_controller.** When switched on, it jumped its target to the ready pose at full
    gain, a violent move if the arm was elsewhere. After reaching a target, it drove back to the ready
    pose. It now holds the current pose, then each target reached.
  - **cartesian_velocity_controller.** It kept moving at the last commanded speed forever if your
    program stopped. It now ramps to zero 0.1 s after commands stop. Also fixed an unsafe data
    sharing between threads.
- **Other fixes:**
  - The `trajectory_duration:` text command of joint_position_controller always failed (parsing error).
  - impedance and spring now treat an empty velocity message as "stop", as joint_velocity_controller does.
  - spring_controller has a `gazebo: true` option, so it runs in simulation.
  - joint_velocity_controller's "RT diag" warning only appears when there's a real timing problem.
  - The hand pose node works on Jazzy (new URDF→KDL converter, checked against Pinocchio).
  - `GripperWidthController` was removed from the plugin list (its source code was missing).
- **Patch to gz_ros2_control** (Gazebo): speed control works again after a torque controller has run.
- **New:** `franka` command, Python library with recorder, nine examples, mock mode with motion,
  robot state broadcaster in simulation, data tools.

Build warnings about `get_value` / `set_value` being deprecated are harmless and are left as they are.
