"""Manufactured parts.  Every part is generated in the ROBOT frame (assembly position).

Rev F: two processes.
  proc "LASER"  flat acrylic plates: a pure 2D profile extruded through the sheet thickness (checked in V18), exported
                as DXF by laser.py.  Protruding features are separate parts (printed add-ons or standard standoffs).
  proc "FDM"    3D-printed parts; ``rot`` gives the rotation used for the STL so the part sits on the bed in its
                intended, support-free orientation."""
import math
import FreeCAD as App
import Part
from cadlib import (box, cyl_x, cyl_y, cyl_z, cone_z, hex_z, rrect_prism, slot_z, teardrop,
                    fuse, cut, mirror_y, polygon_prism_z, V)
from params import (HW, D, FDM, LASER, hw, wheel_axial, pi_to_robot, mdd_holes, mdd_rect,
                    castor_centres, cam_lens_y, clevis_bolt_xy, motor_body_z, motor_hole_angles,
                    grid_nodes_in, plate_fix_nodes, motor_mount_bottom_z, corner_blocks, corner_insert_heights,
                    end_stop_nodes, end_stop_shared_bolts)

C3 = FDM["clr_M3"] / 2                  # printed parts
INS3 = FDM["insert_M3_d"] / 2
INS25 = FDM["insert_M25_d"] / 2
LC3 = LASER["clr_M3"] / 2               # laser-cut acrylic (drawn sizes)
LTAP = LASER["tap_M3"] / 2
LC25 = LASER["clr_M25"] / 2
RC = LASER["cutout_r"]


def to_xz(s):
    """A solid built in XY (feature outline) with a Z extrusion -> rotated +90 deg about X: (x, y, z) -> (x, -z, y).
    Build with y := wanted z range and z := (-y1, -y0) to get a feature in the XZ plane through y0..y1."""
    s = s.copy()
    s.rotate(V(0, 0, 0), V(1, 0, 0), 90)
    return s


def to_yz(s):
    """Feature built in XY (x := wanted y, y := wanted z) extruded along Z (z := x range) -> placed in the YZ plane."""
    s = s.copy()
    m = App.Matrix(0, 0, 1, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 1)    # (x, y, z) -> (z, x, y): a rotation (det +1)
    s.transformShape(m)                                                  # rigid: keeps the geometry analytic
    return s


def castor_slots(cx, cy, w, z0, z1, extend=0.0, rng=None):
    """Diagonal slots that accept any square castor bolt pattern in D['castor_pitch_range'] (or rng)
    (a square pattern scales along its diagonals). extend: extra length at both ends (nut channels)."""
    a, b = rng or D["castor_pitch_range"]
    e = extend / math.sqrt(2.0)
    return [slot_z(cx + sx * (a / 2 - e), cy + sy * (a / 2 - e), cx + sx * (b / 2 + e), cy + sy * (b / 2 + e), w, z0, z1)
            for sx in (-1, 1) for sy in (-1, 1)]


def motor_face_holes(make, r_clear):
    """6 face-hole cylinders around the gearbox centre. make(r, x, z) -> solid."""
    r = hw("motor.hole_pcd") / 2
    zb = motor_body_z()
    return [make(r_clear, r * math.cos(math.radians(a)), zb + r * math.sin(math.radians(a))) for a in motor_hole_angles()]


# ---------------------------------------------------------------------------
def grid_points(x0, x1, y0, y1, pitch=None):
    p = pitch or D["grid_pitch"]
    xs = [i * p for i in range(int(math.ceil(x0 / p)), int(math.floor(x1 / p)) + 1)]
    ys = [j * p for j in range(int(math.ceil(y0 / p)), int(math.floor(y1 / p)) + 1)]
    return [(x, y) for x in xs for y in ys]


def free(pt, rects=(), circles=(), margin=0.0):
    x, y = pt
    for (a, b, c, d) in rects:
        if a - margin <= x <= b + margin and c - margin <= y <= d + margin:
            return False
    for (cx, cy, r) in circles:
        if math.hypot(x - cx, y - cy) < r + margin:
            return False
    return True


def plate_holes(zone, inset=6.0):
    x0, x1, y0, y1 = zone
    return [(x0 + inset, y0 + inset), (x1 - inset, y0 + inset), (x0 + inset, y1 - inset), (x1 - inset, y1 - inset)]


def zone_of(p):
    cx, cy, sx, sy = p
    return (cx - sx / 2, cx + sx / 2, cy - sy / 2, cy + sy / 2)


LEVEL1_PLATES = {"plate_llc": zone_of(D["plate_llc"]), "plate_buck": zone_of(D["plate_buck"])}
DECK_PLATES = {"plate_ssd": D["ssd_zone"], "plate_esp32": D["esp32_zone"], "plate_imu": D["imu_zone"]}


def xt60_foot_holes():
    xc = D["xt60_x"]
    return [(xc - D["xt60_foot_dx"], -77.0), (xc + D["xt60_foot_dx"], -77.0)]


def plate_inset(name, zone):
    return D.get("plate_inset", {}).get(name, 6.0 if (zone[1] - zone[0]) > 20 else 4.0)


def cam_foot_holes():
    return list(D["cam_foot_nodes"])


def post_xy():
    """Mast posts stand on the four pillar tops."""
    return list(D["pillars"])


def cover_screw_xy():
    """Rev D: the cover is screwed to the mast-post tops (through the payload-plate legs when fitted)."""
    return post_xy()


# ---------------------------------------------------------------------------
def chassis_plate():
    """Rev F: 6 mm laser-cut acrylic plate, a pure 2D profile.  Universal 20 mm grid of TAP-READY holes (drawn 2.4 mm,
    tap M3 where a part is fixed): everything on the chassis screws in from the top and nothing protrudes below the plate
    inside the rocker roll zone.  Pillars, MDD10A standoffs and clevis bosses of Rev E are separate parts now."""
    z0, z1 = D["z_base_bot"], D["z_base_top"]
    x0, x1, yh = D["x_rear"], D["x_front"], D["y_half"]
    zz = (z0 - 1, z1 + 1)
    plate = rrect_prism(x0, x1, -yh, yh, D["laser_plate_r"], z0, z1)
    holes = []
    tapped = list(D["pillars"]) + xt60_foot_holes() + clevis_bolt_xy()     # M3 tapped from the top (clevis: from below)
    for (hx, hy) in tapped:
        holes.append(cyl_z(LTAP, hx, hy, *zz))
    for (hx, hy) in mdd_holes():                                            # M2.5 screws from below into the standoffs
        holes.append(cyl_z(LC25, hx, hy, *zz))
    clr = [(bx, s_ * by) for (bx, by) in D["mm_bolts"] for s_ in (1, -1)]  # motor-mount bolts into the mount inserts
    clr += [(cb["cx"], cb["cy"]) for cb in corner_blocks()]                 # corner-block screws from below
    for (hx, hy) in clr:
        holes.append(cyl_z(LC3, hx, hy, *zz))
    # separate pass-throughs: motor power (right) and encoder (left)
    for (a, b, w, _lbl) in D["motor_slots"]:
        holes.append(slot_z(a[0], a[1], b[0], b[1], w, *zz))
    # cable-tie anchor pairs (strain relief): obround 2.2 x 4 slots (no sharp corners in acrylic)
    for (tx, ty) in tie_anchor_xy():
        for dx in (-3.0, 3.0):
            holes.append(slot_z(tx + dx, ty - 0.9, tx + dx, ty + 0.9, 2.2, *zz))
    # universal grid (tap-ready)
    mx0, mx1, my0, my1 = D["motor_slot"]
    keep_r = [(mx0, mx1, my0, my1), (D["xt60_x"] - 18, D["xt60_x"] + 18, -yh, -70), mdd_rect()]
    keep_r += [(cb["x0"], cb["x1"], cb["y0"], cb["y1"]) for cb in corner_blocks()]
    keep_c = [(x, y, 9.0) for (x, y) in D["pillars"]] + [(x, y, 6.0) for (x, y) in clr + tapped]
    keep_c += [(x, y, 7.0) for (x, y) in tie_anchor_xy()]
    e = D["grid_edge_min"]
    for (gx, gy) in grid_points(x0 + e, x1 - e, -yh + e, yh - e):
        if free((gx, gy), keep_r, keep_c, margin=3.0):
            holes.append(cyl_z(D["chassis_grid_hole_d"] / 2, gx, gy, *zz))
    return cut(plate, holes)


