#!/usr/bin/env python3
"""Generate a reproducible Gazebo Harmonic indoor accessibility test world.

Location: SLAM_robot_ws/src/simulation/scripts/generate_indoor_world.py
Run: python3 src/simulation/scripts/generate_indoor_world.py
Uses only Python standard library plus no external 3D mesh downloads.
"""

from pathlib import Path
from math import atan2
import json
import xml.etree.ElementTree as ET

PACKAGE = Path(__file__).resolve().parents[1]
(PACKAGE / "worlds").mkdir(exist_ok=True)
(PACKAGE / "config").mkdir(exist_ok=True)

# World generation - deterministic and self-contained.

SDF = ET.Element("sdf", version="1.9")
world = ET.SubElement(SDF, "world", name="indoor_world")
ET.SubElement(world, "gravity").text = "0 0 -9.81"
for filen, name, extra in [
    ("gz-sim-physics-system", "gz::sim::systems::Physics", {}),
    ("gz-sim-user-commands-system", "gz::sim::systems::UserCommands", {}),
    ("gz-sim-scene-broadcaster-system", "gz::sim::systems::SceneBroadcaster", {}),
    ("gz-sim-sensors-system", "gz::sim::systems::Sensors", {"render_engine": "ogre2"}),
    ("gz-sim-imu-system", "gz::sim::systems::Imu", {}),
]:
    p = ET.SubElement(world, "plugin", filename=filen, name=name)
    for k, v in extra.items():
        ET.SubElement(p, k).text = v
light = ET.SubElement(world, "light", name="sun", type="directional")
ET.SubElement(light, "pose").text = "0 0 15 0 0 0"
ET.SubElement(light, "diffuse").text = "0.85 0.85 0.85 1"
ET.SubElement(light, "specular").text = "0.25 0.25 0.25 1"
ET.SubElement(light, "direction").text = "-0.4 0.3 -0.9"
# Additional omnidirectional interior ceiling lamps (rendered scene no roof)
for i, x in enumerate((-5.5, 0, 5.5)):
    p = ET.SubElement(world, "light", name=f"ceiling_light_{i + 1}", type="point")
    ET.SubElement(p, "pose").text = f"{x} 0 2.35 0 0 0"
    ET.SubElement(p, "diffuse").text = "0.55 0.53 0.50 1"
    atten = ET.SubElement(p, "attenuation")
    for k, v in [
        ("range", "8"),
        ("constant", "0.6"),
        ("linear", "0.08"),
        ("quadratic", "0.015"),
    ]:
        ET.SubElement(atten, k).text = v

COLORS = {
    "wall": (0.76, 0.79, 0.83, 1),
    "white": (0.93, 0.93, 0.90, 1),
    "floor": (0.70, 0.71, 0.68, 1),
    "tile": (0.74, 0.74, 0.72, 1),
    "tile_dark": (0.63, 0.65, 0.65, 1),
    "wood": (0.48, 0.30, 0.18, 1),
    "darkwood": (0.34, 0.20, 0.12, 1),
    "metal": (0.27, 0.31, 0.35, 1),
    "blue": (0.17, 0.42, 0.70, 1),
    "green": (0.17, 0.49, 0.31, 1),
    "orange": (0.85, 0.53, 0.20, 1),
    "rug": (0.32, 0.44, 0.50, 1),
    "red": (0.73, 0.23, 0.21, 1),
    "black": (0.09, 0.10, 0.11, 1),
    "ramp": (0.42, 0.48, 0.53, 1),
    "yellow": (0.95, 0.79, 0.21, 1),
    "cream": (0.87, 0.82, 0.73, 1),
}


def color_str(name):
    return " ".join(f"{x:g}" for x in COLORS.get(name, name))


def pose_str(pos, angles=(0, 0, 0)):
    return " ".join(f"{x:.6f}" for x in (*pos, *angles))


scene_gt = {
    "world": "indoor_world",
    "units": "m",
    "building_outer_size": [18, 14],
    "wall_height": 2.5,
    "door_height": 2.10,
    "corridor_clear_width": 2.25,
    "doors": [],
    "obstacles": [],
    "rooms": [],
    "ground_truth_note": "Door clear widths exclude wall material and include no swinging door leaf; nonstructural trim is visual-only.",
}

