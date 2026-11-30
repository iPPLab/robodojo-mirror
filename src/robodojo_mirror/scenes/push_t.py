"""Geometry for the opt-in Push-T scene against a vertical mirror."""

from math import cos, isfinite, radians, sin

PUSH_T_YAW_DEG = {"i": 90, "pi_left": 0, "pi_right": 180, "cross": 270}
PUSH_T_GAP_M = 0.001


def push_t_layout(table_center, table_size, block_position, block_local_points, config):
    points = tuple(block_local_points)
    if not points or any(not isfinite(v) for point in points for v in point):
        raise ValueError("Push-T requires a finite, nonempty block mesh")

    tx, ty, tz = table_center
    width, depth, table_thickness = table_size
    x, _, z = block_position
    if not all(isfinite(v) for v in (*table_center, *table_size, *block_position)):
        raise ValueError("Push-T requires finite tabletop dimensions and block position")
    if min(table_size) <= 0:
        raise ValueError("Push-T requires positive tabletop dimensions")
    top = tz + table_thickness / 2
    front_y = ty - 0.01
    half_width = min(width, 1.2) / 2
    if not ty - depth / 2 < front_y < front_y + config.thickness_m <= ty + depth / 2:
        raise ValueError("The Push-T mirror does not fit on the tabletop")

    yaw_deg = PUSH_T_YAW_DEG[config.push_t_placement]
    yaw = radians(yaw_deg)
    c, s = cos(yaw), sin(yaw)
    rotated = [(c * px - s * py, s * px + c * py) for px, py, _ in points]
    new_y = front_y - PUSH_T_GAP_M - max(py for _, py in rotated)
    if any(abs(x + px - tx) > half_width or new_y + py < ty - depth / 2
           for px, py in rotated):
        raise ValueError("The native Push-T block position does not fit beside the mirror")

    panel = {
        "name": "single",
        "seam": [tx - half_width, front_y, top],
        "endpoint": [tx + half_width, front_y, top],
        "center": [tx, front_y + config.thickness_m / 2, top + config.height_m / 2],
        "normal": [0, 1, 0],
        "half_extent": [half_width, config.thickness_m / 2, config.height_m / 2],
        "quaternion_xyzw": [0, 0, 0, 1],
        "clearance_m": PUSH_T_GAP_M,
    }
    placement = {
        "name": config.push_t_placement,
        "yaw_deg": yaw_deg,
        "mirror_gap_m": PUSH_T_GAP_M,
        "block_position": [x, new_y, z],
        "quaternion_wxyz": [cos(yaw / 2), 0, 0, sin(yaw / 2)],
    }
    return panel, placement
