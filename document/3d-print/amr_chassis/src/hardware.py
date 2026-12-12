"""Reference models of purchased hardware, placed in the robot frame.

Each item: dict(name, shape, kind, mass, color)
  kind = 'body'      physical solid (must not intersect printed parts)
         'envelope'  packaging / service reservation (must not intersect printed parts
                     nor other envelopes unless listed as compatible)
         'rotating'  swept envelope of a moving part
"""
import math
import FreeCAD as App
import Part
from cadlib import box, cyl_x, cyl_y, cyl_z, hex_z, fuse, V
from params import (HW, D, hw, wheel_axial, pi_to_robot, mdd_rect, mdd_holes, castor_centres, cam_lens_y, motor_body_z,
                    expansion_zone_boxes, castor_shim_stack, clevis_bolt_xy, corner_blocks, joints, solve_joint,
                    NUT_H, LASER)

GREY, DARK, RED, GREEN, BLUE, YEL, ORANGE, WHITE = (
    (0.6, 0.6, 0.62), (0.15, 0.15, 0.17), (0.8, 0.1, 0.1), (0.1, 0.55, 0.2),
    (0.15, 0.3, 0.8), (0.95, 0.8, 0.1), (0.95, 0.5, 0.1), (0.92, 0.92, 0.92))


def _item(name, shape, kind="body", mass=0.0, color=GREY, group="hw"):
    return dict(name=name, shape=shape, kind=kind, mass=mass, color=color, group=group)


def motor(side):
    s = 1 if side == "L" else -1
    za, zb = D["z_axle"], motor_body_z()      # shaft axis / gearbox axis (differ for an off-centre shaft)
    F = D["motor_face_y"]
    gb = hw("motor.gearbox_len")
    r = hw("motor.body_d") / 2
    cl, el = hw("motor.can_len"), hw("motor.encoder_len")
    parts = []
    # Rev E (MFR drawing): gearbox dia 37 (length UNVERIFIED), can dia 34.5 x 30.8, encoder end dia 37 x <15, all coaxial
    # with the gearbox axis zb = shaft axis + 7 mm (motor clocked shaft-down)
    parts.append(cyl_y(r, 0, zb, F - gb, F))
    parts.append(cyl_y(hw("motor.can_d") / 2, 0, zb, F - gb - cl, F - gb))
    parts.append(cyl_y(hw("motor.encoder_d") / 2, 0, zb, F - gb - cl - el, F - gb - cl))
    # boss 12 x 5.8 and the 6 mm shaft to 21.0 from the face (outboard), on the output (wheel) axis za
    bh = hw("motor.boss_h")
    parts.append(cyl_y(hw("motor.boss_d") / 2, 0, za, F, F + bh))
    parts.append(cyl_y(hw("motor.shaft_d") / 2, 0, za, F + bh, F + hw("motor.shaft_plus_boss")))
    body = fuse(parts)
    env = box(-hw("motor.env_w") / 2, hw("motor.env_w") / 2, F - hw("motor.env_len"), F, zb - 22.5, zb + 22.5)
    if s < 0:
        body = body.mirror(V(0, 0, 0), V(0, 1, 0))
        env = env.mirror(V(0, 0, 0), V(0, 1, 0))
    return [_item("motor_" + side, body, "body", hw("motor.mass"), DARK),
            _item("motor_env_" + side, env, "envelope", 0, DARK)]


