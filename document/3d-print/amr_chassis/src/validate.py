"""Independent geometry / engineering validation of the generated CAD.

All checks operate on the generated B-rep solids (and on the re-read STL files),
not on the parameter values alone.  Results -> list of dict(id, name, status, evidence).
"""
import math
import os
import itertools
import FreeCAD as App
import Part
import Mesh
import MeshPart
from params import (HW, D, FDM, LASER, hw, plate_fix_nodes, wheel_axial, pi_to_robot, mdd_holes, castor_centres, cam_lens_y,
                    clevis_bolt_xy, motor_body_z, motor_hole_angles, expansion_zone_boxes, MOTOR_FACE_MFR,
                    motor_mount_bottom_z, castor_shim_stack, shim_combination, grid_nodes_in)
import parts as P
import assembly as A

V = App.Vector
G = 9.81
RESULTS = []


def rec(cid, name, status, evidence):
    RESULTS.append(dict(id=cid, name=name, status=status, evidence=evidence))


# ---------------------------------------------------------------------------
def v01_validity():
    bad = []
    rows = []
    for reg_name, shapes in (("production", A.printed()), ("extra", A.extras())):
        for n, s in shapes.items():
            ok = s.isValid() and len(s.Solids) == 1 and s.isClosed() and s.Volume > 0
            rows.append("%s: valid=%s solids=%d closed=%s vol=%.0f mm3" % (n, s.isValid(), len(s.Solids), s.isClosed(), s.Volume))
            if not ok:
                bad.append(n)
    # Rev F: instances printed from one design must be congruent (same shape after print orientation, up to a rotation
    # about the build axis) - so 4 copies of instance 1 are a valid replacement for the 4 instances
    reg = A.registry()
    ng = 0
    for n, e in reg.items():
        if not e.get("same_as"):
            continue
        ng += 1
        a_ = A.print_oriented(A.printed()[e["same_as"]], reg[e["same_as"]])
        b0 = A.print_oriented(A.printed()[n], e)
        best = 0.0
        for ang in (0, 90, 180, 270):
            b_ = b0.copy()
            b_.rotate(V(0, 0, 0), V(0, 0, 1), ang)
            bb = b_.BoundBox
            b_.translate(V(-(bb.XMin + bb.XMax) / 2, -(bb.YMin + bb.YMax) / 2, -bb.ZMin))
            best = max(best, a_.common(b_).Volume / a_.Volume)
        ok = best > 1 - 1e-6 and abs(a_.Volume - b0.Volume) < 1e-6 * a_.Volume
        rows.append("%s congruent with %s (printed as a copy of it): %s (overlap %.8f)" % (n, e["same_as"], "yes" if ok else "NO", best))
        if not ok:
            bad.append(n)
    rec("V01", "B-rep validity, one closed solid per part; repeated designs congruent", "FAIL" if bad else "PASS",
        ("Invalid: %s; " % bad if bad else "") + "%d parts checked; %d instances proven congruent with the printed design" % (
            len(rows) - ng, ng))
    return rows


# ---------------------------------------------------------------------------
def v02_stl(stl_dir, manifest):
    bad, rows = [], []
    for m in [m for m in manifest if m.get("proc", "FDM") == "FDM"]:
        path = os.path.join(stl_dir, m["file"])
        with open(path, "rb") as f:
            head = f.read(84)
        n_tri = int.from_bytes(head[80:84], "little")
        size_ok = os.path.getsize(path) == 84 + 50 * n_tri
        mesh = Mesh.Mesh(path)
        res = dict(binary=size_ok, solid=mesh.isSolid(), nonmanifold=mesh.hasNonManifolds(),
                   selfint=mesh.hasSelfIntersections(), comps=mesh.countComponents(),
                   invalid_pts=mesh.hasInvalidPoints(), flipped=mesh.hasNonUniformOrientedFacets())
        vol_err = abs(mesh.Volume - m["volume"]) / m["volume"] * 100
        ok = (res["binary"] and res["solid"] and not res["nonmanifold"] and not res["selfint"]
              and res["comps"] == 1 and not res["invalid_pts"] and not res["flipped"] and vol_err < 1.0)
        rows.append("%s: tris=%d binary=%s watertight=%s nonmanifold=%s selfintersect=%s components=%d flipped=%s dV=%.2f%%" % (
            m["file"], n_tri, res["binary"], res["solid"], res["nonmanifold"], res["selfint"], res["comps"], res["flipped"], vol_err))
        if not ok:
            bad.append(m["file"])
    rec("V02", "STL re-read: binary, watertight, manifold, 1 shell, volume match", "FAIL" if bad else "PASS",
        ("Failed: %s; " % bad if bad else "") + "%d STL files re-read from disk" % len(rows))
    return rows


# ---------------------------------------------------------------------------
def v03_bed(manifest):
    bx, by, bz = FDM["bed"]
    bad, rows = [], []
    fdm = [m for m in manifest if m.get("proc", "FDM") == "FDM"]
    for m in fdm:
        dx, dy, dz = m["bbox"]
        a, b = sorted([dx, dy])
        fits = (b <= max(bx, by) and a <= min(bx, by) and dz <= bz)
        rows.append("%s %.1f x %.1f x %.1f %s" % (m["file"], dx, dy, dz, "fits" if fits else "TOO BIG"))
        if not fits:
            bad.append(m["file"])
    big = max(fdm, key=lambda m: max(m["bbox"][:2]))
    rec("V03", "Printed parts fit a standard %.0f x %.0f x %.0f mm bed (no large-format printer)" % FDM["bed"],
        "FAIL" if bad else "PASS",
        ("Too big: %s" % bad) if bad else "all %d printed designs fit; largest %s %.0f x %.0f x %.0f mm" % (
            len(fdm), big["name"], big["bbox"][0], big["bbox"][1], big["bbox"][2]))
    return rows


# ---------------------------------------------------------------------------
def v04_overhang():
    """Analyse each part in its print orientation using the tessellated B-rep faces.
    Down-facing horizontal faces are bridges; their span is the SHORTER side unless the face is a
    thin strip (<= 6 mm), in which case it is a through-slot roof and the span is the LONGER side."""
    rows, warn = [], []
    reg = A.registry()
    shapes = A.fdm_shapes()                                        # Rev F: laser-cut parts are not printed
    lim = math.cos(math.radians(90 - FDM["max_overhang_deg"]))   # nz < -0.7071 -> steeper than 45 deg
    for n, s0 in shapes.items():
        s = A.print_oriented(s0, reg[n])
        steep_area, bridges, bad_bridges, hot = 0.0, 0, [], []
        for f in s.Faces:
            bb = f.BoundBox
            if bb.ZMin < 0.25:
                continue
            if isinstance(f.Surface, Part.Plane):
                nrm = f.normalAt(0, 0)
                if nrm.z < -0.999:
                    a, b = sorted([bb.XLength, bb.YLength])
                    span = b if a <= 6.0 else a
                    bridges += 1
                    if span > FDM["bridge_max"]:
                        bad_bridges.append((round(span, 1), round(bb.Center.x, 1), round(bb.Center.y, 1), round(bb.ZMin, 1)))
                    continue
                continue
        # non-horizontal down-facing area from the outward-oriented mesh (same tessellation as the STL)
        mesh = MeshPart.meshFromShape(Shape=s, LinearDeflection=0.02, AngularDeflection=0.2, Relative=False)
        for fc in mesh.Facets:
            nz = fc.Normal.z
            if -0.999 <= nz < -lim - 0.02:
                pts = fc.Points
                if min(p[2] for p in pts) < 0.25:
                    continue
                steep_area += fc.Area
                hot.append((round(fc.Area, 2), "facet", round(pts[0][0], 1), round(pts[0][1], 1), round(pts[0][2], 1)))
        status = "ok"
        if bad_bridges or steep_area > 60.0:
            status = "check"
            warn.append(n)
        hot.sort(reverse=True)
        rows.append("%s: bridges=%d (span > %.0f mm: %s), overhang area steeper than 45deg = %.0f mm2 %s -> %s" % (
            n, bridges, FDM["bridge_max"], bad_bridges or "none", steep_area,
            ("largest facets: %s" % sorted(hot, reverse=True)[:3]) if hot else "", status))
    rec("V04", "Support-free printing (overhang > 45 deg area, bridge span)", "WARN" if warn else "PASS",
        ("Review: %s" % warn) if warn else "all parts printable without support in the stated orientation")
    return rows


# ---------------------------------------------------------------------------
def comp(name):
    """Component identity: a body, its envelopes and its service zones belong together."""
    n = name
    side = n[-2:] if n[-2:] in ("_L", "_R") else ""
    if side and n.split("_")[0] in ("motor", "wheel", "adapter", "m4"):
        return "drivetrain" + side
    if n.startswith("castor_"):
        return "castor" + side
    if n.startswith("camera_"):
        return "camera" + n[-1]
    for p in ("pi5", "mdd10a", "battery", "xt60"):
        if n == p or n.startswith(p + "_"):
            return p
    return n


def _same_component(a, b):
    return comp(a) == comp(b)


# printed parts that deliberately occupy a hardware packaging envelope
DESIGNED_OVERLAP = {("motor_mount_L", "motor_env_L"), ("motor_mount_R", "motor_env_R")}


def all_solids():
    items = []
    for n, s in A.printed().items():
        items.append(dict(name=n, shape=s, kind="printed"))
    for h in A.hardware():
        items.append(dict(name=h["name"], shape=h["shape"], kind=h["kind"]))
    return items


def v05_interference():
    items = all_solids()
    clashes, rows, checked = [], [], 0
    items = [it for it in items if it["kind"] != "reference"]          # expansion envelopes: checked in V15
    for a, b in itertools.combinations(items, 2):
        if a["kind"] != "printed" and b["kind"] != "printed" and _same_component(a["name"], b["name"]):
            continue
        if (a["name"], b["name"]) in DESIGNED_OVERLAP or (b["name"], a["name"]) in DESIGNED_OVERLAP:
            continue
        ba, bb = a["shape"].BoundBox, b["shape"].BoundBox
        if not ba.intersect(bb):
            continue
        checked += 1
        try:
            v = a["shape"].common(b["shape"]).Volume
        except Exception:
            v = -1
        if v > 0.5 or v < 0:
            clashes.append((a["name"], b["name"], round(v, 1)))
    for c in clashes:
        rows.append("CLASH %s <-> %s : %.1f mm3" % c)
    rec("V05", "Static interference (printed parts, hardware bodies, packaging, rotating & service envelopes)",
        "FAIL" if clashes else "PASS",
        "%d bounding-box-overlapping pairs evaluated with exact B-rep boolean; %d clashes" % (checked, len(clashes)))
    return rows, clashes


# ---------------------------------------------------------------------------
def _get(name):
    for it in all_solids():
        if it["name"] == name:
            return it["shape"]
    raise KeyError(name)


def v06_clearances():
    pairs = [("wheel_rot_L", "motor_mount_L", 3.0), ("wheel_rot_R", "motor_mount_R", 3.0),
             ("wheel_rot_L", "chassis_plate", 3.0), ("wheel_rot_R", "chassis_plate", 3.0),
             ("wheel_rot_L", "panel_left", 3.0), ("wheel_rot_R", "panel_right", 3.0),
             ("castor_swivel_L", "castor_swivel_R", 5.0), ("castor_swivel_L", "motor_mount_L", 3.0),
             ("castor_swivel_L", "wheel_rot_L", 5.0), ("castor_swivel_R", "wheel_rot_R", 5.0),
             ("castor_swivel_L", "battery_guide_front", 3.0), ("castor_swivel_R", "xt60_bracket", 3.0),
             ("castor_swivel_R", "motor_mount_R", 3.0), ("castor_swivel_L", "chassis_plate", 0.0),
             ("stereo_camera_bracket", "panel_front", 1.5), ("stereo_camera_bracket", "corner_block_1", 1.5),
             ("stereo_camera_bracket", "corner_block_2", 1.5),
             ("deck_plate", "panel_left", FDM["mate_clr"]), ("deck_plate", "panel_right", FDM["mate_clr"]),
             ("deck_plate", "panel_front", FDM["mate_clr"]), ("deck_plate", "panel_rear", FDM["mate_clr"]),
             ("deck_plate", "corner_block_1", 0.4), ("deck_plate", "corner_block_4", 0.4),
             ("top_cover", "panel_front", 0.0), ("top_cover", "stereo_camera_bracket", 2.0),
             ("battery_end_stop", "corner_block_3", 1.0), ("battery_guide_rear", "corner_block_4", 1.0),
             ("pi5", "top_cover", 10.0), ("adapter_rot_L", "motor_mount_L", 0.5), ("adapter_rot_R", "motor_mount_R", 0.5),
             ("motor_L", "motor_mount_L", 0.0), ("battery", "chassis_plate", 0.0),
             ("motor_env_L", "motor_env_R", 2.0), ("motor_env_L", "castor_swivel_L", 3.0),
             ("rocker_beam", "chassis_plate", D["rocker_gap"] - 0.01), ("rocker_beam", "rocker_clevis", 0.4),
             ("rocker_beam", "castor_swivel_L", 1.5), ("rocker_clevis", "castor_swivel_L", 1.5),
             ("pivot_bolt", "castor_swivel_L", 1.0), ("rocker_beam", "motor_mount_L", 3.0),
             # Rev F: fastener heads below the chassis (the acrylic plate cannot hide them in counterbores)
             ("rocker_beam", "mdd10a_screws_below", 1.0), ("rocker_beam", "clevis_screws_below", 1.0),
             ("castor_swivel_L", "corner_screws_below", 1.0), ("castor_swivel_L", "mdd10a_screws_below", 1.0),
             ("nuts_under_deck", "mdd10a_terminal_service", 0.0), ("nuts_under_deck", "battery", 2.0)]
    rows, bad = [], []
    for a, b, req in pairs:
        d = _get(a).distToShape(_get(b))[0]
        ok = d >= req - 1e-6
        rows.append("%s <-> %s : min distance %.2f mm (required >= %.1f) %s" % (a, b, d, req, "OK" if ok else "LOW"))
        if not ok:
            bad.append("%s/%s=%.2f" % (a, b, d))
    rec("V06", "Minimum clearances (rotating envelopes, enclosure, cover, cooler intake)", "FAIL" if bad else "PASS",
        ("Low: %s" % bad) if bad else "%d clearance pairs meet their requirement" % len(pairs))
    return rows


