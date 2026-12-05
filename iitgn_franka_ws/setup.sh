#!/usr/bin/env bash
# =============================================================================
# setup.sh - fetch, install and build the IITGN Franka workspace.
#
#   ./setup.sh            first time, and after pulling changes to franka.repos
#   franka setup          same thing, from anywhere
#
# Safe to re-run. Needs: Ubuntu 24.04 + ROS 2 Jazzy
# (../common/setup/setup_ubuntu2404.sh), internet, sudo for apt packages.
# First run takes about 20-40 min (ros2_control and libfranka build from source).
# =============================================================================
set -eo pipefail

WS="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$WS"

step() { printf '\n\033[1;34m[%s] %s\033[0m\n' "$1" "$2"; }
warn() { printf '\033[1;33mWARNING: %s\033[0m\n' "$*"; }
die()  { printf '\033[1;31mERROR: %s\033[0m\n' "$*" >&2; exit 1; }

[ -f /opt/ros/jazzy/setup.bash ] || die "ROS 2 Jazzy not found. Run ../common/setup/setup_ubuntu2404.sh first."
# shellcheck disable=SC1091
source /opt/ros/jazzy/setup.bash
command -v vcs >/dev/null    || die "vcstool missing: sudo apt install python3-vcstool"
command -v rosdep >/dev/null || die "rosdep missing: sudo apt install python3-rosdep"
command -v colcon >/dev/null || die "colcon missing: sudo apt install python3-colcon-common-extensions"

# -----------------------------------------------------------------------------
step 1/4 "Upstream sources (pinned in franka.repos) -> src/upstream"
mkdir -p src/upstream
# --skip-existing: repos fetched earlier are left alone (so a re-run never
# overwrites local edits). To move to new pins after franka.repos changes:
#   vcs import --recursive --force src/upstream < franka.repos
vcs import --recursive --skip-existing src/upstream < franka.repos

# -----------------------------------------------------------------------------
step 2/4 "Patches (patches/<repo>/*.patch)"
for repo_dir in patches/*/; do
    repo="$(basename "$repo_dir")"
    target="src/upstream/$repo"
    [ -d "$target" ] || { warn "patches for '$repo' but $target is missing"; continue; }
    for patch in "$repo_dir"*.patch; do
        [ -e "$patch" ] || continue
        name="$repo/$(basename "$patch")"
        if git -C "$target" apply --reverse --check "$WS/$patch" 2>/dev/null; then
            echo "  already applied: $name"
        elif git -C "$target" apply --check "$WS/$patch" 2>/dev/null; then
            git -C "$target" apply "$WS/$patch"
            echo "  applied:         $name"
        else
            warn "could not apply $name (upstream changed?) - Gazebo controller switching may misbehave"
        fi
    done
done

# -----------------------------------------------------------------------------
step 3/4 "System dependencies (rosdep, needs sudo)"
rosdep update --rosdistro jazzy >/dev/null || warn "rosdep update failed (offline?) - using cached data"
# zed_wrapper: only needed by Franka's vision kit, which this workspace does not use.
rosdep install --from-paths src --ignore-src --rosdistro jazzy -y -r \
    --skip-keys "zed_wrapper"
# Extras: teleop (keyboard / gamepad) and plotting. Not needed to run the robot.
sudo apt-get install -y python3-pygame python3-pynput python3-matplotlib >/dev/null \
    || warn "python3-pygame / pynput / matplotlib not installed - teleop and plotting examples will not run"

# -----------------------------------------------------------------------------
step 4/4 "Build"
# Keep parallel C++ compiles within the RAM of a laptop (~1.5 GB per job).
mem_gb=$(awk '/MemTotal/ {printf "%d", $2/1024/1024}' /proc/meminfo)
jobs=$(( mem_gb * 2 / 3 )); cores=$(nproc)
(( jobs > cores )) && jobs=$cores
(( jobs < 2 )) && jobs=2
workers=$(( jobs >= 4 ? 2 : 1 ))
export MAKEFLAGS="-j$(( jobs / workers ))"
echo "  ${mem_gb} GB RAM, ${cores} cores -> ${workers} packages at a time, MAKEFLAGS=${MAKEFLAGS}"

# The Python package is rebuilt from scratch (2 s): after files are renamed or
# removed, colcon's symlink install would otherwise fail on the old names.
rm -rf build/franka_iitgn_py install/franka_iitgn_py
colcon build --parallel-workers "$workers" \
    --packages-up-to franka_iitgn_bringup franka_iitgn_py

# Make `franka` / `iitgn` available in every new terminal.
ROOT="$(cd "$WS/.." && pwd)"
if ! grep -qs "iitgn.sh" "$HOME/.bashrc"; then
    printf '\n# IITGN robot workspaces\nsource %s/iitgn.sh\n' "$ROOT" >> "$HOME/.bashrc"
    echo "  added 'source $ROOT/iitgn.sh' to ~/.bashrc"
fi

printf '\n\033[1;32mDone.\033[0m  Open a new terminal, then:\n'
echo "  franka doctor            check RT kernel, network, robot"
echo "  franka up sim            try it in Gazebo"