def pillar(i):
    """Rev F printed add-on (Rev E: integral with the printed chassis): base -> deck column.  Spins onto an M3 x 12 stud
    that is screwed flush into the tapped chassis; two 10 mm spanner flats; insert holes at both ends."""
    px, py = D["pillars"][i]
    z0, z1 = D["z_base_top"], D["z_deck_bot"]
    r, f, dep = D["pillar_d"] / 2, D["pillar_flats"] / 2, D["pillar_hole_depth"]
    s = cyl_z(r, px, py, z0, z1).common(box(px - f, px + f, py - r - 1, py + r + 1, z0 - 1, z1 + 1))
    holes = [cyl_z(INS3, px, py, z0 - 1, z0 + dep), cyl_z(INS3, px, py, z1 - dep, z1 + 1)]
    return cut(s, holes)


def tie_anchor_xy():
    """Cable-tie anchor pairs on the chassis plate (2 slots 6 mm apart, for 2.5-3.6 mm ties)."""
    return [(19.0, -26.0), (19.0, 26.0), (54.0, -64.0), (150.0, -30.0), (150.0, 30.0)]


# ---------------------------------------------------------------------------
def motor_mount(side="L"):
    """Face mount + gearbox collar.  The gearbox centre (collar, 6 face holes) is at motor_body_z(); the output
    shaft (boss clearance) is at D['z_axle'] - 7 mm lower (MFR eccentricity, motor clocked shaft-down).
    Rev E: the whole mount is cut flat at motor_mount_bottom_z() (= nominal gearbox bottom), so the bracket does not
    reduce the ground clearance below that of the motor; the collar is open along its underside (C-shape)."""
    za, zt = D["z_axle"], D["z_base_bot"]
    zb = motor_body_z()
    F = D["motor_face_y"]
    hx = D["mm_half_x"]
    wt = D["mm_wall_t"]
    zbot = motor_mount_bottom_z()

    def profile(y0, y1):
        return fuse([box(-hx, hx, y0, y1, zb, zt), cyl_y(hx, 0, zb, y0, y1)]).common(box(-hx - 1, hx + 1, y0 - 1, y1 + 1, zbot, zt + 1))
    wall = profile(F, F + wt)
    collar = profile(D["mm_collar_y0"], F)
    flange = box(-hx, hx, D["mm_flange_y0"], D["mm_collar_y0"] + 0.01, zt - D["mm_flange_t"], zt)
    body = fuse([wall, collar, flange])
    holes = [cyl_y(D["motor_bore_d"] / 2, 0, zb, D["mm_collar_y0"] - 1, F + 0.01),
             cyl_y(D["motor_boss_clear_d"] / 2, 0, za, F - 1, F + wt + 1)]
    holes += motor_face_holes(lambda r_, x, z: cyl_y(r_, x, z, F - 1, F + wt + 1), C3)
    up = (0, -1, 0)   # print-up direction for the left part (outer wall face on bed)
    for (bx, by) in D["mm_bolts"]:
        holes.append(teardrop(INS3, (bx, by, zt + 0.5), (bx, by, zt - FDM["insert_M3_l"]), up))
    s = cut(body, holes)
    if side == "R":
        s = mirror_y(s)
    return s


# ---------------------------------------------------------------------------
def rocker_beam():
    """Transverse beam carrying both castors; pivots about a longitudinal M5 bolt."""
    xc = D["castor_x"]
    zc = D["z_castor_top"]
    zt = zc + D["rocker_pad_t"]
    hx = D["rocker_pad_hx"]
    y0, y1 = D["rocker_pad_y"]
    wx, wy = D["rocker_web"]
    pads = [box(xc - hx, xc + hx, s_ * y0, s_ * y1, zc, zt) for s_ in (1, -1)]
    web = box(xc - wx, xc + wx, -y0 - 0.01, y0 + 0.01, D["rocker_web_zbot"], zt)
    s_ = fuse(pads + [web])
    holes = []
    for (cx, cy) in castor_centres():
        holes += castor_slots(cx, cy, FDM["clr_M5"], zc - 1, zt + 1)
        # nut channels: width = nut across-flats, so the nut cannot turn but can slide with the bolt
        holes += castor_slots(cx, cy, FDM["nut_M5_af"], zt - FDM["nut_M5_t"] - FDM["nut_M5_recess"], zt + 1, extend=1.5)
        holes.append(cyl_z(hw("castor.rivet_d") / 2, cx, cy, zc - 1, zc + hw("castor.rivet_h")))
    zp = D["rocker_pivot_z"]
    holes.append(teardrop(2.8, (xc - wx - 9, 0, zp), (xc + wx + 9, 0, zp), (0, 0, -1)))   # M5 free-running bore 5.6
    return cut(s_, holes)


def rocker_clevis():
    xc = D["castor_x"]
    zu = D["z_base_bot"]
    zp = D["rocker_pivot_z"]
    lx0, lx1 = D["clevis_lug_x"]
    plate = box(xc - 34.0, xc + 24.0, -12.0, 12.0, zu - 5.0, zu)
    lugs = []
    for sx in (-1, 1):
        a, b = sorted([xc + sx * lx0, xc + sx * lx1])
        lugs.append(box(a, b, -10.0, 10.0, zp, zu - 4.99))
        lugs.append(cyl_x(10.0, 0, zp, a, b).common(box(a - 1, b + 1, -10, 10, D["rocker_web_zbot"], zp + 0.01)))
    s_ = fuse([plate] + lugs)
    holes = [teardrop(2.65, (xc - lx1 - 1, 0, zp), (xc + lx1 + 1, 0, zp), (0, 0, -1))]
    for (hx, hy) in clevis_bolt_xy():
        holes.append(cyl_z(C3, hx, hy, zu - 6, zu + 1))
    return cut(s_, holes)