def drive_train(side):
    s = 1 if side == "L" else -1
    w = wheel_axial()
    za = D["z_axle"]
    hexs = hex_z(hw("adapter.hex_af"), 0, 0, w["adapter0"], w["adapter1"], rot=0)
    hexs.rotate(V(0, 0, 0), V(1, 0, 0), -90)  # z-axis -> +y
    hexs.translate(V(0, 0, za))
    adapter = hexs
    rot_adapter = cyl_y(hw("adapter.hex_ac") / 2, 0, za, w["adapter0"], w["adapter1"])
    wheel = cyl_y(hw("wheel.d") / 2, 0, za, w["wheel_in"], w["wheel_out"])
    wheel = wheel.cut(cyl_y(hw("adapter.hex_ac") / 2 + 0.2, 0, za, w["wheel_in"] - 1, w["wheel_out"] + 1))
    rw = cyl_y(hw("wheel.d") / 2 + hw("wheel.runout_r"), 0, za, w["wheel_in"] - hw("wheel.bulge_w"),
               w["wheel_out"] + hw("wheel.bulge_w"))
    head = cyl_y(hw("adapter.washer_d") / 2, 0, za, w["adapter1"], w["screw_head"])
    items = [(("adapter_" + side), adapter, "body", hw("adapter.mass"), WHITE),
             (("adapter_rot_" + side), rot_adapter, "rotating", 0, WHITE),
             (("wheel_" + side), wheel, "body", hw("wheel.mass"), DARK),
             (("wheel_rot_" + side), rw, "rotating", 0, DARK),
             (("m4_head_" + side), head, "body", 2.0, GREY)]
    out = []
    for n, sh, k, m, c in items:
        if s < 0:
            sh = sh.mirror(V(0, 0, 0), V(0, 1, 0))
        out.append(_item(n, sh, k, m, c))
    return out


def castor(side):
    """Castor at its catalogue height (plate top at castor.height); the nominal shim stack fills the gap to the rocker pad
    underside D['z_castor_top'] (Rev E: 76 + 3 = 79)."""
    xc, yc = castor_centres()[0 if side == "L" else 1]
    H = hw("castor.height")
    pl = hw("castor.plate")
    pt = hw("castor.plate_t")
    s_stack = castor_shim_stack()
    plate = box(xc - pl / 2, xc + pl / 2, yc - pl / 2, yc + pl / 2, H - pt, H)
    king = cyl_z(14, xc, yc, H - pt - 10, H - pt)
    off = hw("castor.swivel_offset")
    R = hw("castor.wheel_d") / 2
    ww = hw("castor.wheel_w")
    # wheel trailing (robot moving forward -> wheel behind kingpin, -X)
    wx = xc - off
    wheel = cyl_y(R, wx, R, yc - ww / 2, yc + ww / 2)
    fork = fuse([box(wx - 6, xc + 12, yc - ww / 2 - 3, yc - ww / 2, R, H - pt - 10),
                 box(wx - 6, xc + 12, yc + ww / 2, yc + ww / 2 + 3, R, H - pt - 10),
                 box(wx - 6, xc + 12, yc - ww / 2 - 3, yc + ww / 2 + 3, H - pt - 14, H - pt - 10)])
    body = fuse([plate, king, fork, wheel])
    sweep = cyl_z(hw("castor.swivel_r"), xc, yc, 0.0, H - pt - 0.01)
    out = [_item("castor_" + side, body, "body", hw("castor.mass"), GREY),
           _item("castor_swivel_" + side, sweep, "rotating", 0, GREY)]
    if s_stack > 0.01:
        shims = box(xc - pl / 2, xc + pl / 2, yc - pl / 2, yc + pl / 2, H, H + s_stack)
        out.append(_item("castor_shims_" + side, shims, "body", round(pl * pl * s_stack * LASER["density"] * 1e-3 * 0.85, 1),
                         (0.62, 0.80, 0.92)))
    return out


def _stack(x, y, z_face, down, parts):
    """Coaxial cylinders stacked away from a face: parts = [(radius, height)], down = True -> towards -Z."""
    out, z = [], z_face
    for r, h in parts:
        z1 = z - h if down else z + h
        out.append(cyl_z(r, x, y, min(z, z1), max(z, z1)))
        z = z1
    return out


