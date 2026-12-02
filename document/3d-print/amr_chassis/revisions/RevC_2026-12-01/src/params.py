"""
Central parametric hardware + design database for the AMR chassis.

Units: millimetres, grams, degrees.
Robot frame (ROS REP-103 style): X forward, Y left, Z up.
Origin: on the floor, directly below the midpoint of the drive-wheel axle
        (i.e. base_footprint; base_link = origin + Z_AXLE).

Every hardware value is a P(value, status, source, note) record so that the
provenance of each number is explicit.  Status codes:

  MFR         manufacturer-specified (official drawing / datasheet)
  DIST        distributor-reported (Farnell, DigiKey, Pi Hut, Pimoroni ...)
  USER        supplied by the project owner in the hardware specification
  DERIVED     calculated from other values (formula given in note)
  PROVISIONAL design allowance chosen by the designer (not a hardware fact)
  UNVERIFIED  best estimate that MUST be measured before the dependent part
              is released for manufacture

Edit values here only; every CAD part, check and export is regenerated from
this file by ``run_pipeline.sh``.
"""
import math


class P:
    __slots__ = ("v", "status", "source", "note")

    def __init__(self, v, status, source="", note=""):
        self.v, self.status, self.source, self.note = v, status, source, note

    def __repr__(self):
        return "P(%r,%s)" % (self.v, self.status)


