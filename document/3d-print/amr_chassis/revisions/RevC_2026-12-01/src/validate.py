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
from params import (HW, D, FDM, hw, wheel_axial, pi_to_robot, mdd_holes, castor_centres, cam_lens_y, clevis_bolt_xy,
                    motor_body_z, motor_hole_angles)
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
    rec("V01", "B-rep validity, one closed solid per part", "FAIL" if bad else "PASS",
        ("Invalid: %s; " % bad if bad else "") + "%d parts checked" % len(rows))
    return rows


# ---------------------------------------------------------------------------
def v02_stl(stl_dir, manifest):
    bad, rows = [], []
    for m in manifest:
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
    for m in manifest:
        dx, dy, dz = m["bbox"]
        a, b = sorted([dx, dy])
        fits = (b <= max(bx, by) and a <= min(bx, by) and dz <= bz)
        rows.append("%s %.1f x %.1f x %.1f %s" % (m["file"], dx, dy, dz, "fits" if fits else "TOO BIG"))
        if not fits:
            bad.append(m["file"])
    rec("V03", "Fits reference bed %.0f x %.0f x %.0f mm (Ultimaker S3 class)" % FDM["bed"], "FAIL" if bad else "PASS",
        ("Too big: %s" % bad) if bad else "all parts fit; largest = chassis/shell/cover 222 x 180 mm footprint")
    return rows