def castor_pad_shim(t=1.0):
    """Levelling shim under the castor plate. Rev F: 1/2 mm printed, 3/6 mm laser-cut; slots 39-43 mm (MFR 41) so the
    acrylic web to the shim edge stays ~3 mm."""
    xc, yc = castor_centres()[0]
    zt = D["z_castor_top"]
    pl = hw("castor.plate") / 2
    body = rrect_prism(xc - pl, xc + pl, yc - pl, yc + pl, D["laser_plate_r"], zt - t, zt)
    holes = castor_slots(xc, yc, FDM["clr_M5"] + 0.6, zt - t - 1, zt + 1, rng=D["castor_shim_slots"])
    holes.append(cyl_z(hw("castor.rivet_d") / 2, xc, yc, zt - t - 1, zt + 1))
    return cut(body, holes)


# ---------------------------------------------------------------------------
def rr_cut(x0, x1, y0, y1, z0, z1, r=None):
    """Rounded-rectangle cut-out (laser parts: no sharp internal corners)."""
    return rrect_prism(x0, x1, y0, y1, RC if r is None else r, z0, z1)


def corner_notch_tool(cb, z0, z1, clr):
    """Cut-out tool that removes a plate corner around a corner block, with a rounded re-entrant corner."""
    xa = (cb["x0"] - clr, cb["x0"] + 300.0) if cb["cx"] > 0 else (cb["x1"] - 300.0, cb["x1"] + clr)
    ya = (cb["y0"] - clr, cb["y0"] + 300.0) if cb["cy"] > 0 else (cb["y1"] - 300.0, cb["y1"] + clr)
    return rr_cut(xa[0], xa[1], ya[0], ya[1], z0, z1)


def deck_plate():
    """Rev F: 3 mm laser-cut acrylic deck. Pi 5 on M2.5 x 6 F-F standoffs (standard parts), no ribs, corner notches
    around the enclosure corner blocks."""
    z0, z1 = D["z_deck_bot"], D["z_deck_top"]
    zz = (z0 - 1, z1 + 1)
    dx0, dx1 = D["deck_x"]
    yh = D["deck_y"]
    plate = rrect_prism(dx0, dx1, -yh, yh, 6.0, z0, z1)
    holes = [corner_notch_tool(cb, *zz, clr=D["deck_notch_clear"]) for cb in corner_blocks()]
    pi_holes = [pi_to_robot(*h) for h in hw("pi5.holes")]
    for (hx, hy) in pi_holes:
        holes.append(cyl_z(LC25, hx, hy, *zz))
    req = [(x, y) for (x, y) in D["pillars"]]                           # M3 stud pass-through (pillar -> mast post)
    for (hx, hy) in req:
        holes.append(cyl_z(LC3, hx, hy, *zz))
    a = D["mdd_access_slot"]
    holes.append(rr_cut(a[0], a[1], a[2], a[3], *zz))                    # screwdriver access to MDD10A terminals
    for (sx0, sx1, sy0, sy1) in D["deck_slots"]:
        holes.append(rr_cut(sx0, sx1, sy0, sy1, *zz))
    keep_r = [D["mdd_access_slot"]] + list(D["deck_slots"])
    keep_r += [(cb["x0"] - 3, cb["x1"] + 3, cb["y0"] - 3, cb["y1"] + 3) for cb in corner_blocks()]
    keep_c = [(x, y, 7.0) for (x, y) in pi_holes] + [(x, y, 9.0) for (x, y) in req]
    for (gx, gy) in grid_points(dx0 + 8, dx1 - 8, -yh + 5.5, yh - 5.5):
        if free((gx, gy), keep_r, keep_c, margin=3.0):
            holes.append(cyl_z(D["deck_grid_hole_d"] / 2, gx, gy, *zz))
    return cut(plate, holes)


# ---------------------------------------------------------------------------
PANEL_OF_FACE = {("x", 1): "front", ("x", -1): "rear", ("y", 1): "left", ("y", -1): "right"}


def panel(face):
    """Rev F: flat 3 mm acrylic enclosure panel (Rev E: one printed shell). Front/rear span the full width, the side
    panels fit between them; all four are screwed to the 4 printed corner blocks. Cut-outs are rounded (acrylic)."""
    x0, x1, yh = D["x_rear"], D["x_front"], D["y_half"]
    t = D["wall_t"]
    zb, zt = D["z_base_top"], D["z_shell_top"]
    s = {"front": box(x1 - t, x1, -yh, yh, zb, zt), "rear": box(x0, x0 + t, -yh, yh, zb, zt),
         "left": box(x0 + t, x1 - t, yh - t, yh, zb, zt), "right": box(x0 + t, x1 - t, -yh, -yh + t, zb, zt)}[face]
    holes = []
    if face in ("front", "rear"):
        xa, xb = (x1 - t - 1, x1 + 1) if face == "front" else (x0 - 1, x0 + t + 1)

        def thru(r, u, z):
            return cyl_x(r, u, z, xa, xb)
    else:
        ya, yb = (yh - t - 1, yh + 1) if face == "left" else (-yh - 1, -yh + t + 1)

        def thru(r, u, z):
            return cyl_y(r, u, z, ya, yb)
    for (f, u, z, d) in D["shell_apertures"]:                           # future sensors (parametric, see guide)
        if f == face:
            holes.append(thru(d / 2, u, z))
    if face == "front":                                                 # camera windows (optical clearance, V11)
        for yl in cam_lens_y():
            holes.append(thru(D["shell_cam_hole_d"] / 2, yl, D["cam_z"]))
    if face in ("left", "right"):
        ya, yb = (yh - t - 1, yh + 1) if face == "left" else (-yh - 1, -yh + t + 1)
        vw = D["vent_w"]
        for (xs, zr) in D["vents"]:                                     # closed obround vent slots
            xv = xs[0]
            while xv <= xs[1] + 1e-6:
                holes.append(to_xz(slot_z(xv, zr[0] + vw / 2, xv, zr[1] - vw / 2, vw, -yb, -ya)))
                xv += xs[2]
    if face == "right":                                                 # battery opening + XT60 notch, open at the bottom
        ox0, ox1 = D["bay_open_x"]
        holes.append(to_xz(rr_cut(ox0, ox1, zb - 10.0, zb + D["bay_open_h"], -(-yh + t + 1), -(-yh - 1))))
        w = D["xt60_w"] / 2 + D["xt60_notch_clr"]
        holes.append(to_xz(rr_cut(D["xt60_x"] - w, D["xt60_x"] + w, zb - 10.0, zb + 30.0 + D["xt60_notch_clr"],
                                  -(-yh + t + 1), -(-yh - 1))))
    for cb in corner_blocks():                                          # screws into the corner-block inserts
        for key in ("a", "b"):
            if PANEL_OF_FACE[cb[key]] != face:
                continue
            for z in corner_insert_heights(key):
                holes.append(thru(LC3, cb["cy"] if face in ("front", "rear") else cb["cx"], z))
    return cut(s, holes)