# ---------------------------------------------------------------------------
def corridor(p0, d, L, dia):
    return Part.makeCylinder(dia / 2, L, V(*p0), V(*d).normalize())


def v07_access():
    """Tool-access corridors for every fastener type, in the relevant service state."""
    za = D["z_axle"]
    w = wheel_axial()
    F = D["motor_face_y"]
    items = all_solids()
    bodies = [it for it in items if it["kind"] in ("printed", "body")]

    def blocked(cyl, removed, ignore=()):
        hits = []
        for it in bodies:
            if it["name"] in removed or it["name"] in ignore:
                continue
            if not cyl.BoundBox.intersect(it["shape"].BoundBox):
                continue
            if cyl.common(it["shape"]).Volume > 0.05:
                hits.append(it["name"])
        return hits
    cases = []
    r = hw("motor.hole_pcd") / 2
    wheel_off = ["wheel_L", "wheel_R", "adapter_L", "adapter_R", "m4_head_L", "m4_head_R"]
    for i, ad in enumerate(motor_hole_angles()):
        a = math.radians(ad)
        p = (r * math.cos(a), F + D["mm_wall_t"] + 3.0, motor_body_z() + r * math.sin(a))
        cases.append(("motor face screw L%d (hex key, wheel removed)" % i, corridor(p, (0, 1, 0), 60, 5.5), wheel_off, ()))
    for k, ys in (("1", w["set1"]), ("2", w["set2"])):
        cases.append(("adapter set screw %s (1.5 mm key, wheel fitted)" % k,
                      corridor((7.2, ys, za), (1, 0, 0), 50, 3.0), [], ("adapter_L",)))
    cases.append(("wheel M4 retaining screw", corridor((0, w["screw_head"] + 0.1, za), (0, 1, 0), 60, 8.0), [], ()))
    zt = D["z_base_top"]
    upper = ["top_cover", "payload_plate", "uwb_adapter_plate", "nuts_under_payload", "spacers_uwb_adapter_plate"] + \
            ["payload_spacer_%d" % i for i in range(1, 5)]
    deck_off = upper + ["deck_plate", "pi5", "stereo_camera_bracket", "camera_0", "camera_1", "plate_ssd", "plate_esp32",
                        "plate_imu", "battery", "pi5_standoffs", "pi5_screws_below_deck", "nuts_under_deck",
                        "spacers_plate_ssd", "spacers_plate_esp32", "spacers_plate_imu"] + \
               ["mast_post_%d" % i for i in range(1, 5)]
    from params import end_stop_shared_bolts
    for (bx, by) in D["mm_bolts"]:
        for s_ in (1, -1):
            sh = (bx, s_ * by) in end_stop_shared_bolts()
            cases.append(("motor-mount bolt (%.0f,%.0f) from top, deck + battery removed%s" % (
                bx, s_ * by, " (through the end-stop foot)" if sh else ""),
                corridor((bx, s_ * by, zt + 3.6 + (3.0 if sh else 0.0)), (0, 0, 1), 80, 7.0), deck_off, ("motor_mount_bolt_heads",)))
    for (hx, hy) in clevis_bolt_xy():
        cases.append(("rocker-clevis bolt (%.0f,%.0f) from below" % (hx, hy),
                      corridor((hx, hy, D["z_base_bot"] - 5.0 - 3.6), (0, 0, -1), 60, 7.0), [], ("clevis_screws_below",)))
    lx1 = D["clevis_lug_x"][1]
    cases.append(("rocker pivot bolt head (hex key along -X)",
                  corridor((D["castor_x"] - lx1 - 6.2, 0, D["rocker_pivot_z"]), (-1, 0, 0), 60, 6.0), [], ()))
    cases.append(("rocker pivot nut (spanner along +X)",
                  corridor((D["castor_x"] + lx1 + 6.2, 0, D["rocker_pivot_z"]), (1, 0, 0), 40, 8.0), [], ()))
    for (cx, cy) in castor_centres():
        p = hw("castor.hole_pitch") / 2
        for sx in (-1, 1):
            for sy in (-1, 1):
                zc = hw("castor.height") - hw("castor.plate_t")
                cases.append(("castor M5 bolt (%.0f,%.0f) from below" % (cx + sx * p, cy + sy * p),
                              corridor((cx + sx * p, cy + sy * p, zc - 4.0), (0, 0, -1), 25, 9.0), [], ()))
    cover_off = upper
    for i, (px, py) in enumerate(D["pillars"]):
        cases.append(("mast post %d hex-key socket (6 mm key, from above), cover removed" % (i + 1),
                      corridor((px, py, D["z_shell_top"] + 0.2), (0, 0, 1), 80, 9.0), cover_off, ()))
    for (tx, ty) in [(nx, ty) for side in ("rear", "front") for ty in D["batt_tab_y"]
                     for nx in [D["grid_pitch"] * round((D["batt_xc"] + (-1 if side == "rear" else 1) * (hw("battery.w") / 2 + D["batt_clear"])
                                                         - (-1 if side == "rear" else 1) * 10.0) / D["grid_pitch"])]]:
        cases.append(("battery guide screw (%.0f,%.0f), battery + deck removed" % (tx, ty),
                      corridor((tx, ty, zt + 3.2), (0, 0, 1), 36, 6.0), deck_off, ()))
    for n_ in ("plate_llc", "plate_buck"):
        for (hx, hy) in plate_fix_nodes(P.LEVEL1_PLATES[n_]):
            cases.append(("%s screw (%.0f,%.0f), deck removed" % (n_, hx, hy),
                          corridor((hx, hy, zt + D["plate_feet_h"] + D["plate_t"] + 0.2), (0, 0, 1), 30, 6.0), deck_off, ()))
    for n_ in ("plate_ssd", "plate_esp32", "plate_imu"):
        for (hx, hy) in plate_fix_nodes(P.DECK_PLATES[n_]):
            cases.append(("%s screw (%.0f,%.0f), cover removed" % (n_, hx, hy),
                          corridor((hx, hy, D["z_deck_top"] + D["plate_feet_h"] + D["plate_t"] + 0.2), (0, 0, 1), 30, 6.0),
                          cover_off, ()))
    # Rev F: panels -> corner blocks (button heads from outside), corner blocks -> chassis (from below)
    from params import corner_blocks, corner_insert_heights
    import parts as P_
    for cb in corner_blocks():
        for key in ("a", "b"):
            ax, sg = cb[key]
            for z in corner_insert_heights(key):
                if ax == "x":
                    xo = D["x_front"] if sg > 0 else D["x_rear"]
                    p0 = (xo + sg * 2.2, cb["cy"], z)
                else:
                    yo = D["y_half"] * sg
                    p0 = (cb["cx"], yo + sg * 2.2, z)
                cases.append(("panel %s -> corner block %s screw (z %.0f) from outside" % (P_.PANEL_OF_FACE[cb[key]], cb["key"], z),
                              corridor(p0, (sg, 0, 0) if ax == "x" else (0, sg, 0), 50, 7.0), [], ()))
        cases.append(("corner block %s -> chassis screw from below" % cb["key"],
                      corridor((cb["cx"], cb["cy"], D["z_base_bot"] - 2.2), (0, 0, -1), 40, 7.0), [], ()))
    rocker_off = ["rocker_beam", "rocker_clevis", "pivot_bolt", "castor_L", "castor_R", "castor_shims_L", "castor_shims_R",
                  "clevis_screws_below"]
    for (hx, hy) in mdd_holes():
        cases.append(("MDD10A standoff screw (%.1f,%.1f) from below, before the rocker is fitted" % (hx, hy),
                      corridor((hx, hy, D["z_base_bot"] - 2.3), (0, 0, -1), 40, 5.0), rocker_off, ()))
    for (bx, by) in P.cover_screw_xy():
        cases.append(("cover / payload-plate screw (%.1f,%.1f) from above" % (bx, by),
                      corridor((bx, by, P.payload_top_z() + 3.2), (0, 0, 1), 60, 7.0), [], ()))
    for (hx, hy) in P.cam_foot_holes():
        cases.append(("camera-bracket bolt (%.0f,%.0f), cover removed" % (hx, hy),
                      corridor((hx, hy, D["z_deck_top"] + 5.0 + 3.2), (0, 0, 1), 50, 7.0), cover_off, ()))
    for i, yl in enumerate(cam_lens_y()):
        lx, lz = hw("cam.lens")
        for (hx, hy) in hw("cam.holes"):
            y = yl - lx + hx
            z = D["cam_z"] - lz + hy
            xpcb = D["cam_plate_front_x"] - D["cam_plate_t"] - D["cam_standoff_h"] - hw("cam.pcb_t") - 1.6
            cases.append(("camera %d M2 screw (y=%.1f z=%.1f), cover removed" % (i, y, z),
                          corridor((xpcb, y, z), (-1, 0, 0), 40, 3.8), cover_off, ()))
    mx1 = D["mdd_x0"] + hw("mdd10a.pcb_l")
    for ty in (-22.0, -12.0, 0.0, 12.0, 22.0):
        cases.append(("MDD10A terminal screw (y=%.0f) through deck slot, cover removed" % ty,
                      corridor((mx1 - 5.0, ty, zt + D["mdd_standoff_h"] + 1.6 + 13.0), (0, 0, 1), 90, 5.0),
                      cover_off, ("mdd10a",)))
    for (hx, hy) in mdd_holes():
        cases.append(("MDD10A M2.5 screw (%.1f,%.1f), deck removed" % (hx, hy),
                      corridor((hx, hy, zt + D["mdd_standoff_h"] + 1.6 + 0.2), (0, 0, 1), 80, 5.0), deck_off, ()))
    for (hx, hy) in [pi_to_robot(*h) for h in hw("pi5.holes")]:
        cases.append(("Pi 5 M2.5 screw (%.1f,%.1f), cover removed" % (hx, hy),
                      corridor((hx, hy, D["z_deck_top"] + D["pi_standoff_h"] + 1.6 + 0.2), (0, 0, 1), 60, 5.0),
                      cover_off, ()))
    for (hx, hy) in P.xt60_foot_holes():
        cases.append(("XT60 bracket bolt (%.0f,%.0f), deck removed" % (hx, hy),
                      corridor((hx, hy, zt + 5.0 + 0.2), (0, 0, 1), 36, 7.0), deck_off, ()))
    # battery removal sweep (towards -Y through the side opening)
    bat = _get("battery")
    bb = bat.BoundBox
    sweep = Part.makeBox(bb.XLength, 160.0, bb.ZLength, V(bb.XMin, bb.YMin - 160.0 + 0.01, bb.ZMin))
    cases.append(("battery slide-out path (-Y, through enclosure opening)", sweep, [], ("battery",)))
    # XT60 plug insertion space outside the panel
    xc, zc = D["xt60_x"], D["xt60_z"]
    cases.append(("XT60 mating plug + hand space (40 mm outside panel)",
                  Part.makeBox(30, 40, 20, V(xc - 15, -D["y_half"] - 1.6 - D["xt60_nose"] - 40.0, zc - 10)), [], ()))
    rows, bad = [], []
    for name, cyl, removed, ign in cases:
        hits = blocked(cyl, set(removed), ign)
        rows.append("%s: %s" % (name, "clear" if not hits else "BLOCKED by %s" % hits))
        if hits:
            bad.append(name)
    rec("V07", "Fastener / maintenance tool-access corridors", "FAIL" if bad else "PASS",
        ("%d of %d blocked: %s" % (len(bad), len(cases), bad[:6])) if bad else "%d access corridors clear" % len(cases))
    return rows


# ---------------------------------------------------------------------------
def _cyl_faces(shape, radius, axis, tol=0.02):
    out = []
    for f in shape.Faces:
        s = f.Surface
        if isinstance(s, Part.Cylinder) and abs(s.Radius - radius) < tol:
            ax = s.Axis
            if abs(abs(ax.dot(V(*axis))) - 1) < 1e-6:
                c = s.Center
                out.append(c)
    return out