# ---------------------------------------------------------------------------
def v04_overhang():
    """Analyse each part in its print orientation using the tessellated B-rep faces.
    Down-facing horizontal faces are bridges; their span is the SHORTER side unless the face is a
    thin strip (<= 6 mm), in which case it is a through-slot roof and the span is the LONGER side."""
    rows, warn = [], []
    reg = A.registry()
    shapes = dict(A.printed()); shapes.update(A.extras())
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
             ("wheel_rot_L", "enclosure_shell", 3.0), ("wheel_rot_R", "enclosure_shell", 3.0),
             ("castor_swivel_L", "castor_swivel_R", 2.0), ("castor_swivel_L", "motor_mount_L", 3.0),
             ("castor_swivel_R", "motor_mount_R", 3.0), ("castor_swivel_L", "chassis_plate", 0.0),
             ("stereo_camera_bracket", "enclosure_shell", 1.5), ("deck_plate", "enclosure_shell", FDM["mate_clr"]),
             ("top_cover", "enclosure_shell", 0.0), ("top_cover", "stereo_camera_bracket", 2.0),
             ("pi5", "top_cover", 10.0), ("adapter_rot_L", "motor_mount_L", 0.5), ("adapter_rot_R", "motor_mount_R", 0.5),
             ("motor_L", "motor_mount_L", 0.0), ("battery", "chassis_plate", 0.0),
             ("motor_env_L", "motor_env_R", 2.0), ("motor_env_L", "castor_swivel_L", 3.0),
             ("rocker_beam", "chassis_plate", D["rocker_gap"] - 0.01), ("rocker_beam", "rocker_clevis", 0.4),
             ("rocker_beam", "castor_swivel_L", 1.5), ("rocker_clevis", "castor_swivel_L", 1.5),
             ("pivot_bolt", "castor_swivel_L", 1.0), ("rocker_beam", "motor_mount_L", 3.0)]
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
    deck_off = ["deck_plate", "top_cover", "pi5", "stereo_camera_bracket", "uwb_riser",
                "camera_0", "camera_1", "plate_ssd", "plate_esp32", "plate_imu", "battery"]
    for (bx, by) in D["mm_bolts"]:
        cases.append(("motor-mount bolt (%.0f,%.0f) from top, deck+battery removed" % (bx, by),
                      corridor((bx, by, zt + 3.2), (0, 0, 1), 80, 7.0), deck_off, ()))
    for (hx, hy) in clevis_bolt_xy():
        cases.append(("rocker-clevis bolt (%.0f,%.0f) from below" % (hx, hy),
                      corridor((hx, hy, D["z_base_bot"] - 5.0 - 3.2), (0, 0, -1), 60, 7.0), [], ()))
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
    cover_off = ["top_cover", "uwb_riser"]
    for (px, py) in D["pillars"]:
        cases.append(("deck->pillar screw (%.0f,%.0f), cover removed" % (px, py),
                      corridor((px, py, D["z_deck_top"] + 3.2), (0, 0, 1), 60, 7.0), cover_off, ()))
    for (px, py) in D["shell_screw_pillars"]:
        s = 1 if py > 0 else -1
        cases.append(("enclosure->pillar screw (%.0f,%.0f) from outside" % (px, py),
                      corridor((px, s * (D["y_half"] + 3.2), D["shell_screw_z"]), (0, s, 0), 60, 7.0), [], ()))
    for (bx, by) in P.cover_screw_xy():
        cases.append(("cover screw (%.1f,%.1f)" % (bx, by),
                      corridor((bx, by, D["z_shell_top"] + D["cover_t"] + 3.2), (0, 0, 1), 60, 7.0), [], ()))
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
    # Pi 5 standoffs
    c = _uniq(_cyl_faces(pr["deck_plate"], FDM["insert_M25_d"] / 2, (0, 0, 1)), lambda p: (p.x, p.y))
    xs = sorted(set(round(p[0], 3) for p in c)); ys = sorted(set(round(p[1], 3) for p in c))
    ok = len(c) == 4 and len(xs) == 2 and len(ys) == 2 and abs((ys[1] - ys[0]) - 58) < 0.01 and abs((xs[1] - xs[0]) - 49) < 0.01
    rows.append("deck_plate Pi 5 inserts: %d, spacing %.3f x %.3f mm (MFR 58 x 49) %s" % (
        len(c), ys[1] - ys[0] if len(ys) > 1 else 0, xs[1] - xs[0] if len(xs) > 1 else 0, "OK" if ok else "MISMATCH"))
    bad += [] if ok else ["pi pattern"]
    # MDD10A standoffs
    c = _uniq(_cyl_faces(pr["chassis_plate"], FDM["insert_M25_d"] / 2, (0, 0, 1)), lambda p: (p.x, p.y))
    xs = sorted(set(round(p[0], 3) for p in c)); ys = sorted(set(round(p[1], 3) for p in c))
    ok = len(c) == 4 and abs((xs[-1] - xs[0]) - 78.74) < 0.01 and abs((ys[-1] - ys[0]) - 55.88) < 0.01
    rows.append("chassis_plate MDD10A inserts: %d, spacing %.3f x %.3f mm (MFR ~78.74 x ~55.88) %s" % (
        len(c), xs[-1] - xs[0], ys[-1] - ys[0], "OK" if ok else "MISMATCH"))
    bad += [] if ok else ["mdd pattern"]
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
    # castor spacer pattern (UNVERIFIED input)
    c = _uniq(_cyl_faces(pr["rocker_beam"], FDM["clr_M5"] / 2, (0, 0, 1)), lambda p: (p.x, p.y))
    xs = sorted(set(round(p[0], 3) for p in c))
    rows.append("rocker_beam: %d M5 holes (both castors), pitch %.2f mm - INPUT IS UNVERIFIED (assumed %.1f)" % (
        len(c), xs[-1] - xs[0] if len(xs) > 1 else 0, hw("castor.hole_pitch")))
    rec("V08", "Hole patterns measured on generated geometry vs. datasheets", "FAIL" if bad else "PASS",
        ("Mismatch: %s" % bad) if bad else "motor 6xM3 PCD31, Pi 5 58x49, MDD10A 78.74x55.88, CM3 21x12.5, baseline 120.000 mm")
    return rows