def fasteners():
    """Rev F: standard standoffs / spacers and every fastener part outside a clamped stack where it could clash (under the
    chassis = rocker roll zone, under the deck, under the payload plate). Geometry for V05 / V06 / V13 / V16 only; the
    mass is inside the 180 g wiring / fastener allowance."""
    import parts as P
    zb0, zb1 = D["z_base_bot"], D["z_base_top"]
    zd0, zd1 = D["z_deck_bot"], D["z_deck_top"]
    J = {j["id"]: (j, solve_joint(j)) for j in joints()}

    def prot(jid):                                       # largest thread protrusion past the nyloc (tolerance case)
        return max(J[jid][1]["engage"][2], 0.0)
    GOLD = (0.80, 0.65, 0.25)
    out = []
    w7, w6 = (3.5, 0.5), (3.0, 0.5)                      # M3 / M2.5 washers (OD 7 / 6, 0.5 thick)
    # MDD10A: M2.5 x 8 F-F hex standoffs, pan-head screws + washers from below the chassis
    out.append(_item("mdd10a_standoffs", fuse([cyl_z(2.9, x, y, zb1, zb1 + D["mdd_standoff_h"]) for (x, y) in mdd_holes()]),
                     "body", 0.0, GOLD))
    out.append(_item("mdd10a_screws_below", fuse(sum([_stack(x, y, zb0, True, [w6, (2.5, 1.75)]) for (x, y) in mdd_holes()], [])),
                     "body", 0.0, GREY))
    # corner blocks: button-head screws + washers from below the chassis (outside the rocker zone)
    out.append(_item("corner_screws_below", fuse(sum([_stack(cb["cx"], cb["cy"], zb0, True, [w7, (2.85, 1.65)])
                                                      for cb in corner_blocks()], [])), "body", 0.0, GREY))
    # motor-mount bolts: socket heads + washers ON TOP of the chassis (Rev F: the shared one sits on the end-stop foot)
    from params import end_stop_shared_bolts
    shared = end_stop_shared_bolts()
    heads = []
    for (bx, by) in D["mm_bolts"]:
        for s_ in (1, -1):
            z0 = zb1 + (3.0 if (bx, s_ * by) in shared else 0.0)
            heads += _stack(bx, s_ * by, z0, False, [w7, (2.75, 3.0)])
    out.append(_item("motor_mount_bolt_heads", fuse(heads), "body", 0.0, GREY))
    # rocker clevis: socket-head screws + washers under the 5 mm clevis plate
    out.append(_item("clevis_screws_below", fuse(sum([_stack(x, y, zb0 - 5.0, True, [w7, (2.75, 3.0)])
                                                      for (x, y) in clevis_bolt_xy()], [])), "body", 0.0, GREY))
    # Raspberry Pi 5: M2.5 x 6 F-F standoffs on the deck, screw heads + washers under the deck
    pis = [pi_to_robot(*h) for h in hw("pi5.holes")]
    out.append(_item("pi5_standoffs", fuse([cyl_z(2.9, x, y, zd1, zd1 + D["pi_standoff_h"]) for (x, y) in pis]), "body", 0.0, GOLD))
    out.append(_item("pi5_screws_below_deck", fuse(sum([_stack(x, y, zd0, True, [w6, (2.5, 1.75)]) for (x, y) in pis], [])),
                     "body", 0.0, GREY))
    # small plates: nylon spacers (fixing nodes) and F-F standoffs (rest points) under each plate
    for name, zone, level in [(n, z, D["z_base_top"]) for n, z in P.LEVEL1_PLATES.items()] + \
                             [(n, z, D["z_deck_top"]) for n, z in P.DECK_PLATES.items()] + \
                             [("uwb_adapter_plate", P.uwb_zone(), P.payload_top_z())]:
        fix, rest = P.plate_fix_rest(name, zone)
        sp = [cyl_z(3.25, x, y, level, level + D["plate_feet_h"]) for (x, y) in fix]
        sp += [cyl_z(3.2, x, y, level, level + D["plate_feet_h"]) for (x, y) in rest]
        out.append(_item("spacers_" + name, fuse(sp), "body", 0.0, (0.95, 0.95, 0.90)))
    # nyloc nuts + thread protrusion under the deck (deck plates J14, stereo bracket J15) and under the payload plate (J18)
    nut = lambda jid: [w7, (3.2, NUT_H["M3"]), (1.5, prot(jid))]
    under_deck = []
    for name in P.DECK_PLATES:
        fix, _r = P.plate_fix_rest(name, P.DECK_PLATES[name])
        under_deck += sum([_stack(x, y, zd0, True, nut("J14")) for (x, y) in fix], [])
    under_deck += sum([_stack(x, y, zd0, True, nut("J15")) for (x, y) in P.cam_foot_holes()], [])
    out.append(_item("nuts_under_deck", fuse(under_deck), "body", 0.0, GREY))
    zp0 = D["z_shell_top"] + D["cover_t"] + D["payload_gap"]
    fix, _r = P.plate_fix_rest("uwb_adapter_plate", P.uwb_zone())
    out.append(_item("nuts_under_payload", fuse(sum([_stack(x, y, zp0, True, nut("J18")) for (x, y) in fix], [])),
                     "body", 0.0, GREY))
    return out