def _uniq(pts, keyf, tol=0.01):
    res = []
    for p in pts:
        k = keyf(p)
        if not any(abs(k[0] - q[0]) < tol and abs(k[1] - q[1]) < tol for q in res):
            res.append(k)
    return res


def v08_patterns():
    rows, bad = [], []
    pr = A.printed()
    # motor face pattern
    c = _uniq(_cyl_faces(pr["motor_mount_L"], FDM["clr_M3"] / 2, (0, 1, 0)), lambda p: (p.x, p.z))
    za = motor_body_z()                       # hole pattern is centred on the gearbox, not on the shaft
    rads = sorted(math.hypot(x, z - za) for (x, z) in c)
    angs = sorted(math.degrees(math.atan2(z - za, x)) % 360 for (x, z) in c)
    gaps = [(angs[(i + 1) % len(angs)] - angs[i]) % 360 for i in range(len(angs))]
    adj = [2 * r_ * math.sin(math.radians(30)) for r_ in rads]
    ok = len(c) == 6 and all(abs(r_ - 15.5) < 0.01 for r_ in rads) and all(abs(g - 60) < 0.01 for g in gaps)
    rows.append("motor_mount_L: %d M3 holes, radii %s, angular gaps %s -> adjacent pitch %.3f mm (MFR 15.5) %s" % (
        len(c), [round(x, 3) for x in rads], [round(g, 2) for g in gaps], adj[0] if adj else 0, "OK" if ok else "MISMATCH"))
    bad += [] if ok else ["motor pattern"]
    # Rev E: conformance with the manufacturer coordinate table (FIT0185_Dimension), both mounts. The motor is installed
    # rotated 180 deg from the drawing's face view (drawing: shaft at +7 above the centre; robot: shaft 7 mm BELOW the
    # gearbox axis), so drawing (u, v) -> robot (x, z - zb) = (-u, -v).
    zb = motor_body_z()
    for mname in ("motor_mount_L", "motor_mount_R"):
        cad = _uniq(_cyl_faces(pr[mname], FDM["clr_M3"] / 2, (0, 1, 0)), lambda p: (p.x, p.z))
        boss = _uniq(_cyl_faces(pr[mname], D["motor_boss_clear_d"] / 2, (0, 1, 0)), lambda p: (p.x, p.z))
        exp = [(-u, zb - v) for (u, v) in MOTOR_FACE_MFR["holes"]]
        dev = [min(math.hypot(ex - cx, ez - cz) for (cx, cz) in cad) for (ex, ez) in exp] if cad else [99.0]
        su, sv = MOTOR_FACE_MFR["shaft"]
        sdev = min(math.hypot(-su - bx, (zb - sv) - bz) for (bx, bz) in boss) if boss else 99.0
        ok = len(cad) == 6 and max(dev) < 0.01 and sdev < 0.01
        rows.append("%s vs MFR coordinate table (6 holes, shaft at (0, 7) in the drawing; installed shaft-down): max hole "
                    "deviation %.4f mm, shaft (boss-clearance axis) deviation %.4f mm %s" % (mname, max(dev), sdev,
                                                                                         "OK" if ok else "MISMATCH"))
        bad += [] if ok else ["%s MFR table" % mname]
    # Pi 5 standoff holes (Rev F: M2.5 clearance in the acrylic deck, standard F-F standoffs)
    c = _uniq(_cyl_faces(pr["deck_plate"], LASER["clr_M25"] / 2, (0, 0, 1)), lambda p: (p.x, p.y))
    xs = sorted(set(round(p[0], 3) for p in c)); ys = sorted(set(round(p[1], 3) for p in c))
    ok = len(c) == 4 and len(xs) == 2 and len(ys) == 2 and abs((ys[1] - ys[0]) - 58) < 0.01 and abs((xs[1] - xs[0]) - 49) < 0.01
    rows.append("deck_plate Pi 5 standoff holes: %d, spacing %.3f x %.3f mm (MFR 58 x 49) %s" % (
        len(c), ys[1] - ys[0] if len(ys) > 1 else 0, xs[1] - xs[0] if len(xs) > 1 else 0, "OK" if ok else "MISMATCH"))
    bad += [] if ok else ["pi pattern"]
    # MDD10A standoff holes (Rev F: M2.5 clearance in the acrylic chassis)
    c = _uniq(_cyl_faces(pr["chassis_plate"], LASER["clr_M25"] / 2, (0, 0, 1)), lambda p: (p.x, p.y))
    xs = sorted(set(round(p[0], 3) for p in c)); ys = sorted(set(round(p[1], 3) for p in c))
    ok = len(c) == 4 and abs((xs[-1] - xs[0]) - 78.74) < 0.01 and abs((ys[-1] - ys[0]) - 55.88) < 0.01
    rows.append("chassis_plate MDD10A standoff holes: %d, spacing %.3f x %.3f mm (MFR 3.100 x 2.200 in) %s" % (
        len(c), xs[-1] - xs[0], ys[-1] - ys[0], "OK" if ok else "MISMATCH"))
    bad += [] if ok else ["mdd pattern"]
    # Rev F: every mating interface between a laser-cut plate and its printed add-on / neighbour must be coaxial
    nal, nbad = interface_alignment(rows)
    bad += nbad
    # camera M2 pilots + baseline from window geometry
    c = _uniq(_cyl_faces(pr["stereo_camera_bracket"], FDM["selftap_M2_d"] / 2, (1, 0, 0)), lambda p: (p.y, p.z))
    left = sorted([p for p in c if p[0] > 0]); right = sorted([p for p in c if p[0] < 0])
    def pitch(ps):
        yy = sorted(set(round(p[0], 3) for p in ps)); zz = sorted(set(round(p[1], 3) for p in ps))
        return yy[-1] - yy[0], zz[-1] - zz[0]
    pl, prr = pitch(left), pitch(right)
    cl = (sum(p[0] for p in left) / 4, sum(p[1] for p in left) / 4)
    crr = (sum(p[0] for p in right) / 4, sum(p[1] for p in right) / 4)
    base = cl[0] - crr[0]
    ok = (len(c) == 8 and all(abs(a - 21) < 0.01 for a in (pl[0], prr[0])) and all(abs(b - 12.5) < 0.01 for b in (pl[1], prr[1]))
          and abs(base - D["cam_baseline"]) < 0.01 and abs(cl[1] - crr[1]) < 0.01)
    rows.append("stereo_camera_bracket: %d M2 pilots, per-camera pitch %s / %s (MFR 21 x 12.5); optical-centre baseline from hole "
                "pattern = %.3f mm (target 120.000); vertical offset L-R = %.3f mm %s" % (
                    len(c), [round(x, 3) for x in pl], [round(x, 3) for x in prr], base, cl[1] - crr[1], "OK" if ok else "MISMATCH"))
    bad += [] if ok else ["camera pattern"]
    # front face planarity / parallel optical axes: both windows cut in one planar face
    ff = [f for f in pr["stereo_camera_bracket"].Faces if isinstance(f.Surface, Part.Plane)
          and abs(f.BoundBox.XMin - D["cam_plate_front_x"]) < 1e-6 and abs(f.BoundBox.XMax - D["cam_plate_front_x"]) < 1e-6]
    rows.append("stereo_camera_bracket front datum: %d planar face(s) at X=%.2f carrying both cameras -> optical axes parallel by construction"
                % (len(ff), D["cam_plate_front_x"]))
    # castor pattern: diagonal slots; check that the MFR 41 x 41 pattern lies inside the slot range
    a_, b_ = D["castor_pitch_range"]
    p41 = hw("castor.hole_pitch")
    ok = a_ <= p41 <= b_
    rows.append("rocker_beam / C2: diagonal castor slots accept square patterns %.0f-%.0f mm; MFR W0960 pattern %.0f x %.0f mm "
                "(%s) -> %s" % (a_, b_, p41, p41, HW["castor"]["hole_pitch"].status, "inside the range" if ok else "OUTSIDE"))
    bad += [] if ok else ["castor pattern"]
    rec("V08", "Hole patterns vs. datasheets; mating holes coaxial across parts (Rev F)", "FAIL" if bad else "PASS",
        ("Mismatch: %s" % bad) if bad else "motor 6xM3 PCD31 = MFR coordinate table (both mounts, < 0.01 mm), castor 41x41 "
        "in slot range, Pi 5 58x49, MDD10A 78.74x55.88, CM3 21x12.5, baseline 120.000 mm; %d mating hole axes coaxial "
        "(< 0.01 mm) between plates, add-ons and brackets" % nal)
    return rows


def _hole_axes(shape, axis):
    """Axis positions (2 coordinates across the axis) of every concave cylindrical face parallel to `axis`."""
    ax = {"x": V(1, 0, 0), "y": V(0, 1, 0), "z": V(0, 0, 1)}[axis]
    pts = []
    for f in shape.Faces:
        s = f.Surface
        if not isinstance(s, Part.Cylinder) or abs(abs(s.Axis.dot(ax)) - 1) > 1e-6:
            continue
        u, v = f.ParameterRange[0], f.ParameterRange[2]
        p, n = f.valueAt(u, v), f.normalAt(u, v)
        rel = p - s.Center
        radial = rel - ax * rel.dot(ax)
        if n.dot(radial) >= 0:
            continue
        c = s.Center
        pts.append({"x": (c.y, c.z), "y": (c.x, c.z), "z": (c.x, c.y)}[axis])
    return pts


def interface_alignment(rows):
    """Rev F: the laser-cut plates and the printed add-ons are separate parts; every screw axis that crosses two or more of
    them must exist in each part at the same position."""
    import parts as P_
    from params import corner_blocks, corner_insert_heights
    pr = A.printed()
    cache = {}

    def has(name, axis, a, b):
        k = (name, axis)
        if k not in cache:
            cache[k] = _hole_axes(pr[name], axis)
        return any(abs(a - p) < 0.01 and abs(b - q) < 0.01 for (p, q) in cache[k])
    checks = []
    for i, (x, y) in enumerate(D["pillars"]):
        checks.append(("pillar %d stack" % (i + 1), "z", x, y, ["chassis_plate", "pillar_%d" % (i + 1), "deck_plate",
                                                              "mast_post_%d" % (i + 1), "top_cover", "payload_spacer_%d" % (i + 1),
                                                              "payload_plate"]))
    for (bx, by) in D["mm_bolts"]:
        for s_, side in ((1, "L"), (-1, "R")):
            checks.append(("motor-mount bolt", "z", bx, s_ * by, ["chassis_plate", "motor_mount_" + side]))
    for (x, y) in clevis_bolt_xy():
        checks.append(("clevis bolt", "z", x, y, ["chassis_plate", "rocker_clevis"]))
    for (x, y) in P_.xt60_foot_holes():
        checks.append(("XT60 bracket foot", "z", x, y, ["chassis_plate", "xt60_bracket"]))
    for (x, y) in P_.cam_foot_holes():
        checks.append(("camera bracket foot", "z", x, y, ["deck_plate", "stereo_camera_bracket"]))
    for i, cb in enumerate(corner_blocks()):
        blk = "corner_block_%d" % (i + 1)
        checks.append(("corner block %s bottom" % cb["key"], "z", cb["cx"], cb["cy"], ["chassis_plate", blk]))
        for key in ("a", "b"):
            ax, sg = cb[key]
            for z in corner_insert_heights(key):
                u = cb["cy"] if ax == "x" else cb["cx"]
                checks.append(("corner block %s face %s" % (cb["key"], key), ax, u, z, ["panel_" + P_.PANEL_OF_FACE[cb[key]], blk]))
    for name, zone in list(P_.LEVEL1_PLATES.items()) + list(P_.DECK_PLATES.items()) + [("uwb_adapter_plate", P_.uwb_zone())]:
        base = "chassis_plate" if name in P_.LEVEL1_PLATES else ("deck_plate" if name in P_.DECK_PLATES else "payload_plate")
        fix, _rest = P_.plate_fix_rest(name, zone)
        for (x, y) in fix:
            checks.append(("%s fixing node" % name, "z", x, y, [name, base]))
    for side in ("rear", "front"):
        sg = -1 if side == "rear" else 1
        xin = D["batt_xc"] + sg * (hw("battery.w") / 2 + D["batt_clear"])
        nx = D["grid_pitch"] * round((xin - sg * 10.0) / D["grid_pitch"])
        for ty in D["batt_tab_y"]:
            checks.append(("battery guide %s node" % side, "z", nx, ty, ["chassis_plate"]))
    from params import end_stop_nodes, end_stop_shared_bolts
    for (nx, ny) in end_stop_nodes():
        checks.append(("battery end stop node", "z", nx, ny, ["chassis_plate"]))
    for (bx, by) in end_stop_shared_bolts():
        checks.append(("end stop / motor-mount shared bolt", "z", bx, by, ["chassis_plate", "motor_mount_L"]))
    n, bad = 0, []
    for (bx, by) in end_stop_shared_bolts():                          # the bolt must pass freely through the end-stop fork
        n += 1
        pin = Part.makeCylinder(1.5, 40.0, V(bx, by, D["z_base_top"] - 5.0), V(0, 0, 1))
        if pr["battery_end_stop"].common(pin).Volume > 1e-6:
            bad.append("shared bolt (%.0f, %.0f) blocked by the end-stop foot" % (bx, by))
    for label, ax, a, b, names in checks:
        miss = [nm for nm in names if not has(nm, ax, a, b)]
        n += 1
        if miss:
            bad.append("%s at (%.1f, %.1f): missing in %s" % (label, a, b, miss))
    rows.append("Rev F interface alignment: %d mating axes checked across plates / add-ons / brackets, %d missing%s" % (
        n, len(bad), (": " + "; ".join(bad[:6])) if bad else ""))
    return n, (["interface alignment"] if bad else [])


