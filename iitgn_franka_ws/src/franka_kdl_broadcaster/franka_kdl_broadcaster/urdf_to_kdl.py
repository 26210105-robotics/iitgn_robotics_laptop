"""
Build a PyKDL tree from a URDF (urdf_parser_py model).

ROS 2 Jazzy does not ship kdl_parser_py (it was only ported to ROS 2 for Rolling in
2025), so this small, dependency-free replacement provides the one function the FK
node needs: tree_from_urdf_model(robot) -> (ok, kdl.Tree).

Inertias are left at their defaults: they do not affect forward kinematics.
"""

from __future__ import annotations

import PyKDL as kdl

# Older KDL names the fixed joint type "None", newer versions "Fixed".
_FIXED = getattr(kdl.Joint, 'Fixed', None) or getattr(kdl.Joint, 'None')


def _frame(origin) -> kdl.Frame:
    xyz = list(origin.xyz) if origin is not None and origin.xyz is not None else [0.0, 0.0, 0.0]
    rpy = list(origin.rpy) if origin is not None and origin.rpy is not None else [0.0, 0.0, 0.0]
    return kdl.Frame(kdl.Rotation.RPY(*map(float, rpy)), kdl.Vector(*map(float, xyz)))


def _joint(urdf_joint) -> kdl.Joint:
    parent_to_joint = _frame(urdf_joint.origin)
    jtype = urdf_joint.type if hasattr(urdf_joint, 'type') else urdf_joint.joint_type
    if jtype in ('revolute', 'continuous', 'prismatic'):
        axis_vals = urdf_joint.axis if urdf_joint.axis is not None else [1.0, 0.0, 0.0]
        axis = parent_to_joint.M * kdl.Vector(*map(float, axis_vals))
        kind = kdl.Joint.TransAxis if jtype == 'prismatic' else kdl.Joint.RotAxis
        return kdl.Joint(urdf_joint.name, parent_to_joint.p, axis, kind)
    # fixed, floating, planar -> treated as rigid for FK
    return kdl.Joint(urdf_joint.name, _FIXED)


def tree_from_urdf_model(robot):
    """Return (ok, kdl.Tree) for a urdf_parser_py URDF model."""
    root = robot.get_root()
    tree = kdl.Tree(root)

    def add_children(parent):
        for joint_name, child_name in robot.child_map.get(parent, []):
            urdf_joint = robot.joint_map[joint_name]
            segment = kdl.Segment(child_name, _joint(urdf_joint), _frame(urdf_joint.origin),
                                  kdl.RigidBodyInertia())
            if not tree.addSegment(segment, parent):
                return False
            if not add_children(child_name):
                return False
        return True

    return add_children(root), tree
