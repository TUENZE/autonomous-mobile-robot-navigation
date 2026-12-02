"""Printed (manufactured) parts.  Every part is generated in the ROBOT frame
(assembly position).  ``PRINT`` gives the rotation used for the STL so the
part sits on the bed in its intended, support-free orientation."""
import math
import FreeCAD as App
import Part
from cadlib import (box, cyl_x, cyl_y, cyl_z, cone_z, hex_z, rrect_prism, slot_z, teardrop,
                    fuse, cut, mirror_y, polygon_prism_z, V)
from params import (HW, D, FDM, hw, wheel_axial, pi_to_robot, mdd_holes, mdd_rect,
                    castor_centres, cam_lens_y, clevis_bolt_xy)

C3 = FDM["clr_M3"] / 2
INS3 = FDM["insert_M3_d"] / 2
INS25 = FDM["insert_M25_d"] / 2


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


def estop_tower_holes():
    ex, ey = D["estop_xy"]
    o = D["estop_tower"] / 2 - 5.0
    return [(ex + sx * o, ey + sy * o) for sx in (-1, 1) for sy in (-1, 1)]


def cam_foot_holes():
    return [(162.0, -42.0), (162.0, -15.0), (162.0, 15.0), (162.0, 42.0)]


def uwb_leg_xy():
    ux, uy = D["uwb_riser_xy"]
    px, py = D["uwb_plate"]
    return [(ux + sx * (px / 2 - 7), uy + sy * (py / 2 - 7)) for sx in (-1, 1) for sy in (-1, 1)]


def cover_screw_xy():
    xi0, xi1 = D["x_rear"] + D["wall_t"], D["x_front"] - D["wall_t"]
    yi = D["y_half"] - D["wall_t"]
    r_in = D["corner_r"] - D["wall_t"]
    pts = []
    for cx, sx in ((xi0 + r_in, -1), (xi1 - r_in, 1)):
        for cy, sy in ((yi - r_in, 1), (-(yi - r_in), -1)):
            pts.append((cx + sx * 2.5, cy + sy * 2.5))
    return pts


