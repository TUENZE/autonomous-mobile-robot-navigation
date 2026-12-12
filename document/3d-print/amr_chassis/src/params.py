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

Rev F (2026-12-02): flat plates are laser-cut from acrylic sheet (LASER below); every protruding feature is a separate
printed add-on or a standard part (standoff, spacer). Section LASER and the joint table at the end are new.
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
    # Rev E: dimensions from the manufacturer drawing "37GB-3530-EN MOTOR" (image.dfrobot.com/image/data/FIT0185/
    # FIT0185_Dimension.PNG, copy in datasheets/), cross-checked by the owner against Farnell 3769947 (2026-12-02).
    "motor": {
        "model": P("DFRobot FIT0185 / GB37Y3530-12V-83R, 131:1, 12 V", "MFR", "wiki.dfrobot.com/fit0185; Farnell 3769947"),
        "qty": P(2, "USER", "Onecall order 3769947"),
        "body_d": P(37.0, "MFR", "FIT0185_Dimension: gearbox dia 37.0", "no tolerance on the drawing"),
        "body_len": P(71.8, "DERIVED", "gearbox_len + 30.8 (MFR motor can) + 15 (MFR encoder 'L < 15', upper bound)",
                      "gearbox length 'L' depends on the ratio and is not given on the drawing; the 90 mm USER envelope governs"),
        "env_len": P(90.0, "USER", "user spec packaging envelope 90x45x45", "measured from mounting face, includes wires"),
        "env_w": P(45.0, "USER", "user spec packaging envelope"),
        "shaft_d": P(6.0, "MFR", "FIT0185_Dimension: shaft dia 6.0"),
        "shaft_flat": P(5.5, "MFR", "FIT0185_Dimension: D-flat cross-section 5.5"),
        "dflat_len": P(12.0, "MFR", "FIT0185_Dimension: D-flat length 12.0, measured back from the shaft tip",
                       "no tolerance on the drawing: +-0.2 assumed (ISO 2768-m)"),
        "shaft_plus_boss": P(21.0, "MFR", "FIT0185_Dimension: 21.0 +-0.5 (mounting face -> shaft tip)", "tol +-0.5"),
        "shaft_plus_boss_tol": P(0.5, "MFR", "FIT0185_Dimension: 21.0 +-0.5"),
        "boss_h": P(5.8, "MFR", "FIT0185_Dimension: boss projection 5.8 +-0.3", "tol +-0.3"),
        "boss_h_tol": P(0.3, "MFR", "FIT0185_Dimension: 5.8 +-0.3"),
        "shaft_exposed": P(15.2, "DERIVED", "21.0 - 5.8 (boss top -> shaft tip), range 14.4-16.0 with tolerances"),
        "boss_d": P(12.0, "MFR", "FIT0185_Dimension: boss dia 12.0"),
        "hole_n": P(6, "MFR", "FIT0185_Dimension: 6-M3.0"),
        "hole_adjacent": P(15.5, "DERIVED", "PCD 31 x sin(30 deg) (regular hexagon); DFRobot product page states 15.5"),
        "hole_pcd": P(31.0, "MFR", "FIT0185_Dimension: PCD 31.0, 60 deg spacing"),
        "hole_thread": P("M3", "MFR", "FIT0185_Dimension: 6-M3.0"),
        "hole_max_insert": P(3.0, "MFR", "DFRobot caution: <=3 mm into gearbox"),
        "hole_angle0": P(30.0, "PROVISIONAL", "pattern clocking if the shaft is centred", "unused: the shaft is off-centre (MFR)"),
        "shaft_offset": P(7.0, "MFR", "FIT0185_Dimension: output-shaft eccentricity 7 +-0.1",
                          "the motor is clocked shaft-DOWN (gearbox axis 7 mm above the wheel axle): maximum ground clearance"),
        "shaft_offset_tol": P(0.1, "MFR", "FIT0185_Dimension: 7 +-0.1"),
        "hole_phase": P(30.0, "MFR", "FIT0185_Dimension: the eccentricity direction bisects two adjacent holes "
                        "(holes at 0, 60 ... 300 deg, shaft at 90 deg in the drawing's face view)",
                        "30 = shaft between two holes (MFR); 0 would be a hole in line with the shaft"),
        "gearbox_len": P(26.0, "UNVERIFIED", "typical GB37 131:1", "drawing gives 'L' (ratio dependent), non-critical"),
        "can_d": P(34.5, "MFR", "FIT0185_Dimension: motor can dia 34.5"),
        "encoder_d": P(37.0, "MFR", "FIT0185_Dimension: encoder end view dia 37.0"),
        "can_len": P(30.8, "MFR", "FIT0185_Dimension: 30.8"),
        "encoder_len": P(15.0, "MFR", "FIT0185_Dimension: 'L < 15' (upper bound used)"),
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
        "gap_to_boss": P(0.5, "PROVISIONAL", "minimum adapter-to-boss gap so the adapter never rubs the stationary boss",
                         "Rev E: the adapter position is set by D['adapter_wall_gap']; this is the checked minimum (V09)"),
        "washer_d": P(9.0, "PROVISIONAL", "M4 washer"),
        "head_stack": P(4.8, "PROVISIONAL", "M4 washer 0.8 + button head 4.0"),
        "mass": P(9.1, "MFR", "pololu specs"),
    },
    # ---------------- Penn Elcom W0960 50 mm swivel castor
    # Rev E: Penn Elcom catalogue p.204 (Farnell datasheet 2724147, W0960 drawing) and Penn Elcom R4000 brochure p.2
    # (Farnell 2793234); copies in datasheets/. The official STEP model (3dcontentcentral id 1531217) could not be
    # downloaded (site error page, 2026-12-02): plate thickness, kingpin position and swivel offset stay unverified.
    "castor": {
        "qty": P(2, "USER", "CPC TL12234"),
        "height": P(76.0, "MFR", "W0960 drawing (catalogue p.204): plate face -> wheel bottom 76 mm (3.0 in)",
                    "catalogue sketch without tolerance: a physical measurement is still required to choose the shims"),
        "side_env": P(75.0, "MFR", "W0960 drawing: side-view extent 75 mm (2.95 in), plate edge -> trailing wheel edge"),
        "wheel_d": P(50.0, "MFR", "catalogue p.204: 50 mm / 2 in"),
        "wheel_w": P(22.0, "UNVERIFIED", "Penn Elcom W0997TP 50 mm castor wheel on the same catalogue page: tread 19, hub 22",
                     "not confirmed to be the W0960 wheel"),
        "plate": P(55.0, "MFR", "W0960 drawing: 55 x 55 mm plate"),
        "plate_t": P(3.0, "UNVERIFIED", "estimate (STEP model not obtainable)"),
        "slot_l": P(8.0, "MFR", "W0960 drawing: fixing slots 8 x 6 mm"),
        "slot_w": P(6.0, "MFR", "W0960 drawing: fixing slots 8 x 6 mm"),
        "hole_pitch": P(41.0, "MFR", "Penn Elcom R4000 brochure p.2: '41 mm x 41 mm hole patterns for 50 mm castors "
                        "(W0960, W0995)'; W0995 drawing 41 mm",
                        "nominal; the diagonal slots still accept any square pattern in D['castor_pitch_range']"),
        "bolt": P("M5", "PROVISIONAL", "6 mm slot width -> M5"),
        "swivel_offset": P(22.5, "DERIVED", "side_env 75 - plate/2 27.5 - wheel r 25 (assumes the kingpin at the plate centre)",
                           "used for the castor contact point in V10; UNVERIFIED geometry assumption"),
        "swivel_offset_max": P(28.0, "PROVISIONAL", "conservative bound for the stability check (V10): Rev D estimate, "
                               "5.5 mm more trail than the drawing-derived 22.5 mm",
                               "the payload rating is not raised on the strength of a derived catalogue-sketch value"),
        "swivel_r_drawing": P(48.8, "DERIVED", "sqrt((75 - 27.5)^2 + (22/2)^2): plan sweep implied by the drawing",
                              "assumes the kingpin at the plate centre and a wheel width <= 22 mm"),
        "swivel_r": P(60.0, "PROVISIONAL", "design sweep radius = drawing-derived 48.8 mm + 11 mm margin",
                      "kept conservative because the catalogue sketch is not a toleranced drawing and the STEP model is unavailable"),
        "rivet_d": P(20.0, "PROVISIONAL", "kingpin rivet head recess allowance (generous for a 50 mm castor)"),
        "rivet_h": P(2.0, "UNVERIFIED", "rivet head height allowance"),
        "load_kg": P(40.0, "MFR", "catalogue p.204: carrying weight per wheel 40 kg"),
        "mass": P(202.0, "USER", "owner, Penn Elcom product page (page not reachable from the design workstation)"),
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
    "clr_M2": 2.3, "clr_M25": 2.8, "clr_M3": 3.4, "clr_M4": 4.4, "clr_M5": 5.5,   # Rev D: M3 3.3 -> 3.4
    "mate_clr": 0.3,          # per side, removable mating parts
    "insert_M3_d": 4.0, "insert_M3_l": 6.0,     # M3 x 5.7 heat-set insert
    "insert_M25_d": 3.5, "insert_M25_l": 5.0,   # M2.5 x 4 heat-set insert
    "selftap_M2_d": 1.7,                         # M2 self-tapping pilot (camera PCB)
    "nut_M3_af": 5.5 + 0.4, "nut_M3_t": 2.4,
    "nut_M5_af": 8.0 + 0.4, "nut_M5_t": 4.0 + 0.3, "nut_M5_recess": 1.5,
    "rib_t": 3.0,
    # Rev F: reference bed = a standard full-size printer (Ultimaker S3 230x190, Prusa MK4 250x210, Bambu P1S 256x256)
    # minus margin. Rev F keeps every printed part inside it, so no large-format machine is needed (workshop reply
    # 2026-12-02: the large-bed printer is the bottleneck).
    "bed": (200.0, 190.0, 180.0),
    "max_overhang_deg": 45.0,
    "bridge_max": 25.0,
    "density": {"PLA": 1.24, "PETG": 1.27},
}