def battery():
    xc = D["batt_xc"]
    zb = D["z_base_top"] + D["batt_ledge"][1]          # rests on the guide ledges
    y1 = D["batt_y1"]
    y0 = y1 - hw("battery.l")
    body = box(xc - hw("battery.w") / 2, xc + hw("battery.w") / 2, y0, y1, zb, zb + hw("battery.h"))
    lead = box(xc - 8, xc + 8, y0 - hw("battery.cable_space"), y0, zb, zb + 15)
    return [_item("battery", body, "body", hw("battery.mass"), YEL),
            _item("battery_lead_zone", lead, "envelope", 0, YEL)]


def mdd10a():
    x0, x1, y0, y1 = mdd_rect()
    zp = D["z_base_top"] + D["mdd_standoff_h"]
    pcb = box(x0, x1, y0, y1, zp, zp + 1.6)
    comps = box(x0 + 2, x1 - 2, y0 + 2, y1 - 2, zp + 1.6, zp + 1.6 + hw("mdd10a.comp_h"))
    under = box(x0 + 1, x1 - 1, y0 + 1, y1 - 1, zp - 2.0, zp)          # solder joints
    keep = [cyl_z(3.6, hx, hy, zp - 3, zp + 30) for (hx, hy) in mdd_holes()]   # component-free zone round holes
    comps, under = comps.cut(keep), under.cut(keep)
    body = fuse([pcb, comps, under])
    ex, ey, ez = hw("mdd10a.env")
    cx = (x0 + x1) / 2
    zs = D["z_base_top"] + D["mdd_standoff_h"]                # envelope starts on the standoffs (solder side modelled in body)
    env = box(cx - ex / 2, cx + ex / 2, -ey / 2, ey / 2, zs, zs + ez)
    serv = box(x1, x1 + hw("mdd10a.terminal_service"), -ey / 2, ey / 2,
               D["z_base_top"] + D["mdd_standoff_h"], D["z_base_top"] + D["mdd_standoff_h"] + 25)
    return [_item("mdd10a", body, "body", hw("mdd10a.mass"), (0.1, 0.1, 0.1)),
            _item("mdd10a_env", env, "envelope", 0, BLUE),
            _item("mdd10a_terminal_service", serv, "envelope", 0, BLUE)]


def pi5():
    zp = D["z_deck_top"] + D["pi_standoff_h"]
    L, W = hw("pi5.pcb_l"), hw("pi5.pcb_w")

    def rect_pi(xa, ya, xb, yb, z0, z1):
        p = [pi_to_robot(xa, ya), pi_to_robot(xb, yb)]
        return box(p[0][0], p[1][0], p[0][1], p[1][1], z0, z1)
    pcb = rect_pi(0, 0, L, W, zp, zp + 1.6)
    ports = rect_pi(64, 2, L + hw("pi5.eth_overhang"), 54, zp + 1.6, zp + 1.6 + hw("pi5.port_h"))
    cx, cy = hw("cooler.pos")
    cool = rect_pi(cx, cy, cx + hw("cooler.l"), cy + hw("cooler.w"), zp + 1.6, zp + 1.6 + hw("cooler.h"))
    under = rect_pi(1, 1, L - 1, W - 1, zp - hw("pi5.underside_h"), zp)
    for (hx, hy) in hw("pi5.holes"):
        q = pi_to_robot(hx, hy)
        under = under.cut(cyl_z(3.5, q[0], q[1], zp - 5, zp + 1))
    body = fuse([pcb, ports, cool, under])
    # envelopes
    ex, ey, ez = hw("pi5.env")
    c = pi_to_robot(L / 2, W / 2)
    zs = zp
    env = box(c[0] - ey / 2, c[0] + ey / 2, c[1] - ex / 2, c[1] + ex / 2, zs, zs + ez)
    sv = hw("pi5.service")
    usb_serv = rect_pi(L + hw("pi5.eth_overhang"), 2, L + hw("pi5.eth_overhang") + sv, 54, zp, zp + 1.6 + hw("pi5.port_h"))
    usbc_serv = rect_pi(hw("pi5.usbc_x") - 6, -hw("usb_plug.service"), hw("pi5.usbc_x") + 6, 0, zp - 1, zp + 9)
    fx, fy = hw("cooler.fan_pos")
    fan_clear = rect_pi(fx, fy, fx + hw("cooler.fan"), fy + hw("cooler.fan"), zp + 1.6 + hw("cooler.h"),
                        zp + 1.6 + hw("cooler.h") + hw("cooler.intake_clear"))
    g = hw("pi5.gpio_zone")
    gpio_serv = rect_pi(g[0], g[1], g[2], W + 15, zp + 1.6, zp + 1.6 + 20)
    return [_item("pi5", body, "body", hw("pi5.mass") + hw("cooler.mass"), GREEN),
            _item("pi5_env", env, "envelope", 0, GREEN),
            _item("pi5_usb_eth_service", usb_serv, "envelope", 0, GREEN),
            _item("pi5_usbc_service", usbc_serv, "envelope", 0, GREEN),
            _item("pi5_fan_intake", fan_clear, "envelope", 0, GREEN),
            _item("pi5_gpio_service", gpio_serv, "envelope", 0, GREEN)]