building = ET.SubElement(world, "model", name="building")
ET.SubElement(building, "static").text = "true"
link = ET.SubElement(building, "link", name="structure")


def box(
    target,
    name,
    xyz,
    size,
    material="wall",
    angles=(0, 0, 0),
    collision=True,
    visual=True,
):
    # Avoid invalid zero/negative size.
    if min(size) <= 0:
        raise ValueError(f"Invalid box {name} {size}")
    for kind, do in [("collision", collision), ("visual", visual)]:
        if not do:
            continue
        node = ET.SubElement(target, kind, name=f"{name}_{kind}")
        ET.SubElement(node, "pose").text = pose_str(xyz, angles)
        geometry = ET.SubElement(node, "geometry")
        ET.SubElement(ET.SubElement(geometry, "box"), "size").text = " ".join(
            f"{x:.6f}" for x in size
        )
        if kind == "visual":
            mat = ET.SubElement(node, "material")
            ET.SubElement(mat, "ambient").text = color_str(material)
            ET.SubElement(mat, "diffuse").text = color_str(material)


def add_object(name, components, notes=None):
    m = ET.SubElement(world, "model", name=name)
    ET.SubElement(m, "static").text = "true"
    li = ET.SubElement(m, "link", name="body")
    for idx, c in enumerate(components):
        box(li, f"{name}_{idx}", *c)
    scene_gt["obstacles"].append(
        {"name": name, "notes": notes or "", "components": len(components)}
    )


box(link, "floor", (0, 0, -0.075), (18, 14, 0.15), "floor")
# Floor tile patches for realistic visual texture; flush atop the main floor, no collisions.
for ix in range(-9, 9):
    for iy in range(-7, 7):
        if (ix + iy) % 2 == 0:
            box(
                link,
                f"tile_{ix + 9}_{iy + 7}",
                (ix + 0.5, iy + 0.5, 0.001),
                (0.98, 0.98, 0.002),
                "tile",
                collision=False,
            )
# Exterior walls
T = 0.15
H = 2.5
box(link, "outer_west", (-8.925, 0, H / 2), (T, 14, H))
box(link, "outer_east", (8.925, 0, H / 2), (T, 14, H))
box(link, "outer_north", (0, 6.925, H / 2), (17.85, T, H))
box(link, "outer_south", (0, -6.925, H / 2), (17.85, T, H))
# Inner y walls with openings
centers = [-6.75, -2.25, 2.25, 6.75]
room_names_n = ["bedroom", "study", "living_room", "meeting_room"]
room_names_s = ["kitchen", "bathroom_turning", "dining_room", "ramp_lab"]
room_bounds = [(-8.85, -4.5), (-4.5, 0), (0, 4.5), (4.5, 8.85)]
for side, y, widths, names in [
    ("north", 1.20, [0.70, 0.80, 0.90, 1.05], room_names_n),
    ("south", -1.20, [0.75, 0.85, 0.95, 1.10], room_names_s),
]:
    xs = -8.85
    for i, (cx, w, rn) in enumerate(zip(centers, widths, names)):
        gap_left, gap_right = cx - w / 2, cx + w / 2
        if gap_left - xs > 1e-8:
            box(
                link,
                f"{side}_wall_{i}",
                ((xs + gap_left) / 2, y, H / 2),
                (gap_left - xs, T, H),
            )
        # Lintel above opening, 2.10 m clear
        lintel_h = H - 2.10
        box(link, f"{side}_lintel_{i}", (cx, y, 2.10 + lintel_h / 2), (w, T, lintel_h))
        # Painted jamb strips are visual-only and entirely outside clear width.
        for sign in (-1, 1):
            jx = cx + sign * (w / 2 + 0.025)
            box(
                link,
                f"{side}_jamb_{i}_{sign}",
                (jx, y - (0.09 if side == "north" else -0.09), 1.05),
                (0.045, 0.014, 2.1),
                "blue" if i % 2 == 0 else "orange",
                collision=False,
            )
        scene_gt["doors"].append(
            {
                "id": f"D_{side[0].upper()}{i + 1}",
                "room": rn,
                "side": side,
                "center_xy": [cx, y],
                "clear_width_m": w,
                "clear_height_m": 2.1,
                "plane": "y=constant",
            }
        )
        xs = gap_right
    if 8.85 - xs > 1e-8:
        box(link, f"{side}_end_wall", ((xs + 8.85) / 2, y, H / 2), (8.85 - xs, T, H))