# ---------------------------------------------------------------------------
# 2b. LASER-CUTTING PARAMETERS (Rev F: flat plates are laser-cut from acrylic sheet, protruding features are separate
#     printed add-ons or standard hardware - workshop recommendation, 2026-12-02)
# ---------------------------------------------------------------------------
LASER = {
    "material": "cast acrylic (PMMA)",           # Alex Ottway (workshop): "laser cut from acrylic sheet"
    "t_thin": 3.0, "t_thick": 6.0,               # PROVISIONAL: two of the most common laser stock thicknesses; the
                                                 # workshop's stock is to be confirmed (only these two are used)
    "t_tol": 0.5,                                # +- sheet-thickness deviation every bolted joint is checked for (V19)
    "density": 1.19,                             # g/cm3, typical cast PMMA datasheet value (PROVISIONAL)
    "E": 3200.0,                                 # MPa, typical cast PMMA (PROVISIONAL)
    "sigma_t": 70.0,                             # MPa, typical tensile strength of cast PMMA (PROVISIONAL)
    "sigma_static": 5.0,                         # MPa, conservative long-term design stress (crazing), assumption
    "tap_pullout": 250.0,                        # N, allowable pull-out of an M3 thread tapped in >= 5.5 mm acrylic
                                                 # (estimate: ~1.1 kN ultimate / 4.5; no test data - PROVISIONAL)
    # drawn hole sizes (the beam kerf of ~0.1-0.2 mm makes the cut hole slightly larger; no kerf compensation)
    "clr_M3": 3.3, "tap_M3": 2.4, "clr_M25": 2.8, "clr_M5": 5.4,
    "min_web": 2.0,                              # mm, minimum ligament between two cut contours / contour and edge
    "min_feature": 1.8,                          # mm, smallest slot width / hole diameter
    "cutout_r": 2.0,                             # internal corner radius of rectangular cut-outs and notches
    "stock": "clear, from Tilgear",               # the sheets being bought (job sheet text; size = "sheet")
    "sheet": (600.0, 400.0),                     # nested-layout sheet = the stock bought (Tilgear 600 x 400 mm, 2026-12-03;
                                                 # the workshop asked the student to supply the acrylic)
    "sheet_margin": 5.0, "part_gap": 4.0,        # layout margins
}