# ---------------------------------------------------------------------------
# 1. HARDWARE DATABASE
# ---------------------------------------------------------------------------
HW = {
    # ---------------- DC gear motor (DFRobot FIT0185 = Go Lead GB37Y3530-12V-83R)
    "motor": {
        "model": P("DFRobot FIT0185 / GB37Y3530-12V-83R, 131:1, 12 V", "MFR", "wiki.dfrobot.com/fit0185"),
        "qty": P(2, "USER", "Onecall order 3769947"),
        "body_d": P(37.0, "DIST", "Farnell/DigiKey 'Round 37.00 mm dia'"),
        "body_len": P(73.0, "UNVERIFIED", "user spec 'approx 73 mm'", "endpoints + encoder inclusion unknown"),
        "env_len": P(90.0, "USER", "user spec packaging envelope 90x45x45", "measured from mounting face, includes wires"),
        "env_w": P(45.0, "USER", "user spec packaging envelope"),
        "shaft_d": P(6.0, "MFR", "DFRobot product page"),
        "shaft_flat": P(5.5, "UNVERIFIED", "typical 6 mm D-shaft", "D-flat across-flat"),
        "shaft_exposed": P(15.5, "MFR", "DFRobot '0.61 in long' shaft"),
        "shaft_plus_boss": P(21.0, "DIST", "DigiKey 'shaft and bearing 21 mm'"),
        "boss_h": P(5.5, "DERIVED", "21.0 - 15.5", "UNVERIFIED datum - measure"),
        "boss_d": P(12.0, "UNVERIFIED", "typical 37 mm gearbox bearing boss"),
        "hole_n": P(6, "MFR", "DFRobot: six M3 holes, regular hexagon"),
        "hole_adjacent": P(15.5, "MFR", "DFRobot: adjacent centres 15.5 mm"),
        "hole_pcd": P(31.0, "DERIVED", "regular hexagon: PCD = 2 x 15.5"),
        "hole_thread": P("M3", "MFR", "DFRobot"),
        "hole_max_insert": P(3.0, "MFR", "DFRobot caution: <=3 mm into gearbox"),
        "hole_angle0": P(30.0, "PROVISIONAL", "pattern clocking if the shaft is centred", "any clocking works; set to suit cable exit"),
        "shaft_offset": P(7.0, "UNVERIFIED", "DFRobot FIT0186 photo (same GB37Y3530 gearbox face) shows the output shaft "
                          "off-centre; 7 mm is the 37 mm gearbox-family standard (e.g. Pololu 37D)",
                          "MEASURE/LOOK: 0.0 if the shaft is centred on the 37 mm face. The motor is clocked shaft-DOWN"),
        "hole_phase": P(30.0, "UNVERIFIED", "angle from the shaft-offset direction to the nearest face hole",
                        "30 = shaft lies between two holes, 0 = one hole is in line with the shaft"),
        "gearbox_len": P(26.0, "UNVERIFIED", "typical GB37 131:1"),
        "can_d": P(35.0, "UNVERIFIED", "'3530' = 35 mm can"),
        "mass": P(205.0, "MFR", "DFRobot"),
        "stall_torque_Nm": P(4.4, "MFR", "45 kg.cm"),
        "stall_A": P(7.0, "MFR", "DFRobot / Go Lead spec 4-8"),
        "noload_rpm": P(83.0, "MFR", "DFRobot"),
        "rated_torque_Nm": P(1.18, "MFR", "Go Lead spec 2-3: 12 kg.cm rated load"),
    },
    # ---------------- Wheel (The Pi Hut MMP-1170, 65 x 25, 12 mm hex)
    "wheel": {
        "qty": P(2, "USER", "Pi Hut MMP-1170 pair"),
        "d": P(65.0, "DIST", "Pi Hut listing"),
        "w": P(25.0, "DIST", "Pi Hut listing"),
        "hex_af": P(12.0, "DIST", "Pi Hut '12 mm hex'"),
        "hex_socket_depth": P(25.0, "UNVERIFIED", "assumed hub through full width", "measure; changes wheel axial position"),
        "hub_outer_flush": P(True, "UNVERIFIED", "hub outer face flush with tyre"),
        "runout_r": P(1.0, "PROVISIONAL", "radial runout + tyre growth allowance"),
        "bulge_w": P(1.0, "PROVISIONAL", "axial tyre bulge allowance per side"),
        "mass": P(35.0, "UNVERIFIED", "estimate"),
        "mu": P(0.7, "PROVISIONAL", "rubber on sealed lab floor (conservative)"),
    },
    # ---------------- Pololu #2687 12 mm hex adapter, 6 mm shaft, extended
    "adapter": {
        "qty": P(2, "USER", "Pi Hut POL-2687 pair"),
        "len": P(35.0, "MFR", "pololu.com/file/0J853/2687-dimensions.pdf"),
        "hex_af": P(12.0, "MFR", "drawing"),
        "hex_ac": P(13.86, "DERIVED", "12 / cos30"),
        "bore_d": P(6.0, "MFR", "drawing"),
        "bore_depth": P(28.0, "DERIVED", "35 - 7 (M4 thread length)"),
        "m4_depth": P(7.0, "MFR", "drawing"),
        "setscrew_1": P(2.75, "MFR", "drawing, from shaft-entry end"),
        "setscrew_2": P(7.25, "MFR", "drawing, 2.75 + 4.5"),
        "gap_to_boss": P(1.0, "PROVISIONAL", "assembly gap so adapter never rubs the stationary boss"),
        "washer_d": P(9.0, "PROVISIONAL", "M4 washer"),
        "head_stack": P(4.8, "PROVISIONAL", "M4 washer 0.8 + button head 4.0"),
        "mass": P(9.1, "MFR", "pololu specs"),
    },
    # ---------------- Penn Elcom W0960 50 mm swivel castor
    "castor": {
        "qty": P(2, "USER", "CPC TL12234"),
        "height": P(76.0, "USER", "Penn Elcom catalogue drawing (approx.)",
                    "measure floor -> plate top; the braked twin W0995 is listed at 70.5 mm. If lower than 76, "
                    "level the chassis with castor_pad_shim (no reprint of other parts)"),
        "wheel_d": P(50.0, "MFR", "catalogue"),
        "wheel_w": P(20.0, "UNVERIFIED", "estimate"),
        "plate": P(55.0, "USER", "catalogue: 55 x 55 mm plate"),
        "plate_t": P(3.0, "UNVERIFIED", "estimate"),
        "slot_l": P(8.0, "USER", "catalogue: 4 x 8 x 6 slots"),
        "slot_w": P(6.0, "USER", "catalogue"),
        "hole_pitch": P(41.0, "UNVERIFIED", "assumed square pattern centre-to-centre (55 mm plate, 8 x 6 slots)",
                        "not blocking: rocker pads, shims and C2 have diagonal slots for any square pattern "
                        "in D['castor_pitch_range']"),
        "bolt": P("M5", "PROVISIONAL", "6 mm slot width -> M5"),
        "swivel_offset": P(28.0, "UNVERIFIED", "kingpin-to-axle trail estimate"),
        "swivel_r": P(60.0, "PROVISIONAL", "conservative plan swept radius = offset 28 + wheel r 25 + 7 margin",
                      "all clearance checks pass with this conservative envelope"),
        "rivet_d": P(20.0, "PROVISIONAL", "kingpin rivet head recess allowance (generous for a 50 mm castor)"),
        "rivet_h": P(2.0, "UNVERIFIED", "rivet head height allowance"),
        "mass": P(202.0, "USER", "catalogue"),
    },
    # ---------------- Raspberry Pi 5 (official drawing RP-008347)
    "pi5": {
        "pcb_l": P(85.0, "MFR", "RP-008347"),
        "pcb_w": P(56.0, "MFR", "RP-008347"),
        "pcb_t": P(1.6, "UNVERIFIED", "typical"),
        "holes": P([(3.5, 3.5), (61.5, 3.5), (3.5, 52.5), (61.5, 52.5)], "MFR", "RP-008347 (origin bottom-left, USB/Ethernet on right)"),
        "hole_d": P(2.7, "MFR", "RP-008347"),
        "usbc_x": P(11.2, "MFR", "RP-008347 bottom edge"),
        "hdmi_x": P([25.8, 39.2], "MFR", "RP-008347 bottom edge"),
        "eth_overhang": P(3.0, "MFR", "RP-008347 (port overhang beyond PCB)"),
        "port_h": P(16.0, "UNVERIFIED", "USB/Ethernet stack height above PCB"),
        "underside_h": P(2.5, "UNVERIFIED", "bottom components / pins"),
        "csi_zone": P((42.0, 2.0, 58.0, 30.0), "UNVERIFIED", "approx. CAM/DISP connector zone (x0,y0,x1,y1) read from RP-008347"),
        "gpio_zone": P((7.0, 49.0, 58.0, 56.0), "UNVERIFIED", "40-pin header along top edge"),
        "env": P((100.0, 70.0, 35.0), "USER", "packaging envelope"),
        "service": P(35.0, "USER", "30-40 mm connector/cable service space"),
        "mass": P(46.0, "UNVERIFIED", "Pi 5 8 GB"),
    },
    "cooler": {
        "l": P(63.5, "MFR", "RP-008187 Active Cooler drawing"),
        "w": P(42.5, "MFR", "RP-008187"),
        "h": P(13.7, "MFR", "RP-008187 overall incl. push pins", "used conservatively as height above PCB"),
        "fan": P(30.0, "MFR", "RP-008187"),
        "pos": P((2.0, 6.0), "UNVERIFIED", "cooler outline origin on Pi PCB (approx.)"),
        "fan_pos": P((36.0, 14.0), "UNVERIFIED", "fan square origin on Pi PCB (approx.)"),
        "intake_clear": P(10.0, "USER", "min clearance above fan"),
        "mass": P(25.0, "UNVERIFIED", "estimate"),
    },
    # ---------------- Camera Module 3 standard (RP-008153)
    "cam": {
        "qty": P(2, "USER", "RS 219-259"),
        "pcb_w": P(25.0, "MFR", "RP-008153"),
        "pcb_h": P(23.862, "MFR", "RP-008153"),
        "pcb_t": P(1.12, "MFR", "RP-008153"),
        "thick": P(11.3, "MFR", "RP-008153 overall"),
        "holes": P([(2.0, 2.0), (23.0, 2.0), (2.0, 14.5), (23.0, 14.5)], "MFR", "RP-008153 (lens side, FPC at bottom)"),
        "hole_d": P(2.2, "MFR", "RP-008153"),
        "lens": P((12.5, 14.4), "MFR", "RP-008153 lens centre"),
        "housing": P(10.8, "MFR", "RP-008153 square lens housing"),
        "housing_h": P(7.4, "UNVERIFIED", "housing height above PCB front = 11.3-1.12-2.75 (assumed rear-side parts 2.75)"),
        "aperture_d": P(5.75, "MFR", "RP-008153 lens circular feature"),
        "rear_h": P(2.75, "UNVERIFIED", "rear-side connector height"),
        "hfov": P(66.0, "MFR", "raspberrypi.com camera docs"),
        "vfov": P(41.0, "MFR", "raspberrypi.com camera docs"),
        "dfov": P(75.0, "MFR", "raspberrypi.com"),
        "fpc_w": P(16.0, "UNVERIFIED", "FPC width allowance"),
        "mass": P(4.0, "UNVERIFIED", ""),
    },
    # ---------------- Cytron MDD10A Rev2.0 (user manual p.6)
    "mdd10a": {
        "pcb_l": P(84.5, "MFR", "Cytron manual p.6 (~84.5)"),
        "pcb_w": P(62.0, "MFR", "Cytron manual p.6"),
        "hole_px": P(78.74, "MFR", "Cytron manual p.6 (~78.74)", "= 3.100 in exactly: PCB laid out on a 0.1 in grid"),
        "hole_py": P(55.88, "MFR", "Cytron manual p.6 (~55.88)", "= 2.200 in exactly: PCB laid out on a 0.1 in grid"),
        "hole_d": P(3.0, "MFR", "Cytron manual p.6 (~3 mm)"),
        "edge_x": P(2.88, "DERIVED", "(84.5-78.74)/2 - centred assumption, UNVERIFIED"),
        "edge_y": P(3.06, "DERIVED", "(62-55.88)/2 - centred assumption, UNVERIFIED"),
        "comp_h": P(19.0, "UNVERIFIED", "tallest component above PCB (caps / terminal)"),
        "env": P((95.0, 75.0, 25.0), "USER", "packaging envelope"),
        "terminal_service": P(25.0, "USER", "wire space on power-terminal side"),
        "terminal_edge": P("short edge (62 mm)", "MFR", "manual p.7 board layout"),
        "mass": P(50.4, "USER", ""),
    },
    # ---------------- Overlander 2646 3S 2200 mAh LiPo
    "battery": {
        "l": P(101.0, "DIST", "Pimoroni / Wheelspin 101x33x23"),
        "w": P(33.0, "DIST", "Pimoroni"),
        "h": P(23.0, "DIST", "Pimoroni"),
        "tray": P((108.0, 40.0), "USER", "internal tray footprint"),
        "clear_h": P(30.0, "USER", "body clearance height"),
        "cable_space": P(35.0, "USER", "30-40 mm at cable-exit end"),
        "mass": P(169.0, "DIST", "Pimoroni"),
    },
    "buck": {"chip": P((17.0, 10.0, 3.3), "DIST", "gotronic (conflicts with TinyTronics 25x20x7.7)", "UNVERIFIED"),
             "env": P((40.0, 30.0, 15.0), "USER", "module + carrier + connections"), "mass": P(10.0, "UNVERIFIED", "")},
    "imu": {"pcb": P((25.0, 20.0, 7.0), "MFR", "Joy-it SEN-MPU6050"),
            "env": P((35.0, 30.0, 20.0), "USER", ""), "mass": P(1.0, "MFR", "")},
    "llc": {"pcb": P((22.0, 22.0), "DIST", "Pi Hut SOL-333029"), "env": P((30.0, 30.0, 25.0), "USER", ""),
            "mass": P(3.0, "UNVERIFIED", "")},
    "fuse": {"body": P((50.0, 17.2, 12.0), "MFR", "Littelfuse FHAC0001ZXJ drawing (per user spec)"),
             "env": P((60.0, 30.0, 30.0), "USER", "holder body + cap removal"), "mass": P(25.0, "UNVERIFIED", "")},
    "xt60": {
        "flange": P((27.10, 12.10), "MFR", "Multicomp Pro MP011787 datasheet (per user spec)"),
        "depth": P(16.70, "MFR", "datasheet (per user spec)"),
        "hole_pitch": P(21.5, "UNVERIFIED", "assumed: 27.1 mm flange minus 2 x 2.8 mm ear",
                        "not blocking: bracket slots accept 19-24 mm pitch (D['xt60_pitch_range']) with M2.5 screws"),
        "hole_d": P(2.8, "PROVISIONAL", "M2.5 clearance (fits M2.5- and M3-size flange holes)"),
        "cutout": P((16.6, 8.8), "PROVISIONAL", "XT60 housing ~15.6 x 8.1 + 0.35-0.5 mm per side; stays inside the flange"),
        "panel_area": P((35.0, 20.0), "USER", ""),
        "int_depth": P(35.0, "USER", "internal depth for connector + termination"),
        "mass": P(4.0, "UNVERIFIED", ""),
    },
    "ssd": {"env": P((120.0, 45.0, 25.0), "USER", "provisional reservation (connection hardware unconfirmed)"),
            "mass": P(60.0, "UNVERIFIED", "SSD + enclosure estimate")},
    "esp32": {"env": P((65.0, 35.0, 25.0), "USER", "provisional"), "mass": P(10.0, "UNVERIFIED", "")},
    "uwb": {"env": P((60.0, 50.0, 25.0), "USER", "provisional"), "mass": P(20.0, "UNVERIFIED", "")},
    "usb_plug": {"service": P(40.0, "USER", "insertion/removal space beyond socket")},
}


