# IITGN Franka workspace (FR3 · ROS 2 Jazzy · Ubuntu 24.04)

| Read this | For |
|---|---|
| **[WI_franka.md](WI_franka.md)** | Step-by-step work instruction: switch on, connect, run a program, record data, shut down |
| **[README_franka.md](README_franka.md)** | Reference manual: setup, what `setup.sh` does, every controller, examples, data collection, topics, troubleshooting |

Two terminals: one runs the robot, one runs your code (from any folder).

```bash
franka up                    # Terminal 1: real robot   (franka up sim = Gazebo, franka up mock = no physics)

iitgn use franka             # Terminal 2
python3 my_program.py
```

```python
from franka_iitgn_py import Franka

with Franka() as robot:
    robot.wait_until_ready()
    print(robot.q, robot.ee_position)                     # joint angles [rad], hand position [m]
    robot.send_joint_velocity([0, 0, 0, 0, 0, 0, 0.1])     # send at 100 Hz while moving
    robot.stop()
```

First time on a new PC: `./setup.sh` (see README_franka.md, Section 3).
