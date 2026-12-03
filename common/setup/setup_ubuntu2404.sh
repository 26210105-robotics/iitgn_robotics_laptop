#!/usr/bin/env bash
# =============================================================================
# setup_ubuntu2404.sh - one-time PC setup for IITGN robotics
#   Ubuntu 24.04 + ROS 2 Jazzy + ros2_control + Gazebo Harmonic + RT permissions
#
# Run AFTER the PC is on Ubuntu 24.04, as your normal user (not root):
#     bash setup_ubuntu2404.sh
#
# Safe to re-run: every step checks before it changes anything.
# Takes ~20-40 min depending on internet speed (ROS desktop is a few GB).
# =============================================================================
set -euo pipefail

ROS_DISTRO=jazzy

step() { printf '\n\033[1;34m==> %s\033[0m\n' "$*"; }
ok()   { printf '\033[1;32m    ok: %s\033[0m\n' "$*"; }
die()  { printf '\033[1;31mERROR: %s\033[0m\n' "$*" >&2; exit 1; }

# --- Pre-checks ---------------------------------------------------------------
# shellcheck disable=SC1091
[[ "$(. /etc/os-release && echo "$VERSION_ID")" == "24.04" ]] \
  || die "This script is for Ubuntu 24.04. Run 'lsb_release -a' to check your version."
[[ $EUID -ne 0 ]] || die "Run as your normal user, not with sudo. The script asks for sudo when needed."
sudo -v   # ask for the password once at the start

# --- 1. Locale ----------------------------------------------------------------
step "1/8 Locale (UTF-8)"
sudo apt-get update
sudo apt-get install -y locales
sudo locale-gen en_US en_US.UTF-8
sudo update-locale LC_ALL=en_US.UTF-8 LANG=en_US.UTF-8
export LANG=en_US.UTF-8
ok "locale set"

# --- 2. ROS 2 apt repository --------------------------------------------------
step "2/8 ROS 2 apt repository"
sudo apt-get install -y software-properties-common curl
sudo add-apt-repository -y universe
if dpkg -s ros2-apt-source >/dev/null 2>&1; then
  ok "ros2-apt-source already installed"
else
  ROS_APT_SOURCE_VERSION=$(curl -s https://api.github.com/repos/ros-infrastructure/ros-apt-source/releases/latest \
    | grep -F '"tag_name"' | awk -F'"' '{print $4}')
  [[ -n "$ROS_APT_SOURCE_VERSION" ]] \
    || die "Could not read the ros-apt-source version from GitHub (rate limit or no internet). Wait a minute and re-run."
  # shellcheck disable=SC1091
  CODENAME=$(. /etc/os-release && echo "${UBUNTU_CODENAME:-${VERSION_CODENAME}}")
  curl -fL -o /tmp/ros2-apt-source.deb \
    "https://github.com/ros-infrastructure/ros-apt-source/releases/download/${ROS_APT_SOURCE_VERSION}/ros2-apt-source_${ROS_APT_SOURCE_VERSION}.${CODENAME}_all.deb"
  sudo dpkg -i /tmp/ros2-apt-source.deb
  ok "ROS apt source ${ROS_APT_SOURCE_VERSION} installed"
fi
sudo apt-get update
sudo apt-get upgrade -y

# --- 3. ROS 2 Jazzy -----------------------------------------------------------
step "3/8 ROS 2 ${ROS_DISTRO} desktop + developer tools (largest step)"
sudo apt-get install -y "ros-${ROS_DISTRO}-desktop" ros-dev-tools
ok "ROS 2 ${ROS_DISTRO} installed"

# --- 4. Robot-control packages ------------------------------------------------
step "4/8 ros2_control, Gazebo Harmonic, URDF tools"
sudo apt-get install -y \
  "ros-${ROS_DISTRO}-ros2-control" \
  "ros-${ROS_DISTRO}-ros2-controllers" \
  "ros-${ROS_DISTRO}-ros-gz" \
  "ros-${ROS_DISTRO}-gz-ros2-control" \
  "ros-${ROS_DISTRO}-xacro" \
  "ros-${ROS_DISTRO}-joint-state-publisher-gui" \
  "ros-${ROS_DISTRO}-generate-parameter-library" \
  "ros-${ROS_DISTRO}-pinocchio" \
  python3-colcon-mixin
ok "robot-control packages installed"

# --- 5. Everyday tools --------------------------------------------------------
step "5/8 Everyday tools"
sudo apt-get install -y git tmux htop net-tools ethtool python3-pip python3-venv
ok "tools installed"

# --- 6. rosdep + colcon mixins -----------------------------------------------
step "6/8 rosdep and colcon defaults"
if [[ ! -f /etc/ros/rosdep/sources.list.d/20-default.list ]]; then
  sudo rosdep init
fi
rosdep update
if ! colcon mixin list 2>/dev/null | grep -q '^default'; then
  colcon mixin add default https://raw.githubusercontent.com/colcon/colcon-mixin-repository/master/index.yaml
fi
colcon mixin update default
ok "rosdep and colcon ready"

# --- 7. Real-time permissions (needed to control the Franka) ------------------
step "7/8 Real-time permissions for user '${USER}'"
getent group realtime >/dev/null || sudo groupadd realtime
sudo usermod -a -G realtime "$USER"
sudo tee /etc/security/limits.d/99-realtime.conf >/dev/null <<'EOF'
# Allow members of the 'realtime' group to run real-time control loops (Franka/libfranka)
@realtime soft rtprio 99
@realtime soft priority 99
@realtime soft memlock 102400
@realtime hard rtprio 99
@realtime hard priority 99
@realtime hard memlock 102400
EOF
ok "user '${USER}' added to 'realtime' group (takes effect after log out / log in)"

# --- 8. Shell setup + stay on 24.04 ------------------------------------------
step "8/8 Shell setup"
LINE="source /opt/ros/${ROS_DISTRO}/setup.bash"
if grep -qxF "$LINE" ~/.bashrc; then
  ok "$HOME/.bashrc already sources ROS"
else
  printf '\n# ROS 2 %s\n%s\n' "$ROS_DISTRO" "$LINE" >> ~/.bashrc
  ok "added ROS to $HOME/.bashrc"
fi
# Ubuntu would otherwise offer an upgrade to 26.04, which ROS 2 Jazzy does not support.
if [[ -f /etc/update-manager/release-upgrades ]]; then
  sudo sed -i 's/^Prompt=.*/Prompt=never/' /etc/update-manager/release-upgrades
  ok "release-upgrade prompts turned off (stays on 24.04)"
fi

cat <<EOF

=============================================================================
 Done. Next:
   1. Log out and log back in (for the realtime group).
   2. Install the real-time kernel (only on the PC that connects to the Franka):
        sudo pro attach <YOUR_FREE_TOKEN>      # token from ubuntu.com/pro
        sudo pro enable realtime-kernel
        sudo reboot
   3. Check:  uname -v        -> contains PREEMPT_RT
              ulimit -r       -> 99
              ros2 run demo_nodes_cpp talker
=============================================================================
EOF
