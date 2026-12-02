"""Builds every printed part and hardware model once and caches them."""
import FreeCAD as App
import Part
import parts as P
import hardware as H

PART_COLORS = {
    "chassis_plate": (0.20, 0.45, 0.70), "motor_mount_L": (0.85, 0.45, 0.10), "motor_mount_R": (0.85, 0.45, 0.10),
    "castor_spacer_L": (0.85, 0.45, 0.10), "castor_spacer_R": (0.85, 0.45, 0.10), "deck_plate": (0.30, 0.60, 0.80),
    "enclosure_shell": (0.85, 0.85, 0.88), "top_cover": (0.75, 0.78, 0.82), "stereo_camera_bracket": (0.9, 0.3, 0.3),
    "estop_tower": (0.95, 0.8, 0.1), "uwb_riser": (0.5, 0.75, 0.5), "xt60_bracket": (0.85, 0.45, 0.10),
}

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


def print_oriented(shape, entry):
    s = shape.copy()
    if entry.get("rot"):
        ax, ang = entry["rot"]
        s.rotate(App.Vector(0, 0, 0), App.Vector(*ax), ang)
    b = s.BoundBox
    s.translate(App.Vector(-(b.XMin + b.XMax) / 2, -(b.YMin + b.YMax) / 2, -b.ZMin))
    return s