# ---------------------------------------------------------------------------
def chassis_plate():
    z0, z1 = D["z_base_bot"], D["z_base_top"]
    x0, x1, yh = D["x_rear"], D["x_front"], D["y_half"]
    plate = rrect_prism(x0, x1, -yh, yh, D["corner_r"], z0, z1)
    adds, holes = [], []
    zd = D["z_deck_bot"]
    # pillars
    for (px, py) in D["pillars"]:
        adds.append(cyl_z(D["pillar_d"] / 2, px, py, z1, zd))
        adds.append(cone_z(D["pillar_root_d"] / 2, D["pillar_d"] / 2, px, py, z1, z1 + 2.0))
        holes.append(cyl_z(INS3, px, py, zd - FDM["insert_M3_l"], zd + 1))
    # horizontal inserts for the enclosure screws
    for (px, py) in D["shell_screw_pillars"]:
        s = 1 if py > 0 else -1
        yo = py + s * D["pillar_d"] / 2
        holes.append(teardrop(INS3, (px, yo + s * 1.0, D["shell_screw_z"]), (px, yo - s * FDM["insert_M3_l"], D["shell_screw_z"]), (0, 0, 1)))
    # MDD10A standoffs (M2.5 inserts)
    for (hx, hy) in mdd_holes():
        adds.append(cyl_z(3.5, hx, hy, z1, z1 + D["mdd_standoff_h"]))
        holes.append(cyl_z(INS25, hx, hy, z1 + D["mdd_standoff_h"] - 7.0, z1 + D["mdd_standoff_h"] + 1))
    # battery bay ------------------------------------------------------------
    bx0, bx1 = D["bay_x"]
    t, h = D["bay_wall_t"], D["bay_wall_h"]
    yend = D["bay_y_end"]
    ystart = -40.0
    adds.append(box(bx0 - t, bx0, ystart, yend + t, z1, z1 + h))           # rear wall
    adds.append(box(bx1, bx1 + t, ystart, yend + t, z1, z1 + h))           # front wall
    adds.append(box(bx0 - t, bx1 + t, yend, yend + t, z1, z1 + h))         # end stop
    for rx in D["bay_rails_x"]:                                             # rails (strap channels between)
        adds.append(box(rx - 2.0, rx + 2.0, -yh + 6.0, yend, z1, z1 + D["bay_rail_h"]))
    for sy in D["strap_slots_y"]:                                           # strap slots through the plate,
        for sx in (bx0 + 1.5, bx1 - 1.5):                                    # just inside each bay wall
            holes.append(box(sx - 1.25, sx + 1.25, sy - 11.0, sy + 11.0, z0 - 1, z1 + 1))
    # holes -------------------------------------------------------------------
    req = []
    for (bx, by) in D["mm_bolts"]:
        for s in (1, -1):
            req.append((bx, s * by))
    req += xt60_foot_holes()
    for n_, z in LEVEL1_PLATES.items():
        req += plate_holes(z, plate_inset(n_, z))
    for (hx, hy) in req:
        holes.append(cyl_z(C3, hx, hy, z0 - 1, z1 + 1))
    # rocker clevis: M3 heat-set inserts pressed in from the UNDERSIDE into flush bosses
    for (hx, hy) in clevis_bolt_xy():
        adds.append(cyl_z(4.5, hx, hy, z1, z1 + 4.0))
        holes.append(cyl_z(INS3, hx, hy, z0 - 1, z0 + FDM["insert_M3_l"]))
        req.append((hx, hy))
    mx0, mx1, my0, my1 = D["motor_slot"]
    holes.append(slot_z(mx0 + 4, (my0 + my1) / 2, mx1 - 4, (my0 + my1) / 2, 8.0, z0 - 1, z1 + 1))
    holes.append(slot_z((mx0 + mx1) / 2, my0 + 4, (mx0 + mx1) / 2, my1 - 4, 8.0, z0 - 1, z1 + 1))
    # general-purpose M3 grid (cable ties, future modules)
    keep_r = [(bx0 - t, bx1 + t, -yh, yend + t), (mx0, mx1, my0, my1), (D["xt60_x"] - 18, D["xt60_x"] + 18, -yh, -70)]
    keep_r += list(LEVEL1_PLATES.values()) + [mdd_rect()]
    keep_c = [(x, y, 9.0) for (x, y) in D["pillars"]] + [(x, y, 6.0) for (x, y) in req]
    for (gx, gy) in grid_points(x0 + 12, x1 - 12, -yh + 9, yh - 9):
        if free((gx, gy), keep_r, keep_c, margin=3.0):
            holes.append(cyl_z(C3, gx, gy, z0 - 1, z1 + 1))
    # keep every feature inside the enclosure inner skin (- mating clearance)
    c = FDM["mate_clr"]
    t_ = D["wall_t"]
    inner = rrect_prism(x0 + t_ + c, x1 - t_ - c, -yh + t_ + c, yh - t_ - c, D["corner_r"] - t_ - c, z1 - 0.01, z1 + 200)
    adds = [a.common(inner) for a in adds]
    s = cut(fuse([plate] + adds), holes)
    return s


