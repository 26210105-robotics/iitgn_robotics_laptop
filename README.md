# IITGN Robotics workspaces

Ready-to-use ROS 2 workspaces for the IITGN lab robots. Each robot gets one folder and one command.

| Workspace | Robot | Command | Status |
|---|---|---|---|
| [`iitgn_franka_ws`](iitgn_franka_ws/README.md) | Franka FR3 | `franka` | ready: [work instruction](iitgn_franka_ws/WI_franka.md), [manual](iitgn_franka_ws/README_franka.md) |
| `iitgn_heal_ws` | Addverb Heal | `heal` | planned |
| `iitgn_dual_arm_ws` | dual arm | `dualarm` | planned |

Everything targets **Ubuntu 24.04 + ROS 2 Jazzy** (supported until May 2029).

## Quick start (new PC)

```bash
git clone <this repo> ~/iitgn_robotics
~/iitgn_robotics/common/setup/setup_ubuntu2404.sh      # Ubuntu + ROS 2, once per PC
~/iitgn_robotics/iitgn_franka_ws/setup.sh              # one robot workspace
# open a new terminal
franka doctor
franka up sim
```

## How it works

- `iitgn.sh` is sourced from `~/.bashrc` and puts every robot command (`franka`, …) on your PATH.
- `iitgn use <robot>` loads that workspace into the current shell, for your own code.
- `iitgn list` shows the workspaces and whether they're built.
- Each workspace pins its upstream code in a `*.repos` file. `setup.sh` fetches it into
  `src/upstream/`, which isn't committed, so this repo only contains IITGN's own code.

```
iitgn_robotics/
├── iitgn.sh                    iitgn command, PATH, tab completion
├── common/setup/               PC setup (Ubuntu 24.04, ROS 2 Jazzy, real-time permissions)
└── iitgn_franka_ws/            Franka FR3. See its README.
```

## Adding a robot workspace

1. Create `iitgn_<robot>_ws/` with `src/`, a pinned `<robot>.repos`, `setup.sh`, `env.sh` and
   `tools/<robot>`. Copy `iitgn_franka_ws` as a template.
2. Keep the same two-terminal pattern: `<robot> up` for the robot, `iitgn use <robot>` for code.
3. `iitgn use <robot>` and PATH setup pick it up automatically from the folder name.