def hw(path):
    """hw('motor.body_d') -> value"""
    a, b = path.split(".")
    return HW[a][b].v


# ---------------------------------------------------------------------------
# 2. MANUFACTURING / FDM PARAMETERS (user spec section 20, provisional)
# ---------------------------------------------------------------------------
FDM = {
    "clr_M2": 2.3, "clr_M25": 2.8, "clr_M3": 3.3, "clr_M4": 4.4, "clr_M5": 5.5,
    "mate_clr": 0.3,          # per side, removable mating parts
    "insert_M3_d": 4.0, "insert_M3_l": 6.0,     # M3 x 5.7 heat-set insert
    "insert_M25_d": 3.5, "insert_M25_l": 5.0,   # M2.5 x 4 heat-set insert
    "selftap_M2_d": 1.7,                         # M2 self-tapping pilot (camera PCB)
    "nut_M3_af": 5.5 + 0.4, "nut_M3_t": 2.4,
    "nut_M5_af": 8.0 + 0.4, "nut_M5_t": 4.0 + 0.3, "nut_M5_recess": 1.5,
    "rib_t": 3.0,
    "bed": (225.0, 185.0, 200.0),   # reference: Ultimaker S3 230x190x200 minus 5 mm margin
    "max_overhang_deg": 45.0,
    "bridge_max": 25.0,
    "density": {"PLA": 1.24, "PETG": 1.27},
}

