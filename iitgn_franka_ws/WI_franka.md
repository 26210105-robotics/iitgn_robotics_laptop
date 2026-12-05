# Work Instruction: Operating the Franka FR3 robot arm

| | |
|---|---|
| **Document** | WI-FR3-001 |
| **Revision** | 1.0 (2026-12-05) |
| **Equipment** | Franka Research 3 (FR3) with Franka Hand, Control box, Ubuntu 24.04 PC |
| **Software** | `iitgn_robotics/iitgn_franka_ws` |
| **Prepared by** | |
| **Approved by** | |

Details behind each step are in **[README_franka.md](README_franka.md)** (the reference manual).

---

## 1. Purpose

How to switch on the Franka robot arm safely, connect a computer, run a program, record data, and
shut down. Written for people who have never used a robot.

## 2. Scope

All users of the IITGN Franka FR3, for experiments, demonstrations and data collection.
Not covered: hardware repair, firmware updates, changing the robot's safety settings in Desk.

## 3. Who may operate the robot

- Anyone who has read Section 4 of this document, **and**
- has been shown the emergency stop by a trained lab member, **and**
- for their first three sessions, works with a trained lab member present.

## 4. Safety rules

| # | Rule |
|---|---|
| S1 | Before every session, **locate the emergency stop** (red button connected to the Control box). Pressing it stops the arm at once. |
| S2 | **Never** put any part of your body inside the arm's reach while a program is running, unless the task is designed for it (for example hand guiding). |
| S3 | **Try every new or changed program in simulation first** (`franka up sim`, Part F). |
| S4 | Keep the table around the robot clear of loose objects, cables and liquids. |
| S5 | Stay at the robot while it can move. Don't leave it running unattended. |
| S6 | Start with slow speeds and short distances. Increase them only after the program behaves as expected. |
| S7 | If anything unexpected happens: **press the emergency stop first**, think afterwards. |
| S8 | If a tool other than the Franka Hand is mounted, its mass must be set in Desk before use. |

## 5. What you need

- The robot PC (or your own PC, prepared once with Part A)
- The Ethernet cable between the PC and the **Control box LAN port**
- The Desk login (ask the lab in-charge)

---

## 6. Procedure

Tick ☐ each step as you go. If the **expected result** doesn't happen, stop and see Section 7.

### Part A: Prepare a PC (once per computer)

Skip this part on the lab's robot PC; it's already prepared.

| Step | Action | Expected result |
|---|---|---|
| ☐ A1 | In a terminal: `~/iitgn_robotics/common/setup/setup_ubuntu2404.sh`, then log out and back in. | Ends with "Done." |
| ☐ A2 | Real-time kernel: `sudo pro attach <token>`, `sudo pro enable realtime-kernel`, `sudo reboot`. (Token from ubuntu.com/pro/dashboard. Needed for the real robot only.) | After the reboot, `uname -v` shows `PREEMPT_RT`. |
| ☐ A3 | `~/iitgn_robotics/iitgn_franka_ws/setup.sh` (20–40 min). | Ends with "Done." |
| ☐ A4 | Connect the Ethernet cable (PC ↔ Control box LAN port). Run `nmcli device` and note the Ethernet port's name (for example `enp3s0`). | The port is listed with TYPE `ethernet`. |
| ☐ A5 | Set the fixed address (replace `enp3s0`):<br>`nmcli con add type ethernet ifname enp3s0 con-name franka ipv4.method manual ipv4.addresses 192.168.1.2/24 ipv6.method disabled`<br>`nmcli con mod franka connection.autoconnect-priority 10` | "Connection 'franka' … successfully added." |
| ☐ A6 | Open a **new** terminal and run `franka doctor`. | All lines `[ok]`. The robot lines turn `[ok]` once the robot is on (Part B). |

### Part B: Switch on the robot

| Step | Action | Expected result |
|---|---|---|
| ☐ B1 | Check the area around the arm is clear (S4) and the emergency stop is released (not pressed). | |
| ☐ B2 | Switch on the Control box (power switch on the box). | Fans start; the lights on the arm start up. |
| ☐ B3 | Wait about 1 minute for the robot to boot. | |
| ☐ B4 | On the PC: `ping -c 3 192.168.1.11` | 3 replies, each under 1 ms. |

### Part C: Unlock the arm and enable control (Desk)

| Step | Action | Expected result |
|---|---|---|
| ☐ C1 | Open a browser at `https://192.168.1.11`. If a certificate warning appears, choose "Advanced" → "Accept the risk / Proceed". | The Desk login page appears. |
| ☐ C2 | Log in with the lab's Desk account. | The Desk main screen appears. |
| ☐ C3 | Click **unlock** for the joints (padlock icon). | You hear the brakes release (clicks). Desk shows the joints unlocked. |
| ☐ C4 | Open the Desk menu (top right) and click **Activate FCI**. | Desk confirms FCI is active (the lights on the arm turn blue). |

### Part D: Start the robot software (Terminal 1)

| Step | Action | Expected result |
|---|---|---|
| ☐ D1 | Open a terminal. Run `franka up`. | Many lines scroll past and stop with no red `[ERROR]` lines. The line `[franka] mode=real …` appears near the top. |
| ☐ D2 | **Leave this terminal open.** It is the robot. Closing it or pressing `Ctrl+C` stops the robot software. | |

To use the simulation instead (no robot needed; do this first for every new program):
run `franka up sim` here and skip Parts B and C. A Gazebo window opens with the arm.

### Part E: Check that everything works (Terminal 2)