def corner_block_rot(cb):
    """Print rotation that puts face 'a' on the bed (all 4 blocks print identically)."""
    return {("x", 1): ((0, 1, 0), 90), ("x", -1): ((0, 1, 0), -90), ("y", 1): ((1, 0, 0), -90),
            ("y", -1): ((1, 0, 0), 90)}[cb["a"]]


def corner_block(i):
    """Rev F printed add-on: 10 x 10 mm enclosure corner block, full panel height. Inserts: 2 in face 'a', 2 in face 'b'
    (different heights so they never meet), 1 at the bottom for the chassis screw. Printed lying on face 'a'."""
    cb = corner_blocks()[i]
    zb, zt = D["z_base_top"], D["z_shell_top"]
    s = box(cb["x0"], cb["x1"], cb["y0"], cb["y1"], zb, zt)
    ax, sg = cb["a"]
    up = (-sg, 0, 0) if ax == "x" else (0, -sg, 0)                     # print-up (model frame) = inward normal of face a
    dep = D["corner_ins_depth"]
    holes = [teardrop(INS3, (cb["cx"], cb["cy"], zb - 1), (cb["cx"], cb["cy"], zb + D["corner_bottom_depth"]), up)]
    for key in ("a", "b"):
        fax, fsg = cb[key]
        for z in corner_insert_heights(key):
            if fax == "x":
                xf = cb["x1"] if fsg > 0 else cb["x0"]
                p0, p1 = (xf + fsg, cb["cy"], z), (xf - fsg * dep, cb["cy"], z)
            else:
                yf = cb["y1"] if fsg > 0 else cb["y0"]
                p0, p1 = (cb["cx"], yf + fsg, z), (cb["cx"], yf - fsg * dep, z)
            if key == "a":                                              # vertical when printed: plain hole from the bed
                holes.append(Part.makeCylinder(INS3, dep + 1, V(*p0), V(*p1).sub(V(*p0)).normalize()))
            else:
                holes.append(teardrop(INS3, p0, p1, up))
    return cut(s, holes)


# ---------------------------------------------------------------------------
def top_cover():
    """Rev F: flat 3 mm acrylic cover (no skirt), screwed to the 4 mast posts; rests on the panels and corner blocks."""
    x0, x1, yh = D["x_rear"], D["x_front"], D["y_half"]
    zt = D["z_shell_top"]
    s = rrect_prism(x0, x1, -yh, yh, D["laser_plate_r"], zt, zt + D["cover_t"])
    holes = [cyl_z(LC3, bx, by, zt - 1, zt + 10) for (bx, by) in cover_screw_xy()]
    # fan intake vents above the Active Cooler fan
    fx, fy = hw("cooler.fan_pos")
    f = hw("cooler.fan")
    a, b = pi_to_robot(fx, fy), pi_to_robot(fx + f, fy + f)
    xa, xb = min(a[0], b[0]) - 4, max(a[0], b[0]) + 4
    ya, yb = min(a[1], b[1]) - 4, max(a[1], b[1]) + 4
    xv = xa + 3
    web = LASER["min_web"] + 1.0
    while xv <= xb - 3:
        y_lo, y_hi = ya + 2, yb - 2
        for (sx, sy) in D["payload_cable_slots"]:                       # Rev F: never merge into a cable slot (acrylic)
            if sx - 15.0 - web - 1.75 < xv < sx + 15.0 + web + 1.75:
                if sy > 0:
                    y_hi = min(y_hi, sy - 5.0 - web - 1.75)
                else:
                    y_lo = max(y_lo, sy + 5.0 + web + 1.75)
        if y_hi > y_lo:
            holes.append(slot_z(xv, y_lo, xv, y_hi, 3.5, zt - 10, zt + 10))
        xv += 7.0
    for (sx, sy) in D["payload_cable_slots"]:                         # payload / UWB cables into the robot
        holes.append(slot_z(sx - 10, sy, sx + 10, sy, 10.0, zt - 10, zt + 10))
    return cut(s, holes)


# ---------------------------------------------------------------------------
def camera_bracket():
    xf = D["cam_plate_front_x"]
    xb = xf - D["cam_plate_t"]
    yh = D["cam_plate_y"]
    zd = D["z_deck_top"]
    zt = D["cam_z"] + hw("cam.pcb_h") - hw("cam.lens")[1] + 2.5
    plate = box(xb, xf, -yh, yh, zd, zt)
    foot = box(D["cam_foot_x0"], xb + 0.01, -yh, yh, zd, zd + 5.0)
    fw = hw("cam.fpc_w") / 2 + 1.0
    fpc_cuts = [box(D["cam_foot_x0"] - 1, xb - 0.6, yl - fw, yl + fw, zd - 1, zd + 6) for yl in cam_lens_y()]
    foot = foot.cut(fpc_cuts)
    gus = []
    for gy in (0.0, 30.0, -30.0):
        pts = [V(xb + 0.01, gy - 1.5, zd + 5.0), V(D["cam_foot_x0"] + 2, gy - 1.5, zd + 5.0), V(xb + 0.01, gy - 1.5, zd + 26.0)]
        f = Part.Face(Part.makePolygon(pts + [pts[0]]))
        gus.append(f.extrude(V(0, 3.0, 0)))
    bosses, holes = [], []
    w = D["cam_window"] / 2
    up = (-1, 0, 0)
    for yl in cam_lens_y():
        holes.append(box(xb - 1, xf + 1, yl - w, yl + w, D["cam_z"] - w, D["cam_z"] + w))
        lx, lz = hw("cam.lens")
        for (hx, hy) in hw("cam.holes"):
            y = yl - lx + hx
            z = D["cam_z"] - lz + hy
            bosses.append(cyl_x(2.5, y, z, xb - D["cam_standoff_h"], xb + 0.01))
            holes.append(cyl_x(FDM["selftap_M2_d"] / 2, y, z, xb - D["cam_standoff_h"] - 1, xb + 4.0))
    for (hx, hy) in cam_foot_holes():
        holes.append(teardrop(C3, (hx, hy, zd - 1), (hx, hy, zd + 6), up))
    s = fuse([plate, foot] + gus + bosses)
    return cut(s, holes)


# ---------------------------------------------------------------------------
# ---------------------------------------------------------------------------
def mast_post(i):
    """Structural column pillar -> cover.  Clamps the deck to the pillar with an M3 x 16 stud (insert in the pillar
    top and in the post foot); carries the cover and the payload plate (insert in the post head)."""
    px, py = post_xy()[i]
    z0, z1 = D["z_deck_top"], D["z_shell_top"]
    r = D["post_d"] / 2
    s = cyl_z(r, px, py, z0, z1)
    hs, hd = D["post_hex_socket"]
    holes = [cyl_z(INS3, px, py, z0 - 1, z0 + D["post_foot_depth"]),                # foot insert (stud B)
             hex_z(hs + 0.2, px, py, z1 - hd, z1 + 1, rot=0),                       # 6 mm hex-key socket (tightening)
             cyl_z(INS3, px, py, z1 - hd - D["post_head_depth"], z1 - hd + 0.1)]   # head insert (cover screws, J06/J07)
    return cut(s, holes)