# ---------------------------------------------------------------------------
# 3. DESIGN PARAMETERS (layout) - all derived from HW where possible
# ---------------------------------------------------------------------------
D = {}
D["z_axle"] = hw("wheel.d") / 2.0                       # 32.5
# Rev B: castors carried by a pivoting rocker beam (statically determinate support)
D["rocker_pad_t"] = 10.0                                # castor pad thickness
D["rocker_gap"] = 6.0                                   # pad-end to chassis gap = roll stop (asin(6/90) = 3.8 deg)
# Rev E: castor datum. The pad underside is FROZEN at the catalogue height + a nominal 3 mm shim stack, so a measured
# castor height never changes a printed part: shim stack = z_castor_top - castor.height (V09 checks 0..11 mm).
# Window: castor heights 68-79 mm (-8 / +3 mm about the 76 mm catalogue value) level with the 1/2/3/5 mm shim set.
D["castor_datum_h"] = 76.0                              # W0960 catalogue height used as the design datum (frozen)
D["castor_shim_nom"] = 3.0                              # nominal shim stack per castor (one 3 mm shim)
D["z_castor_top"] = D["castor_datum_h"] + D["castor_shim_nom"]   # 79: rocker pad underside
D["z_base_bot"] = D["z_castor_top"] + D["rocker_pad_t"] + D["rocker_gap"]   # 95
D["rocker_web"] = (15.0, 29.0)                          # centre web half-length X, half-width Y
# web 1.5 mm above the castor swivel envelope in the worst case (tallest castor in the window, no shim)
D["rocker_web_zbot"] = D["z_castor_top"] - hw("castor.plate_t") + 1.5     # 77.5
D["rocker_pivot_z"] = D["rocker_web_zbot"] + 5.75       # 83.25: 3.0 mm wall above and below the 5.6 mm pivot bore
D["rocker_pad_y"] = (36.0, 94.0)                       # castor centre +- 29 (Rev D: pads 4 mm beyond the body side)
D["rocker_pad_hx"] = 37.5
D["clevis_lug_x"] = (15.5, 22.0)                        # |x - castor_x| range of the clevis lugs
D["clevis_bolts"] = [(-29.0, -8.0), (-29.0, 8.0)]       # rel. to (castor_x, 0); M3 into inserts in chassis bosses (rear end,
                                                        # outside the MDD10A terminal service zone)
D["pivot_bolt"] = "M5 x 55 socket head + M5 nyloc + 2 washers"
D["base_t"] = LASER["t_thick"]                          # Rev F: 6 mm laser-cut acrylic (Rev D/E: 6 mm printed PETG)
D["z_base_top"] = D["z_base_bot"] + D["base_t"]         # 101
D["x_rear"], D["x_front"] = -41.0, 181.0                # chassis outline (222 long)
D["y_half"] = 90.0                                      # 180 wide
D["corner_r"] = 1.0                                     # Rev F: square enclosure of 4 flat panels (Rev E: 10 mm round)
D["wall_t"] = LASER["t_thin"]                           # enclosure panels, 3 mm acrylic
D["shell_h"] = 90.0                                     # above chassis plate (user: 100 initial, optimised)
D["z_shell_top"] = D["z_base_top"] + D["shell_h"]       # 191
D["cover_t"] = LASER["t_thin"]                          # 3 mm acrylic cover
D["cover_skirt_h"] = 0.0                                # Rev F: flat laser-cut cover, located by the 4 post screws
D["lower_tier_h"] = 42.0                                # base top -> deck underside
D["z_deck_bot"] = D["z_base_top"] + D["lower_tier_h"]   # 143
D["deck_t"] = LASER["t_thin"]                           # Rev F: 3 mm acrylic (Rev E: 4 mm PETG + ribs)
D["z_deck_top"] = D["z_deck_bot"] + D["deck_t"]         # 146 (Rev F)
D["deck_x"] = (-36.0, 176.0)
D["deck_y"] = 86.0
D["grid_pitch"] = 20.0                                  # universal M3 mounting grid, aligned to the robot origin
# Rev F: the acrylic chassis grid is TAP-READY (drawn 2.4 -> M3 tap): every fixing on the chassis screws in from the top,
# nothing protrudes below the plate (rocker roll stop, see V13/V19). Heat-set inserts do not work in acrylic.
D["chassis_grid_hole_d"] = LASER["tap_M3"]
D["deck_grid_hole_d"] = LASER["clr_M3"]                 # 3.3 drawn: through-hole, nut underneath (deck is removable)
D["grid_edge_min"] = 9.0                                # min. hole-centre distance to an edge / shell skin
D["laser_plate_r"] = 1.0                                # outer corner radius of the rectangular acrylic parts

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
# Rev E: the mount is cut flat at the nominal gearbox bottom (z 21.0), so the printed bracket is never lower than the
# motor itself; the collar becomes a C-shape with a 6.7 mm slot along its underside.
D["mm_bottom_above_gearbox"] = 0.0
# Rev E: wheel adapter axial position, set at assembly with a 3.5 mm drill shank (or the calliper depth rod) used as a
# feeler between the mount wall and the adapter. Puts both set screws fully on the 12 mm D-flat with >= 0.5 mm margin for
# the full 21 +-0.5 / 5.8 +-0.3 tolerance range while keeping ~2 x shaft-diameter engagement (V09).
D["adapter_wall_gap"] = 3.5
# Owner decisions on release gates: the gate stays recorded on the part, but the part is released without the fit test.
D["waived_gates"] = {"C1": "owner decision 2026-12-02: whole vehicle printed directly, without fit-test coupons"}
D["castor_pitch_range"] = (36.0, 46.0)                  # square castor bolt patterns accepted by the diagonal slots
D["xt60_pitch_range"] = (19.0, 24.0)                    # XT60 flange-hole pitches accepted by the bracket slots
D["motor_screw_len"] = 8.0                              # M3x8 socket head
D["mm_bolts"] = [(-16.0, 64.0), (16.0, 64.0), (-16.0, 82.0), (16.0, 82.0)]   # (x, |y|) chassis bolts

# castors
D["castor_x"] = 125.0
D["castor_y"] = 65.0                                     # Rev D: 130 mm apart -> 10 mm between two 60 mm swivel sweeps
# Rev F: 1 and 2 mm shims printed (too thin for common acrylic stock), 3 and 6 mm shims laser-cut from the two sheets.
# One of each per castor combines to 0-12 mm in 1 mm steps (2 of each are made).
D["castor_shim_set"] = [1.0, 2.0, 3.0, 6.0]
D["castor_shim_laser"] = [3.0, 6.0]
D["castor_shim_slots"] = (39.0, 43.0)                   # Rev F: shim slots accept square patterns 39-43 mm (MFR 41) so the
                                                        # web to the shim edge stays ~3 mm (acrylic); rocker keeps 36-46