# ---------------------------------------------------------------------------
def v09_drivetrain():
    """Drive-train axial stack-up with the MFR tolerances (Rev E), screw engagement, boss clearance, castor levelling."""
    w = wheel_axial()
    rows, bad = [], []
    F, wt = w["face"], D["mm_wall_t"]
    T = hw("motor.shaft_plus_boss_tol")
    bt = hw("motor.boss_h_tol")
    fl_tol = 0.2                                               # D-flat length: no tolerance on the drawing (ISO 2768-m assumed)
    rows.append("Motor face Y=%.1f; mount wall outer face %.1f; boss top %.1f (+-%.1f); shaft tip %.1f (+-%.1f); adapter %.1f..%.1f; "
                "wheel %.1f..%.1f (centre %.2f); M4 head to %.1f" % (F, F + wt, w["boss_top"], bt, w["shaft_tip"], T, w["adapter0"],
                                                                      w["adapter1"], w["wheel_in"], w["wheel_out"], w["wheel_c"], w["screw_head"]))
    # 1. adapter clear of the stationary boss and of the mount wall (worst case: tallest boss)
    g_boss = w["adapter0"] - (w["boss_top"] + bt)
    g_wall = w["adapter0"] - (F + wt)
    ok = g_boss >= hw("adapter.gap_to_boss") and g_wall >= 1.0
    rows.append("Adapter to boss top >= %.1f mm worst case (boss 5.8 + 0.3): %.2f mm; adapter to mount wall %.1f mm (feeler at "
                "assembly) %s" % (hw("adapter.gap_to_boss"), g_boss, g_wall, "OK" if ok else "FAIL"))
    bad += [] if ok else ["adapter gap"]
    # 2. both set screws on the 12 mm D-flat (flat measured back from the tip), full tolerance range
    r_ss = 1.5                                                 # M3 set screw: whole thread diameter must sit on the flat
    flat0_max = w["flat0"] + T + fl_tol                        # longest shaft + shortest flat -> flat starts furthest out
    tip_min = w["shaft_tip"] - T
    m1 = w["set1"] - r_ss - flat0_max
    m2 = tip_min - (w["set2"] + r_ss)
    ok = m1 >= 0.5 and m2 >= 0.5                               # whole M3 diameter on the flat + 0.5 mm, worst case
    rows.append("D-flat (MFR 12.0 from the tip) spans Y %.2f..%.2f nominal, worst-case start %.2f; set screws at Y %.2f / %.2f "
                "(Pololu MFR 2.75 / 7.25 from the adapter end): margin to the flat start %.2f mm, to the shaft tip %.2f mm "
                "(after the 1.5 mm screw radius; required >= 0.5) %s" % (w["flat0"], w["shaft_tip"], flat0_max, w["set1"], w["set2"], m1, m2,
                                                         "OK" if ok else "FAIL - set screw off the flat"))
    bad += [] if ok else ["set screw on flat"]
    rev_d = F + 5.5 + 1.0 + hw("adapter.setscrew_1")           # Rev D position (adapter 1 mm off a 5.5 mm boss)
    rows.append("  (Rev D adapter position put set screw 1 at Y %.2f: %.2f mm inside the nominal flat start, %.2f mm worst case "
                "-> corrected in Rev E)" % (rev_d, rev_d - w["flat0"], rev_d - r_ss - flat0_max))
    # 3. shaft engagement in the adapter bore
    e_min, e_max = tip_min - w["adapter0"], w["shaft_tip"] + T - w["adapter0"]
    d6 = hw("motor.shaft_d")
    ok = w["shaft_engage"] >= 2 * d6 - 1e-6 and e_min >= 1.75 * d6 and e_max <= hw("adapter.bore_depth")
    rows.append("Shaft engagement in the adapter %.1f mm nominal (%.1f..%.1f; design rule nominal >= 2 x shaft dia = %.0f, worst "
                "case >= 1.75 x = %.1f; bore depth %.0f) %s" % (w["shaft_engage"], e_min, e_max, 2 * d6, 1.75 * d6,
                                                                hw("adapter.bore_depth"), "OK" if ok else "FAIL"))
    bad += [] if ok else ["shaft engagement"]
    rows.append("Wheel hex engagement = %.1f mm of %.1f mm wheel width (UNVERIFIED socket depth)" % (w["wheel_hex_engage"], hw("wheel.w")))
    rows.append("Set screws reachable between the mount wall (%.1f) and the wheel inner face (%.1f) (corridor check in V07)" % (
        F + wt, w["wheel_in"]))
    rows.append("Track (wheel centre to centre) = %.1f mm; overall width over M4 heads = %.1f mm" % (w["track"], w["overall_w"]))
    # 4. M3 face screws: thread depth in the gearbox (MFR limit 3 mm) with screw-length and printed-wall tolerances
    scr = D["motor_screw_len"] - wt
    lt, wtol = 0.29, 0.15                                       # ISO 4762 js15 length tol (6-10 mm); printed wall +-0.15 (assumed)
    s_max, s_min = D["motor_screw_len"] + lt - (wt - wtol), D["motor_screw_len"] - lt - (wt + wtol)
    ok_s = s_min >= 1.5 and s_max <= hw("motor.hole_max_insert")
    rows.append("Motor face screw M3x%.0f through the %.1f mm wall, no washer: thread depth in the gearbox %.2f mm nominal, "
                "%.2f..%.2f worst case (MFR limit %.1f, minimum 1.5 = 3 threads) %s" % (
                    D["motor_screw_len"], wt, scr, s_min, s_max, hw("motor.hole_max_insert"), "OK" if ok_s else "FAIL"))
    bad += [] if ok_s else ["screw engagement"]
    # 5. boss clearance (eccentricity tol + screw-hole float + print tolerance)
    float_ = (FDM["clr_M3"] - 3.0) / 2
    rc = (D["motor_boss_clear_d"] - hw("motor.boss_d")) / 2
    rc_min = rc - hw("motor.shaft_offset_tol") - float_ - 0.1
    ok = rc_min >= 0.3
    rows.append("Boss clearance hole dia %.1f for the MFR dia %.1f boss: radial %.2f mm nominal, %.2f mm worst case (eccentricity "
                "+-%.1f, M3 hole float %.2f, print 0.1) %s" % (D["motor_boss_clear_d"], hw("motor.boss_d"), rc, rc_min,
                                                              hw("motor.shaft_offset_tol"), float_, "OK" if ok else "FAIL"))
    bad += [] if ok else ["boss clearance"]
    rows.append("Gearbox collar bore dia %.1f for the MFR dia %.1f gearbox (%.2f mm per side); collar open along the underside "
                "(slot %.1f mm) so the mount underside is level with the gearbox bottom (Z %.2f)" % (
                    D["motor_bore_d"], hw("motor.body_d"), (D["motor_bore_d"] - hw("motor.body_d")) / 2,
                    2 * math.sqrt(max(0.0, (D["motor_bore_d"] / 2) ** 2 - (motor_body_z() - motor_mount_bottom_z()) ** 2)),
                    motor_mount_bottom_z()))
    # 6. castor levelling: shim stack for the current castor.height, adjustment window, contact residual
    stack = castor_shim_stack()
    combo = shim_combination(stack)
    smax = sum(D["castor_shim_set"])                           # one of each size per castor (2 of each are printed)
    lo_h, hi_h = D["z_castor_top"] - smax, D["z_castor_top"]
    zw = D["z_axle"] - hw("wheel.d") / 2
    zc = D["z_castor_top"] - (sum(combo) if combo else 0.0) - hw("castor.height")   # castor wheel bottom after shimming
    ok_c = combo is not None and 0 <= stack <= smax and abs(zc - zw) <= 0.5
    rows.append("Castor levelling: rocker pad underside Z %.1f (frozen datum %.0f + nominal %.0f mm shim); castor.height %.1f (%s) -> "
                "shim stack %.1f mm = %s per castor; ground-contact residual %.2f mm %s" % (
                    D["z_castor_top"], D["castor_datum_h"], D["castor_shim_nom"], hw("castor.height"), HW["castor"]["height"].status,
                    stack, "+".join("%.0f" % x for x in combo) if combo else ("none" if combo == [] else "NOT AVAILABLE"),
                    zc - zw, "OK" if ok_c else "FAIL"))
    xcc = D["castor_x"] - hw("castor.swivel_offset")
    rows.append("  Adjustment window with the shim set (1 + 2 mm printed, 3 + 6 mm laser-cut acrylic, one of each per castor): "
                "castor heights %.0f..%.0f mm level the chassis "
                "(catalogue 76: -%.0f / +%.0f mm). 1 mm of residual height error = %.2f deg chassis pitch (castor trailing) - "
                "residual after shimming <= 0.5 mm -> <= %.2f deg" % (lo_h, hi_h, 76 - lo_h, hi_h - 76,
                                                                      math.degrees(math.atan(1.0 / xcc)), math.degrees(math.atan(0.5 / xcc))))
    rows.append("  Taller than %.0f mm (outside the window): reduce D['castor_datum_h'] or D['castor_shim_nom'] and reprint the "
                "rocker beam, clevis and motor mounts (chassis datum moves)" % hi_h)
    rows.append("  Rev F: acrylic sheet thickness varies (cast sheet typically +-10 %%): measure the shim stack with the calliper "
                "and use the measured value, not the nominal one, when levelling (MEASUREMENT_CHECKLIST)")
    bad += [] if ok_c else ["castor levelling"]
    ok = not bad
    rec("V09", "Drive-train stack-up with MFR tolerances, set screws on the D-flat, screw engagement, castor levelling",
        "PASS" if ok else "FAIL",
        ("Failed: %s" % bad) if bad else "set-screw margin %.2f mm worst case, shaft engagement %.1f-%.1f mm, M3 depth %.2f-%.2f mm "
        "(limit 3), boss clearance %.2f mm, track %.1f mm, castor shim %.0f mm (window %.0f-%.0f mm)" % (
            min(m1, m2), e_min, e_max, s_min, s_max, rc_min, w["track"], stack, lo_h, hi_h))
    return rows, w


# ---------------------------------------------------------------------------
INFILL = {"motor_mount_L": 0.5, "motor_mount_R": 0.5, "rocker_beam": 0.5, "rocker_clevis": 0.6,
          "xt60_bracket": 0.5, "stereo_camera_bracket": 0.5, "mast_post": 0.6, "pillar": 0.6, "payload_spacer": 0.6,
          "corner_block": 0.4, "battery_guide": 0.4, "battery_end_stop": 0.4, "castor_shim": 0.5}


def infill_of(name):
    """Infill fraction for a part (exact name or family prefix, default 20 %)."""
    if name in INFILL:
        return INFILL[name]
    for k, v in INFILL.items():
        if name.startswith(k):
            return v
    return 0.2


def walls_of(name):
    return A.registry().get(name, {}).get("walls", 3)


def printed_mass(name, s, density=1.25, perim=None):
    """FDM: shell (walls x 0.45 mm) + infill. Rev F LASER parts: solid acrylic (LASER['density'])."""
    if A.proc(name) == "LASER":
        return LASER["density"] * s.Volume / 1000.0, A.com(s)
    perim = 0.45 * walls_of(name) if perim is None else perim
    shell_v = min(s.Volume, s.Area * perim)
    inf = infill_of(name)
    return density * (shell_v + inf * (s.Volume - shell_v)) / 1000.0, A.com(s)