# ---------------------------------------------------------------------------
# 3. DESIGN PARAMETERS (layout) - all derived from HW where possible
# ---------------------------------------------------------------------------
D = {}
D["z_axle"] = hw("wheel.d") / 2.0                       # 32.5
# Rev B: castors carried by a pivoting rocker beam (statically determinate support)
D["rocker_pad_t"] = 10.0                                # castor pad thickness
D["rocker_gap"] = 6.0                                   # pad-end to chassis gap = roll stop (asin(6/90) = 3.8 deg)
D["z_castor_top"] = hw("castor.height")                 # 76: castor plate top (floor -> plate)
D["z_base_bot"] = D["z_castor_top"] + D["rocker_pad_t"] + D["rocker_gap"]   # 92
D["rocker_web"] = (15.0, 29.0)                          # centre web half-length X, half-width Y
D["rocker_web_zbot"] = 74.5                             # 1.5 mm above the castor swivel envelope top (76 - 3 mm plate)
D["rocker_pivot_z"] = 80.25                             # 3.0 mm wall above and below the 5.6 mm pivot bore
D["rocker_pad_y"] = (32.0, 90.0)                       # castor centre +- 29 (pad edge flush with the body)
D["rocker_pad_hx"] = 37.5
D["clevis_lug_x"] = (15.5, 22.0)                        # |x - castor_x| range of the clevis lugs
D["clevis_bolts"] = [(-29.0, -8.0), (-29.0, 8.0)]       # rel. to (castor_x, 0); M3 into inserts in chassis bosses (rear end,
                                                        # outside the MDD10A terminal service zone)