# pillars (base -> deck). Rev F: separate printed add-ons (the acrylic chassis is a flat plate). Each pillar spins onto an
# M3 x 12 stud screwed flush into a tapped chassis hole (nothing below the plate) and is tightened with a 10 mm spanner
# on its two flats.
D["pillars"] = [(48.0, 80.7), (150.0, 80.7), (30.0, -80.7), (150.0, -80.7)]   # 0.3 mm off the enclosure panel
D["pillar_d"] = 12.0
D["pillar_flats"] = 10.0                                # across the two spanner flats
D["pillar_hole_depth"] = 8.0                            # insert holes at both ends (studs never bottom)
D["shell_screw_pillars"] = []                           # Rev F: the panels are fixed to the corner blocks, not the pillars
D["shell_screw_z"] = D["z_base_top"] + 19.0
# Rev F enclosure: 4 flat 3 mm acrylic panels (front/rear full width, sides between them) joined by 4 printed corner
# blocks (one design, 4 off). Block insert heights alternate between the two panel faces so the inserts never meet.
D["corner_block"] = 10.0                                # square section
D["corner_ins_a"] = (14.0, -14.0)                       # face 'a' insert heights: z_base_top + 14, z_shell_top - 14
D["corner_ins_b"] = (44.0, -24.0)                       # face 'b': z_base_top + 44 (above the battery opening), top - 24
D["corner_ins_depth"] = 7.0                             # horizontal insert holes (block 10 mm: 3 mm left behind)
D["corner_bottom_depth"] = 8.0                          # vertical insert hole for the chassis screw (from below)
D["deck_notch_clear"] = 1.0                             # deck corner notches around the corner blocks (>= 0.29 x the 2 mm
                                                        # fillet radius so the fillet clears the block corner)
D["xt60_notch_clr"] = 1.0                               # right-panel notch around the XT60 bracket panel (same rule)

# battery zone (Rev D: two adjustable guide rails + adjustable end stop on the grid, no fixed bay)
D["batt_xc"] = -10.0                                    # battery centre X (long axis along Y, slides out to -Y)
D["batt_y1"] = 71.0                                     # battery +Y end (against the end stop)
D["batt_clear"] = 0.5                                   # per side, battery to guide wall
D["batt_guide_y"] = (-40.0, 70.0)                       # guide rail length (ends before the end stop)
D["batt_guide_t"] = 3.0                                 # wall thickness
D["batt_guide_h"] = 18.0                                # wall height above the chassis plate
D["batt_ledge"] = (5.0, 6.0)                            # inward ledge width, height (battery rests 6 mm above the plate)
D["batt_tab_y"] = (-20.0, 40.0)                         # guide fixing tabs on grid rows (clear of the y=+-64 bolt corridors)
D["batt_adjust"] = 4.0                                  # +- slot travel (guides: battery width; end stop: battery length)
D["batt_strap_y"] = (5.0, 60.0)                         # 20 mm hook-and-loop straps pass under the battery through both guides
D["bay_open_x"] = (-29.5, 9.5)                          # shell side opening for battery slide-out
D["bay_open_h"] = 37.0

# motor cable pass-throughs in the chassis plate: power (right, y<0) and encoder (left, y>0) kept apart
D["motor_slot"] = (12.0, 26.0, -18.0, 18.0)             # overall keep-out
D["motor_slots"] = [((19.0, -15.0), (19.0, -7.0), 9.0, "motor power"), ((19.0, 7.0), (19.0, 15.0), 9.0, "encoder")]

# XT60 bracket (right side, between pillars)
D["xt60_x"] = 54.0                                      # connector centre X
D["xt60_w"] = 33.0                                      # bracket plate width (user panel area 35 -> 33 to fit between pillars)
D["xt60_z"] = D["z_base_top"] + 16.0
D["xt60_foot_dx"] = 12.0                                # foot bolts at xt60_x +- 12 (clear of connector body)
D["xt60_plate_t"] = 4.0                                 # Rev D: 4 mm panel (insertion/extraction load)
D["xt60_nose"] = 8.0                                    # UNVERIFIED: housing length outside the panel

# MDD10A: long axis along X, terminal block at the FRONT edge
D["mdd_x0"] = 61.0                                      # PCB rear edge
D["mdd_standoff_h"] = 8.0                               # 8 mm: >= 4 mm air gap over flush insert bosses

# level-1 universal plates (centre x, centre y, size x, size y)
D["plate_llc"] = (39.0, 50.0, 30.0, 40.0)                # Rev F: +4 mm in X (deck-plate nyloc above the old corner)
D["plate_buck"] = (115.0, 58.0, 50.0, 36.0)
D["plate_inset"] = {"plate_buck": 8.0}
D["plate_feet_h"] = 6.0
D["plate_t"] = 3.0
D["fuse_zone"] = (96.0, 156.0, -74.0, -44.0)

# deck items
D["pi_x_front"] = 114.0                                 # Pi PCB front (USB-C/HDMI/CSI) edge X
D["pi_y0"] = -40.0                                      # Pi PCB right edge (microSD side) Y
D["pi_standoff_h"] = 6.0
D["ssd_zone"] = (-6.0, 43.0, -48.0, 72.0)               # Rev D: on grid nodes x {0,20}, y {-40,60}; clear of the mast post
D["imu_zone"] = (-32.0, -8.0, -25.5, 25.5)              # grid nodes (-20,+-20); IMU centre (-20, -4). Rev F: +-25.5 (was
                                                        # +-24, which excluded the +-20 nodes: Rev D/E plate holes missed the grid)
D["esp32_zone"] = (80.0, 142.0, -85.0, -50.0)           # Rev D: grid nodes x {100,120}, y {-80,-60}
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
D["cam_plate_y"] = 73.0                                 # Rev D: 1.7 mm clear of the front mast posts
D["cam_foot_x0"] = 154.0
D["cam_foot_nodes"] = [(160.0, -40.0), (160.0, -20.0), (160.0, 20.0), (160.0, 40.0)]   # Rev D: on the deck grid
D["cam_window"] = hw("cam.housing") + 2 * 0.6           # 12.0 square housing pass-through
D["shell_cam_hole_d"] = 16.0
D["shell_cam_chamfer"] = 0.0