def v10_mass_stability():
    rows = []
    items = []
    for n, s in A.printed().items():
        m, c = printed_mass(n, s)
        items.append((n, m, c))
    for h in A.hardware():
        if h["mass"] > 0:
            items.append((h["name"], h["mass"], A.com(h["shape"])))
    # wiring + fasteners + inserts allowance
    items.append(("wiring+fasteners allowance", 180.0, V(60.0, 0.0, 105.0)))
    M = sum(m for _, m, _ in items)
    cg = V(0, 0, 0)
    for _, m, c in items:
        cg = cg + c * m
    cg = cg * (1.0 / M)
    printed_m = sum(m for n, m, _ in items if n in A.printed() and A.proc(n) == "FDM")
    acryl_m = sum(m for n, m, _ in items if n in A.printed() and A.proc(n) == "LASER")
    for n, m, c in items:
        rows.append("  mass item %-28s %7.1f g at (%.0f, %.0f, %.0f)" % (n, m, c.x, c.y, c.z))
    rows.append("Total mass %.0f g (laser-cut acrylic %.0f g, printed %.0f g, hardware %.0f g incl. 180 g wiring/fastener/"
                "standoff allowance)" % (M, acryl_m, printed_m, M - printed_m - acryl_m))
    rows.append("Centre of gravity: x=%.1f (ahead of drive axle), y=%.1f, z=%.1f mm above floor" % (cg.x, cg.y, cg.z))
    W = M / 1000 * G
    # Rev E: tipping and payload use the conservative castor trail (swivel_offset_max); the drawing-derived value is reported
    off_c = max(hw("castor.swivel_offset"), hw("castor.swivel_offset_max"))
    xcc_f = D["castor_x"] - off_c                           # castor contact, moving forward (trailing), conservative
    xcc_r = D["castor_x"] + hw("castor.swivel_offset")      # moving backward
    w = wheel_axial()
    yw = w["wheel_c"]
    ycc = D["castor_y"]
    mu = hw("wheel.mu")
    res = {}
    for label, xcc in (("forward", xcc_f), ("reverse", xcc_r)):
        Nc = W * cg.x / xcc
        Nd = W - Nc
        rows.append("[%s] castor contact x=%.0f: drive wheels carry %.0f %% (%.1f N), castors %.0f %% (%.1f N)" % (
            label, xcc, Nd / W * 100, Nd, Nc / W * 100, Nc))
        res[label] = (Nd, Nc)
    ratio = cg.x / xcc_f
    rocker = "rocker_beam" in A.printed()
    rows.append("CG at %.0f %% of the drive-axle -> castor-contact distance. Rigid 4-point support would need < 45-50 %% to keep "
                "both drive wheels loaded on a twisted floor -> %s" % (ratio * 100, "OK" if ratio < 0.45 else "NOT MET"))
    if rocker:
        twist = 2 * D["castor_y"] * math.sin(math.asin(D["rocker_gap"] / D["rocker_pad_y"][1]))
        rows.append("Castor rocker fitted: support is statically determinate (2 drive wheels + rocker pivot) -> both drive "
                    "wheels stay loaded for any CG position; rocker absorbs +-%.1f mm floor twist between castors (roll stop %.1f deg)"
                    % (twist, math.degrees(math.asin(D["rocker_gap"] / D["rocker_pad_y"][1]))))
        # lateral tip about line drive-wheel contact -> rocker pivot (before roll stop engages)
        dx, dy = xcc_f, -yw
        d_l = abs(dx * (0 - cg.y) - dy * (cg.x - 0)) / math.hypot(dx, dy)
        d_l = abs((cg.x - 0) * dy - (cg.y - yw) * dx) / math.hypot(dx, dy)
        rows.append("Lateral stability inside the roll stop (triangle wheel-wheel-pivot): CG %.1f mm from tipping line -> %.1f deg; "
                    "beyond the roll stop the 4-point polygon applies" % (d_l, math.degrees(math.atan(d_l / cg.z))))
    # tip-back under acceleration about the drive axle
    a_tip = G * cg.x / cg.z
    Nd = res["forward"][0]
    a_trac = mu * Nd / (M / 1000)
    rows.append("Tip-back (wheelie) needs a > g*x/z = %.2f m/s2; traction limit mu*Nd/m = %.2f m/s2 -> %s" % (
        a_tip, a_trac, "cannot tip (slips first)" if a_trac < a_tip else "CAN TIP - limit acceleration in firmware"))
    # forward braking: castors ahead, so pitch-forward is resisted by castors
    a_tip_f = G * (xcc_f - cg.x) / cg.z
    rows.append("Pitch-forward under braking needs a > %.2f m/s2 (castors ahead of CG) -> no nose-dive" % a_tip_f)
    # ramps
    th = math.radians(8.0)
    tipback = math.degrees(math.atan(cg.x / cg.z))
    rows.append("Static tip-back angle (facing uphill) = %.1f deg (8 deg ramp requirement) %s" % (tipback, "OK" if tipback > 8 else "FAIL"))
    Nd_down = W * (math.cos(th) * (1 - cg.x / xcc_f) - math.sin(th) * cg.z / xcc_f)
    hold = mu * Nd_down >= W * math.sin(th)
    rows.append("Descending 8 deg nose-down: drive load %.1f N; traction %.1f N vs required %.1f N %s" % (
        Nd_down, mu * Nd_down, W * math.sin(th), "OK" if hold else "INSUFFICIENT"))
    Nd_up = W * (math.cos(th) * (1 - cg.x / xcc_f) + math.sin(th) * cg.z / xcc_f)
    T_req = W * (math.sin(th) + 0.03) * (hw("wheel.d") / 2000) / 2
    rows.append("Climbing 8 deg: torque per motor %.2f N.m (rated %.2f N.m) ; traction %.1f N vs %.1f N %s" % (
        T_req, hw("motor.rated_torque_Nm"), mu * Nd_up, W * (math.sin(th) + 0.03), "OK" if mu * Nd_up > W * (math.sin(th) + 0.03) else "LOW"))
    # lateral: line through left drive contact (0,yw) and left castor contact (xcc_f, ycc)
    dx, dy = xcc_f, ycc - yw
    dist = abs(dy * (cg.x - 0) - dx * (cg.y - yw)) / math.hypot(dx, dy)
    rows.append("Lateral tip angle (narrowest side of support trapezoid) = %.1f deg" % math.degrees(math.atan(dist / cg.z)))
    # speed
    v12 = hw("motor.noload_rpm") * math.pi * hw("wheel.d") / 1000 / 60
    rows.append("No-load speed %.3f m/s at 12 V, %.3f m/s at 11.1 V nominal (target 0.25 m/s) -> %s" % (
        v12, v12 * 11.1 / 12, "OK" if v12 * 11.1 / 12 >= 0.25 else "MARGINAL (loaded speed will be lower)"))
    # thresholds: front castors pushed over a step
    Nc = res["forward"][1]
    Rc = hw("castor.wheel_d") / 2
    avail = mu * res["forward"][0]
    for h in (5.0, 10.0, 15.0):
        cth = (Rc - h) / Rc
        tan = math.sqrt(1 - cth ** 2) / cth
        need = Nc * tan
        rows.append("Step %2.0f mm, castors leading: push force %.1f N vs drive traction %.1f N -> %s" % (
            h, need, avail, "OK" if avail > 1.3 * need else "MARGINAL" if avail > need else "NOT CLIMBABLE"))
    Rw = hw("wheel.d") / 2
    hmax = Rw * (1 - 1 / math.sqrt(1 + mu ** 2))
    rows.append("Driven wheel leading (reverse) self-climb limit h <= R(1-1/sqrt(1+mu^2)) = %.1f mm" % hmax)
    # future payload on the top plate (expandability): CG 60 mm above the plate, at the plate centre
    zp = D["z_shell_top"] + D["cover_t"] + D["payload_gap"] + D["payload_t"] + 60.0
    xp = (D["payload_plate"][0] + D["payload_plate"][1]) / 2
    pay_ok = True
    amin = D["tip_angle_min"]
    for mp in (0.2, D["payload_max_mass"], 1.0):
        M2 = M + mp * 1000
        cg2 = (cg * M + V(xp, 0, zp) * mp * 1000) * (1.0 / M2)
        tb2 = math.degrees(math.atan(cg2.x / cg2.z))
        dist2 = abs(dy * (cg2.x - 0) - dx * (cg2.y - yw)) / math.hypot(dx, dy)
        lat2 = math.degrees(math.atan(dist2 / cg2.z))
        Nd2 = M2 / 1000 * G * (1 - cg2.x / xcc_f)
        fwd2 = math.degrees(math.atan((xcc_f - cg2.x) / cg2.z))
        okp = min(tb2, lat2, fwd2) >= amin
        rows.append("Payload %.2f kg on the top plate (CG z=%.0f): total %.2f kg, CG x=%.1f z=%.1f; tip-back %.1f, forward %.1f, "
                    "lateral %.1f deg; drive load %.0f %% -> %s" % (mp, zp, M2 / 1000, cg2.x, cg2.z, tb2, fwd2, lat2,
                                                                  Nd2 / (M2 / 1000 * G) * 100,
                                                                  "OK (>= %.0f deg)" % amin if okp else "below %.0f deg - not allowed" % amin))
    # allowable payload (bisection on the smallest static tip angle)
    def allow(xc):
        ddx, ddy = xc, ycc - yw
        lo, hi = 0.0, 3.0
        for _ in range(40):
            mid = (lo + hi) / 2
            cgm = (cg * M + V(xp, 0, zp) * mid * 1000) * (1.0 / (M + mid * 1000))
            dm = abs(ddy * (cgm.x - 0) - ddx * (cgm.y - yw)) / math.hypot(ddx, ddy)
            amin_m = min(math.degrees(math.atan(cgm.x / cgm.z)), math.degrees(math.atan((xc - cgm.x) / cgm.z)),
                         math.degrees(math.atan(dm / cgm.z)))
            lo, hi = (mid, hi) if amin_m >= amin else (lo, mid)
        return lo
    m_allow = allow(xcc_f)
    m_nom = allow(D["castor_x"] - hw("castor.swivel_offset"))
    rows.append("Allowable payload on the top plate (CG 60 mm above the plate centre, every static tip angle >= %.0f deg, "
                "conservative castor trail %.1f mm): %.2f kg (design value %.2f kg). With the drawing-derived trail %.1f mm it "
                "would be %.2f kg - not adopted until the castor is measured. Mount heavy payloads towards the rear of the plate "
                "(x < 60) to raise this." % (amin, off_c, m_allow, D["payload_max_mass"], hw("castor.swivel_offset"), m_nom))
    pay_ok = m_allow >= D["payload_max_mass"]
    st = "PASS" if ((ratio < 0.45 or rocker) and tipback > 8 and hold and pay_ok) else "FAIL"
    rec("V10", "Mass, CG, traction, tipping, ramp, step capability", st,
        "m=%.2f kg, CG x=%.1f z=%.1f mm, CG at %.0f%% of wheelbase, drive load %.0f%%" % (M / 1000, cg.x, cg.z, ratio * 100,
                                                                                    res["forward"][0] / W * 100))
    return rows, dict(M=M, cg=cg, items=items, Nd=res["forward"][0], Nc=res["forward"][1], m_allow=m_allow)