def payload_top_z():
    return D["z_shell_top"] + D["cover_t"] + D["payload_gap"] + D["payload_t"]


def payload_plate():
    """Rev F: removable 3 mm acrylic expansion plate (20 mm M3 grid) on 4 printed 25 mm spacers that stand on the cover
    over the mast posts. One M3 x 45 per corner clamps plate + spacer + cover to the post head."""
    x0, x1, y0, y1 = D["payload_plate"]
    zc = D["z_shell_top"] + D["cover_t"]
    zb = zc + D["payload_gap"]
    zt = zb + D["payload_t"]
    zz = (zb - 1, zt + 1)
    s = rrect_prism(x0, x1, y0, y1, 10.0, zb, zt)
    holes = [cyl_z(LC3, px, py, *zz) for (px, py) in post_xy()]
    for (sx, sy) in D["payload_cable_slots"]:
        holes.append(slot_z(sx - 10, sy, sx + 10, sy, 10.0, *zz))
    keep_c = [(px, py, 10.0) for (px, py) in post_xy()]
    keep_c += [(sx + dx, sy, 8.0) for (sx, sy) in D["payload_cable_slots"] for dx in (-10, 0, 10)]
    for (gx, gy) in grid_points(x0 + 6, x1 - 6, y0 + 6, y1 - 6):
        if free((gx, gy), circles=keep_c):
            holes.append(cyl_z(D["deck_grid_hole_d"] / 2, gx, gy, *zz))
    return cut(s, holes)


def payload_spacer(i):
    """Rev F printed add-on (Rev E: integral payload-plate leg): 12 mm tube, cover top -> payload plate underside."""
    px, py = post_xy()[i]
    zc = D["z_shell_top"] + D["cover_t"]
    return cut(cyl_z(D["post_d"] / 2, px, py, zc, zc + D["payload_gap"]), [cyl_z(C3, px, py, zc - 1, zc + D["payload_gap"] + 1)])


def uwb_zone():
    nx0, nx1, ny0, ny1 = D["uwb_nodes"]
    return (nx0 - 6, nx1 + 6, ny0 - 6, ny1 + 6)


def battery_guide(side):
    """Adjustable battery guide rail: wall + inward ledge (battery rests 6 mm above the plate, clear of screw heads),
    two fixing tabs with X-slots on grid nodes (battery width adjustment) and two strap tunnels under the ledge."""
    z1 = D["z_base_top"]
    xc, w, c = D["batt_xc"], hw("battery.w"), D["batt_clear"]
    t, h = D["batt_guide_t"], D["batt_guide_h"]
    lw, lh = D["batt_ledge"]
    ya, yb = D["batt_guide_y"]
    sg = -1 if side == "rear" else 1
    xin = xc + sg * (w / 2 + c)
    xout = xin + sg * t
    wall = box(min(xin, xout), max(xin, xout), ya, yb, z1, z1 + h)
    xl = xin - sg * lw
    ledge = box(min(xin, xl), max(xin, xl), ya, yb, z1, z1 + lh)
    node_x = D["grid_pitch"] * round((xin - sg * 10.0) / D["grid_pitch"])
    a = D["batt_adjust"]
    tabs, holes, gaps = [], [], []
    for ty in D["batt_tab_y"]:
        xa, xb = node_x - a - 4.5, node_x + a + 4.5
        tabs.append(box(min(xa, xout), max(xb, xout), ty - 6, ty + 6, z1, z1 + 3.0))
        gaps.append(box(min(xin, xl) - 0.01, max(xin, xl) + 0.01, ty - 7, ty + 7, z1 + 3.0, z1 + lh + 1))
        holes.append(slot_z(node_x - a, ty, node_x + a, ty, C3 * 2, z1 - 1, z1 + 4))
    ledge = ledge.cut(gaps)
    for sy in D["batt_strap_y"]:                                     # 22 x 3.5 strap tunnels (22 mm bridge)
        holes.append(box(min(xout, xl) - 1, max(xout, xl) + 1, sy - 11, sy + 11, z1 + 1.0, z1 + lh - 1.5))
    return cut(fuse([wall, ledge] + tabs), holes)


def battery_end_stop():
    """Adjustable end stop at the closed (+Y) end: Y-slots on two grid nodes give +-4 mm for the battery length."""
    z1 = D["z_base_top"]
    xc, w = D["batt_xc"], hw("battery.w")
    y1 = D["batt_y1"] + 0.5
    xa, xb = xc - w / 2 + 1.0, xc + w / 2 - 1.0
    blk = box(xa, xb, y1, y1 + 3.5, z1, z1 + D["batt_guide_h"])
    foot = box(xa, xb, y1, 86.0, z1, z1 + 3.0)
    gus = []
    for gx in (xa + 2.0, xc + 4.0):                                 # Rev F: clear of the shared motor-mount bolt head
        pts = [V(gx - 1.5, y1 + 3.49, z1 + 2.99), V(gx - 1.5, y1 + 11.0, z1 + 2.99), V(gx - 1.5, y1 + 3.49, z1 + 14.0)]
        gus.append(Part.Face(Part.makePolygon(pts + [pts[0]])).extrude(V(3.0, 0, 0)))
    a = D["batt_adjust"]
    holes = []
    for (nx, ny) in end_stop_nodes():                                # Y-slot on the free grid node(s)
        holes.append(slot_z(nx, ny - a, nx, ny + a, C3 * 2, z1 - 1, z1 + 4))
    for (bx, by) in end_stop_shared_bolts():                         # Rev F: open fork over the motor-mount bolt (shared)
        holes.append(slot_z(bx, by - a, bx, 100.0, C3 * 2, z1 - 1, z1 + 4))
    return cut(fuse([blk, foot] + gus), holes)


def cable_clip():
    """Cable saddle across two grid nodes (20 mm); 12 x 8 mm channel.  Modelled on the chassis grid at (90, -80)."""
    L, W, iw, ih = D["clip"]
    cx, cy, z1 = 90.0, -80.0, D["z_base_top"]
    base = box(cx - L / 2, cx + L / 2, cy - W / 2, cy + W / 2, z1, z1 + 2.5)
    arch = box(cx - iw / 2 - 2.5, cx + iw / 2 + 2.5, cy - W / 2, cy + W / 2, z1, z1 + ih + 2.0)
    s = fuse([base, arch])
    holes = [box(cx - iw / 2, cx + iw / 2, cy - W / 2 - 1, cy + W / 2 + 1, z1 - 1, z1 + ih),
             cyl_z(C3, cx - 10, cy, z1 - 1, z1 + 4), cyl_z(C3, cx + 10, cy, z1 - 1, z1 + 4)]
    return cut(s, holes)