# ---------------------------------------------------------------------------
def motor_mount(side="L"):
    za, zt = D["z_axle"], D["z_base_bot"]
    F = D["motor_face_y"]
    hx = D["mm_half_x"]
    wt = D["mm_wall_t"]

    def profile(y0, y1):
        return fuse([box(-hx, hx, y0, y1, za, zt), cyl_y(hx, 0, za, y0, y1)])
    wall = profile(F, F + wt)
    collar = profile(D["mm_collar_y0"], F)
    flange = box(-hx, hx, D["mm_flange_y0"], D["mm_collar_y0"] + 0.01, zt - D["mm_flange_t"], zt)
    body = fuse([wall, collar, flange])
    holes = [cyl_y(D["motor_bore_d"] / 2, 0, za, D["mm_collar_y0"] - 1, F + 0.01),
             cyl_y(8.0, 0, za, F - 1, F + wt + 1)]
    r = hw("motor.hole_pcd") / 2
    for i in range(hw("motor.hole_n")):
        a = math.radians(hw("motor.hole_angle0") + 60 * i)
        holes.append(cyl_y(C3, r * math.cos(a), za + r * math.sin(a), F - 1, F + wt + 1))
    up = (0, -1, 0)   # print-up direction for the left part (outer wall face on bed)
    for (bx, by) in D["mm_bolts"]:
        holes.append(teardrop(INS3, (bx, by, zt + 0.5), (bx, by, zt - FDM["insert_M3_l"]), up))
    # wire / inspection notch at the bottom of the collar (lets encoder wiring be seen)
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
    p = hw("castor.hole_pitch") / 2
    for (cx, cy) in castor_centres():
        for dx in (-p, p):
            for dy in (-p, p):
                holes.append(cyl_z(FDM["clr_M5"] / 2, cx + dx, cy + dy, zc - 1, zt + 1))
                holes.append(hex_z(FDM["nut_M5_af"], cx + dx, cy + dy, zt - FDM["nut_M5_t"] - FDM["nut_M5_recess"], zt + 1, rot=30))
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
    xc, yc = castor_centres()[0]
    zt = D["z_castor_top"]
    pl = hw("castor.plate") / 2
    body = box(xc - pl, xc + pl, yc - pl, yc + pl, zt - t, zt)
    p = hw("castor.hole_pitch") / 2
    holes = [cyl_z(FDM["clr_M5"] / 2 + 0.3, xc + dx, yc + dy, zt - t - 1, zt + 1) for dx in (-p, p) for dy in (-p, p)]
    holes.append(cyl_z(hw("castor.rivet_d") / 2, xc, yc, zt - t - 1, zt + 1))
    return cut(body, holes)


# ---------------------------------------------------------------------------
def deck_plate():
    z0, z1 = D["z_deck_bot"], D["z_deck_top"]
    dx0, dx1 = D["deck_x"]
    yh = D["deck_y"]
    plate = rrect_prism(dx0, dx1, -yh, yh, 6.0, z0, z1)
    adds, holes = [], []
    # Raspberry Pi 5 standoffs (M2.5 heat-set inserts)
    rt, rh, rx = D["deck_rib"]
    adds.append(box(dx0 + 1.0, dx0 + 1.0 + rt, -yh + 6, yh - 6, z1, z1 + rh))                   # rear edge rib
    for sy in (1, -1):
        rib = box(dx0 + 6, rx, sy * (yh - 1.0 - rt), sy * (yh - 1.0), z1, z1 + rh)               # side ribs
        rib = rib.cut([box(px - 6.5, px + 6.5, -yh, yh, z1 - 1, z1 + rh + 1) for (px, py) in D["pillars"] if py * sy > 0])
        adds.append(rib)
    pi_holes = [pi_to_robot(*h) for h in hw("pi5.holes")]
    for (hx, hy) in pi_holes:
        adds.append(cyl_z(3.25, hx, hy, z1, z1 + D["pi_standoff_h"]))
        holes.append(cyl_z(INS25, hx, hy, z1 + D["pi_standoff_h"] - 6.0, z1 + D["pi_standoff_h"] + 1))
    req = [(x, y) for (x, y) in D["pillars"]] + cam_foot_holes() + estop_tower_holes()
    for n_, z in DECK_PLATES.items():
        req += plate_holes(z, plate_inset(n_, z))
    for (hx, hy) in req:
        holes.append(cyl_z(C3, hx, hy, z0 - 1, z1 + 1))
    ex, ey = D["estop_xy"]
    holes.append(cyl_z(17.0, ex, ey, z0 - 1, z1 + 1))                  # e-stop body pass-through
    a = D["mdd_access_slot"]
    holes.append(box(a[0], a[1], a[2], a[3], z0 - 1, z1 + 1))           # screwdriver access to MDD10A terminals
    for (sx0, sx1, sy0, sy1) in D["deck_slots"]:
        holes.append(box(sx0, sx1, sy0, sy1, z0 - 1, z1 + 1))
    # FPC pass slots are not needed (cameras on the deck) ; general grid
    pi_c = pi_to_robot(hw("pi5.pcb_l") / 2, hw("pi5.pcb_w") / 2)
    keep_r = list(DECK_PLATES.values()) + [D["mdd_access_slot"]] + list(D["deck_slots"])
    keep_r += [(D["cam_foot_x0"] - 2, dx1, -yh, yh), (dx0, dx0 + 8, -yh, yh), (dx0, rx + 4, yh - 8, yh), (dx0, rx + 4, -yh, -yh + 8)]
    t = D["estop_tower"] / 2
    keep_r += [(ex - t, ex + t, ey - t, ey + t)]
    keep_c = [(x, y, 7.0) for (x, y) in pi_holes] + [(x, y, 6.0) for (x, y) in req]
    for (gx, gy) in grid_points(dx0 + 8, dx1 - 8, -yh + 7, yh - 7):
        if free((gx, gy), keep_r, keep_c, margin=3.0):
            holes.append(cyl_z(C3, gx, gy, z0 - 1, z1 + 1))
    return cut(fuse([plate] + adds), holes)


