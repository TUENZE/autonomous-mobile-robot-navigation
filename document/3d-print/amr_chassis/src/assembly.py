"""Builds every printed part and hardware model once and caches them."""
import FreeCAD as App
import Part
import parts as P
import hardware as H

ACRYLIC = (0.62, 0.80, 0.92)          # laser-cut acrylic parts (Rev F)
PART_COLORS = {
    "chassis_plate": (0.45, 0.68, 0.86), "motor_mount_L": (0.85, 0.45, 0.10), "motor_mount_R": (0.85, 0.45, 0.10),
    "rocker_beam": (0.85, 0.45, 0.10), "rocker_clevis": (0.85, 0.45, 0.10), "deck_plate": ACRYLIC,
    "top_cover": (0.80, 0.88, 0.94), "stereo_camera_bracket": (0.9, 0.3, 0.3),
    "xt60_bracket": (0.85, 0.45, 0.10), "payload_plate": ACRYLIC, "uwb_adapter_plate": (0.5, 0.75, 0.5),
    "battery_guide_rear": (0.85, 0.45, 0.10), "battery_guide_front": (0.85, 0.45, 0.10),
    "battery_end_stop": (0.85, 0.45, 0.10), "cable_clip": (0.9, 0.9, 0.3),
}
for _k in ("panel_front", "panel_rear", "panel_left", "panel_right"):
    PART_COLORS[_k] = (0.86, 0.90, 0.93)
for _k in ("plate_llc", "plate_buck", "plate_ssd", "plate_esp32", "plate_imu"):
    PART_COLORS[_k] = ACRYLIC
for _i in range(1, 5):
    PART_COLORS["mast_post_%d" % _i] = (0.45, 0.45, 0.50)
    PART_COLORS["pillar_%d" % _i] = (0.45, 0.45, 0.50)
    PART_COLORS["payload_spacer_%d" % _i] = (0.45, 0.45, 0.50)
    PART_COLORS["corner_block_%d" % _i] = (0.85, 0.45, 0.10)
ENCLOSURE = ("panel_front", "panel_rear", "panel_left", "panel_right", "corner_block_1", "corner_block_2",
             "corner_block_3", "corner_block_4")

_cache = {}


def as_solid(s):
    """Normalise boolean results: a compound holding exactly one solid -> that Solid."""
    if s.ShapeType == "Solid":
        return s
    if len(s.Solids) == 1:
        return s.Solids[0]
    return s


def com(s):
    if hasattr(s, "CenterOfMass"):
        return s.CenterOfMass
    tot, acc = 0.0, App.Vector(0, 0, 0)
    for so in s.Solids:
        acc = acc + so.CenterOfMass * so.Volume
        tot += so.Volume
    return acc * (1.0 / tot)


def printed():
    if "printed" not in _cache:
        out = {}
        for n, e in P.PARTS.items():
            out[n] = as_solid(e["fn"]())
        _cache["printed"] = out
    return _cache["printed"]


def extras():
    if "extras" not in _cache:
        out = {}
        for reg in (P.OPTIONAL, P.COUPONS):
            for n, e in reg.items():
                out[n] = as_solid(e["fn"]())
        _cache["extras"] = out
    return _cache["extras"]


def hardware():
    if "hw" not in _cache:
        items = H.all_hardware()
        for it in items:
            it["shape"] = as_solid(it["shape"])
        _cache["hw"] = items
    return _cache["hw"]


def registry():
    reg = {}
    for r in (P.PARTS, P.OPTIONAL, P.COUPONS):
        reg.update(r)
    return reg


def proc(name):
    """'FDM' (3D printed) or 'LASER' (laser-cut acrylic)."""
    return registry()[name].get("proc", "FDM")


def fdm_shapes():
    """Every 3D-printed design (robot parts, printed shims, coupons) - the STL set."""
    s = dict(printed())
    s.update(extras())
    return {n: v for n, v in s.items() if proc(n) == "FDM"}


def laser_shapes():
    s = dict(printed())
    s.update(extras())
    return {n: v for n, v in s.items() if proc(n) == "LASER"}


def laser_profile(name):
    """Cached 2D cutting profile of a laser part: face (XY, origin at the bbox corner), thickness, contours for the DXF,
    engrave polylines (same 2D frame), width / height."""
    key = "lp_" + name
    if key not in _cache:
        import laser as L
        e = registry()[name]
        s = laser_shapes()[name]
        f2, t, off, M = L.flat_profile(s, e["axis"])
        # engrave paths are given in robot XY on the top face (z plates only)
        engr = [L.map_points([(x, y, 0.0) for (x, y) in pl], M, off) for pl in P.engrave_paths(name)]
        b = f2.BoundBox
        _cache[key] = dict(face=f2, t=t, contours=L.face_contours(f2), engrave=engr, W=b.XLength, H=b.YLength)
    return _cache[key]


def print_oriented(shape, entry):
    s = shape.copy()
    if entry.get("rot"):
        ax, ang = entry["rot"]
        s.rotate(App.Vector(0, 0, 0), App.Vector(*ax), ang)
    b = s.BoundBox
    s.translate(App.Vector(-(b.XMin + b.XMax) / 2, -(b.YMin + b.YMax) / 2, -b.ZMin))
    return s
