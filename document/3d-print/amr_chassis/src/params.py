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
D["base_t"] = 6.0                                       # Rev D: 6 mm (stiffness; heat-set insert fits in any grid hole)
D["z_base_top"] = D["z_base_bot"] + D["base_t"]         # 101 (Rev E)
D["x_rear"], D["x_front"] = -41.0, 181.0                # chassis outline (222 long)
D["y_half"] = 90.0                                      # 180 wide
D["corner_r"] = 10.0
D["wall_t"] = 3.0                                       # enclosure wall
D["shell_h"] = 90.0                                     # above chassis plate (user: 100 initial, optimised)
D["z_shell_top"] = D["z_base_top"] + D["shell_h"]       # 191 (Rev E)
D["cover_t"] = 3.0
D["cover_skirt_h"] = 4.0
D["lower_tier_h"] = 42.0                                # base top -> deck underside
D["z_deck_bot"] = D["z_base_top"] + D["lower_tier_h"]   # 143 (Rev E)
D["deck_t"] = 4.0
D["z_deck_top"] = D["z_deck_bot"] + D["deck_t"]         # 147 (Rev E)
D["deck_x"] = (-36.0, 176.0)
D["deck_y"] = 86.0
D["grid_pitch"] = 20.0                                  # universal M3 mounting grid, aligned to the robot origin
D["chassis_grid_hole_d"] = FDM["insert_M3_d"]           # 4.0: insert-ready (heat-set insert OR loose M3 + nut)
D["deck_grid_hole_d"] = FDM["clr_M3"]                   # 3.4: through-hole, nut underneath (deck is removable)
D["grid_edge_min"] = 9.0                                # min. hole-centre distance to an edge / shell skin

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
D["castor_shim_set"] = [1.0, 2.0, 3.0, 5.0]             # combinable levelling shims (0-11 mm in 1 mm steps), 2 of each


# pillars (base -> deck), integrated into the chassis plate
D["pillars"] = [(48.0, 80.7), (150.0, 80.7), (30.0, -80.7), (150.0, -80.7)]   # 0.3 mm off the shell skin
D["pillar_d"] = 12.0
D["pillar_root_d"] = 13.0
D["shell_screw_pillars"] = list(D["pillars"])
D["shell_screw_z"] = D["z_base_top"] + 19.0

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
D["plate_llc"] = (35.0, 50.0, 30.0, 40.0)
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
D["imu_zone"] = (-32.0, -8.0, -24.0, 24.0)              # Rev D: grid nodes (-20,+-20); IMU centre (-20, -4)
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
D["stud"] = "M3 x 16 set screw (DIN 913)"
D["payload_gap"] = 25.0                                 # cover top -> payload plate underside (cable + air gap)
D["payload_plate"] = (20.0, 160.0, -87.0, 87.0)         # outline x0, x1, y0, y1 (legs on the posts at y = +-80.7)
D["payload_t"] = 4.0
D["payload_rib"] = (3.0, 6.0)                           # perimeter rib width, depth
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

# vents
D["vent_w"] = 4.0


# Future-expansion reference envelopes (Rev D): verified free of every body, envelope and service zone (V15);
# NOT physical obstructions.  name: (x0, x1, y0, y1, z0, z1, interface, note)
D["expansion_zones"] = {
    "CH-X1": (28.0, 54.0, -50.0, 26.0, None, None, "chassis grid (insert-ready)", "rear-centre, between battery and MDD10A"),
    "CH-X2": (142.0, 176.0, 40.0, 73.0, None, None, "chassis grid (insert-ready)", "front-left"),
    "CH-X3": (158.0, 176.0, -73.0, -40.0, None, None, "chassis grid (insert-ready)", "front-right"),
    "DK-X1": (-30.0, 22.0, -80.0, -52.0, None, None, "deck grid", "deck rear-right"),
    "DK-X2": (-30.0, -10.0, 28.0, 80.0, None, None, "deck grid", "deck rear-left"),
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
    ("chassis_grid_hole_mm", "D", "chassis_grid_hole_d", "insert-ready grid hole"),
    ("deck_grid_hole_mm", "D", "deck_grid_hole_d", "deck / payload grid clearance hole"),
    ("m3_clearance_mm", "FDM", "clr_M3", "printed M3 clearance hole"),
    ("mating_clearance_mm", "FDM", "mate_clr", "per side, removable mating parts"),
    ("payload_gap_mm", "D", "payload_gap", "cover top -> payload plate"),
    ("payload_max_mass_kg", "D", "payload_max_mass", "verified payload on the top plate"),
    ("battery_centre_x_mm", "D", "batt_xc", "battery centre X"),
    ("battery_adjust_mm", "D", "batt_adjust", "+- guide / end-stop slot travel"),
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