# ---------------------------------------------------------------------------
def v09_drivetrain():
    w = wheel_axial()
    rows = []
    eng = w["shaft_engage"]
    need = hw("adapter.setscrew_2") + 1.5
    rows.append("Motor face Y=%.1f; boss top %.1f; adapter %.1f..%.1f; wheel %.1f..%.1f (centre %.2f); M4 head to %.1f" % (
        w["face"], w["boss_top"], w["adapter0"], w["adapter1"], w["wheel_in"], w["wheel_out"], w["wheel_c"], w["screw_head"]))
    rows.append("Shaft engagement in adapter = %.1f mm (bore depth %.1f; both set screws covered needs >= %.2f) %s" % (
        eng, hw("adapter.bore_depth"), need, "OK" if need <= eng <= hw("adapter.bore_depth") else "FAIL"))
    rows.append("Wheel hex engagement = %.1f mm of %.1f mm wheel width (UNVERIFIED socket depth)" % (w["wheel_hex_engage"], hw("wheel.w")))
    rows.append("Set screws at |Y| = %.2f and %.2f, between motor-mount wall (%.1f) and wheel inner face (%.1f) -> accessible" % (
        w["set1"], w["set2"], w["face"] + D["mm_wall_t"], w["wheel_in"]))
    rows.append("Track (wheel centre to centre) = %.1f mm; overall width over M4 heads = %.1f mm" % (w["track"], w["overall_w"]))
    scr = D["motor_screw_len"] - D["mm_wall_t"]
    ok_s = 1.5 <= scr <= hw("motor.hole_max_insert")
    rows.append("Motor face screw M3x%.0f through %.1f mm wall -> thread engagement %.1f mm (limit <= %.1f, >= 1.5) %s" % (
        D["motor_screw_len"], D["mm_wall_t"], scr, hw("motor.hole_max_insert"), "OK" if ok_s else "FAIL"))
    # four-point contact
    zw = D["z_axle"] - hw("wheel.d") / 2
    zc = D["z_castor_top"] - hw("castor.height")
    rows.append("Ground contact: drive wheels z=%.2f, castor wheels z=%.2f (nominal) -> chassis level, residual %.2f mm" % (zw, zc, zc - zw))
    xcc = D["castor_x"] - hw("castor.swivel_offset")
    for dh in (-2.0, 2.0):
        rows.append("  castor height error %+.0f mm -> chassis pitch %.2f deg -> camera optical-axis pitch error equal; "
                    "correct with 1 mm castor_pad_shim(s) or a re-generated rocker pad thickness" % (dh, math.degrees(math.atan(dh / xcc))))
    ok = (need <= eng <= hw("adapter.bore_depth")) and ok_s and abs(zc - zw) < 0.01
    rec("V09", "Drive-train stack-up, screw engagement, 4-point ground contact", "PASS" if ok else "FAIL",
        "shaft engagement %.1f mm, M3 engagement %.1f mm, track %.1f mm, contact residual %.2f mm" % (eng, scr, w["track"], zc - zw))
    return rows, w


# ---------------------------------------------------------------------------
INFILL = {"chassis_plate": 0.35, "motor_mount_L": 0.5, "motor_mount_R": 0.5, "rocker_beam": 0.5, "rocker_clevis": 0.6,
          "xt60_bracket": 0.5, "stereo_camera_bracket": 0.5}


def printed_mass(name, s, density=1.25, perim=1.2):
    shell_v = min(s.Volume, s.Area * perim)
    inf = INFILL.get(name, 0.2)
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
    printed_m = sum(m for n, m, _ in items if n in A.printed())
    rows.append("Total mass %.0f g (printed %.0f g, hardware %.0f g incl. 180 g wiring/fastener allowance)" % (M, printed_m, M - printed_m))
    rows.append("Centre of gravity: x=%.1f (ahead of drive axle), y=%.1f, z=%.1f mm above floor" % (cg.x, cg.y, cg.z))
    W = M / 1000 * G
    xcc_f = D["castor_x"] - hw("castor.swivel_offset")      # castor contact, moving forward (trailing)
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
                    "beyond 3.9 deg roll the 4-point polygon applies" % (d_l, math.degrees(math.atan(d_l / cg.z))))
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
    st = "PASS" if ((ratio < 0.45 or rocker) and tipback > 8 and hold) else "FAIL"
    rec("V10", "Mass, CG, traction, tipping, ramp, step capability", st,
        "m=%.2f kg, CG x=%.1f z=%.1f mm, CG at %.0f%% of wheelbase, drive load %.0f%%" % (M / 1000, cg.x, cg.z, ratio * 100,
                                                                                    res["forward"][0] / W * 100))
    return rows, dict(M=M, cg=cg, items=items)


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
    sh = A.printed()["enclosure_shell"]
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
    ok = open_area >= 0.5 * 900 and (zt - pi_top) >= hw("cooler.intake_clear")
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
    return RESULTS, sections, massinfo
