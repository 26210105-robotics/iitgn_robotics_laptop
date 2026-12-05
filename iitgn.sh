# shellcheck shell=bash
# =============================================================================
# iitgn.sh - entry point for all IITGN robot workspaces in this repo.
#
# Add to ~/.bashrc once (each workspace's setup.sh does this for you):
#     source ~/iitgn_robotics/iitgn.sh
#
# Then, in any terminal:
#     franka up / franka status / ...   each robot's command works everywhere
#     iitgn use franka                  load a workspace into THIS shell
#                                       (for your own Python / ROS code)
#     iitgn list                        workspaces in this repo
# =============================================================================

IITGN_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
export IITGN_ROOT

# Put every workspace's command (tools/<robot>) on PATH.
for _iitgn_tools in "$IITGN_ROOT"/iitgn_*_ws/tools; do
    [ -d "$_iitgn_tools" ] || continue
    case ":$PATH:" in
        *":$_iitgn_tools:"*) ;;
        *) PATH="$_iitgn_tools:$PATH" ;;
    esac
done
unset _iitgn_tools
export PATH

_iitgn_workspaces() {
    local d
    for d in "$IITGN_ROOT"/iitgn_*_ws; do
        [ -d "$d" ] || continue
        d="${d##*/iitgn_}"
        echo "${d%_ws}"
    done
}

iitgn() {
    case "${1:-help}" in
        use)
            local ws="$IITGN_ROOT/iitgn_${2:-}_ws"
            if [ -z "${2:-}" ] || [ ! -f "$ws/env.sh" ]; then
                echo "usage: iitgn use <$(_iitgn_workspaces | paste -sd'|')>" >&2
                return 2
            fi
            # shellcheck disable=SC1091
            source "$ws/env.sh" && echo "[iitgn] using ${2} workspace ($ws)"
            ;;
        list)
            local name
            for name in $(_iitgn_workspaces); do
                if [ -f "$IITGN_ROOT/iitgn_${name}_ws/install/setup.bash" ]; then
                    printf '  %-12s built\n' "$name"
                else
                    printf '  %-12s not built  (run: %s setup)\n' "$name" "$name"
                fi
            done
            ;;
        cd)
            cd "$IITGN_ROOT" || return 1
            ;;
        *)
            echo "iitgn use <robot>   load a robot workspace into this shell"
            echo "iitgn list          workspaces in $IITGN_ROOT"
            echo "iitgn cd            go to the repo"
            ;;
    esac
}

# Tab completion
complete -W "use list cd help" iitgn 2>/dev/null
_iitgn_complete_use() {
    if [ "$COMP_CWORD" -eq 2 ] && [ "${COMP_WORDS[1]}" = use ]; then
        mapfile -t COMPREPLY < <(compgen -W "$(_iitgn_workspaces)" -- "${COMP_WORDS[2]}")
    elif [ "$COMP_CWORD" -eq 1 ]; then
        mapfile -t COMPREPLY < <(compgen -W "use list cd help" -- "${COMP_WORDS[1]}")
    fi
}
complete -F _iitgn_complete_use iitgn 2>/dev/null
complete -W "up status list switch home recover record bag bag2csv topics rviz kill teleop examples setup build doctor cd help" franka 2>/dev/null