# Rev D: upper expansion level. 4 mast posts stand on the pillar tops (pillar -> deck -> post clamped by an
# M3 x 16 stud), carry the cover and a removable payload plate. All payload loads bypass the cover and the deck.
D["post_d"] = 12.0
D["post_hex_socket"] = (6.0, 8.0)                       # hex-key socket in the post head: AF, depth (insert below it)
D["post_foot_depth"] = 10.0                             # Rev F: foot insert hole (stud B never bottoms)
D["post_head_depth"] = 8.0                              # Rev F: head insert hole below the socket (cover screws, V19)
D["stud"] = "M3 x 16 set screw (DIN 913)"
D["payload_gap"] = 25.0                                 # cover top -> payload plate underside (cable + air gap)
D["payload_plate"] = (20.0, 160.0, -87.0, 87.0)         # outline x0, x1, y0, y1 (spacers on the posts at y = +-80.7)
D["payload_t"] = LASER["t_thin"]                        # Rev F: 3 mm acrylic on 4 printed 25 mm spacers
D["payload_rib"] = (0.0, 0.0)                           # Rev F: no rim (flat laser-cut plate)
D["payload_cable_slots"] = [(95.0, 30.0), (95.0, -30.0)]   # 30 x 10 pass-throughs (payload plate + cover)
D["payload_max_mass"] = 0.35                            # kg, allowable (V10: all static tip angles >= 15 deg, CG 60 mm up,
                                                        # conservative castor trail). Rev E: 0.40 -> 0.35 (chassis +3 mm)
D["tip_angle_min"] = 15.0                               # deg, static stability criterion (~2x the 8 deg design ramp)
D["uwb_nodes"] = (40.0, 80.0, 20.0, 60.0)               # UWB adapter plate on payload-grid nodes x0,x1,y0,y1
D["uwb_riser_xy"] = (60.0, 40.0)                        # UWB module centre (on the payload plate)
# shell apertures for future sensors: list of (face, u, z, d) with face in front/rear/left/right; u = y (front/rear)
# or x (left/right). Teardrop-shaped automatically so the shell still prints without support.
D["shell_apertures"] = []
# cable clip (bolts across two grid nodes)
D["clip"] = (28.0, 10.0, 12.0, 8.0)                     # length, width, inner opening w, h

# vents (Rev F: closed obround slots in the acrylic side panels, >= 3 mm above the bottom edge)
D["vent_w"] = 4.0
D["vents"] = [((60.0, 128.0, 8.0), (140.0, 166.0)),     # (x first, last, pitch), (z0, z1): Pi / ESP32 level
              ((96.0, 152.0, 8.0), (104.0, 120.0))]     # driver / buck / fuse level


# Future-expansion reference envelopes (Rev D): verified free of every body, envelope and service zone (V15);
# NOT physical obstructions.  name: (x0, x1, y0, y1, z0, z1, interface, note)
D["expansion_zones"] = {
    "CH-X1": (28.0, 54.0, -50.0, 26.0, None, None, "chassis grid (tap-ready)", "rear-centre, between battery and MDD10A"),
    "CH-X2": (142.0, 176.0, 45.0, 73.0, None, None, "chassis grid (tap-ready)", "front-left"),        # Rev F: clear of the
    "CH-X3": (158.0, 176.0, -73.0, -45.0, None, None, "chassis grid (tap-ready)", "front-right"),     # deck nylocs
    "DK-X1": (-26.0, 22.0, -80.0, -52.0, None, None, "deck grid", "deck rear-right"),      # Rev F: clear of the corner block
    "DK-X2": (-26.0, -10.0, 28.0, 80.0, None, None, "deck grid", "deck rear-left"),
    "DK-X3": (122.0, 150.0, 28.0, 72.0, None, None, "deck grid", "deck front-left"),
    "PL-X1": (22.0, 158.0, -84.0, 10.0, None, None, "payload grid", "payload plate, right/centre (LiDAR, RGB-D, antennas)"),
    "PL-X2": (92.0, 158.0, 14.0, 74.0, None, None, "payload grid", "payload plate, front-left (beside the UWB adapter)"),
}

# Named key parameters (exported to the FreeCAD spreadsheet as aliases and to docs/KEY_PARAMETERS.md)
PARAM_DOC = [
    ("chassis_length_mm", "D", "x_front", "chassis outline length (x_front - x_rear)"),
    ("chassis_width_mm", "D", "y_half", "half width (full width = 2x)"),
    ("chassis_thickness_mm", "D", "base_t", "main chassis plate"),
    ("deck_thickness_mm", "D", "deck_t", "electronics deck"),
    ("wheel_radius_mm", "D", "z_axle", "driven-wheel rolling radius = axle height"),
    ("castor_mount_height_mm", "HW", "castor.height", "floor -> castor plate top (MFR catalogue drawing; measure to pick shims)"),
    ("castor_datum_height_mm", "D", "castor_datum_h", "frozen design datum for the rocker pads (catalogue height)"),
    ("castor_nominal_shim_mm", "D", "castor_shim_nom", "nominal shim stack per castor (window -8 / +3 mm)"),
    ("motor_mount_bottom_z_mm", "D", "mm_bottom_above_gearbox", "mount underside above the nominal gearbox bottom"),
    ("adapter_wall_gap_mm", "D", "adapter_wall_gap", "wheel adapter to motor-mount wall (3.5 mm drill-shank feeler)"),
    ("castor_swivel_radius_mm", "HW", "castor.swivel_r", "plan swept radius (conservative)"),
    ("castor_centre_y_mm", "D", "castor_y", "castor spacing = 2x"),
    ("castor_x_mm", "D", "castor_x", "castor pivot X = wheelbase to the castor axes"),
    ("rocker_pad_thickness_mm", "D", "rocker_pad_t", "castor pad thickness"),
    ("rocker_gap_mm", "D", "rocker_gap", "pad to chassis gap = roll stop"),
    ("motor_shaft_eccentricity_mm", "HW", "motor.shaft_offset", "output shaft below the gearbox axis"),
    ("motor_hole_phase_deg", "HW", "motor.hole_phase", "eccentricity direction -> nearest face hole"),
    ("motor_mount_pcd_mm", "HW", "motor.hole_pcd", "6 x M3 face-hole pitch circle"),
    ("motor_wall_mm", "D", "mm_wall_t", "motor mounting wall"),
    ("stereo_baseline_mm", "D", "cam_baseline", "camera optical-centre distance"),
    ("camera_height_mm", "D", "cam_z", "lens centre above the floor"),
    ("grid_pitch_mm", "D", "grid_pitch", "universal M3 mounting grid"),
    ("chassis_grid_hole_mm", "D", "chassis_grid_hole_d", "tap-ready grid hole in the 6 mm acrylic chassis (M3 tap), drawn size"),
    ("deck_grid_hole_mm", "D", "deck_grid_hole_d", "deck / payload grid clearance hole (acrylic), drawn size"),
    ("m3_clearance_mm", "FDM", "clr_M3", "printed M3 clearance hole"),
    ("acrylic_thin_mm", "LASER", "t_thin", "acrylic sheet: deck, cover, payload plate, panels, small plates, 3 mm shims"),
    ("acrylic_thick_mm", "LASER", "t_thick", "acrylic sheet: chassis plate, 6 mm shims"),
    ("acrylic_thickness_tol_mm", "LASER", "t_tol", "+- sheet thickness covered by the fastener stack-up check (V19)"),
    ("mating_clearance_mm", "FDM", "mate_clr", "per side, removable mating parts"),
    ("payload_gap_mm", "D", "payload_gap", "cover top -> payload plate"),
    ("payload_max_mass_kg", "D", "payload_max_mass", "verified payload on the top plate"),
    ("battery_centre_x_mm", "D", "batt_xc", "battery centre X"),
    ("battery_adjust_mm", "D", "batt_adjust", "+- guide / end-stop slot travel"),
]