# Room dividing walls
for i, x in enumerate((-4.5, 0, 4.5)):
    box(link, f"partition_n_{i}", (x, 4.05, H / 2), (T, 5.70, H))
    box(link, f"partition_s_{i}", (x, -4.05, H / 2), (T, 5.70, H))
for side, names, bounds in [
    ("north", room_names_n, room_bounds),
    ("south", room_names_s, room_bounds),
]:
    for nm, bd in zip(names, bounds):
        scene_gt["rooms"].append(
            {
                "name": nm,
                "x_bounds": list(bd),
                "y_bounds": [1.275, 6.85] if side == "north" else [-6.85, -1.275],
            }
        )
# Wall panels for stereo textured correspondences, visual-only grid features
for side, y, ysign in [("north", 1.2, -1), ("south", -1.2, 1)]:
    for i, cx in enumerate(centers):
        px = cx + 1.23 if i < 3 else cx - 1.23
        # 6*4 alternating colored checker patches (beside, not across, doorway)
        for r in range(4):
            for c in range(6):
                if (r + c) % 2 == 0:
                    box(
                        link,
                        f"panel_{side}_{i}_{r}_{c}",
                        (px - 0.225 + 0.09 * c, y + ysign * 0.083, 1.00 + r * 0.105),
                        (0.086, 0.008, 0.10),
                        "black" if i % 2 == 0 else "blue",
                        collision=False,
                    )
# Small visual baseboard strips on selected walls to create more features
for side, y in [("north", 1.2), ("south", -1.2)]:
    for i, x in enumerate((-5.0, -0.5, 4.0)):
        box(
            link,
            f"baseboard_{side}_{i}",
            (x, y, 0.12),
            (0.5, 0.16, 0.06),
            "darkwood",
            collision=False,
        )

# furniture: all objects with colliders and meaningful color variety
add_object(
    "bed",
    [
        ((-7.2, 4.7, 0.28), (2.15, 1.35, 0.56), "cream"),
        ((-8.08, 4.7, 0.64), (0.18, 1.35, 0.73), "wood"),
    ],
    "bedroom",
)
add_object(
    "bedside_table", [((-5.42, 5.35, 0.30), (0.55, 0.55, 0.60), "wood")], "bedroom"
)
add_object(
    "desk",
    [
        ((-2.40, 4.75, 0.73), (1.45, 0.70, 0.09), "wood"),
        ((-2.95, 4.75, 0.37), (0.09, 0.65, 0.73), "metal"),
        ((-1.85, 4.75, 0.37), (0.09, 0.65, 0.73), "metal"),
    ],
    "study desk",
)
add_object(
    "study_chair",
    [
        ((-2.4, 3.55, 0.25), (0.46, 0.46, 0.5), "blue"),
        ((-2.4, 3.75, 0.70), (0.46, 0.10, 0.75), "blue"),
    ],
    "study chair",
)
add_object(
    "bookshelf", [((-0.55, 5.8, 0.90), (0.48, 0.70, 1.8), "darkwood")], "study shelf"
)
add_object(
    "sofa",
    [
        ((3.10, 5.50, 0.34), (2.00, 0.77, 0.68), "blue"),
        ((3.10, 5.90, 0.69), (2.00, 0.18, 0.78), "blue"),
    ],
    "lounge sofa",
)
add_object(
    "coffee_table", [((2.35, 3.65, 0.24), (1.10, 0.65, 0.48), "wood")], "living room"
)
add_object(
    "conference_table", [((6.7, 4.9, 0.38), (1.65, 1.15, 0.76), "wood")], "meeting"
)
for ii, (cx, cy) in enumerate(((5.6, 4.9), (7.8, 4.9), (6.7, 3.9))):
    add_object(
        f"meeting_chair_{ii}", [((cx, cy, 0.32), (0.48, 0.48, 0.64), "metal")], "chair"
    )