# ---------------------------------------------------------------------------
def shell():
    x0, x1, yh, R = D["x_rear"], D["x_front"], D["y_half"], D["corner_r"]
    t = D["wall_t"]
    zb, zt = D["z_base_top"], D["z_shell_top"]
    outer = rrect_prism(x0, x1, -yh, yh, R, zb, zt)
    inner = rrect_prism(x0 + t, x1 - t, -yh + t, yh - t, R - t, zb - 1, zt + 1)
    s = outer.cut(inner)
    up = (0, 0, -1)          # printed upside-down
    adds = []
    for (bx, by) in cover_screw_xy():
        adds.append(cyl_z(4.5, bx, by, zt - 16.0, zt))
        adds.append(cone_z(0.5, 4.5, bx, by, zt - 20.0, zt - 16.0))
    s = fuse([s] + adds)
    holes = []
    for (bx, by) in cover_screw_xy():
        holes.append(cyl_z(INS3, bx, by, zt - FDM["insert_M3_l"], zt + 1))
    # camera windows (optical clearance - see validation FOV check)
    rr = D["shell_cam_hole_d"] / 2
    for yl in cam_lens_y():
        holes.append(teardrop(rr, (x1 - t - 1, yl, D["cam_z"]), (x1 + 1, yl, D["cam_z"]), up))
        if D["shell_cam_chamfer"] > 0:
            holes.append(Part.makeCone(rr, rr + D["shell_cam_chamfer"] + 0.5, D["shell_cam_chamfer"] + 0.5,
                                       V(x1 - D["shell_cam_chamfer"], yl, D["cam_z"]), V(1, 0, 0)))
    # battery opening (right side) and XT60 notch - both open at the bottom edge
    ox0, ox1 = D["bay_open_x"]
    holes.append(box(ox0, ox1, -yh - 1, -yh + t + 1, zb - 1, zb + D["bay_open_h"]))
    w = D["xt60_w"] / 2 + FDM["mate_clr"]
    holes.append(box(D["xt60_x"] - w, D["xt60_x"] + w, -yh - 1, -yh + t + 1, zb - 1, zb + 30.0 + FDM["mate_clr"]))
    # enclosure screws into the chassis pillars
    for (px, py) in D["shell_screw_pillars"]:
        s_ = 1 if py > 0 else -1
        holes.append(teardrop(C3, (px, s_ * (yh - t - 1), D["shell_screw_z"]), (px, s_ * (yh + 1), D["shell_screw_z"]), up))
    # ventilation slots (vertical, 4 mm)
    vw = D["vent_w"]
    for xs, zr, sides in (((60, 128, 8), (140, 166), (1, -1)),     # Pi / ESP32 level
                          ((96, 152, 8), (96, 120), (1, -1))):     # driver / buck / fuse level
        for x in range(xs[0], xs[1] + 1, xs[2]):
            for s_ in sides:
                holes.append(box(x - vw / 2, x + vw / 2, s_ * (yh - t - 1), s_ * (yh + 1), zr[0], zr[1]))
    return cut(s, holes)