# ---------------------------------------------------------------------------
# Rev F: bolted-joint stack-ups. V19 picks the screw length for every joint from the standard lengths and proves it for the
# nominal sheet thickness AND +-LASER["t_tol"] on every acrylic layer (and +-0.15 mm on printed layers).
#   layers: (label, thickness, tolerance) clamped under the head, washers included
#   target: ("tapped", plate)  thread tapped in the acrylic chassis: engagement 3.5 mm .. thinnest plate (never protrudes)
#           ("insert", depth)  heat-set insert hole in a printed part: engagement >= 3 mm, tip >= 0.5 mm off the bottom
#           ("nut", p_max)     M3 nyloc (4 mm): >= 1 mm thread past the nut, <= p_max (clearance budget below)
#           ("standoff", L)    female-female standoff of length L, one screw from the top only
# ---------------------------------------------------------------------------
STD_LEN = {"M3": [6, 8, 10, 12, 16, 20, 25, 30, 35, 40, 45], "M3_uncommon": [14, 18],
           "M2.5": [4, 5, 6, 8, 10, 12, 16, 20], "M5": [12, 16, 20, 25, 30]}
_TA = LASER["t_tol"]
_PR = 0.15                                                   # printed-layer tolerance (assumed)
WASHER = ("washer", 0.5, 0.0)


def joints():
    """Bolted joints that depend on the Rev F stack (acrylic + printed add-ons). qty = number of screws."""
    tA, tT = LASER["t_thin"], LASER["t_thick"]
    return [
        dict(id="J02", what="Motor mount -> chassis (from the top, into the mount inserts)", size="M3", head="socket cap",
             qty=7, layers=[WASHER, ("chassis acrylic", tT, _TA)], target=("insert", FDM["insert_M3_l"])),
        dict(id="J02b", what="Rear-left motor-mount bolt, through the battery end-stop foot (shared fixing)", size="M3",
             head="socket cap", qty=1, layers=[WASHER, ("end-stop foot (printed)", 3.0, _PR), ("chassis acrylic", tT, _TA)],
             target=("insert", FDM["insert_M3_l"])),
        dict(id="J03", what="Rocker clevis -> chassis (from below, into the tapped chassis)", size="M3", head="socket cap",
             qty=2, layers=[WASHER, ("clevis plate (printed)", 5.0, _PR)], target=("tapped", tT)),
        dict(id="J06", what="Top cover -> mast post head (no payload plate)", size="M3", head="button",
             qty=4, layers=[WASHER, ("cover acrylic", tA, _TA), ("post hex socket (open)", D["post_hex_socket"][1], 0.2)],
             target=("insert", D["post_head_depth"])),
        dict(id="J07", what="Payload plate + spacer + cover -> mast post head", size="M3", head="socket cap",
             qty=4, layers=[WASHER, ("payload acrylic", tA, _TA), ("payload spacer (printed)", D["payload_gap"], _PR),
                            ("cover acrylic", tA, _TA), ("post hex socket (open)", D["post_hex_socket"][1], 0.2)],
             target=("insert", D["post_head_depth"])),
        dict(id="J08", what="Corner block -> chassis (from below)", size="M3", head="button",
             qty=4, layers=[WASHER, ("chassis acrylic", tT, _TA)], target=("insert", D["corner_bottom_depth"])),
        dict(id="J09", what="Enclosure panel -> corner block", size="M3", head="button",
             qty=16, layers=[WASHER, ("panel acrylic", tA, _TA)], target=("insert", D["corner_ins_depth"])),
        dict(id="J10", what="Battery guides (4) + end stop (1) -> chassis grid", size="M3", head="button",
             qty=5, layers=[WASHER, ("tab (printed)", 3.0, _PR)], target=("tapped", tT)),
        dict(id="J11", what="XT60 bracket -> chassis", size="M3", head="socket cap",
             qty=2, layers=[WASHER, ("bracket foot (printed)", 5.0, _PR)], target=("tapped", tT)),
        dict(id="J12", what="plate_llc / plate_buck + 6 mm nylon spacer -> chassis grid", size="M3", head="socket cap",
             qty=None, layers=[WASHER, ("plate acrylic", tA, _TA), ("nylon spacer M3 x 6", D["plate_feet_h"], 0.1)],
             target=("tapped", tT)),
        dict(id="J13", what="Small plates: rest standoff (M3 x 6 F-F hex standoff, screwed from the top only)", size="M3",
             head="button", qty=None, layers=[WASHER, ("plate acrylic", tA, _TA)], target=("standoff", D["plate_feet_h"])),
        dict(id="J14", what="plate_ssd / plate_esp32 / plate_imu + spacer -> deck (nyloc under the deck)", size="M3",
             head="socket cap", qty=None, layers=[WASHER, ("plate acrylic", tA, _TA), ("nylon spacer M3 x 6", D["plate_feet_h"], 0.1),
                                                  ("deck acrylic", tA, _TA), WASHER], target=("nut", 5.0)),
        dict(id="J15", what="Stereo camera bracket -> deck (nyloc under the deck)", size="M3", head="socket cap",
             qty=4, layers=[("bracket foot (printed)", 5.0, _PR), ("deck acrylic", tA, _TA), WASHER], target=("nut", 5.0)),
        dict(id="J16", what="Cable clip -> chassis grid", size="M3", head="button",
             qty=12, layers=[WASHER, ("clip base (printed)", 2.5, _PR)], target=("tapped", tT)),
        dict(id="J17", what="Cable clip -> deck grid (nyloc under the deck), if clips are used on the deck", size="M3",
             head="button", qty=0, layers=[WASHER, ("clip base (printed)", 2.5, _PR), ("deck acrylic", tA, _TA), WASHER],
             target=("nut", 6.0)),
        dict(id="J18", what="uwb_adapter_plate + spacer -> payload plate (nyloc under)", size="M3", head="socket cap",
             qty=None, layers=[WASHER, ("plate acrylic", tA, _TA), ("nylon spacer M3 x 6", D["plate_feet_h"], 0.1),
                               ("payload acrylic", tA, _TA), WASHER], target=("nut", 10.0)),
    ]