D["pivot_bolt"] = "M5 x 50 socket head + M5 nyloc + 2 washers"
D["base_t"] = 4.0                                       # user spec 4 mm
D["z_base_top"] = D["z_base_bot"] + D["base_t"]         # 86
D["x_rear"], D["x_front"] = -41.0, 181.0                # chassis outline (222 long)
D["y_half"] = 90.0                                      # 180 wide
D["corner_r"] = 10.0
D["wall_t"] = 3.0                                       # enclosure wall
D["shell_h"] = 90.0                                     # above chassis plate (user: 100 initial, optimised)
D["z_shell_top"] = D["z_base_top"] + D["shell_h"]       # 176
D["cover_t"] = 3.0
D["cover_skirt_h"] = 4.0
D["lower_tier_h"] = 42.0                                # base top -> deck underside
D["z_deck_bot"] = D["z_base_top"] + D["lower_tier_h"]   # 128
D["deck_t"] = 4.0
D["z_deck_top"] = D["z_deck_bot"] + D["deck_t"]         # 132
D["deck_x"] = (-36.0, 176.0)
D["deck_y"] = 86.0
D["grid_pitch"] = 20.0

# drive
D["motor_face_y"] = 2.0 + hw("motor.env_len")           # 92: 4 mm gap between the two 90 mm envelopes
D["mm_wall_t"] = 5.5                                    # motor wall (user 5-6); 5.5 + 2.5 thread = M3x8
D["mm_half_x"] = 24.0
D["mm_collar_y0"] = 70.0                                # collar inner end (gearbox support 70..92)
D["mm_flange_y0"] = 60.0
D["mm_flange_t"] = 8.0
D["motor_bore_d"] = hw("motor.body_d") + 2 * FDM["mate_clr"]   # 37.6
D["motor_body_dz"] = hw("motor.shaft_offset")           # gearbox centre ABOVE the shaft (motor clocked shaft-down)
D["motor_boss_clear_d"] = hw("motor.boss_d") + 2.0      # 14: clearance around the bearing boss
D["castor_pitch_range"] = (36.0, 46.0)                  # square castor bolt patterns accepted by the diagonal slots
D["xt60_pitch_range"] = (19.0, 24.0)                    # XT60 flange-hole pitches accepted by the bracket slots
D["motor_screw_len"] = 8.0                              # M3x8 socket head
D["mm_bolts"] = [(-16.0, 64.0), (16.0, 64.0), (-16.0, 82.0), (16.0, 82.0)]   # (x, |y|) chassis bolts

