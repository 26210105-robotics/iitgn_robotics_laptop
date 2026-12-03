# shellcheck shell=bash
# Source this in any terminal that talks to the Franka (or run `iitgn use franka`):
#
#     source ~/iitgn_robotics/iitgn_franka_ws/env.sh
#
# Afterwards `ros2 ...`, `python3 my_script.py` (with `from franka_iitgn_py import Franka`)
# and the `franka` command all work from any folder.

_FRANKA_WS="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

if [ ! -f /opt/ros/jazzy/setup.bash ]; then
    echo "[franka] ROS 2 Jazzy not found - run common/setup/setup_ubuntu2404.sh first." >&2
    # shellcheck disable=SC2317
    return 1 2>/dev/null || exit 1
fi
# shellcheck disable=SC1091
source /opt/ros/jazzy/setup.bash

if [ -f "$_FRANKA_WS/install/setup.bash" ]; then
    # shellcheck disable=SC1091
    source "$_FRANKA_WS/install/setup.bash"
else
    echo "[franka] workspace not built yet - run: franka setup" >&2
fi

# Keep ROS traffic on this PC so two people on the lab network never see each
# other's /franka topics. To talk to another PC, set this to SUBNET (and pick a
# shared ROS_DOMAIN_ID) before sourcing.
export ROS_AUTOMATIC_DISCOVERY_RANGE="${ROS_AUTOMATIC_DISCOVERY_RANGE:-LOCALHOST}"

export FRANKA_WS="$_FRANKA_WS"
export FRANKA_NAMESPACE="${FRANKA_NAMESPACE:-franka}"
case ":$PATH:" in
    *":$_FRANKA_WS/tools:"*) ;;
    *) export PATH="$_FRANKA_WS/tools:$PATH" ;;
esac
unset _FRANKA_WS