NUT_H = {"M3": 4.0, "M2.5": 3.5}                             # nyloc heights (DIN 985)


def _lens(size):
    return [(L, False) for L in STD_LEN[size]] + [(L, True) for L in STD_LEN.get(size + "_uncommon", [])]


def solve_joint(j):
    """Choose the screw length for one joint (V19). Rules per target type (see the table comment above); a length must
    satisfy them for the extreme stack (all layers at -tol and at +tol). Prefers common lengths; for threads into the
    part (insert / tapped / standoff) the longest valid length (most engagement), for nuts the shortest."""
    grip = sum(t for _, t, _ in j["layers"])
    tol = sum(tt for _, _, tt in j["layers"])
    kind, arg = j["target"]
    ok_l = []
    for L, unc in _lens(j["size"]):
        e_nom = L - grip
        e_min, e_max = e_nom - tol, e_nom + tol
        if kind == "tapped":
            ok = e_min >= 3.5 and e_max <= arg - LASER["t_tol"]
            res = dict(engage=(e_min, e_nom, e_max), rule="engagement 3.5 mm .. thinnest plate %.1f mm (no protrusion)"
                       % (arg - LASER["t_tol"]))
        elif kind in ("insert", "standoff"):
            ok = e_min >= 3.0 and e_max <= arg - 0.5
            res = dict(engage=(e_min, e_nom, e_max), rule="engagement >= 3.0 mm, tip >= 0.5 mm off the bottom of the "
                       "%.1f mm %s" % (arg, "insert hole" if kind == "insert" else "standoff"))
        else:
            nh = NUT_H[j["size"]]
            p = (e_min - nh, e_nom - nh, e_max - nh)
            ok = p[0] >= 1.0 and p[2] <= arg
            res = dict(engage=p, rule="thread past the nyloc 1.0 .. %.1f mm" % arg)
        if ok:
            ok_l.append((L, unc, res))
    if not ok_l:
        return dict(ok=False, L=None, uncommon=False, grip=grip, tol=tol, engage=(0, 0, 0), rule="no standard length fits")
    common = [x for x in ok_l if not x[1]] or ok_l
    pick = common[0] if kind == "nut" else common[-1]
    return dict(ok=True, L=pick[0], uncommon=pick[1], grip=grip, tol=tol, **pick[2])


def solve_standoff_joint(j):
    """F-F standoff with a screw from each end: e_bottom, e_top >= 2.0 mm and e_bottom + e_top <= standoff - 0.5."""
    gb = sum(t for _, t, _ in j["bottom"]); tb = sum(tt for _, _, tt in j["bottom"])
    gt = sum(t for _, t, _ in j["top"]); tt_ = sum(tt for _, _, tt in j["top"])
    best = None
    for Lb, ub in _lens(j["size"]):
        for Lt, ut in _lens(j["size"]):
            eb = (Lb - gb - tb, Lb - gb, Lb - gb + tb)
            et = (Lt - gt - tt_, Lt - gt, Lt - gt + tt_)
            if eb[0] >= 2.0 and et[0] >= 2.0 and eb[2] + et[2] <= j["standoff"] - 0.5:
                score = (min(eb[0], et[0]), -(ub + ut))
                if best is None or score > best[0]:
                    best = (score, Lb, Lt, eb, et)
    if best is None:
        return dict(ok=False)
    return dict(ok=True, Lb=best[1], Lt=best[2], eb=best[3], et=best[4])


def castor_bolt_table():
    """Castor M5 bolt length per shim stack s (castor plate + shims + pad, nut in the pad channel): the nut must be
    >= 80 % engaged and the tip >= 1 mm below the pad top -> 10.4 + s <= L - washers <= 12.0 + s (castor plate 3 mm,
    UNVERIFIED). Washers DIN 125 M5, 1.0 mm."""
    pt = hw("castor.plate_t")
    nut_bot = D["rocker_pad_t"] - FDM["nut_M5_t"] - FDM["nut_M5_recess"]       # 4.2 above the pad underside
    lo_off = pt + nut_bot + 0.8 * 4.0
    hi_off = pt + D["rocker_pad_t"] - 1.0
    rows = []
    for s in range(0, int(sum(D["castor_shim_set"])) + 1):
        combo = shim_combination(s)
        pick = None
        for L in STD_LEN["M5"]:
            for w in range(0, 4):
                if lo_off + s <= L - w <= hi_off + s:
                    pick = (L, w)
                    break
            if pick:
                break
        rows.append((s, combo, pick))
    return rows, lo_off, hi_off


def standoff_joints():
    """Two-sided F-F standoff joints (one screw from each end): (id, what, size, standoff L, bottom layers, top layers)."""
    return [
        dict(id="J19", what="Raspberry Pi 5 on M2.5 x 6 F-F standoffs on the deck", size="M2.5", qty=4,
             standoff=D["pi_standoff_h"], bottom=[WASHER, ("deck acrylic", LASER["t_thin"], _TA)],
             top=[("Pi 5 PCB", 1.6, 0.1)]),
        dict(id="J20", what="MDD10A on M2.5 x 8 F-F standoffs on the chassis (bottom screws fitted before the rocker)",
             size="M2.5", qty=4, standoff=D["mdd_standoff_h"], bottom=[WASHER, ("chassis acrylic", LASER["t_thick"], _TA)],
             top=[("MDD10A PCB", 1.6, 0.1)]),
    ]