# castors
D["castor_x"] = 125.0
D["castor_y"] = 61.0                                     # 122 mm apart: two 60 mm swivel sweeps keep 2 mm


# pillars (base -> deck), integrated into the chassis plate
D["pillars"] = [(48.0, 80.7), (150.0, 80.7), (30.0, -80.7), (150.0, -80.7)]   # 0.3 mm off the shell skin
D["pillar_d"] = 12.0
D["pillar_root_d"] = 13.0
D["shell_screw_pillars"] = list(D["pillars"])
D["shell_screw_z"] = D["z_base_top"] + 19.0

# battery bay (on chassis plate, rear, long axis along Y, slides out to the right)
D["bay_x"] = (-35.0, 5.0)                               # inner, 40 mm (user tray 108 x 40)
D["bay_y_end"] = 72.0                                   # closed end (left)
D["bay_wall_t"] = 3.0
D["bay_wall_h"] = 15.0
D["bay_rail_h"] = 5.0                                   # battery sits on rails above bolt heads
D["bay_rails_x"] = (-29.0, -23.0, -6.0)                 # clear of the motor-mount bolt tool corridors at x=-16
D["strap_slots_y"] = (-15.0, 40.0)                      # 20 mm hook-and-loop straps pass through the chassis plate
D["bay_open_x"] = (-37.0, 6.0)                          # shell opening (right wall)
D["bay_open_h"] = 37.0

# motor cable pass-through in chassis plate
D["motor_slot"] = (12.0, 26.0, -14.0, 14.0)

# XT60 bracket (right side, between pillars)
D["xt60_x"] = 54.0                                      # connector centre X
D["xt60_w"] = 33.0                                      # bracket plate width (user panel area 35 -> 33 to fit between pillars)
D["xt60_z"] = D["z_base_top"] + 16.0
D["xt60_foot_dx"] = 12.0                                # foot bolts at xt60_x +- 12 (clear of connector body)
D["xt60_nose"] = 8.0                                    # UNVERIFIED: housing length outside the panel

# MDD10A: long axis along X, terminal block at the FRONT edge
D["mdd_x0"] = 61.0                                      # PCB rear edge
D["mdd_standoff_h"] = 8.0                               # 8 mm: >= 4 mm air gap over flush insert bosses

# level-1 universal plates (centre x, centre y, size x, size y)
D["plate_llc"] = (35.0, 50.0, 30.0, 40.0)
D["plate_buck"] = (115.0, 58.0, 50.0, 36.0)
D["plate_inset"] = {"plate_buck": 8.0}
D["fuse_zone"] = (96.0, 156.0, -74.0, -44.0)

# deck items
D["pi_x_front"] = 114.0                                 # Pi PCB front (USB-C/HDMI/CSI) edge X
D["pi_y0"] = -40.0                                      # Pi PCB right edge (microSD side) Y
D["pi_standoff_h"] = 6.0
D["ssd_zone"] = (-2.0, 43.0, -40.0, 80.0)
D["imu_zone"] = (-32.0, -2.0, -17.5, 17.5)
D["esp32_zone"] = (80.0, 145.0, -85.0, -50.0)
D["mdd_access_slot"] = (138.0, 150.0, -28.0, 28.0)      # deck slot over MDD screw terminals
D["deck_slots"] = [(120.0, 136.0, -48.0, -34.0), (120.0, 136.0, 34.0, 48.0), (45.0, 55.0, -10.0, 10.0)]
D["deck_rib"] = (3.0, 8.0, 30.0)                        # thickness, height, rear ribs run from deck rear edge to X=30