# ---------------------------------------------------------------------------
def top_cover():
    x0, x1, yh, R = D["x_rear"], D["x_front"], D["y_half"], D["corner_r"]
    t = D["wall_t"]
    zt = D["z_shell_top"]
    plate = rrect_prism(x0, x1, -yh, yh, R, zt, zt + D["cover_t"])
    c = FDM["mate_clr"]
    sk_o = rrect_prism(x0 + t + c, x1 - t - c, -yh + t + c, yh - t - c, R - t - c, zt - D["cover_skirt_h"], zt + 0.01)
    sk_i = rrect_prism(x0 + t + c + 2, x1 - t - c - 2, -yh + t + c + 2, yh - t - c - 2, R - t - c - 2, zt - D["cover_skirt_h"] - 1, zt + 1)
    skirt = sk_o.cut(sk_i)
    notches = [cyl_z(8.5, bx, by, zt - 10, zt + 0.02) for (bx, by) in cover_screw_xy()]
    ex, ey = D["estop_xy"]
    hcut = D["estop_tower"] / 2 + 3.0
    notches.append(box(ex - hcut, ex + hcut, ey - hcut, ey + hcut, zt - 10, zt + 0.02))
    skirt = skirt.cut(notches)
    s = fuse([plate, skirt])
    holes = [cyl_z(C3, bx, by, zt - 1, zt + 10) for (bx, by) in cover_screw_xy()]
    holes.append(box(ex - hcut, ex + hcut, ey - hcut, ey + hcut, zt - 10, zt + 10))
    # fan intake vents above the Active Cooler fan
    fx, fy = hw("cooler.fan_pos")
    f = hw("cooler.fan")
    a, b = pi_to_robot(fx, fy), pi_to_robot(fx + f, fy + f)
    xa, xb = min(a[0], b[0]) - 4, max(a[0], b[0]) + 4
    ya, yb = min(a[1], b[1]) - 4, max(a[1], b[1]) + 4
    xv = xa + 3
    while xv <= xb - 3:
        holes.append(slot_z(xv, ya + 2, xv, yb - 2, 3.5, zt - 10, zt + 10))
        xv += 7.0
    for (lx, ly) in uwb_leg_xy():
        holes.append(cyl_z(C3, lx, ly, zt - 10, zt + 10))
    ux, uy = D["uwb_riser_xy"]
    holes.append(slot_z(ux - 8, uy, ux + 8, uy, 8.0, zt - 10, zt + 10))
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
def estop_tower():
    ex, ey = D["estop_xy"]
    a = D["estop_tower"] / 2
    zb, zt = D["z_deck_top"], D["z_shell_top"] + D["cover_t"]
    t = 3.0
    outer = box(ex - a, ex + a, ey - a, ey + a, zb, zt)
    inner = box(ex - a + t, ex + a - t, ey - a + t, ey + a - t, zb - 1, zt - 3.0)
    s = outer.cut(inner)
    cols = [cyl_z(4.5, hx, hy, zb, zt - 2.9) for (hx, hy) in estop_tower_holes()]
    s = fuse([s] + cols)
    holes = [cyl_z(INS3, hx, hy, zb - 1, zb + FDM["insert_M3_l"]) for (hx, hy) in estop_tower_holes()]
    holes.append(cyl_z(hw("estop.hole_d") / 2, ex, ey, zt - 5, zt + 1))
    holes.append(box(ex - 1.6, ex + 1.6, ey + hw("estop.hole_d") / 2 - 1, ey + hw("estop.hole_d") / 2 + 1.5, zt - 5, zt + 1))  # anti-rotation key
    holes.append(box(ex + a - t - 1, ex + a + 1, ey - 9, ey + 9, zb - 1, zb + 14))               # wiring window
    return cut(s, holes)


# ---------------------------------------------------------------------------
def uwb_riser():
    ux, uy = D["uwb_riser_xy"]
    px, py = D["uwb_plate"]
    zc = D["z_shell_top"] + D["cover_t"]
    zt = zc + D["uwb_riser_h"]
    plate = box(ux - px / 2, ux + px / 2, uy - py / 2, uy + py / 2, zt - 3.0, zt)
    legs = [box(lx - 5, lx + 5, ly - 5, ly + 5, zc, zt - 2.9) for (lx, ly) in uwb_leg_xy()]
    s = fuse([plate] + legs)
    holes = [cyl_z(C3, lx, ly, zc - 1, zt + 1) for (lx, ly) in uwb_leg_xy()]
    holes.append(slot_z(ux - 8, uy, ux + 8, uy, 8.0, zt - 4, zt + 1))
    for (gx, gy) in grid_points(ux - px / 2 + 6, ux + px / 2 - 6, uy - py / 2 + 6, uy + py / 2 - 6, pitch=10.0):
        if free((gx, gy), circles=[(x, y, 7.0) for (x, y) in uwb_leg_xy()] + [(ux, uy, 9.0)], margin=0):
            holes.append(cyl_z(C3, gx, gy, zt - 4, zt + 1))
    return cut(s, holes)