# ---------------------------------------------------------------------------
def xt60_flange_slots(xc, zc, y0, y1):
    """Horizontal slots for the two flange screws: accept any pitch in D['xt60_pitch_range']."""
    a, b = D["xt60_pitch_range"]
    r = hw("xt60.hole_d") / 2
    out = []
    for sx in (-1, 1):
        x0, x1 = xc + sx * a / 2, xc + sx * b / 2
        out.append(fuse([cyl_y(r, x0, zc, y0, y1), cyl_y(r, x1, zc, y0, y1),
                         box(min(x0, x1), max(x0, x1), y0, y1, zc - r, zc + r)]))
    return out


def xt60_bracket():
    xc, zc = D["xt60_x"], D["xt60_z"]
    w = D["xt60_w"] / 2
    yh = D["y_half"]
    zb = D["z_base_top"]
    pt = D["xt60_plate_t"]
    plate = box(xc - w, xc + w, -yh, -yh + pt, zb, zb + 30.0)
    foot = box(xc - w, xc + w, -yh + pt - 0.01, -yh + 18.0, zb, zb + 5.0)
    pts = [V(xc - w, -yh + pt - 0.01, zb + 4.9), V(xc - w, -yh + pt + 6.0, zb + 4.9), V(xc - w, -yh + pt - 0.01, zb + 11.0)]
    fil = Part.Face(Part.makePolygon(pts + [pts[0]])).extrude(V(2 * w, 0, 0))     # 6 mm 45-deg root fillet
    gus = []
    for gx in (xc - w, xc + w - 3.0):                                             # end gussets (insertion load)
        g = [V(gx, -yh + pt - 0.01, zb + 4.9), V(gx, -yh + pt + 5.0, zb + 4.9), V(gx, -yh + pt - 0.01, zb + 24.0)]
        gus.append(Part.Face(Part.makePolygon(g + [g[0]])).extrude(V(3.0, 0, 0)))
    s = fuse([plate, foot, fil] + gus)
    cw, ch = hw("xt60.cutout")
    holes = [box(xc - cw / 2, xc + cw / 2, -yh - 1, -yh + pt + 1, zc - ch / 2, zc + ch / 2)]
    up = (0, 1, 0)
    holes += xt60_flange_slots(xc, zc, -yh - 1, -yh + pt + 1)
    for dx in (-3.0, 3.0):                                                         # tie anchor: lead strain relief
        holes.append(box(xc + dx - 1.1, xc + dx + 1.1, -yh + 12.0, -yh + 16.0, zb - 1, zb + 6))
    for (hx, hy) in xt60_foot_holes():
        holes.append(teardrop(C3, (hx, hy, zb - 1), (hx, hy, zb + 6), up))
    return cut(s, holes)


# ---------------------------------------------------------------------------
def plate_fix_rest(name, zone):
    """Fixing points (screwed into the grid through a nylon spacer) and rest points (F-F standoff screwed to the plate
    only) of a universal plate."""
    x0, x1, y0, y1 = zone
    fix = plate_fix_nodes(zone)
    if len(fix) < 2:
        fix = plate_holes(zone, plate_inset(name, zone))
    rest = []
    xs = sorted({p[0] for p in fix})
    ys = sorted({p[1] for p in fix})
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    if len(xs) == 1:
        sides = [x0 + 5.0, x1 - 5.0] if abs(xs[0] - cx) < 0.25 * (x1 - x0) else [x0 + 5.0 if xs[0] > cx else x1 - 5.0]
        rest = [(xr, y) for xr in sides for y in ys if abs(xr - xs[0]) > 6.0]
    elif len(ys) == 1:
        sides = [y0 + 5.0, y1 - 5.0] if abs(ys[0] - cy) < 0.25 * (y1 - y0) else [y0 + 5.0 if ys[0] > cy else y1 - 5.0]
        rest = [(x, yr) for yr in sides for x in xs if abs(yr - ys[0]) > 6.0]
    return fix, rest


def universal_plate(name, zone, level_z, imu_slots=False, cable_slot=False):
    """Universal adapter plate, Rev F: 3 mm laser-cut acrylic on standard 6 mm parts (nylon spacers at the fixing nodes,
    F-F standoffs at the rest points). Fixes to the extreme grid nodes inside its outline (any plate fits any grid
    location with the same node pattern)."""
    x0, x1, y0, y1 = zone
    zb = level_z + D["plate_feet_h"]
    zz = (zb - 1, zb + D["plate_t"] + 1)
    s = rrect_prism(x0, x1, y0, y1, D["laser_plate_r"], zb, zb + D["plate_t"])
    fix, rest = plate_fix_rest(name, zone)
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    holes = [cyl_z(LC3, hx, hy, *zz) for (hx, hy) in fix + rest]
    if imu_slots:
        for sx in (-1, 1):
            holes.append(slot_z(cx + sx * 6.0, cy - 4.0, cx + sx * 10.5, cy - 4.0, 3.2, *zz))
        holes.append(slot_z(cx - 7.5, cy + 7.5, cx + 7.5, cy + 7.5, 3.0, *zz))   # header pin clearance slot (obround)
        # +X arrow: laser ENGRAVED (engrave_paths), not cut, so the IMU axes are aligned with base_link
    else:
        if cable_slot:
            holes.append(slot_z(cx - 8, cy, cx + 8, cy, 8.0, *zz))
        circ = [(x, y, 8.0) for (x, y) in fix + rest] + ([(cx, cy, 10.0)] if cable_slot else [])
        for (gx, gy) in grid_points(x0 + 5, x1 - 5, y0 + 8, y1 - 8, pitch=10.0):
            if free((gx, gy), circles=circ):
                holes.append(cyl_z(LC3, gx, gy, *zz))
        keep = [(x, y, LC3 + 2.0 + LASER["min_web"] + 1.0) for (x, y) in fix + rest]   # ligament >= min_web to every hole
        for yy in (y0 + 3.0, y1 - 3.0):                                 # cable-tie slots (obround 4 x 1.8)
            xx = x0 + 12
            while xx <= x1 - 12:
                if free((xx, yy), circles=keep):
                    holes.append(slot_z(xx - 1.1, yy, xx + 1.1, yy, 1.8, *zz))
                xx += 10
    return cut(s, holes)


def engrave_paths(name):
    """Laser ENGRAVE geometry (not cut): closed polylines in robot XY on the top face."""
    if name != "plate_imu":
        return []
    x0, x1, y0, y1 = DECK_PLATES["plate_imu"]
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    # +X arrow (robot forward) so the IMU axes can be aligned with base_link
    return [[(cx - 6.0, cy - 12.8), (cx + 0.0, cy - 12.8), (cx + 0.0, cy - 15.0), (cx + 6.0, cy - 12.0),
             (cx + 0.0, cy - 9.0), (cx + 0.0, cy - 11.2), (cx - 6.0, cy - 11.2)]]