# stereo camera
D["cam_baseline"] = 120.0
D["cam_pitch"] = 0.0                                    # optical axes horizontal (see report)
D["cam_z"] = D["z_deck_top"] + 25.0                    # lens centre height
D["cam_plate_t"] = 4.5
D["cam_standoff_h"] = 2.5
D["cam_plate_front_x"] = 176.0                          # 2 mm behind shell inner face (178)
D["cam_plate_y"] = 75.0
D["cam_foot_x0"] = 155.0
D["cam_window"] = hw("cam.housing") + 2 * 0.6           # 12.0 square housing pass-through
D["shell_cam_hole_d"] = 16.0
D["shell_cam_chamfer"] = 0.0

# UWB riser on cover
D["uwb_riser_xy"] = (0.0, 45.0)
D["uwb_riser_h"] = 30.0
D["uwb_plate"] = (70.0, 60.0)

# vents
D["vent_w"] = 4.0


# ---------------------------------------------------------------------------
# 4. Derived geometry helpers
# ---------------------------------------------------------------------------
def wheel_axial():
    """Axial (|y|) stack-up of the drive train from the motor mounting face."""
    F = D["motor_face_y"]
    boss = hw("motor.boss_h")
    a0 = F + boss + hw("adapter.gap_to_boss")          # adapter shaft-entry end
    a1 = a0 + hw("adapter.len")                         # adapter outer end
    engage = hw("motor.shaft_exposed") - hw("adapter.gap_to_boss")
    w_out = a1                                          # wheel outer face (hub flush, UNVERIFIED)
    w_in = w_out - hw("wheel.w")
    wheel_engage = min(hw("wheel.hex_socket_depth"), hw("wheel.w"))
    head = a1 + hw("adapter.head_stack")
    return dict(face=F, boss_top=F + boss, adapter0=a0, adapter1=a1, shaft_engage=engage,
                wheel_in=w_in, wheel_out=w_out, wheel_c=(w_in + w_out) / 2, wheel_hex_engage=wheel_engage,
                screw_head=head, set1=a0 + hw("adapter.setscrew_1"), set2=a0 + hw("adapter.setscrew_2"),
                track=w_in + w_out, overall_w=2 * head)


def cam_lens_y():
    return [D["cam_baseline"] / 2.0, -D["cam_baseline"] / 2.0]


def pi_to_robot(xp, yp):
    """Pi PCB coords (origin bottom-left, USB/Eth on +x_pi) -> robot XY.
    Bottom edge (USB-C/HDMI/CSI) faces +X (towards the cameras); USB/Eth face +Y."""
    return (D["pi_x_front"] - yp, D["pi_y0"] + xp)


def mdd_holes():
    hx, hy = hw("mdd10a.hole_px"), hw("mdd10a.hole_py")
    x0 = D["mdd_x0"] + hw("mdd10a.edge_x")
    return [(x0, -hy / 2), (x0 + hx, -hy / 2), (x0, hy / 2), (x0 + hx, hy / 2)]


def mdd_rect():
    return (D["mdd_x0"], D["mdd_x0"] + hw("mdd10a.pcb_l"), -hw("mdd10a.pcb_w") / 2, hw("mdd10a.pcb_w") / 2)


def motor_body_z():
    """Gearbox (and face-hole pattern) centre height; the output shaft is at D['z_axle']."""
    return D["z_axle"] + D["motor_body_dz"]


def motor_hole_angles():
    """Angles (deg, in the X-Z plane about the gearbox centre) of the 6 face holes."""
    if D["motor_body_dz"] == 0:
        a0 = hw("motor.hole_angle0")
    else:
        a0 = 270.0 + hw("motor.hole_phase")          # 270 deg = straight down = direction of the shaft
    return [a0 + 60.0 * i for i in range(hw("motor.hole_n"))]


def castor_centres():
    return [(D["castor_x"], D["castor_y"]), (D["castor_x"], -D["castor_y"])]


def clevis_bolt_xy():
    return [(D["castor_x"] + dx, dy) for (dx, dy) in D["clevis_bolts"]]