# ---------------------------------------------------------------------------
def xt60_bracket():
    xc, zc = D["xt60_x"], D["xt60_z"]
    w = D["xt60_w"] / 2
    yh = D["y_half"]
    zb = D["z_base_top"]
    plate = box(xc - w, xc + w, -yh, -yh + 3.0, zb, zb + 30.0)
    foot = box(xc - w, xc + w, -yh + 3.0 - 0.01, -yh + 18.0, zb, zb + 5.0)
    pts = [V(xc - w, -yh + 2.99, zb + 4.9), V(xc - w, -yh + 9.0, zb + 4.9), V(xc - w, -yh + 2.99, zb + 11.0)]
    fil = Part.Face(Part.makePolygon(pts + [pts[0]])).extrude(V(2 * w, 0, 0))     # 6 mm 45-deg root fillet
    s = fuse([plate, foot, fil])
    cw, ch = hw("xt60.cutout")
    holes = [box(xc - cw / 2, xc + cw / 2, -yh - 1, -yh + 4, zc - ch / 2, zc + ch / 2)]
    up = (0, 1, 0)
    hp = hw("xt60.hole_pitch") / 2
    for dx in (-hp, hp):
        holes.append(cyl_y(C3, xc + dx, zc, -yh - 1, -yh + 4))
    for (hx, hy) in xt60_foot_holes():
        holes.append(teardrop(C3, (hx, hy, zb - 1), (hx, hy, zb + 6), up))
    return cut(s, holes)


# ---------------------------------------------------------------------------
def universal_plate(name, zone, level_z, feet_h=6.0, imu_slots=False):
    x0, x1, y0, y1 = zone
    zb = level_z + feet_h
    plate = box(x0, x1, y0, y1, zb, zb + 3.0)
    inset = plate_inset(name, zone)
    hp = plate_holes(zone, inset)
    feet = [cyl_z(4.0, hx, hy, level_z, zb + 0.01) for (hx, hy) in hp]
    s = fuse([plate] + feet)
    holes = [cyl_z(C3, hx, hy, level_z - 1, zb + 4) for (hx, hy) in hp]
    if imu_slots:
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        for sx in (-1, 1):
            holes.append(slot_z(cx + sx * 6.0, cy - 4.0, cx + sx * 10.5, cy - 4.0, 3.2, zb - 1, zb + 4))
        holes.append(box(cx - 9, cx + 9, cy + 6.0, cy + 9.0, zb - 1, zb + 4))   # header pin clearance slot
        # engraved +X arrow (0.6 mm deep) so the IMU axes are aligned with base_link
        holes.append(polygon_prism_z([(cx + 6.0, cy - 12.0), (cx + 0.0, cy - 9.0), (cx + 0.0, cy - 15.0)], zb + 2.4, zb + 3.1))
        holes.append(box(cx - 6.0, cx + 0.01, cy - 12.8, cy - 11.2, zb + 2.4, zb + 3.1))
    else:
        for (gx, gy) in grid_points(x0 + 5, x1 - 5, y0 + 5, y1 - 5, pitch=10.0):
            if free((gx, gy), circles=[(x, y, 8.0) for (x, y) in hp]):
                holes.append(cyl_z(C3, gx, gy, zb - 1, zb + 4))
        # cable-tie slot pairs along the long edges
        for yy in (y0 + 2.5, y1 - 2.5):
            xx = x0 + 12
            while xx <= x1 - 12:
                holes.append(box(xx - 2, xx + 2, yy - 0.9, yy + 0.9, zb - 1, zb + 4))
                xx += 10
    return cut(s, holes)