| Step | Action | Expected result |
|---|---|---|
| ☐ E1 | Open a second terminal. Run `franka status`. | Shows `arm controller : joint_velocity_controller`, 7 joint angles, the hand position, and the external force. |
| ☐ E2 | Run `franka home`. **The arm moves** to the ready pose (S2, S7). | "reached the ready pose". |

### Part F: Run a program

| Step | Action | Expected result |
|---|---|---|
| ☐ F1 | Make a folder for your work and go into it: `mkdir -p ~/projects/<your_name> && cd ~/projects/<your_name>` | |
| ☐ F2 | Load the workspace into this terminal: `iitgn use franka` | "[iitgn] using franka workspace". |
| ☐ F3 | Copy an example (list them with `franka examples`):<br>`cp $(franka cd)/src/franka_iitgn_py/examples/01_read_state.py .` | The file is in your folder. |
| ☐ F4 | Run it: `python3 01_read_state.py` | Joint angles and position are printed. No motion. |
| ☐ F5 | For a program that moves the arm (for example `02_joint_velocity.py`): first run it with `franka up sim` in Terminal 1, then on the real robot. | In the real run, the program asks you to press **Enter**. Keep a hand near the emergency stop before pressing it. |
| ☐ F6 | To stop a program early: press `Ctrl+C` in its terminal. | The arm slows to a stop within a second. |

### Part G: Record data (optional)

| Step | Action | Expected result |
|---|---|---|
| ☐ G1 | In Terminal 2, in your folder: `franka record --seconds 30 trial1.csv` | "recording 100 rows/s to …/trial1.csv". After 30 s: "saved … rows". |
| ☐ G2 | While it records, do the experiment (run your program in a **third** terminal, or guide the arm by hand after `franka switch impedance_controller`). | |
| ☐ G3 | Check the file: `python3 $(franka cd)/src/franka_iitgn_py/examples/09_plot_csv.py trial1.csv` | A plot `trial1.png` is saved next to the CSV. |
| ☐ G4 | For full-rate data (1000 Hz, all topics): `franka bag trial2`, stop with `Ctrl+C`, then `franka bag2csv trial2`. | A folder `trial2_csv/` with one CSV per topic. |
| ☐ G5 | If you used impedance mode, switch back: `franka switch joint_velocity_controller`. | |

Column meanings: README_franka.md, Section 11.

### Part H: Finish and shut down

| Step | Action | Expected result |
|---|---|---|
| ☐ H1 | Stop your program (`Ctrl+C` in Terminal 2). Optionally run `franka home`. | Arm still. |
| ☐ H2 | Terminal 1: press `Ctrl+C`. | The robot software stops. The prompt returns. |
| ☐ H3 | In Desk: lock the joints (padlock icon). | Brakes click. |
| ☐ H4 | If you're the last user of the day: in the Desk menu choose **Shut down** and wait until Desk says it's safe to switch off. Then switch off the Control box. | Lights off. |
| ☐ H5 | Copy your data off the PC (USB drive or your own git repo). Leave the table clean. | |

---

## 7. If something goes wrong

| Situation | What to do |
|---|---|
| **Danger: unexpected motion, collision, someone in the way** | Press the **emergency stop** at once. Then make the area safe. |
| **After using the emergency stop** | 1) Twist the red button to release it. 2) In Desk, unlock the joints again (C3) and activate FCI (C4). 3) If Terminal 1 ended, run `franka up` again. |
| **Robot stopped by itself with a red error** (for example a collision or a speed limit) | Make the area safe, then in Terminal 2: `franka recover`. Run your program again more slowly. If it repeats, ask the lab in-charge. |
| `ping` gets no reply | Robot on and booted? Cable in the **Control box** LAN port? Run `nmcli con up franka`. |
| Desk is very slow or won't open | Settings → Network → Proxy: add `192.168.1.0/24` to "Ignore hosts". Try another browser. |
| `franka up` says the robot cannot be reached or FCI isn't active | Repeat Part C. Run `franka doctor` and fix each `[fix]` line. |
| `franka up` says old Franka processes are still running | `franka kill`, then `franka up`. |
| Terminal 1 shows "RT diag" warnings, or `communication_constraints_violation` | The PC isn't keeping the 1 kHz timing: check `franka doctor` (real-time kernel), close other heavy programs. |
| A program prints "No robot found" | Is `franka up` running in Terminal 1? Did you run `iitgn use franka` in this terminal? |
| Anything else | Copy the red lines from Terminal 1 and ask the lab in-charge. Don't change Desk safety settings. |

## 8. Quick reference

```
TERMINAL 1 (robot)          TERMINAL 2 (you)
franka up                   franka status          franka home
franka up sim               franka switch <name>   franka recover
franka up mock              franka record x.csv    franka bag <name>
Ctrl+C = stop robot sw      iitgn use franka  ->  python3 my_program.py
                            franka examples        franka doctor
```

| Controller | Use it for | Switch with |
|---|---|---|
| joint_velocity_controller | Speed of each joint (default) | `franka switch joint_velocity_controller` |
| joint_position_controller | Go to joint angles | `franka switch joint_position_controller` |
| spring_controller | Hand held by springs; contact tasks | `franka switch spring_controller` |
| impedance_controller | Soft arm; guide by hand | `franka switch impedance_controller` |
| cartesian_velocity_controller | Speed of the hand in space (real only) | `franka switch cartesian_velocity_controller` |

Robot: `192.168.1.11` · PC: `192.168.1.2` · Desk: `https://192.168.1.11`

## 9. Revision history

| Rev | Date | Change | By |
|---|---|---|---|
| 1.0 | 2026-12-05 | First issue | |