def cam_board_origin(yl):
    """Robot-frame placement of the camera PCB: returns (x_front_of_pcb, y_left_edge, z_bottom)."""
    xf = D["cam_plate_front_x"] - D["cam_plate_t"] - D["cam_standoff_h"]  # PCB front face X
    lx, lz = hw("cam.lens")
    # looking along +X at lens side: board local +x = robot -Y (right), local +y = +Z
    return xf, yl + lx, D["cam_z"] - lz


def cameras():
    out = []
    for i, yl in enumerate(cam_lens_y()):
        xf, yleft, zb = cam_board_origin(yl)
        w, h, t = hw("cam.pcb_w"), hw("cam.pcb_h"), hw("cam.pcb_t")
        pcb = box(xf - t, xf, yleft - w, yleft, zb, zb + h)
        hs = hw("cam.housing")
        hh = hw("cam.housing_h")
        hous = box(xf, xf + hh, yl - hs / 2, yl + hs / 2, D["cam_z"] - hs / 2, D["cam_z"] + hs / 2)
        rear = box(xf - t - hw("cam.rear_h"), xf - t, yl - 8.5, yl + 8.5, zb, zb + 8)
        body = fuse([pcb, hous, rear])
        fpc = box(xf - t - 6, xf - t, yl - hw("cam.fpc_w") / 2, yl + hw("cam.fpc_w") / 2, D["z_deck_top"] + 0.5, zb)
        out.append(_item("camera_%d" % i, body, "body", hw("cam.mass"), DARK))
        out.append(_item("camera_fpc_zone_%d" % i, fpc, "envelope", 0, ORANGE))
    return out


def env_box(name, zone, z0, h, color=BLUE, mass=0.0):
    x0, x1, y0, y1 = zone
    return _item(name, box(x0, x1, y0, y1, z0, z0 + h), "envelope", mass, color)


def plate_zone(p):
    cx, cy, sx, sy = p
    return (cx - sx / 2, cx + sx / 2, cy - sy / 2, cy + sy / 2)