add_object(
    "kitchen_counter",
    [((-7.6, -5.90, 0.45), (2.0, 0.60, 0.9), "cream")],
    "kitchen counter",
)
add_object(
    "kitchen_island", [((-6.15, -3.75, 0.43), (1.25, 0.70, 0.86), "wood")], "kitchen"
)
add_object(
    "sink_counter", [((-3.6, -5.80, 0.42), (1.45, 0.62, 0.84), "white")], "bathroom"
)
add_object("toilet", [((-1.25, -5.45, 0.30), (0.55, 0.68, 0.60), "white")], "bathroom")
# 90-degree constrained corner inside turning room (no room access blocked)
add_object(
    "turning_partition",
    [
        ((-3.35, -3.40, 0.55), (1.7, 0.12, 1.1), "wall"),
        ((-2.50, -4.00, 0.55), (0.12, 1.25, 1.1), "wall"),
    ],
    "turning clearance test, L-shaped obstacle",
)
add_object("dining_table", [((2.1, -4.5, 0.38), (1.6, 1.0, 0.76), "wood")], "dining")
for i, (cx, cy) in enumerate(((2.1, -3.55), (2.1, -5.45), (0.9, -4.5), (3.3, -4.5))):
    add_object(
        f"dining_chair_{i}",
        [((cx, cy, 0.3), (0.46, 0.46, 0.60), "metal")],
        "dining chair",
    )
# Narrow clearance passages along central corridor
add_object(
    "corridor_box_A",
    [((-2.4, 0.72, 0.27), (0.60, 0.50, 0.54), "orange")],
    "corridor obstacle",
)
add_object(
    "corridor_box_B",
    [((3.1, -0.74, 0.36), (0.55, 0.46, 0.72), "blue")],
    "corridor obstacle",
)
# Indoor ramp in south-east room, x rises eastwards
rise = 0.12
length = 1.4
angle = atan2(rise, length)
thick = 0.035
ramp_model = ET.SubElement(world, "model", name="ramp_station")
ET.SubElement(ramp_model, "static").text = "true"
ramp_link = ET.SubElement(ramp_model, "link", name="body")
box(
    ramp_link,
    "incline",
    (5.65, -4.7, rise / 2 - thick / 2),
    (length, 1.20, thick),
    "ramp",
    angles=(0, -angle, 0),
)
# Upper platform x from 6.35 .. 8.2, with height 0.12
box(ramp_link, "landing", (7.275, -4.7, rise / 2), (1.85, 1.2, rise), "ramp")
for idx in range(6):
    # Small colored visual-only anti-slip surface stripes
    x = 5.08 + idx * 0.22
    surface_z = (x - (5.65 - length / 2)) * rise / length + 0.001
    box(
        ramp_link,
        f"ramp_marker_{idx}",
        (x, -4.7, surface_z),
        (0.035, 1.15, 0.003),
        "yellow",
        angles=(0, -angle, 0),
        collision=False,
    )
scene_gt["obstacles"].append(
    {
        "name": "ramp_station",
        "notes": "Slope rise 0.12 m over 1.4 m, approximately 4.9 degrees",
    }
)
# contrasting standardized flat targets: fixed static geometry allows depth estimation validation in a real room.
# Mounted as a board perpendicular to +X in northwest room.
board = ET.SubElement(world, "model", name="depth_target")
ET.SubElement(board, "static").text = "true"
bl = ET.SubElement(board, "link", name="body")
box(bl, "white_target", (-7.95, 3.4, 1.05), (0.02, 0.8, 0.64), "white")
for r in range(4):
    for c in range(5):
        if (r + c) % 2 == 0:
            box(
                bl,
                f"check_{r}_{c}",
                (-7.938, 3.08 + 0.16 * c, 0.81 + 0.16 * r),
                (0.004, 0.155, 0.155),
                "black",
                collision=False,
            )

# Save the World and metadata.
world_path = PACKAGE / "worlds" / "indoor_world.sdf"
ET.indent(SDF, space="  ")
ET.ElementTree(SDF).write(world_path, encoding="utf-8", xml_declaration=True)
(PACKAGE / "config" / "indoor_ground_truth.json").write_text(
    json.dumps(scene_gt, indent=2, ensure_ascii=False), encoding="utf-8"
)
print(f"Generated {world_path} ({world_path.stat().st_size} bytes)")
print(
    f"Ground truth: {len(scene_gt['doors'])} doors, {len(scene_gt['rooms'])} rooms, {len(scene_gt['obstacles'])} obstacles"
)