# ---------------------------------------------------------------------------
# Fit-test coupons (flat, quick prints) - geometry copied from the real interfaces
def coupon_motor_face():
    """Rev E: a slice of the real motor_mount_L (same function, same parameters): full 5.5 mm face wall with the 6 MFR
    holes and the boss clearance, 8 mm of the open-bottom collar and the flat underside. Checks before the full mounts
    are released: screws, boss, gearbox fit, shaft-down clocking and the 11.5 mm underside -> shaft-axis height."""
    F = D["motor_face_y"]
    zb = motor_body_z()
    clip = box(-D["mm_half_x"] - 1, D["mm_half_x"] + 1, F - 8.0, F + D["mm_wall_t"] + 1, motor_mount_bottom_z() - 1,
               zb + D["mm_half_x"])
    return motor_mount("L").common(clip).removeSplitter()


def coupon_castor():
    """2 mm plate: castor bolt pattern + 55 x 55 plate scribe, to check against the real W0960."""
    xc, yc = castor_centres()[0]
    zt = D["z_castor_top"] + 2.0
    pl = hw("castor.plate") / 2
    body = box(xc - pl - 6, xc + pl + 6, yc - pl - 6, yc + pl + 6, zt - 2.0, zt)
    holes = castor_slots(xc, yc, FDM["clr_M5"], zt - 3, zt + 1)
    holes.append(cyl_z(hw("castor.rivet_d") / 2, xc, yc, zt - 3, zt + 1))
    holes.append(box(xc - pl - 0.4, xc + pl + 0.4, yc - pl - 0.4, yc + pl + 0.4, zt - 0.6, zt + 1).cut(
        box(xc - pl, xc + pl, yc - pl, yc + pl, zt - 1, zt + 2)))
    return cut(body, holes)


def coupon_xt60():
    xc, zc = D["xt60_x"], D["xt60_z"]
    yh = D["y_half"]
    s = box(xc - 20, xc + 20, -yh, -yh + D["xt60_plate_t"], zc - 12, zc + 12)
    cw, ch = hw("xt60.cutout")
    holes = [box(xc - cw / 2, xc + cw / 2, -yh - 1, -yh + D["xt60_plate_t"] + 1, zc - ch / 2, zc + ch / 2)]
    holes += xt60_flange_slots(xc, zc, -yh - 1, -yh + D["xt60_plate_t"] + 1)
    return cut(s, holes)


def coupon_mdd10a():
    z1 = D["z_base_top"]
    hs = mdd_holes()
    xs = [h[0] for h in hs]; ys = [h[1] for h in hs]
    frame = [box(min(xs) - 4, max(xs) + 4, min(ys) - 4, min(ys) + 4, z1 - 3, z1),
             box(min(xs) - 4, max(xs) + 4, max(ys) - 4, max(ys) + 4, z1 - 3, z1),
             box(min(xs) - 4, min(xs) + 4, min(ys) - 4, max(ys) + 4, z1 - 3, z1),
             box(max(xs) - 4, max(xs) + 4, min(ys) - 4, max(ys) + 4, z1 - 3, z1)]
    st = [cyl_z(3.5, x, y, z1 - 0.01, z1 + D["mdd_standoff_h"]) for (x, y) in hs]
    holes = [cyl_z(INS25, x, y, z1 - 4, z1 + D["mdd_standoff_h"] + 1) for (x, y) in hs]
    return cut(fuse(frame + st), holes)


def coupon_camera():
    full = camera_bracket()
    yl = cam_lens_y()[0]
    clip = box(D["cam_plate_front_x"] - D["cam_plate_t"] - D["cam_standoff_h"] - 0.5, D["cam_plate_front_x"] + 0.5,
               yl - 17, yl + 17, D["cam_z"] - 17, D["cam_z"] + 14)
    return full.common(clip).removeSplitter()


def coupon_tolerance():
    s = box(0, 96, 0, 24, 0, 6)
    holes = []
    x = 6.0
    for d in (FDM["clr_M2"], FDM["clr_M25"], FDM["clr_M3"], FDM["clr_M4"], FDM["clr_M5"]):
        holes.append(cyl_z(d / 2, x, 6, -1, 7)); x += 9.0
    for d, l in ((FDM["insert_M25_d"], 5.0), (FDM["insert_M3_d"], 6.0)):
        holes.append(cyl_z(d / 2, x, 6, 6 - l, 7)); x += 9.0
    holes.append(hex_z(FDM["nut_M3_af"], x, 6, 6 - FDM["nut_M3_t"] - 0.2, 7, rot=30)); holes.append(cyl_z(C3, x, 6, -1, 7)); x += 11.0
    holes.append(hex_z(FDM["nut_M5_af"], x + 1, 6, 6 - FDM["nut_M5_t"], 7, rot=30)); holes.append(cyl_z(FDM["clr_M5"] / 2, x + 1, 6, -1, 7))
    # 0.3 mm/side sliding-fit check: 10 mm square peg pocket
    holes.append(box(70.0, 80.6, 7.0, 17.6, 2, 7))       # 10 mm peg + 2 x 0.3 mm pocket
    return cut(s, holes)


# ---------------------------------------------------------------------------
# Registry: name -> builder, qty, process, material, print rotation (axis, deg), up-note, release flags
# release: list of hardware keys that must be verified before the part may be manufactured
def _laser(fn, t, axis="z", qty=1, blockers=()):
    """Laser-cut acrylic part: a 2D profile normal to `axis`, sheet thickness t."""
    return dict(fn=fn, qty=qty, proc="LASER", sheet_t=t, axis=axis, mat="%s %g mm" % (LASER["material"], t), rot=None,
                walls=0, orient="flat sheet (2D profile, DXF)", supports="-", blockers=list(blockers))