# ---------------------------------------------------------------------------
# Fit-test coupons (flat, quick prints) - geometry copied from the real interfaces
def coupon_motor_face():
    F = D["motor_face_y"]
    za = D["z_axle"]
    wall = cyl_y(22.0, 0, za, F, F + D["mm_wall_t"])
    ring = cyl_y(22.0, 0, za, F - 8.0, F + 0.01)
    s = fuse([wall, ring])
    holes = [cyl_y(D["motor_bore_d"] / 2, 0, za, F - 9, F + 0.01), cyl_y(8.0, 0, za, F - 1, F + 7)]
    r = hw("motor.hole_pcd") / 2
    for i in range(6):
        a = math.radians(hw("motor.hole_angle0") + 60 * i)
        holes.append(cyl_y(C3, r * math.cos(a), za + r * math.sin(a), F - 1, F + 7))
    return cut(s, holes)


def coupon_castor():
    """2 mm plate: castor bolt pattern + 55 x 55 plate scribe, to check against the real W0960."""
    xc, yc = castor_centres()[0]
    zt = D["z_castor_top"] + 2.0
    pl = hw("castor.plate") / 2
    body = box(xc - pl - 6, xc + pl + 6, yc - pl - 6, yc + pl + 6, zt - 2.0, zt)
    p = hw("castor.hole_pitch") / 2
    holes = [cyl_z(FDM["clr_M5"] / 2, xc + dx, yc + dy, zt - 3, zt + 1) for dx in (-p, p) for dy in (-p, p)]
    holes.append(cyl_z(hw("castor.rivet_d") / 2, xc, yc, zt - 3, zt + 1))
    holes.append(box(xc - pl - 0.4, xc + pl + 0.4, yc - pl - 0.4, yc + pl + 0.4, zt - 0.6, zt + 1).cut(
        box(xc - pl, xc + pl, yc - pl, yc + pl, zt - 1, zt + 2)))
    return cut(body, holes)