# ---------------------------------------------------------------------------
def frustum(yl, L=1500.0):
    x0 = D["cam_plate_front_x"] - D["cam_plate_t"] - D["cam_standoff_h"] + hw("cam.housing_h")   # lens front
    a = hw("cam.aperture_d") / 2
    hh = math.tan(math.radians(hw("cam.hfov") / 2))
    vv = math.tan(math.radians(hw("cam.vfov") / 2))
    z = D["cam_z"]
    p = math.radians(D["cam_pitch"])

    def rect(d, hw_, hh_):
        pts = [V(x0 + d, yl + sy * hw_, z + sz * hh_) for (sy, sz) in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        return Part.makePolygon(pts + [pts[0]])
    w0 = rect(0.05, a, a)
    w1 = rect(L, a + L * hh, a + L * vv)
    s = Part.makeLoft([w0, w1], True)
    if p:
        s.rotate(V(x0, yl, z), V(0, 1, 0), -math.degrees(p))
    return s, x0


def v11_camera():
    rows, bad = [], []
    items = [it for it in all_solids() if it["kind"] in ("printed", "body") and not it["name"].startswith("camera_")]
    floor = Part.makeBox(4000, 4000, 10, V(-1000, -2000, -10))
    for i, yl in enumerate(cam_lens_y()):
        fr, x0 = frustum(yl)
        hits = []
        for it in items:
            if fr.BoundBox.intersect(it["shape"].BoundBox):
                v = fr.common(it["shape"]).Volume
                if v > 0.01:
                    hits.append("%s(%.1f mm3)" % (it["name"], v))
        rows.append("camera %d (y=%+.0f): lens front X=%.1f; FOV frustum %gx%g deg vs robot geometry: %s" % (
            i, yl, x0, hw("cam.hfov"), hw("cam.vfov"), "unobstructed" if not hits else "OBSTRUCTED " + ", ".join(hits)))
        if hits:
            bad.append(i)
    # analytic window margins
    t_wall = D["wall_t"]
    lf = D["cam_plate_front_x"] - D["cam_plate_t"] - D["cam_standoff_h"] + hw("cam.housing_h")
    d_out = D["x_front"] - lf
    a = hw("cam.aperture_d") / 2
    need_h = a + d_out * math.tan(math.radians(hw("cam.hfov") / 2))
    need_v = a + d_out * math.tan(math.radians(hw("cam.vfov") / 2))
    need_d = a + d_out * math.tan(math.radians(hw("cam.dfov") / 2))
    rows.append("Shell window: lens front %.1f mm behind outer skin; required half-openings H %.2f / V %.2f / diag %.2f mm; "
                "provided radius %.1f mm (+%.1f chamfer) -> diagonal margin %.2f mm" % (
                    d_out, need_h, need_v, need_d, D["shell_cam_hole_d"] / 2, D["shell_cam_chamfer"], D["shell_cam_hole_d"] / 2 - need_d))
    rec_ = (D["shell_cam_hole_d"] / 2 - a) / math.tan(math.radians(hw("cam.dfov") / 2))
    rows.append("Tolerance to lens recess: window still clears the 75 deg diagonal FOV if the lens front sits up to %.1f mm behind "
                "the outer skin (nominal %.1f mm)" % (rec_, d_out))
    zf = D["cam_z"] / 1000
    dmin = zf / math.tan(math.radians(hw("cam.vfov") / 2 - D["cam_pitch"]))
    rows.append("Floor first visible at %.2f m ahead of the lens (lens height %.0f mm, pitch %.0f deg); at 1.5 m the view spans "
                "0 .. %.2f m height" % (dmin, D["cam_z"], D["cam_pitch"], zf + 1.5 * math.tan(math.radians(hw("cam.vfov") / 2))))
    rec("V11", "Stereo camera FOV obstruction & window sizing", "FAIL" if bad else "PASS",
        "both 66x41 deg frustums clear of every robot solid; baseline 120.000 mm on one rigid datum face")
    return rows


# ---------------------------------------------------------------------------
def v12_cooling_wiring():
    rows = []
    cov = A.printed()["top_cover"]
    fx, fy = hw("cooler.fan_pos")
    f = hw("cooler.fan")
    a, b = pi_to_robot(fx, fy), pi_to_robot(fx + f, fy + f)
    zt = D["z_shell_top"]
    probe = Part.makeBox(abs(b[0] - a[0]) + 8, abs(b[1] - a[1]) + 8, D["cover_t"],
                         V(min(a[0], b[0]) - 4, min(a[1], b[1]) - 4, zt))
    solid = probe.common(cov).Volume
    open_area = (probe.Volume - solid) / D["cover_t"]
    rows.append("Cover vent open area above the 30x30 fan = %.0f mm2 (fan face 900 mm2) -> %.0f %%" % (open_area, open_area / 9))
    pi_top = D["z_deck_top"] + D["pi_standoff_h"] + 1.6 + hw("cooler.h")
    rows.append("Fan top Z=%.1f, cover underside Z=%.1f -> intake gap %.1f mm (required >= %.0f)" % (
        pi_top, zt, zt - pi_top, hw("cooler.intake_clear")))
    sh = A.printed()["panel_left"].fuse(A.printed()["panel_right"])      # Rev F: flat acrylic side panels
    side_open = 0.0
    for s_ in (1, -1):
        pr = Part.makeBox(220, D["wall_t"], 60, V(-40, s_ * D["y_half"] - (D["wall_t"] if s_ > 0 else 0), 96))
        side_open += (pr.Volume - pr.common(sh).Volume) / D["wall_t"]
    rows.append("Enclosure side vent + opening area (exhaust/convection) = %.0f mm2" % side_open)
    # FPC length estimate (Manhattan path camera connector -> Pi CSI zone)
    cz = hw("pi5.csi_zone")
    csi = pi_to_robot((cz[0] + cz[2]) / 2, (cz[1] + cz[3]) / 2)
    for yl in cam_lens_y():
        xb = D["cam_plate_front_x"] - D["cam_plate_t"] - D["cam_standoff_h"] - 3
        zb = D["cam_z"] - hw("cam.lens")[1]
        L = (zb - D["z_deck_top"] - 3) + abs(xb - csi[0]) + abs(yl - csi[1]) + 25
        rows.append("Camera FPC (y=%+.0f) routed length estimate %.0f mm -> %s" % (
            yl, L, "200 mm cable OK" if L < 180 else "use 300 mm Pi 5 camera cable"))
    gap = D["payload_gap"] - D["payload_rib"][1]
    rows.append("Payload plate above the cover: %.0f mm clear under the rim, %.0f mm under the plate -> lateral air path to the "
                "cover vents (required >= 15 mm)" % (gap, D["payload_gap"]))
    ok = open_area >= 0.5 * 900 and (zt - pi_top) >= hw("cooler.intake_clear") and gap >= 15.0
    rec("V12", "Pi 5 cooling path and camera FPC length", "PASS" if ok else "WARN",
        "vent %.0f mm2 above fan, intake gap %.1f mm" % (open_area, zt - pi_top))
    return rows


def v13_rocker():
    rows, bad = [], []
    if "rocker_beam" not in A.printed():
        return rows
    beam = A.printed()["rocker_beam"]
    cast = [h["shape"] for h in A.hardware() if h["name"] in ("castor_L", "castor_R")]
    others = {n: A.printed()[n] for n in ("chassis_plate", "rocker_clevis", "motor_mount_L", "motor_mount_R")}
    others["pivot_bolt"] = _get("pivot_bolt")
    for n in ("mdd10a_screws_below", "clevis_screws_below", "corner_screws_below"):       # Rev F: heads under the plate
        others[n] = _get(n)
    stop = math.degrees(math.asin(D["rocker_gap"] / D["rocker_pad_y"][1]))
    piv = V(D["castor_x"], 0, D["rocker_pivot_z"])
    for ang in (-stop + 0.1, -2.0, 2.0, stop - 0.1, stop + 0.5):
        moving = [beam.copy()] + [c.copy() for c in cast]
        for m in moving:
            m.rotate(piv, V(1, 0, 0), ang)
        hits = []
        for n, o in others.items():
            for m in moving:
                if m.BoundBox.intersect(o.BoundBox) and m.common(o).Volume > 0.05:
                    hits.append(n)
        expect_contact = ang > stop
        ok = (bool(hits) == expect_contact) if expect_contact else not hits
        rows.append("roll %+.1f deg: %s %s" % (ang, ("contact with %s" % sorted(set(hits))) if hits else "free",
                                                 "(expected: roll stop)" if expect_contact else ""))
        if not ok:
            bad.append(ang)
    rec("V13", "Castor rocker roll sweep (free within stop, positive stop on chassis)", "FAIL" if bad else "PASS",
        "free to +-%.1f deg, hard stop on the chassis underside beyond" % stop)
    return rows


# Both workshop packages have been sent (3D print to Alex Ottway, laser cut to Adam Woodruff on 2026-12-03 14:19)
FROZEN_DIR = os.path.join("revisions", "RevF_2026-12-08")
FROZEN_PACKAGES = (("print_submission/AMR_RevF_3D_print", "RevF_3D_print_package_SHA256.txt"),
                   ("print_submission/AMR_RevF_laser_cut", "RevF_laser_cut_package_SHA256.txt"))
FROZEN_STL_HASHES = "RevF_output_stl_SHA256.txt"


def _sha(path):
    import hashlib
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def _hash_list(path):
    ref = {}
    for line in open(path):
        if line.strip():
            h, n = line.split(None, 1)
            ref[n.strip()] = h
    return ref


def v20_frozen_packages(stl_dir):
    """The sent packages are unchanged (every file, SHA-256) and every printed design still exports the same STL."""
    root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(stl_dir))))
    rows, bad = [], []
    ref = _hash_list(os.path.join(root, FROZEN_DIR, FROZEN_STL_HASHES))
    now = {f: _sha(os.path.join(stl_dir, f)) for f in os.listdir(stl_dir) if f.lower().endswith(".stl")}
    diff = sorted(n for n in set(ref) | set(now) if ref.get(n) != now.get(n))
    bad += diff
    rows.append("%d STL designs in output/cad/stl compared with the list of the sent job: %d identical%s" % (
        len(set(ref) | set(now)), len(set(ref) | set(now)) - len(diff), (" - DIFFERENT: %s" % diff) if diff else ""))
    nfiles = 0
    for rel, lst in FROZEN_PACKAGES:
        want = _hash_list(os.path.join(root, FROZEN_DIR, lst))
        pk = os.path.join(root, rel)
        have = {}
        for dp, _, fs in os.walk(pk):
            for f in fs:
                if f != ".DS_Store":
                    have["./" + os.path.relpath(os.path.join(dp, f), pk)] = _sha(os.path.join(dp, f))
        d = sorted(n for n in set(want) | set(have) if want.get(n) != have.get(n))
        bad += ["%s/%s" % (rel, n) for n in d]
        nfiles += len(want)
        rows.append("%s: %d files, %d identical to what was sent%s" % (
            rel, len(want), len(want) - len([n for n in d if n in want]), (" - DIFFERENT: %s" % d) if d else ""))
    rec("V20", "Sent packages frozen: the 3D-print and laser-cut folders are byte-identical to what was sent; every STL "
        "design unchanged", "FAIL" if bad else "PASS", ("Different: %s" % bad) if bad else
        "%d STL designs and %d sent files identical (SHA-256)" % (len(now), nfiles))
    return rows


def run_all(stl_dir, manifest):
    sections = {}
    sections["V01"] = v01_validity()
    sections["V02"] = v02_stl(stl_dir, manifest)
    sections["V03"] = v03_bed(manifest)
    sections["V04"] = v04_overhang()
    sections["V05"], clashes = v05_interference()
    sections["V06"] = v06_clearances()
    sections["V07"] = v07_access()
    sections["V08"] = v08_patterns()
    sections["V09"], _ = v09_drivetrain()
    sections["V10"], massinfo = v10_mass_stability()
    sections["V11"] = v11_camera()
    sections["V12"] = v12_cooling_wiring()
    sections["V13"] = v13_rocker()
    sections["V14"] = v14_structural(massinfo)
    sections["V15"] = v15_expansion()
    sections["V16"], massinfo["ground"] = v16_ground_clearance()
    sections["V17"] = v17_drive_axis()
    sections["V18"] = v18_laser(os.path.join(os.path.dirname(stl_dir), "dxf"), manifest)
    sections["V19"] = v19_fasteners()
    sections["V20"] = v20_frozen_packages(stl_dir)
    return RESULTS, sections, massinfo


# ---------------------------------------------------------------------------
# Rev D checks
# ---------------------------------------------------------------------------
E_PETG = 2000.0          # MPa, printed PETG, in-layer (conservative: datasheets 2000-2100)
SIG_XY = 45.0            # MPa, printed PETG tensile, in-layer
SIG_Z = 20.0             # MPa, printed PETG tensile, across layers (~45 % of in-layer)
SF_REQ = 3.0
INSERT_PULL = 300.0      # N, allowable M3 heat-set insert pull-out in PETG (published tests 800-1100 N; /3)