def misc():
    zb, zd = D["z_base_top"], D["z_deck_top"]
    out = []
    # level-1 modules on universal plates (plate feet 6 + plate 3 -> module from +9)
    lx = plate_zone(D["plate_llc"]); cx, cy = (lx[0] + lx[1]) / 2, (lx[2] + lx[3]) / 2
    e = hw("llc.env"); out.append(env_box("llc_env", (cx - e[0] / 2, cx + e[0] / 2, cy - e[1] / 2, cy + e[1] / 2), zb + 9, e[2], mass=hw("llc.mass")))
    lx = plate_zone(D["plate_buck"]); cx, cy = (lx[0] + lx[1]) / 2, (lx[2] + lx[3]) / 2
    e = hw("buck.env"); out.append(env_box("buck_env", (cx - e[0] / 2, cx + e[0] / 2, cy - e[1] / 2, cy + e[1] / 2), zb + 9, e[2], mass=hw("buck.mass")))
    out.append(env_box("fuse_env", D["fuse_zone"], zb + 0.01, hw("fuse.env")[2], mass=hw("fuse.mass")))
    # deck modules
    out.append(env_box("ssd_env", D["ssd_zone"], zd + 9, hw("ssd.env")[2], mass=hw("ssd.mass")))
    out.append(env_box("esp32_env", D["esp32_zone"], zd + 9, hw("esp32.env")[2], mass=hw("esp32.mass")))
    out.append(env_box("imu_env", D["imu_zone"], zd + 9, hw("imu.env")[2], mass=hw("imu.mass")))
    # XT60 connector body + termination depth
    xc, zc = D["xt60_x"], D["xt60_z"]
    fl = hw("xt60.flange")
    body = fuse([box(xc - fl[0] / 2, xc + fl[0] / 2, -D["y_half"] - 1.5, -D["y_half"] + 0.0, zc - fl[1] / 2, zc + fl[1] / 2),
                 box(xc - 7.8, xc + 7.8, -D["y_half"] - 1.5 - D["xt60_nose"], -D["y_half"] - 1.5, zc - 4.0, zc + 4.0),
                 box(xc - 8, xc + 8, -D["y_half"] + D["xt60_plate_t"], -D["y_half"] + D["xt60_plate_t"] + hw("xt60.depth"), zc - 4.2, zc + 4.2)])
    out.append(_item("xt60", body, "body", hw("xt60.mass"), YEL))
    pt = D["xt60_plate_t"]
    term = box(xc - 12, xc + 12, -D["y_half"] + pt + hw("xt60.depth"), -D["y_half"] + pt + hw("xt60.int_depth"), zc - 8, zc + 8)
    out.append(_item("xt60_termination", term, "envelope", 0, YEL))
    # (no hardware e-stop: owner decision 2026-12-01, stop via ESP32 command; XT60 unplug = power disconnect)
    ztop = D["z_shell_top"] + D["cover_t"]
    # UWB module on its adapter plate on the payload plate (feet 6 + plate 3)
    ux, uy = D["uwb_riser_xy"]
    zu = ztop + D["payload_gap"] + D["payload_t"] + D["plate_feet_h"] + D["plate_t"]
    e = hw("uwb.env")
    out.append(env_box("uwb_env", (ux - e[0] / 2, ux + e[0] / 2, uy - e[1] / 2, uy + e[1] / 2), zu, e[2], mass=hw("uwb.mass")))
    # future-expansion reference envelopes: documentation only, never physical obstructions (checked free in V15)
    for name, (x0, x1, y0, y1, z0, z1) in expansion_zone_boxes().items():
        out.append(_item("expansion_" + name, box(x0, x1, y0, y1, z0, z1), "reference", 0, (0.3, 0.8, 0.3)))
    return out


def pivot_bolt():
    xc, zp = D["castor_x"], D["rocker_pivot_z"]
    lx1 = D["clevis_lug_x"][1]
    shank = cyl_x(2.45, 0, zp, xc - lx1 - 1.0, xc + lx1 + 6.0)
    head = cyl_x(4.25, 0, zp, xc - lx1 - 1.0 - 5.0, xc - lx1 - 1.0)
    nut = cyl_x(4.6, 0, zp, xc + lx1 + 1.0, xc + lx1 + 6.0)
    washers = [cyl_x(5.0, 0, zp, xc - lx1 - 1.0, xc - lx1 - 0.01), cyl_x(5.0, 0, zp, xc + lx1 + 0.01, xc + lx1 + 1.0)]
    return [_item("pivot_bolt", fuse([shank, head, nut] + washers), "body", 12.0, GREY)]


def all_hardware():
    items = []
    for s in ("L", "R"):
        items += motor(s) + drive_train(s) + castor(s)
    items += battery() + mdd10a() + pi5() + cameras() + misc() + pivot_bolt() + fasteners()
    return items