def coupon_xt60():
    xc, zc = D["xt60_x"], D["xt60_z"]
    yh = D["y_half"]
    s = box(xc - 20, xc + 20, -yh, -yh + 3.0, zc - 12, zc + 12)
    cw, ch = hw("xt60.cutout")
    hp = hw("xt60.hole_pitch") / 2
    holes = [box(xc - cw / 2, xc + cw / 2, -yh - 1, -yh + 4, zc - ch / 2, zc + ch / 2)]
    holes += [cyl_y(C3, xc + dx, zc, -yh - 1, -yh + 4) for dx in (-hp, hp)]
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
# Registry: name -> (builder, qty, material, print rotation (axis, deg), up-note, release flags)
# release: list of hardware keys that must be verified before the part may be manufactured
PARTS = {
    "chassis_plate":   dict(fn=chassis_plate, qty=1, mat="PETG (PLA+ acceptable)", rot=None,
                            orient="Underside on bed, pillars up", supports="None",
                            blockers=["mdd10a.hole_px", "mdd10a.hole_py"]),
    "motor_mount_L":   dict(fn=lambda: motor_mount("L"), qty=1, mat="PETG", rot=((1, 0, 0), -90),
                            orient="Outer wall face (6-hole face) on bed", supports="None",
                            blockers=["motor.shaft_concentric", "motor.body_d"]),
    "motor_mount_R":   dict(fn=lambda: motor_mount("R"), qty=1, mat="PETG", rot=((1, 0, 0), 90),
                            orient="Outer wall face (6-hole face) on bed", supports="None",
                            blockers=["motor.shaft_concentric", "motor.body_d"]),
    "rocker_beam":     dict(fn=rocker_beam, qty=1, mat="PETG", rot=((1, 0, 0), 180),
                            orient="UPSIDE DOWN: castor-pad top faces (nut pockets) on bed", supports="None",
                            blockers=["castor.hole_pitch", "castor.height", "castor.rivet_d", "castor.swivel_r"]),
    "rocker_clevis":   dict(fn=rocker_clevis, qty=1, mat="PETG", rot=((1, 0, 0), 180),
                            orient="Mounting face on bed, lugs up", supports="None", blockers=[]),
    "deck_plate":      dict(fn=deck_plate, qty=1, mat="PLA or PETG", rot=None,
                            orient="Underside on bed, standoffs up", supports="None", blockers=[]),
    "enclosure_shell": dict(fn=shell, qty=1, mat="PLA or PETG", rot=((1, 0, 0), 180),
                            orient="UPSIDE DOWN: top rim on bed", supports="None",
                            blockers=[]),
    "top_cover":       dict(fn=top_cover, qty=1, mat="PLA or PETG", rot=((1, 0, 0), 180),
                            orient="Outer (top) face on bed, skirt up", supports="None",
                            blockers=["estop.mushroom_d", "estop.purchased"]),
    "stereo_camera_bracket": dict(fn=camera_bracket, qty=1, mat="PETG (PLA acceptable)", rot=((0, 1, 0), 90),
                            orient="Lens-side face on bed", supports="None",
                            blockers=[]),
    "estop_tower":     dict(fn=estop_tower, qty=1, mat="PLA or PETG", rot=((1, 0, 0), 180),
                            orient="Top (button) face on bed", supports="None",
                            blockers=["estop.hole_d", "estop.body_depth", "estop.purchased"]),
    "uwb_riser":       dict(fn=uwb_riser, qty=1, mat="PLA or PETG", rot=((1, 0, 0), 180),
                            orient="Platform top face on bed, legs up", supports="None",
                            blockers=[]),
    "xt60_bracket":    dict(fn=xt60_bracket, qty=1, mat="PETG", rot=((1, 0, 0), 90),
                            orient="Outer panel face on bed", supports="None",
                            blockers=["xt60.hole_pitch", "xt60.cutout"]),
    "plate_llc":       dict(fn=lambda: universal_plate("plate_llc", LEVEL1_PLATES["plate_llc"], D["z_base_top"]), qty=1, mat="PLA or PETG",
                            rot=((1, 0, 0), 180), orient="Top face on bed, feet up", supports="None", blockers=[]),
    "plate_buck":      dict(fn=lambda: universal_plate("plate_buck", LEVEL1_PLATES["plate_buck"], D["z_base_top"]), qty=1, mat="PETG",
                            rot=((1, 0, 0), 180), orient="Top face on bed, feet up", supports="None", blockers=[]),
    "plate_ssd":       dict(fn=lambda: universal_plate("plate_ssd", DECK_PLATES["plate_ssd"], D["z_deck_top"]), qty=1, mat="PLA or PETG",
                            rot=((1, 0, 0), 180), orient="Top face on bed, feet up", supports="None", blockers=[]),
    "plate_esp32":     dict(fn=lambda: universal_plate("plate_esp32", DECK_PLATES["plate_esp32"], D["z_deck_top"]), qty=1, mat="PLA or PETG",
                            rot=((1, 0, 0), 180), orient="Top face on bed, feet up", supports="None", blockers=[]),
    "plate_imu":       dict(fn=lambda: universal_plate("plate_imu", DECK_PLATES["plate_imu"], D["z_deck_top"], imu_slots=True), qty=1, mat="PLA or PETG",
                            rot=((1, 0, 0), 180), orient="Top face on bed, feet up", supports="None", blockers=[]),
}

OPTIONAL = {
    "castor_pad_shim_1mm": dict(fn=lambda: castor_pad_shim(1.0), qty=4, mat="PETG", rot=None,
                            orient="Flat", supports="None", blockers=["castor.hole_pitch"]),
}

COUPONS = {
    "C1_motor_face_coupon": dict(fn=coupon_motor_face, qty=1, mat="PETG", rot=((1, 0, 0), -90),
                                 orient="6-hole face on bed", supports="None", blockers=[]),
    "C2_castor_pattern_coupon": dict(fn=coupon_castor, qty=1, mat="PLA or PETG", rot=None, orient="Flat", supports="None", blockers=[]),
    "C3_xt60_panel_coupon": dict(fn=coupon_xt60, qty=1, mat="PLA or PETG", rot=((1, 0, 0), 90), orient="Flat", supports="None", blockers=[]),
    "C4_mdd10a_standoff_coupon": dict(fn=coupon_mdd10a, qty=1, mat="PLA or PETG", rot=None, orient="Frame on bed", supports="None", blockers=[]),
    "C5_camera_mount_coupon": dict(fn=coupon_camera, qty=1, mat="PLA or PETG", rot=((0, 1, 0), 90), orient="Lens face on bed", supports="None", blockers=[]),
    "C6_fdm_tolerance_coupon": dict(fn=coupon_tolerance, qty=1, mat="PETG", rot=None, orient="Flat", supports="None", blockers=[]),
}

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