T3, T6 = LASER["t_thin"], LASER["t_thick"]
PARTS = {
    # ---- laser-cut acrylic (Rev F) ----
    "chassis_plate":   _laser(chassis_plate, T6, blockers=["mdd10a.hole_px", "mdd10a.hole_py"]),
    "deck_plate":      _laser(deck_plate, T3),
    "top_cover":       _laser(top_cover, T3),
    "payload_plate":   _laser(payload_plate, T3),
    "panel_front":     _laser(lambda: panel("front"), T3, axis="x"),
    "panel_rear":      _laser(lambda: panel("rear"), T3, axis="x"),
    "panel_left":      _laser(lambda: panel("left"), T3, axis="y"),
    "panel_right":     _laser(lambda: panel("right"), T3, axis="y"),
    "plate_llc":       _laser(lambda: universal_plate("plate_llc", LEVEL1_PLATES["plate_llc"], D["z_base_top"]), T3),
    "plate_buck":      _laser(lambda: universal_plate("plate_buck", LEVEL1_PLATES["plate_buck"], D["z_base_top"]), T3),
    "plate_ssd":       _laser(lambda: universal_plate("plate_ssd", DECK_PLATES["plate_ssd"], D["z_deck_top"]), T3),
    "plate_esp32":     _laser(lambda: universal_plate("plate_esp32", DECK_PLATES["plate_esp32"], D["z_deck_top"]), T3),
    "plate_imu":       _laser(lambda: universal_plate("plate_imu", DECK_PLATES["plate_imu"], D["z_deck_top"], imu_slots=True), T3),
    "uwb_adapter_plate": _laser(lambda: universal_plate("uwb_adapter_plate", uwb_zone(), payload_top_z(), cable_slot=True), T3),
    # ---- 3D printed (FDM) ----
    # Rev E: motor interface from the MFR drawing -> no measurement blocker left; gate C1 waived by the owner.
    "motor_mount_L":   dict(fn=lambda: motor_mount("L"), qty=1, mat="PETG", rot=((1, 0, 0), -90), walls=5,
                            orient="Outer wall face (6-hole face) on bed", supports="None", gate="C1",
                            blockers=["motor.shaft_offset", "motor.hole_phase", "motor.hole_pcd", "motor.body_d",
                                      "motor.boss_d", "motor.shaft_plus_boss"]),
    "motor_mount_R":   dict(fn=lambda: motor_mount("R"), qty=1, mat="PETG", rot=((1, 0, 0), 90), walls=5,
                            orient="Outer wall face (6-hole face) on bed", supports="None", gate="C1",
                            blockers=["motor.shaft_offset", "motor.hole_phase", "motor.hole_pcd", "motor.body_d",
                                      "motor.boss_d", "motor.shaft_plus_boss"]),
    "rocker_beam":     dict(fn=rocker_beam, qty=1, mat="PETG", rot=((1, 1, 0), 180), walls=5,
                            orient="UPSIDE DOWN and turned 90 deg: castor-pad top faces (nut channels) on bed",
                            supports="None", blockers=["castor.plate"]),
    "rocker_clevis":   dict(fn=rocker_clevis, qty=1, mat="PETG", rot=((1, 0, 0), 180), walls=5,
                            orient="Mounting face on bed, lugs up", supports="None", blockers=[]),
    "stereo_camera_bracket": dict(fn=camera_bracket, qty=1, mat="PETG (PLA acceptable)", rot=((0, 1, 0), 90), walls=5,
                            orient="Lens-side face on bed", supports="None", blockers=[]),
    "xt60_bracket":    dict(fn=xt60_bracket, qty=1, mat="PETG", rot=((1, 0, 0), 90), walls=5,
                            orient="Outer panel face on bed", supports="None", blockers=["xt60.flange"]),
    "battery_guide_rear":  dict(fn=lambda: battery_guide("rear"), qty=1, mat="PETG", rot=None, walls=4,
                            orient="As installed: tabs and wall bottom on bed", supports="None", blockers=[]),
    "battery_guide_front": dict(fn=lambda: battery_guide("front"), qty=1, mat="PETG", rot=None, walls=4,
                            orient="As installed: tabs and wall bottom on bed", supports="None", blockers=[]),
    "battery_end_stop": dict(fn=battery_end_stop, qty=1, mat="PETG", rot=None, walls=4,
                            orient="As installed: foot on bed", supports="None", blockers=[]),
    "cable_clip":      dict(fn=cable_clip, qty=6, mat="PLA or PETG", rot=None, walls=3,
                            orient="As installed: base on bed", supports="None", blockers=[]),
}
for _i in range(4):
    # Rev F add-ons that replace the protruding features of the Rev E printed plates (workshop recommendation)
    PARTS["pillar_%d" % (_i + 1)] = dict(fn=(lambda k=_i: pillar(k)), qty=1, mat="PETG", rot=None, walls=5,
                                         orient="Standing: either end on bed", supports="None", blockers=[])
for _i in range(4):
    PARTS["mast_post_%d" % (_i + 1)] = dict(fn=(lambda k=_i: mast_post(k)), qty=1, mat="PETG", rot=None, walls=5,
                                            orient="Standing: foot on bed", supports="None", blockers=[])
for _i in range(4):
    PARTS["payload_spacer_%d" % (_i + 1)] = dict(fn=(lambda k=_i: payload_spacer(k)), qty=1, mat="PETG", rot=None, walls=5,
                                                 orient="Standing: either end on bed", supports="None", blockers=[])
for _i in range(4):
    PARTS["corner_block_%d" % (_i + 1)] = dict(fn=(lambda k=_i: corner_block(k)), qty=1, mat="PLA or PETG",
                                               rot=corner_block_rot(corner_blocks()[_i]), walls=4,
                                               orient="Lying on its side (face 'a' on bed)", supports="None", blockers=[])

OPTIONAL = {}
for _t in D["castor_shim_set"]:
    if _t in D["castor_shim_laser"]:
        OPTIONAL["castor_shim_%dmm" % _t] = _laser((lambda t=_t: castor_pad_shim(t)), _t, qty=2)
    else:
        OPTIONAL["castor_shim_%dmm" % _t] = dict(fn=(lambda t=_t: castor_pad_shim(t)), qty=2, mat="PETG", rot=None,
                                                 walls=3, orient="Flat", supports="None", blockers=[])

# Fit-test coupons: generated in output/cad/stl/ only (owner decision 2026-12-02: not submitted). Rev F: C4 (printed
# MDD10A standoffs) removed - the MDD10A sits on standard M2.5 standoffs.
COUPONS = {
    "C1_motor_face_coupon": dict(fn=coupon_motor_face, qty=1, walls=5, mat="PETG", rot=((1, 0, 0), -90),
                                 orient="6-hole face on bed", supports="None", blockers=[]),
    "C2_castor_pattern_coupon": dict(fn=coupon_castor, qty=1, walls=3, mat="PLA or PETG", rot=None, orient="Flat", supports="None", blockers=[]),
    "C3_xt60_panel_coupon": dict(fn=coupon_xt60, qty=1, mat="PLA or PETG", rot=((1, 0, 0), 90), orient="Flat", supports="None", blockers=[]),
    "C5_camera_mount_coupon": dict(fn=coupon_camera, qty=1, walls=3, mat="PLA or PETG", rot=((0, 1, 0), 90), orient="Lens face on bed", supports="None", blockers=[]),
    "C6_fdm_tolerance_coupon": dict(fn=coupon_tolerance, qty=1, walls=3, mat="PETG", rot=None, orient="Flat", supports="None", blockers=[]),
}
for _r in (PARTS, OPTIONAL, COUPONS):
    for _e in _r.values():
        _e.setdefault("proc", "FDM")
# Rev F: the 4 instances of each column / block family are one printed design (congruence checked in V01); the print
# package sends instance 1 four times (one piece per STL file).
for _fam in ("pillar", "mast_post", "payload_spacer", "corner_block"):
    for _i in range(2, 5):
        PARTS["%s_%d" % (_fam, _i)]["same_as"] = "%s_1" % _fam


def is_laser(name):
    for r in (PARTS, OPTIONAL, COUPONS):
        if name in r:
            return r[name].get("proc") == "LASER"
    return False

# teardrop "up" vector bookkeeping for the overhang check (model frame)
PRINT_UP = {}


def print_up_vector(entry):
    """Model-frame direction that becomes +Z on the printer."""
    rot = entry["rot"]
    if rot is None:
        return V(0, 0, 1)
    ax, ang = rot
    r = App.Rotation(V(*ax), ang)
    return r.inverted().multVec(V(0, 0, 1))