def v14_structural(massinfo):
    """Analytical beam-theory checks on the governing load cases (hand calculations, NOT FEA)."""
    rows, worst = [], []
    M = massinfo["M"] / 1000.0
    W = M * G
    Nd, Nc = massinfo["Nd"], massinfo["Nc"]
    dyn = 3.0                                                       # bump / kerb-drop dynamic factor

    def res(name, load, stress, allow, extra=""):
        sf = allow / stress if stress > 0 else 99.0
        worst.append((sf, name))
        rows.append("%s: %s -> %.2f MPa vs %.0f MPa allowable basis, SF = %.1f %s %s" % (
            name, load, stress, allow, sf, "OK" if sf >= SF_REQ else "LOW", extra))

    # 1. chassis plate (Rev F: 6 mm cast acrylic): simply supported between the drive-axle line and the clevis, whole
    #    weight x dyn at mid-span. Acrylic is brittle: SF on the tensile strength AND the static stress below the
    #    long-term (crazing) design stress; hole stress concentration Kt = 3 applied to the static check.
    E_A, S_A, S_LT = LASER["E"], LASER["sigma_t"], LASER["sigma_static"]
    L = D["castor_x"] + D["clevis_bolts"][0][0]
    t = D["base_t"] - LASER["t_tol"]                                     # thinnest sheet in the tolerance band
    b_net = 2 * D["y_half"] * (1 - D["chassis_grid_hole_d"] / D["grid_pitch"])
    I = b_net * t ** 3 / 12.0
    P = W * dyn
    sig = (P * L / 4.0) * (t / 2.0) / I
    sig1 = sig / dyn
    dlt = P * L ** 3 / (48 * E_A * I)
    dlt1 = W * L ** 3 / (48 * E_A * I)
    res("Chassis plate bending, cast acrylic (span %.0f mm, net width %.0f mm after the grid holes, t %.1f mm = nominal "
        "- tolerance)" % (L, b_net, t), "P = %.1f N (3 g)" % P, sig, S_A,
        "; deflection %.2f mm at 3 g, %.2f mm static (pillars + deck add stiffness, ignored)" % (dlt, dlt1))
    k_lt = S_LT / (3.0 * sig1)
    worst.append((k_lt * SF_REQ, "chassis static stress vs long-term"))
    rows.append("  static stress %.2f MPa x Kt 3 (hole) = %.2f MPa vs %.0f MPa long-term design stress for acrylic (crazing) "
                "-> %s" % (sig1, 3 * sig1, S_LT, "OK" if k_lt >= 1.0 else "TOO HIGH"))
    rows.append("  -> camera pitch error from static plate sag ~ atan(%.2f/%.0f) = %.3f deg (calibrate on the assembled robot)"
                % (dlt1, L, math.degrees(math.atan(dlt1 / L))))
    # 1b. Rev F: bolted joints in acrylic - washer bearing and pull-through at the motor-mount bolts (stall-torque couple)
    T_ = hw("motor.stall_torque_Nm") * 1000.0
    Fb = T_ / (2 * abs(D["mm_bolts"][0][0])) / 2.0
    bear = Fb / (math.pi / 4 * (7.0 ** 2 - LASER["clr_M3"] ** 2))
    pull = Fb / (math.pi * 7.0 * t)
    res("Motor-mount bolt washer bearing on the acrylic (stall torque, M3 washer OD 7)", "%.0f N per bolt" % Fb, bear, 100.0,
        "(compressive yield of PMMA ~100 MPa, typical)")
    res("Motor-mount bolt pull-through of the acrylic (shear ring OD 7 x t %.1f)" % t, "%.0f N per bolt" % Fb, pull, S_A / 2.0,
        "(shear ~ tensile / 2)")
    # 2. motor mount: wheel load as a cantilever from the face wall; stall-torque reaction on screws / inserts
    w = wheel_axial()
    arm = w["wheel_c"] - D["motor_face_y"]
    Fw = Nd / 2.0 * dyn
    Mw = Fw * arm
    zw = D["mm_wall_t"]
    Zwall = (2 * D["mm_half_x"]) * zw ** 2 / 6.0
    res("Motor-mount face wall, wheel load cantilever (arm %.1f mm)" % arm, "F = %.1f N (3 g)" % Fw, Mw / Zwall, SIG_XY,
        "(printed face-down: in-layer bending)")
    T = hw("motor.stall_torque_Nm") * 1000.0
    r = hw("motor.hole_pcd") / 2
    shear = T / (6 * r)
    As = 5.03                                                       # M3 stress area mm2
    res("Motor face screws, stall torque %.1f N.m (wheel jammed)" % (T / 1000), "%.0f N per M3 in shear" % shear,
        shear / As, 240.0 * 0.6, "(A2-70 shear basis)")
    xb = abs(D["mm_bolts"][0][0])
    Fins = T / (2 * xb) / 2.0
    sf_ins = INSERT_PULL / Fins
    worst.append((sf_ins * SF_REQ / 3.0, "motor-mount inserts"))
    rows.append("Motor-mount chassis inserts, stall-torque couple over x = +-%.0f mm: %.0f N per insert vs %.0f N allowable "
                "-> SF %.1f %s" % (xb, Fins, INSERT_PULL, sf_ins, "OK" if sf_ins >= 1.0 else "LOW"))
    # 3. rocker beam at the pivot: net section with the M5 bore
    Fc = Nc / 2.0 * dyn
    Mr = Fc * D["castor_y"]
    bw = 2 * D["rocker_web"][0]
    h = D["z_base_bot"] - D["rocker_gap"] - D["rocker_web_zbot"]
    hb = 5.6
    hs = (h - hb) / 2.0
    I_r = 2 * (bw * hs ** 3 / 12.0 + bw * hs * ((hs + hb) / 2.0) ** 2)
    res("Rocker beam at the pivot bore (web %.0f x %.1f mm, bore %.1f)" % (bw, h, hb), "F = %.1f N per castor (3 g), "
        "M = %.0f N.mm" % (Fc, Mr), Mr * (h / 2.0) / I_r, SIG_XY, "(printed flat: in-layer)")
    pw = 2 * D["rocker_pad_hx"] - 2 * FDM["nut_M5_af"]
    tp = D["rocker_pad_t"] - FDM["nut_M5_t"] - FDM["nut_M5_recess"]
    Mp = Fc * 29.0 / 2.0
    res("Rocker pad across the slotted nut channels (net width %.0f, floor %.1f mm)" % (pw, tp), "M = %.0f N.mm" % Mp,
        Mp / (pw * tp ** 2 / 6.0), SIG_XY)
    perim = 6 * FDM["nut_M5_af"] / math.sqrt(3)
    res("Castor M5 nut push-through (channel floor %.1f mm)" % tp, "F = %.1f N per bolt (3 g)" % (Fc / 2), (Fc / 2) / (perim * tp),
        SIG_XY / 2.0, "(shear)")
    # 4. XT60 bracket: insertion / extraction force at connector height
    Fx = 50.0
    lever = D["xt60_z"] - D["z_base_top"]
    Zx = D["xt60_w"] * D["xt60_plate_t"] ** 2 / 6.0
    res("XT60 bracket root (4 mm panel, without gussets)", "50 N plug force at %.0f mm" % lever, Fx * lever / Zx, SIG_XY,
        "(printed panel-down: in-layer; 2 gussets + fillet add margin)")
    # 5. payload plate posts: payload at its limit, 1 g lateral (bump / tilt) + vertical 3 g
    mp = D["payload_max_mass"]
    zl = D["payload_gap"] + D["payload_t"] + 60.0 + (D["z_shell_top"] - D["z_deck_top"])
    Fl = mp * G * 1.0
    Mpst = Fl * zl / 4.0
    Zp = math.pi * (D["post_d"] ** 4 - FDM["insert_M3_d"] ** 4) / (32 * D["post_d"])
    res("Mast post at the deck (4 posts, payload %.1f kg, 1 g lateral at %.0f mm)" % (mp, zl), "M = %.0f N.mm per post" % Mpst,
        Mpst / Zp, SIG_Z, "(printed standing: ACROSS layers - conservative basis)")
    Ft = mp * G * dyn / 2.0 + Mpst * 4 / (2 * 161.4)
    worst.append((INSERT_PULL / Ft, "post inserts"))
    rows.append("Post stud / insert tension (payload %.2f kg, 3 g + overturning): %.0f N vs %.0f N -> SF %.1f" % (
        mp, Ft, INSERT_PULL, INSERT_PULL / Ft))
    # 6. Rev F: pillar studs tapped into the acrylic chassis carry the same tension plus the deck level (whole upper mass)
    m_up = sum(m for n, m, c in massinfo["items"] if c.z > D["z_deck_bot"]) / 1000.0
    Fs = (m_up + mp) * G * dyn / 4.0 + Mpst * 4 / (2 * 161.4)
    worst.append((LASER["tap_pullout"] / Fs, "pillar studs tapped in acrylic (insert-type check)"))
    rows.append("Pillar stud M3 tapped in the 6 mm acrylic (upper mass %.2f kg + payload, 3 g + overturning): %.0f N per stud "
                "vs %.0f N allowable (estimate) -> SF %.1f" % (m_up, Fs, LASER["tap_pullout"], LASER["tap_pullout"] / Fs))
    # 7. Rev F: 3 mm acrylic payload plate, payload at the plate centre on a 40 mm foot, 4 point supports (Roark, simply
    #    supported plate with a central load, doubled for point supports - approximation)
    a_, b_ = D["payload_plate"][1] - D["payload_plate"][0], D["payload_plate"][3] - D["payload_plate"][2]
    tp_ = D["payload_t"] - LASER["t_tol"]
    Wp = mp * G * dyn
    sp_ = 2.0 * 3 * Wp / (2 * math.pi * tp_ ** 2) * ((1 + 0.37) * math.log(2 * min(a_, b_) / (math.pi * 20.0)) + 0.4)
    res("Payload plate, 3 mm acrylic (t %.1f), %.2f kg at the centre" % (tp_, mp), "W = %.1f N (3 g)" % Wp, sp_, S_A,
        "(static %.2f MPa vs %.0f long-term)" % (sp_ / dyn, S_LT))
    worst.append((S_LT / (sp_ / dyn) * SF_REQ, "payload plate static vs long-term"))
    mn = min(worst)
    ok = mn[0] >= 1.0 and all(sf >= SF_REQ for sf, n in worst if "insert" not in n)
    rec("V14", "Structural hand calculations (beam / plate theory, governing load cases; not FEA)", "PASS" if ok else "WARN",
        "lowest safety factor %.1f (%s); acrylic E=%.0f MPa, %.0f MPa tensile, static <= %.0f MPa; printed PETG "
        "in-layer %.0f / across-layer %.0f MPa; target SF %.0f" % (mn[0], mn[1], LASER["E"], LASER["sigma_t"],
                                                                 LASER["sigma_static"], SIG_XY, SIG_Z, SF_REQ))
    return rows


def v15_expansion():
    """Expansion envelopes must be free of every part, body, envelope and rotating zone; report area fractions."""
    rows, bad = [], []
    zones = expansion_zone_boxes()
    solids = [it for it in all_solids() if it["kind"] != "reference"]
    for n, (x0, x1, y0, y1, z0, z1) in zones.items():
        bx = Part.makeBox(x1 - x0, y1 - y0, z1 - z0, V(x0, y0, z0))
        hits = []
        for it in solids:
            if not bx.BoundBox.intersect(it["shape"].BoundBox):
                continue
            if bx.common(it["shape"]).Volume > 0.05:
                hits.append(it["name"])
        info = D["expansion_zones"][n]
        rows.append("%s %s: %.0f x %.0f mm footprint, %.0f mm clear height, %s -> %s" % (
            n, info[7], x1 - x0, y1 - y0, z1 - z0, info[6], "free" if not hits else "OCCUPIED by %s" % hits))
        if hits:
            bad.append(n)
    yi = D["y_half"] - D["wall_t"]
    lv = {"CH": ((D["x_front"] - D["x_rear"] - 2 * D["wall_t"]) * 2 * yi, "chassis level"),
          "DK": ((D["deck_x"][1] - D["deck_x"][0]) * 2 * D["deck_y"], "deck level"),
          "PL": ((D["payload_plate"][1] - D["payload_plate"][0]) * (D["payload_plate"][3] - D["payload_plate"][2]), "payload plate")}
    tot_a = tot_r = in_a = in_r = 0.0
    for k, (area, label) in lv.items():
        r_ = sum((z[1] - z[0]) * (z[3] - z[2]) for n, z in zones.items() if n.startswith(k))
        rows.append("%s: reserved expansion footprint %.0f mm2 of %.0f mm2 usable = %.1f %%" % (label, r_, area, 100 * r_ / area))
        tot_a += area
        tot_r += r_
        if k != "PL":
            in_a += area
            in_r += r_
    rows.append("Inside the enclosure: %.1f %%; whole robot incl. payload plate: %.1f %% (target 15-25 %%)" % (
        100 * in_r / in_a, 100 * tot_r / tot_a))
    rec("V15", "Future-expansion envelopes free + reserved area", "FAIL" if bad else "PASS",
        ("occupied: %s" % bad) if bad else "%d zones free; %.0f %% inside the enclosure, %.0f %% incl. payload plate" % (
            len(zones), 100 * in_r / in_a, 100 * tot_r / tot_a))
    return rows


def v16_ground_clearance():
    """Lowest point of every non-rolling item above the floor datum (wheel rolling radius)."""
    rows, data = [], []
    for it in all_solids():
        if it["kind"] not in ("printed", "body"):
            continue
        n = it["name"]
        if n.startswith(("wheel_", "castor_", "adapter_", "m4_head_")):
            continue
        data.append((it["shape"].BoundBox.ZMin, n))
    data.sort()
    for z, n in data[:10]:
        rows.append("%-26s lowest point %.1f mm above the floor" % (n, z))
    zmin, nmin = data[0]
    lim = 13.0
    # Rev E: motor orientation study (MFR eccentricity 7 mm; wheel radius = axle height)
    za, e, r = D["z_axle"], hw("motor.shaft_offset"), hw("motor.body_d") / 2
    rows.append("Motor clocking study (gearbox dia %.0f, eccentricity %.1f, axle Z %.1f): shaft DOWN (chosen) -> gearbox bottom "
                "%.1f mm; shaft horizontal -> %.1f mm; shaft UP -> %.1f mm" % (2 * r, e, za, za + e - r, za - r, za - e - r))
    mm = min(z for z, n in data if n.startswith("motor_mount"))
    gb = min(z for z, n in data if n.startswith("motor_"))
    rows.append("Complete motor-mount geometry: lowest point %.2f mm (Rev D 15.5 mm: semicircular collar 24 mm radius); gearbox "
                "body %.2f mm -> the printed bracket no longer reduces the clearance below the motor itself" % (mm, gb))
    tol = hw("motor.shaft_offset_tol") + (FDM["clr_M3"] - 3.0) / 2 + 0.1 + 1.0
    rows.append("Worst-case estimate at the motors: %.2f - %.1f (eccentricity) - %.1f (M3 hole float) - 0.1 (gearbox dia, assumed) "
                "- 1.0 (tyre deflection, estimated) = %.1f mm (not physically verified)" % (
                    gb, hw("motor.shaft_offset_tol"), (FDM["clr_M3"] - 3.0) / 2, gb - tol))
    rows.append("Floor datum: drive-wheel rolling radius %.1f mm (unloaded tyre; under load the clearance drops by the tyre "
                "deflection, ~1 mm estimated)" % D["z_axle"])
    rows.append("Reference: 13 mm (1/2 in) is the largest accessible level change without a bevel; the robot's climbing "
                "limit is lower (V10), so clearance is not the limiting factor")
    rec("V16", "Ground clearance (non-rolling parts above the floor datum)", "PASS" if zmin - 1.0 >= lim else "WARN",
        "minimum %.1f mm at %s (castor/rocker region %.1f mm)" % (zmin, nmin,
                                                                 min(z for z, n in data if n.startswith("rocker"))))
    return rows, data


# ---------------------------------------------------------------------------
# Rev E check
# ---------------------------------------------------------------------------
def _axes(shape, radius, axis=(0, 1, 0)):
    return _uniq(_cyl_faces(shape, radius, axis), lambda p: (p.x, p.z))