# ---------------------------------------------------------------------------
# 4. Derived geometry helpers
# ---------------------------------------------------------------------------
def wheel_axial():
    """Axial (|y|) stack-up of the drive train from the motor mounting face (Rev E: the adapter is located from the
    outer face of the motor-mount wall, not from the boss)."""
    F = D["motor_face_y"]
    boss = hw("motor.boss_h")
    a0 = F + D["mm_wall_t"] + D["adapter_wall_gap"]    # adapter shaft-entry end
    a1 = a0 + hw("adapter.len")                         # adapter outer end
    engage = F + hw("motor.shaft_plus_boss") - a0       # nominal shaft length inside the adapter
    w_out = a1                                          # wheel outer face (hub flush, UNVERIFIED)
    w_in = w_out - hw("wheel.w")
    wheel_engage = min(hw("wheel.hex_socket_depth"), hw("wheel.w"))
    head = a1 + hw("adapter.head_stack")
    return dict(face=F, boss_top=F + boss, adapter0=a0, adapter1=a1, shaft_engage=engage, shaft_tip=F + hw("motor.shaft_plus_boss"),
                flat0=F + hw("motor.shaft_plus_boss") - hw("motor.dflat_len"),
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


# Rev E: manufacturer face-hole coordinates (FIT0185_Dimension, owner cross-check 2026-12-02). Origin = gearbox-face
# centre, output shaft at (0, +7) in the drawing's face view. V08 compares the generated CAD against this table.
MOTOR_FACE_MFR = dict(shaft=(0.0, 7.0), holes=[(15.5, 0.0), (7.75, 13.423), (-7.75, 13.423), (-15.5, 0.0),
                                               (-7.75, -13.423), (7.75, -13.423)])


def motor_mount_bottom_z():
    """Underside of the motor mount (Rev E: flush with the nominal gearbox bottom)."""
    return motor_body_z() - hw("motor.body_d") / 2.0 + D["mm_bottom_above_gearbox"]


def castor_shim_stack():
    """Shim stack needed between the castor plate and the rocker pad for the current castor.height."""
    return D["z_castor_top"] - hw("castor.height")


def shim_combination(s, shims=None):
    """Smallest combination of the printed shim set (2 of each size) that makes s (mm, rounded to 1 mm); None if impossible."""
    import itertools
    shims = shims or D["castor_shim_set"]
    target = int(round(s))
    if target == 0:
        return []
    best = None
    for n in range(1, len(shims) + 1):
        for combo in itertools.combinations(shims, n):
            if abs(sum(combo) - target) < 1e-6 and (best is None or len(combo) < len(best)):
                best = list(combo)
        if best:
            break
    return best


def expansion_zone_boxes():
    """Expansion zones with their Z range filled in from the level they belong to."""
    zc = D["z_shell_top"] + D["cover_t"]
    zp = zc + D["payload_gap"] + D["payload_t"]
    lv = {"CH": (D["z_base_top"] + 0.5, D["z_deck_bot"] - 0.5),
          "DK": (D["z_deck_top"] + 0.5, D["z_shell_top"] - D["cover_skirt_h"] - 0.5),
          "PL": (zp + 0.5, zp + 120.0)}
    out = {}
    for n, (x0, x1, y0, y1, z0, z1, _i, _note) in D["expansion_zones"].items():
        za, zb = lv[n[:2]]
        out[n] = (x0, x1, y0, y1, za if z0 is None else z0, zb if z1 is None else z1)
    return out


def grid_nodes_in(x0, x1, y0, y1, inset=4.5, pitch=None):
    """Grid nodes (multiples of the grid pitch) lying at least `inset` inside a rectangle."""
    p = pitch or D["grid_pitch"]
    xs = [p * i for i in range(int(math.ceil((x0 + inset) / p)), int(math.floor((x1 - inset) / p)) + 1)]
    ys = [p * j for j in range(int(math.ceil((y0 + inset) / p)), int(math.floor((y1 - inset) / p)) + 1)]
    return xs, ys


def plate_fix_nodes(zone, inset=4.5):
    """Universal adapter plates fix to grid nodes: the extreme nodes inside the plate outline (2 or 4 points)."""
    xs, ys = grid_nodes_in(*zone, inset=inset)
    if not xs or not ys:
        return []
    return sorted({(x, y) for x in (xs[0], xs[-1]) for y in (ys[0], ys[-1])})


def castor_centres():
    return [(D["castor_x"], D["castor_y"]), (D["castor_x"], -D["castor_y"])]


def clevis_bolt_xy():
    return [(D["castor_x"] + dx, dy) for (dx, dy) in D["clevis_bolts"]]


def end_stop_shared_bolts():
    """Rev F: motor-mount bolts that pass through the battery end-stop foot (the grid node next to them cannot exist)."""
    xa, xb = D["batt_xc"] - hw("battery.w") / 2 + 1.0, D["batt_xc"] + hw("battery.w") / 2 - 1.0
    return [(bx, by) for (bx, by) in D["mm_bolts"] if xa < bx < xb and by > D["batt_y1"]]


def end_stop_nodes():
    """Grid nodes used by the battery end stop: inside its foot and >= 9 mm from every motor-mount bolt."""
    xa, xb = D["batt_xc"] - hw("battery.w") / 2 + 1.0, D["batt_xc"] + hw("battery.w") / 2 - 1.0
    bolts = [(bx, s_ * by) for (bx, by) in D["mm_bolts"] for s_ in (1, -1)]
    return [(nx, 80.0) for nx in grid_nodes_in(xa, xb, 0, 1, inset=4.0)[0]
            if all(math.hypot(nx - bx, 80.0 - by) >= 9.0 for (bx, by) in bolts)]


def corner_blocks():
    """Rev F enclosure corner blocks, inside the 4 panel corners. Faces are (axis, sign) of the outward normals touching a
    panel. The same printed design is used 4 times: going anticlockwise (seen from above) face 'a' comes before face 'b'.
    Returns dicts: key, x0, x1, y0, y1, centre (cx, cy), a, b."""
    t, B = D["wall_t"], D["corner_block"]
    x0, x1, yh = D["x_rear"], D["x_front"], D["y_half"]
    out = []
    for key, sx, sy, a, b in (("FL", 1, 1, ("x", 1), ("y", 1)), ("FR", 1, -1, ("y", -1), ("x", 1)),
                              ("RL", -1, 1, ("y", 1), ("x", -1)), ("RR", -1, -1, ("x", -1), ("y", -1))):
        xa = (x1 - t - B, x1 - t) if sx > 0 else (x0 + t, x0 + t + B)
        ya = (yh - t - B, yh - t) if sy > 0 else (-yh + t, -yh + t + B)
        out.append(dict(key=key, x0=xa[0], x1=xa[1], y0=ya[0], y1=ya[1], cx=(xa[0] + xa[1]) / 2, cy=(ya[0] + ya[1]) / 2,
                        a=a, b=b))
    return out


def corner_insert_heights(face_key):
    """Absolute Z of the two horizontal inserts in face 'a' or 'b' of a corner block."""
    lo, hi = D["corner_ins_" + face_key]
    return (D["z_base_top"] + lo, D["z_shell_top"] + hi)