def v17_drive_axis():
    """Both drive-wheel axes coaxial, and the CAD mounts, purchased-hardware models and URDF mutually consistent."""
    import reports as RP
    rows, bad = [], []
    za, zb = D["z_axle"], motor_body_z()
    pr = A.printed()

    def near(pts, x, z, tol=1e-3):
        return any(abs(px - x) < tol and abs(pz - z) < tol for (px, pz) in pts)
    # 1. printed mounts: boss-clearance axis on the wheel axle, gearbox bore on the gearbox axis (both sides)
    for side in ("L", "R"):
        m = pr["motor_mount_" + side]
        ok = near(_axes(m, D["motor_boss_clear_d"] / 2), 0.0, za) and near(_axes(m, D["motor_bore_d"] / 2), 0.0, zb)
        rows.append("motor_mount_%s: boss-clearance axis at (x 0, z %.2f), gearbox bore axis at (x 0, z %.2f) %s" % (
            side, za, zb, "OK" if ok else "MISMATCH"))
        bad += [] if ok else ["mount %s axes" % side]
    # 2. purchased-hardware models: shaft and wheel axes on the axle, gearbox 7 mm above (shaft-down clocking, both sides)
    hwm = {h["name"]: h["shape"] for h in A.hardware()}
    for side in ("L", "R"):
        sh = near(_axes(hwm["motor_" + side], hw("motor.shaft_d") / 2), 0.0, za)
        gbx = near(_axes(hwm["motor_" + side], hw("motor.body_d") / 2), 0.0, zb)
        wh = near(_axes(hwm["wheel_rot_" + side], hw("wheel.d") / 2 + hw("wheel.runout_r")), 0.0, za)
        ok = sh and gbx and wh
        rows.append("motor_%s / wheel_%s models: shaft axis on the axle %s, gearbox axis %+.1f mm above it %s, wheel axis %s" % (
            side, side, "yes" if sh else "NO", zb - za, "yes" if gbx else "NO", "yes" if wh else "NO"))
        bad += [] if ok else ["hardware %s axes" % side]
    yl = [h for h in (hwm["wheel_rot_L"].BoundBox, hwm["wheel_rot_R"].BoundBox)]
    sym = abs(yl[0].YMin + yl[1].YMax) < 1e-6 and abs(yl[0].YMax + yl[1].YMin) < 1e-6
    rows.append("Wheel envelopes mirror-symmetric about the XZ plane: %s (wheel centres y = +-%.2f mm)" % (
        "yes" if sym else "NO", wheel_axial()["wheel_c"]))
    bad += [] if sym else ["wheel symmetry"]
    # 3. URDF: wheel joints coaxial and on the CAD axle; motor collision cylinders on the gearbox axis
    root = RP.urdf_tree()
    j = {e.get("name"): e for e in root.findall("joint")}
    links = {e.get("name"): e for e in root.findall("link")}

    def xyz(e):
        return [float(v) * 1000.0 for v in e.find("origin").get("xyz").split()]
    zbl = xyz(j["base_joint"])[2]
    lw, rw = xyz(j["left_wheel_joint"]), xyz(j["right_wheel_joint"])
    axl, axr = j["left_wheel_joint"].find("axis").get("xyz"), j["right_wheel_joint"].find("axis").get("xyz")
    ok = (abs(lw[0] - rw[0]) < 0.05 and abs(lw[2] - rw[2]) < 0.05 and abs(lw[1] + rw[1]) < 0.05 and axl == axr == "0 1 0"
          and abs(zbl + lw[2] - za) < 0.05 and abs(lw[1] - wheel_axial()["wheel_c"]) < 0.05)
    rows.append("URDF wheel joints: left (%.1f, %.1f, %.1f), right (%.1f, %.1f, %.1f) mm from base_link (z %.1f), axes %s / %s -> "
                "coaxial on the CAD axle: %s" % (lw[0], lw[1], lw[2], rw[0], rw[1], rw[2], zbl, axl, axr, "yes" if ok else "NO"))
    bad += [] if ok else ["URDF wheel joints"]
    for side, nm in (("L", "left"), ("R", "right")):
        mj = xyz(j["%s_motor_joint" % nm])
        col = links["%s_motor_link" % nm].find("collision")
        co = [float(v) * 1000.0 for v in col.find("origin").get("xyz").split()]
        rad = float(col.find("geometry").find("cylinder").get("radius")) * 1000.0
        ok = (abs(mj[0]) < 0.05 and abs(abs(mj[1]) - D["motor_face_y"]) < 0.05 and abs(zbl + mj[2] - za) < 0.05
              and abs(co[2] - (zb - za)) < 0.05 and abs(rad - hw("motor.body_d") / 2) < 0.05)
        rows.append("URDF %s_motor_link: origin = output shaft at the mounting face (y %+.1f), collision cylinder r %.1f on the "
                    "gearbox axis %+.1f mm above the shaft -> %s" % (nm, mj[1], rad, co[2], "consistent" if ok else "INCONSISTENT"))
        bad += [] if ok else ["URDF motor %s" % side]
    rec("V17", "Drive-axis coaxiality and CAD / hardware-model / URDF consistency", "FAIL" if bad else "PASS",
        ("Inconsistent: %s" % bad) if bad else "both wheel axes on (x 0, z %.1f) in the mounts, hardware models and URDF; motors "
        "clocked shaft-down (gearbox axis +%.1f mm) on both sides" % (za, zb - za))
    return rows


# ---------------------------------------------------------------------------
# Rev F checks
# ---------------------------------------------------------------------------
def v18_laser(dxf_dir, manifest):
    """Every laser part: a pure 2D profile of the stated sheet thickness, DXF identical to the B-rep face (read back),
    no sharp re-entrant corners (crack starters in acrylic), ligaments >= min_web, features >= min_feature, fits the
    reference sheet; plus the nesting of all pieces per thickness."""
    import laser as L
    rows, bad = [], []
    W, H = LASER["sheet"]
    mg = LASER["sheet_margin"]
    las = [m for m in manifest if m.get("proc") == "LASER"]
    for m in las:
        n = m["name"]
        e = A.registry()[n]
        pr = A.laser_profile(n)
        f = pr["face"]
        s = A.laser_shapes()[n]
        iss = []
        prism = abs(s.Volume - f.Area * pr["t"]) / s.Volume
        if prism > 1e-6:
            iss.append("not a pure 2D profile (volume error %.1e)" % prism)
        if abs(pr["t"] - e["sheet_t"]) > 1e-6:
            iss.append("thickness %.2f != sheet %.2f" % (pr["t"], e["sheet_t"]))
        fr, nent = L.dxf_face(os.path.join(dxf_dir, m["file"]))
        com = f.common(fr).Area
        dA = max(abs(f.Area - com), abs(fr.Area - com)) / f.Area
        if dA > 1e-5 or nent != len(pr["contours"]):
            iss.append("DXF differs from the model (area %.1e, %d vs %d contours)" % (dA, nent, len(pr["contours"])))
        sharp = L.sharp_reentrant_corners(f)
        if sharp:
            iss.append("%d sharp re-entrant corners %s" % (len(sharp), sharp[:3]))
        merged = L.nonconvex_holes(f)
        if merged:
            iss.append("%d merged (non-convex) cut-outs at %s" % (len(merged), merged[:3]))
        web, where = L.min_web(f, max(LASER["min_web"], 2 * pr["t"]))
        if web < LASER["min_web"] - 1e-6:
            iss.append("ligament %.2f mm < %.1f at %s" % (web, LASER["min_web"], where))
        feat = L.min_feature(f)
        if feat < LASER["min_feature"] - 1e-6:
            iss.append("feature %.2f mm < %.1f" % (feat, LASER["min_feature"]))
        a_, b_ = sorted([pr["W"], pr["H"]])
        if b_ > W - 2 * mg or a_ > H - 2 * mg:
            iss.append("does not fit a %.0f x %.0f sheet" % (W, H))
        rows.append("%s: %.1f x %.1f mm, %.0f mm sheet, %d contours (%d in the DXF), DXF = model within %.0e of the area, "
                    "volume = area x t within %.0e, sharp re-entrant corners %d, merged cut-outs %d, min ligament %.2f mm, min "
                    "feature %.2f mm -> %s" % (n, pr["W"], pr["H"], pr["t"], len(pr["contours"]), nent, dA, prism, len(sharp),
                                              len(merged), web, feat,
                       "OK" if not iss else "; ".join(iss)))
        if iss:
            bad.append(n)
    for t in sorted({m["sheet_t"] for m in las}):
        items = []
        for m in las:
            if abs(m["sheet_t"] - t) < 1e-6:
                pr = A.laser_profile(m["name"])
                items += [(m["name"] + "#%d" % k, pr["W"], pr["H"]) for k in range(m["qty"])]
        sheets = L.nest(items, W, H, mg, LASER["part_gap"])
        area = sum(w * h for _, w, h in items)
        rows.append("Sheet %.0f mm: %d pieces, bounding area %.0f cm2, nested on %d sheet(s) of %.0f x %.0f mm" % (
            t, len(items), area / 100.0, len(sheets), W, H))
    rec("V18", "Laser-cut parts: 2D profile, DXF round trip, acrylic-safe geometry, sheet fit (Rev F)",
        "FAIL" if bad else "PASS",
        ("Failed: %s" % bad) if bad else "%d acrylic designs: DXF read back = B-rep profile, pure 2D (volume = area x t), no "
        "sharp re-entrant corners, no merged cut-outs, ligaments >= %.1f mm, features >= %.1f mm" % (len(las), LASER["min_web"], LASER["min_feature"]))
    return rows


def v19_fasteners():
    """Every Rev F bolted joint (acrylic + printed add-ons): standard screw length that works for the nominal sheet
    thickness and for +-LASER['t_tol'] on every acrylic layer (printed layers +-0.15)."""
    from params import joints, solve_joint, standoff_joints, solve_standoff_joint, castor_bolt_table
    rows, bad = [], []
    for j in joints():
        r = solve_joint(j)
        kind = j["target"][0]
        lab = {"tapped": "thread engagement in the tapped acrylic", "insert": "engagement in the insert",
               "standoff": "engagement in the standoff", "nut": "thread past the nyloc"}[kind]
        rows.append("%s %s: %s x %s %s%s; grip %.2f +- %.2f mm; %s %.2f / %.2f / %.2f mm (min / nom / max); rule: %s -> %s" % (
            j["id"], j["what"], j["size"], r["L"], j["head"], " (less common length)" if r.get("uncommon") else "",
            r["grip"], r["tol"], lab, r["engage"][0], r["engage"][1], r["engage"][2], r["rule"], "OK" if r["ok"] else "NO FIT"))
        if not r["ok"]:
            bad.append(j["id"])
    for j in standoff_joints():
        r = solve_standoff_joint(j)
        if not r["ok"]:
            bad.append(j["id"])
            rows.append("%s %s: NO FIT" % (j["id"], j["what"]))
            continue
        rows.append("%s %s: bottom %s x %d (engagement %.2f..%.2f), top %s x %d (%.2f..%.2f), sum <= %.1f mm -> OK" % (
            j["id"], j["what"], j["size"], r["Lb"], r["eb"][0], r["eb"][2], j["size"], r["Lt"], r["et"][0], r["et"][2],
            j["standoff"] - 0.5))
    ta = LASER["t_tol"]
    tT, tA = LASER["t_thick"], LASER["t_thin"]
    # pillar stud A: M3 x 12 set screw, flush with the chassis underside (never protrudes into the rocker zone)
    eA = (tT - ta, tT + ta)
    eP = (12 - (tT + ta), 12 - (tT - ta))
    ok = eA[0] >= 3.5 and eP[0] >= 3.0 and eP[1] <= D["pillar_hole_depth"] - 0.5
    rows.append("J04 Pillar stud: M3 x 12 set screw flush with the chassis underside: %.1f..%.1f mm in the tapped acrylic, "
                "%.1f..%.1f mm in the pillar insert (hole %.0f mm) -> %s" % (eA[0], eA[1], eP[0], eP[1], D["pillar_hole_depth"],
                                                                         "OK" if ok else "NO FIT"))
    bad += [] if ok else ["J04"]
    # deck clamp stud B: M3 x 16, 5 mm into the pillar-top insert at assembly
    eB = (16 - 5 - (tA + ta), 16 - 5 - (tA - ta))
    ok = eB[0] >= 3.0 and eB[1] <= D["post_foot_depth"] - 0.5
    rows.append("J05 Deck clamp: M3 x 16 set screw, 5 mm into the pillar-top insert, deck %.1f..%.1f mm, %.1f..%.1f mm into "
                "the post-foot insert (hole %.0f mm) -> %s" % (tA - ta, tA + ta, eB[0], eB[1], D["post_foot_depth"],
                                                               "OK" if ok else "NO FIT"))
    bad += [] if ok else ["J05"]
    tbl, lo, hi = castor_bolt_table()
    miss = [s for s, c, p in tbl if c is None or p is None]
    rows.append("J21 Castor M5 bolts: rule %.1f + s <= L - washers <= %.1f + s; every shim stack 0..%d mm has a standard bolt "
                "and a shim combination: %s" % (lo, hi, len(tbl) - 1, "yes" if not miss else "NO for %s" % miss))
    bad += [] if not miss else ["J21"]
    rec("V19", "Fastener stack-ups with +-%.1f mm acrylic tolerance (screw length, engagement, no protrusion; Rev F)" % ta,
        "FAIL" if bad else "PASS",
        ("No fit: %s" % bad) if bad else "%d joints: every screw has a standard length that works over the whole sheet "
        "tolerance band; nothing protrudes below the tapped chassis" % (len(joints()) + len(standoff_joints()) + 3))
    return rows
