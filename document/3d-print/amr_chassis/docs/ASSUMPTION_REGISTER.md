# Hardware dimension & assumption register (auto-generated from `src/params.py`)

Status: **MFR** manufacturer drawing/datasheet - **MFR-APPROX** manufacturer value given only as '~' - **DIST** distributor listing - **USER** owner's hardware specification - **DERIVED** calculated - **PROVISIONAL** design allowance - **UNVERIFIED** estimate that must be measured.

Rows marked *blocks* hold the listed part(s) at **HOLD** in the manufacturing manifest until the value is measured and the status in `params.py` is changed to MFR/USER (measured).

| Key | Value | Status | Source | Note | Blocks release of |
|---|---|---|---|---|---|
| `buck.mass` | 10 | UNVERIFIED |  |  | - |
| `cam.fpc_w` | 16 | UNVERIFIED | FPC width allowance |  | - |
| `cam.housing_h` | 7.4 | UNVERIFIED | housing height above PCB front = 11.3-1.12-2.75 (assumed rear-side parts 2.75) |  | - |
| `cam.mass` | 4 | UNVERIFIED |  |  | - |
| `cam.rear_h` | 2.75 | UNVERIFIED | rear-side connector height |  | - |
| `castor.plate_t` | 3 | UNVERIFIED | estimate (STEP model not obtainable) |  | - |
| `castor.rivet_h` | 2 | UNVERIFIED | rivet head height allowance |  | - |
| `castor.wheel_w` | 22 | UNVERIFIED | Penn Elcom W0997TP 50 mm castor wheel on the same catalogue page: tread 19, hub 22 | not confirmed to be the W0960 wheel | - |
| `cooler.fan_pos` | (36.0, 14.0) | UNVERIFIED | fan square origin on Pi PCB (approx.) |  | - |
| `cooler.mass` | 25 | UNVERIFIED | estimate |  | - |
| `cooler.pos` | (2.0, 6.0) | UNVERIFIED | cooler outline origin on Pi PCB (approx.) |  | - |
| `esp32.mass` | 10 | UNVERIFIED |  |  | - |
| `fuse.mass` | 25 | UNVERIFIED |  |  | - |
| `llc.mass` | 3 | UNVERIFIED |  |  | - |
| `mdd10a.comp_h` | 19 | UNVERIFIED | tallest component above PCB (caps / terminal) |  | - |
| `motor.gearbox_len` | 26 | UNVERIFIED | typical GB37 131:1 | drawing gives 'L' (ratio dependent), non-critical | - |
| `pi5.csi_zone` | (42.0, 2.0, 58.0, 30.0) | UNVERIFIED | approx. CAM/DISP connector zone (x0,y0,x1,y1) read from RP-008347 |  | - |
| `pi5.gpio_zone` | (7.0, 49.0, 58.0, 56.0) | UNVERIFIED | 40-pin header along top edge |  | - |
| `pi5.mass` | 46 | UNVERIFIED | Pi 5 8 GB |  | - |
| `pi5.pcb_t` | 1.6 | UNVERIFIED | typical |  | - |
| `pi5.port_h` | 16 | UNVERIFIED | USB/Ethernet stack height above PCB |  | - |
| `pi5.underside_h` | 2.5 | UNVERIFIED | bottom components / pins |  | - |
| `ssd.mass` | 60 | UNVERIFIED | SSD + enclosure estimate |  | - |
| `uwb.mass` | 20 | UNVERIFIED |  |  | - |
| `wheel.hex_socket_depth` | 25 | UNVERIFIED | assumed hub through full width | measure; changes wheel axial position | - |
| `wheel.hub_outer_flush` | True | UNVERIFIED | hub outer face flush with tyre |  | - |
| `wheel.mass` | 35 | UNVERIFIED | estimate |  | - |
| `xt60.hole_pitch` | 21.5 | UNVERIFIED | assumed: 27.1 mm flange minus 2 x 2.8 mm ear | not blocking: bracket slots accept 19-24 mm pitch (D['xt60_pitch_range']) with M2.5 screws | - |
| `xt60.mass` | 4 | UNVERIFIED |  |  | - |
| `adapter.gap_to_boss` | 0.5 | PROVISIONAL | minimum adapter-to-boss gap so the adapter never rubs the stationary boss | Rev E: the adapter position is set by D['adapter_wall_gap']; this is the checked minimum (V09) | - |
| `adapter.head_stack` | 4.8 | PROVISIONAL | M4 washer 0.8 + button head 4.0 |  | - |
| `adapter.washer_d` | 9 | PROVISIONAL | M4 washer |  | - |
| `castor.bolt` | M5 | PROVISIONAL | 6 mm slot width -> M5 |  | - |
| `castor.rivet_d` | 20 | PROVISIONAL | kingpin rivet head recess allowance (generous for a 50 mm castor) |  | - |
| `castor.swivel_offset_max` | 28 | PROVISIONAL | conservative bound for the stability check (V10): Rev D estimate, 5.5 mm more trail than the drawing-derived 22.5 mm | the payload rating is not raised on the strength of a derived catalogue-sketch value | - |
| `castor.swivel_r` | 60 | PROVISIONAL | design sweep radius = drawing-derived 48.8 mm + 11 mm margin | kept conservative because the catalogue sketch is not a toleranced drawing and the STEP model is unavailable | - |
| `motor.hole_angle0` | 30 | PROVISIONAL | pattern clocking if the shaft is centred | unused: the shaft is off-centre (MFR) | - |
| `wheel.bulge_w` | 1 | PROVISIONAL | axial tyre bulge allowance per side |  | - |
| `wheel.mu` | 0.7 | PROVISIONAL | rubber on sealed lab floor (conservative) |  | - |
| `wheel.runout_r` | 1 | PROVISIONAL | radial runout + tyre growth allowance |  | - |
| `xt60.cutout` | (16.6, 8.8) | PROVISIONAL | XT60 housing ~15.6 x 8.1 + 0.35-0.5 mm per side; stays inside the flange |  | - |
| `xt60.hole_d` | 2.8 | PROVISIONAL | M2.5 clearance (fits M2.5- and M3-size flange holes) |  | - |
| `adapter.bore_depth` | 28 | DERIVED | 35 - 7 (M4 thread length) |  | - |
| `adapter.hex_ac` | 13.86 | DERIVED | 12 / cos30 |  | - |
| `castor.swivel_offset` | 22.5 | DERIVED | side_env 75 - plate/2 27.5 - wheel r 25 (assumes the kingpin at the plate centre) | used for the castor contact point in V10; UNVERIFIED geometry assumption | - |
| `castor.swivel_r_drawing` | 48.8 | DERIVED | sqrt((75 - 27.5)^2 + (22/2)^2): plan sweep implied by the drawing | assumes the kingpin at the plate centre and a wheel width <= 22 mm | - |
| `mdd10a.edge_x` | 2.88 | DERIVED | (84.5-78.74)/2 - centred assumption, UNVERIFIED |  | - |
| `mdd10a.edge_y` | 3.06 | DERIVED | (62-55.88)/2 - centred assumption, UNVERIFIED |  | - |
| `motor.body_len` | 71.8 | DERIVED | gearbox_len + 30.8 (MFR motor can) + 15 (MFR encoder 'L < 15', upper bound) | gearbox length 'L' depends on the ratio and is not given on the drawing; the 90 mm USER envelope governs | - |
| `motor.hole_adjacent` | 15.5 | DERIVED | PCD 31 x sin(30 deg) (regular hexagon); DFRobot product page states 15.5 |  | - |
| `motor.shaft_exposed` | 15.2 | DERIVED | 21.0 - 5.8 (boss top -> shaft tip), range 14.4-16.0 with tolerances |  | - |
| `battery.h` | 23 | DIST | Pimoroni |  | - |
| `battery.l` | 101 | DIST | Pimoroni / Wheelspin 101x33x23 |  | - |
| `battery.mass` | 169 | DIST | Pimoroni |  | - |
| `battery.w` | 33 | DIST | Pimoroni |  | - |
| `buck.chip` | (17.0, 10.0, 3.3) | DIST | gotronic (conflicts with TinyTronics 25x20x7.7) | UNVERIFIED | - |
| `llc.pcb` | (22.0, 22.0) | DIST | Pi Hut SOL-333029 |  | - |
| `wheel.d` | 65 | DIST | Pi Hut listing |  | - |
| `wheel.hex_af` | 12 | DIST | Pi Hut '12 mm hex' |  | - |
| `wheel.w` | 25 | DIST | Pi Hut listing |  | - |
| `adapter.qty` | 2 | USER | Pi Hut POL-2687 pair |  | - |
| `battery.cable_space` | 35 | USER | 30-40 mm at cable-exit end |  | - |
| `battery.clear_h` | 30 | USER | body clearance height |  | - |
| `battery.tray` | (108.0, 40.0) | USER | internal tray footprint |  | - |
| `buck.env` | (40.0, 30.0, 15.0) | USER | module + carrier + connections |  | - |
| `cam.qty` | 2 | USER | RS 219-259 |  | - |
| `castor.mass` | 202 | USER | owner, Penn Elcom product page (page not reachable from the design workstation) |  | - |
| `castor.qty` | 2 | USER | CPC TL12234 |  | - |
| `cooler.intake_clear` | 10 | USER | min clearance above fan |  | - |
| `esp32.env` | (65.0, 35.0, 25.0) | USER | provisional |  | - |
| `fuse.env` | (60.0, 30.0, 30.0) | USER | holder body + cap removal |  | - |
| `imu.env` | (35.0, 30.0, 20.0) | USER |  |  | - |
| `llc.env` | (30.0, 30.0, 25.0) | USER |  |  | - |
| `mdd10a.env` | (95.0, 75.0, 25.0) | USER | packaging envelope |  | - |
| `mdd10a.mass` | 50.4 | USER |  |  | - |
| `mdd10a.terminal_service` | 25 | USER | wire space on power-terminal side |  | - |
| `motor.env_len` | 90 | USER | user spec packaging envelope 90x45x45 | measured from mounting face, includes wires | - |
| `motor.env_w` | 45 | USER | user spec packaging envelope |  | - |
| `motor.qty` | 2 | USER | Onecall order 3769947 |  | - |
| `pi5.env` | (100.0, 70.0, 35.0) | USER | packaging envelope |  | - |
| `pi5.service` | 35 | USER | 30-40 mm connector/cable service space |  | - |
| `ssd.env` | (120.0, 45.0, 25.0) | USER | provisional reservation (connection hardware unconfirmed) |  | - |
| `usb_plug.service` | 40 | USER | insertion/removal space beyond socket |  | - |
| `uwb.env` | (60.0, 50.0, 25.0) | USER | provisional |  | - |
| `wheel.qty` | 2 | USER | Pi Hut MMP-1170 pair |  | - |
| `xt60.int_depth` | 35 | USER | internal depth for connector + termination |  | - |
| `xt60.panel_area` | (35.0, 20.0) | USER |  |  | - |
| `adapter.bore_d` | 6 | MFR | drawing |  | - |
| `adapter.hex_af` | 12 | MFR | drawing |  | - |
| `adapter.len` | 35 | MFR | pololu.com/file/0J853/2687-dimensions.pdf |  | - |
| `adapter.m4_depth` | 7 | MFR | drawing |  | - |
| `adapter.mass` | 9.1 | MFR | pololu specs |  | - |
| `adapter.setscrew_1` | 2.75 | MFR | drawing, from shaft-entry end |  | - |
| `adapter.setscrew_2` | 7.25 | MFR | drawing, 2.75 + 4.5 |  | - |
| `cam.aperture_d` | 5.75 | MFR | RP-008153 lens circular feature |  | - |
| `cam.dfov` | 75 | MFR | raspberrypi.com |  | - |
| `cam.hfov` | 66 | MFR | raspberrypi.com camera docs |  | - |
| `cam.hole_d` | 2.2 | MFR | RP-008153 |  | - |
| `cam.holes` | [(2.0, 2.0), (23.0, 2.0), (2.0, 14.5), (23.0, 14.5)] | MFR | RP-008153 (lens side, FPC at bottom) |  | - |
| `cam.housing` | 10.8 | MFR | RP-008153 square lens housing |  | - |
| `cam.lens` | (12.5, 14.4) | MFR | RP-008153 lens centre |  | - |
| `cam.pcb_h` | 23.862 | MFR | RP-008153 |  | - |
| `cam.pcb_t` | 1.12 | MFR | RP-008153 |  | - |
| `cam.pcb_w` | 25 | MFR | RP-008153 |  | - |
| `cam.thick` | 11.3 | MFR | RP-008153 overall |  | - |
| `cam.vfov` | 41 | MFR | raspberrypi.com camera docs |  | - |
| `castor.height` | 76 | MFR | W0960 drawing (catalogue p.204): plate face -> wheel bottom 76 mm (3.0 in) | catalogue sketch without tolerance: a physical measurement is still required to choose the shims | - |
| `castor.hole_pitch` | 41 | MFR | Penn Elcom R4000 brochure p.2: '41 mm x 41 mm hole patterns for 50 mm castors (W0960, W0995)'; W0995 drawing 41 mm | nominal; the diagonal slots still accept any square pattern in D['castor_pitch_range'] | - |
| `castor.load_kg` | 40 | MFR | catalogue p.204: carrying weight per wheel 40 kg |  | - |
| `castor.plate` | 55 | MFR | W0960 drawing: 55 x 55 mm plate |  | rocker_beam |
| `castor.side_env` | 75 | MFR | W0960 drawing: side-view extent 75 mm (2.95 in), plate edge -> trailing wheel edge |  | - |
| `castor.slot_l` | 8 | MFR | W0960 drawing: fixing slots 8 x 6 mm |  | - |
| `castor.slot_w` | 6 | MFR | W0960 drawing: fixing slots 8 x 6 mm |  | - |
| `castor.wheel_d` | 50 | MFR | catalogue p.204: 50 mm / 2 in |  | - |
| `cooler.fan` | 30 | MFR | RP-008187 |  | - |
| `cooler.h` | 13.7 | MFR | RP-008187 overall incl. push pins | used conservatively as height above PCB | - |
| `cooler.l` | 63.5 | MFR | RP-008187 Active Cooler drawing |  | - |
| `cooler.w` | 42.5 | MFR | RP-008187 |  | - |
| `fuse.body` | (50.0, 17.2, 12.0) | MFR | Littelfuse FHAC0001ZXJ drawing (per user spec) |  | - |
| `imu.mass` | 1 | MFR |  |  | - |
| `imu.pcb` | (25.0, 20.0, 7.0) | MFR | Joy-it SEN-MPU6050 |  | - |
| `mdd10a.hole_d` | 3 | MFR | Cytron manual p.6 (~3 mm) |  | - |
| `mdd10a.hole_px` | 78.74 | MFR | Cytron manual p.6 (~78.74) | = 3.100 in exactly: PCB laid out on a 0.1 in grid | chassis_plate |
| `mdd10a.hole_py` | 55.88 | MFR | Cytron manual p.6 (~55.88) | = 2.200 in exactly: PCB laid out on a 0.1 in grid | chassis_plate |
| `mdd10a.pcb_l` | 84.5 | MFR | Cytron manual p.6 (~84.5) |  | - |
| `mdd10a.pcb_w` | 62 | MFR | Cytron manual p.6 |  | - |
| `mdd10a.terminal_edge` | short edge (62 mm) | MFR | manual p.7 board layout |  | - |
| `motor.body_d` | 37 | MFR | FIT0185_Dimension: gearbox dia 37.0 | no tolerance on the drawing | motor_mount_L, motor_mount_R |
| `motor.boss_d` | 12 | MFR | FIT0185_Dimension: boss dia 12.0 |  | motor_mount_L, motor_mount_R |
| `motor.boss_h` | 5.8 | MFR | FIT0185_Dimension: boss projection 5.8 +-0.3 | tol +-0.3 | - |
| `motor.boss_h_tol` | 0.3 | MFR | FIT0185_Dimension: 5.8 +-0.3 |  | - |
| `motor.can_d` | 34.5 | MFR | FIT0185_Dimension: motor can dia 34.5 |  | - |
| `motor.can_len` | 30.8 | MFR | FIT0185_Dimension: 30.8 |  | - |
| `motor.dflat_len` | 12 | MFR | FIT0185_Dimension: D-flat length 12.0, measured back from the shaft tip | no tolerance on the drawing: +-0.2 assumed (ISO 2768-m) | - |
| `motor.encoder_d` | 37 | MFR | FIT0185_Dimension: encoder end view dia 37.0 |  | - |
| `motor.encoder_len` | 15 | MFR | FIT0185_Dimension: 'L < 15' (upper bound used) |  | - |
| `motor.hole_max_insert` | 3 | MFR | DFRobot caution: <=3 mm into gearbox |  | - |
| `motor.hole_n` | 6 | MFR | FIT0185_Dimension: 6-M3.0 |  | - |
| `motor.hole_pcd` | 31 | MFR | FIT0185_Dimension: PCD 31.0, 60 deg spacing |  | motor_mount_L, motor_mount_R |
| `motor.hole_phase` | 30 | MFR | FIT0185_Dimension: the eccentricity direction bisects two adjacent holes (holes at 0, 60 ... 300 deg, shaft at 90 deg in the drawing's face view) | 30 = shaft between two holes (MFR); 0 would be a hole in line with the shaft | motor_mount_L, motor_mount_R |
| `motor.hole_thread` | M3 | MFR | FIT0185_Dimension: 6-M3.0 |  | - |
| `motor.mass` | 205 | MFR | DFRobot |  | - |
| `motor.model` | DFRobot FIT0185 / GB37Y3530-12V-83R, 131:1, 12 V | MFR | wiki.dfrobot.com/fit0185; Farnell 3769947 |  | - |
| `motor.noload_rpm` | 83 | MFR | DFRobot |  | - |
| `motor.rated_torque_Nm` | 1.18 | MFR | Go Lead spec 2-3: 12 kg.cm rated load |  | - |
| `motor.shaft_d` | 6 | MFR | FIT0185_Dimension: shaft dia 6.0 |  | - |
| `motor.shaft_flat` | 5.5 | MFR | FIT0185_Dimension: D-flat cross-section 5.5 |  | - |
| `motor.shaft_offset` | 7 | MFR | FIT0185_Dimension: output-shaft eccentricity 7 +-0.1 | the motor is clocked shaft-DOWN (gearbox axis 7 mm above the wheel axle): maximum ground clearance | motor_mount_L, motor_mount_R |
| `motor.shaft_offset_tol` | 0.1 | MFR | FIT0185_Dimension: 7 +-0.1 |  | - |
| `motor.shaft_plus_boss` | 21 | MFR | FIT0185_Dimension: 21.0 +-0.5 (mounting face -> shaft tip) | tol +-0.5 | motor_mount_L, motor_mount_R |
| `motor.shaft_plus_boss_tol` | 0.5 | MFR | FIT0185_Dimension: 21.0 +-0.5 |  | - |
| `motor.stall_A` | 7 | MFR | DFRobot / Go Lead spec 4-8 |  | - |
| `motor.stall_torque_Nm` | 4.4 | MFR | 45 kg.cm |  | - |
| `pi5.eth_overhang` | 3 | MFR | RP-008347 (port overhang beyond PCB) |  | - |
| `pi5.hdmi_x` | [25.8, 39.2] | MFR | RP-008347 bottom edge |  | - |
| `pi5.hole_d` | 2.7 | MFR | RP-008347 |  | - |
| `pi5.holes` | [(3.5, 3.5), (61.5, 3.5), (3.5, 52.5), (61.5, 52.5)] | MFR | RP-008347 (origin bottom-left, USB/Ethernet on right) |  | - |
| `pi5.pcb_l` | 85 | MFR | RP-008347 |  | - |
| `pi5.pcb_w` | 56 | MFR | RP-008347 |  | - |
| `pi5.usbc_x` | 11.2 | MFR | RP-008347 bottom edge |  | - |
| `xt60.depth` | 16.7 | MFR | datasheet (per user spec) |  | - |
| `xt60.flange` | (27.1, 12.1) | MFR | Multicomp Pro MP011787 datasheet (per user spec) |  | xt60_bracket |

## Key design parameters (`params.D`)

| Parameter | Value |
|---|---|
| `z_axle` | 32.5 |
| `rocker_pad_t` | 10.0 |
| `rocker_gap` | 6.0 |
| `castor_datum_h` | 76.0 |
| `castor_shim_nom` | 3.0 |
| `z_castor_top` | 79.0 |
| `z_base_bot` | 95.0 |
| `rocker_web` | (15.0, 29.0) |
| `rocker_web_zbot` | 77.5 |
| `rocker_pivot_z` | 83.25 |
| `rocker_pad_y` | (36.0, 94.0) |
| `rocker_pad_hx` | 37.5 |
| `clevis_lug_x` | (15.5, 22.0) |
| `clevis_bolts` | [(-29.0, -8.0), (-29.0, 8.0)] |
| `pivot_bolt` | M5 x 55 socket head + M5 nyloc + 2 washers |
| `base_t` | 6.0 |
| `z_base_top` | 101.0 |
| `x_rear` | -41.0 |
| `x_front` | 181.0 |
| `y_half` | 90.0 |
| `corner_r` | 1.0 |
| `wall_t` | 3.0 |
| `shell_h` | 90.0 |
| `z_shell_top` | 191.0 |
| `cover_t` | 3.0 |
| `cover_skirt_h` | 0.0 |
| `lower_tier_h` | 42.0 |
| `z_deck_bot` | 143.0 |
| `deck_t` | 3.0 |
| `z_deck_top` | 146.0 |
| `deck_x` | (-36.0, 176.0) |
| `deck_y` | 86.0 |
| `grid_pitch` | 20.0 |
| `chassis_grid_hole_d` | 2.4 |
| `deck_grid_hole_d` | 3.3 |
| `grid_edge_min` | 9.0 |
| `laser_plate_r` | 1.0 |
| `motor_face_y` | 92.0 |
| `mm_wall_t` | 5.5 |
| `mm_half_x` | 24.0 |
| `mm_collar_y0` | 70.0 |
| `mm_flange_y0` | 60.0 |
| `mm_flange_t` | 8.0 |
| `motor_bore_d` | 37.6 |
| `motor_body_dz` | 7.0 |
| `motor_boss_clear_d` | 14.0 |
| `mm_bottom_above_gearbox` | 0.0 |
| `adapter_wall_gap` | 3.5 |
| `waived_gates` | {'C1': 'owner decision 2026-12-02: whole vehicle printed directly, without fit-test coupons'} |
| `castor_pitch_range` | (36.0, 46.0) |
| `xt60_pitch_range` | (19.0, 24.0) |
| `motor_screw_len` | 8.0 |
| `mm_bolts` | [(-16.0, 64.0), (16.0, 64.0), (-16.0, 82.0), (16.0, 82.0)] |
| `castor_x` | 125.0 |
| `castor_y` | 65.0 |
| `castor_shim_set` | [1.0, 2.0, 3.0, 6.0] |
| `castor_shim_laser` | [3.0, 6.0] |
| `castor_shim_slots` | (39.0, 43.0) |
| `pillars` | [(48.0, 80.7), (150.0, 80.7), (30.0, -80.7), (150.0, -80.7)] |
| `pillar_d` | 12.0 |
| `pillar_flats` | 10.0 |
| `pillar_hole_depth` | 8.0 |
| `shell_screw_pillars` | [] |
| `shell_screw_z` | 120.0 |
| `corner_block` | 10.0 |
| `corner_ins_a` | (14.0, -14.0) |
| `corner_ins_b` | (44.0, -24.0) |
| `corner_ins_depth` | 7.0 |
| `corner_bottom_depth` | 8.0 |
| `deck_notch_clear` | 1.0 |
| `xt60_notch_clr` | 1.0 |
| `batt_xc` | -10.0 |
| `batt_y1` | 71.0 |
| `batt_clear` | 0.5 |
| `batt_guide_y` | (-40.0, 70.0) |
| `batt_guide_t` | 3.0 |
| `batt_guide_h` | 18.0 |
| `batt_ledge` | (5.0, 6.0) |
| `batt_tab_y` | (-20.0, 40.0) |
| `batt_adjust` | 4.0 |
| `batt_strap_y` | (5.0, 60.0) |
| `bay_open_x` | (-29.5, 9.5) |
| `bay_open_h` | 37.0 |
| `motor_slot` | (12.0, 26.0, -18.0, 18.0) |
| `motor_slots` | [((19.0, -15.0), (19.0, -7.0), 9.0, 'motor power'), ((19.0, 7.0), (19.0, 15.0), 9.0, 'encoder')] |
| `xt60_x` | 54.0 |
| `xt60_w` | 33.0 |
| `xt60_z` | 117.0 |
| `xt60_foot_dx` | 12.0 |
| `xt60_plate_t` | 4.0 |
| `xt60_nose` | 8.0 |
| `mdd_x0` | 61.0 |
| `mdd_standoff_h` | 8.0 |
| `plate_llc` | (39.0, 50.0, 30.0, 40.0) |
| `plate_buck` | (115.0, 58.0, 50.0, 36.0) |
| `plate_inset` | {'plate_buck': 8.0} |
| `plate_feet_h` | 6.0 |
| `plate_t` | 3.0 |
| `fuse_zone` | (96.0, 156.0, -74.0, -44.0) |
| `pi_x_front` | 114.0 |
| `pi_y0` | -40.0 |
| `pi_standoff_h` | 6.0 |
| `ssd_zone` | (-6.0, 43.0, -48.0, 72.0) |
| `imu_zone` | (-32.0, -8.0, -25.5, 25.5) |
| `esp32_zone` | (80.0, 142.0, -85.0, -50.0) |
| `mdd_access_slot` | (138.0, 150.0, -28.0, 28.0) |
| `deck_slots` | [(120.0, 136.0, -48.0, -34.0), (120.0, 136.0, 34.0, 48.0), (45.0, 55.0, -10.0, 10.0)] |
| `deck_rib` | (3.0, 8.0, 30.0) |
| `cam_baseline` | 120.0 |
| `cam_pitch` | 0.0 |
| `cam_z` | 171.0 |
| `cam_plate_t` | 4.5 |
| `cam_standoff_h` | 2.5 |
| `cam_plate_front_x` | 176.0 |
| `cam_plate_y` | 73.0 |
| `cam_foot_x0` | 154.0 |
| `cam_foot_nodes` | [(160.0, -40.0), (160.0, -20.0), (160.0, 20.0), (160.0, 40.0)] |
| `cam_window` | 12.0 |
| `shell_cam_hole_d` | 16.0 |
| `shell_cam_chamfer` | 0.0 |
| `post_d` | 12.0 |
| `post_hex_socket` | (6.0, 8.0) |
| `post_foot_depth` | 10.0 |
| `post_head_depth` | 8.0 |
| `stud` | M3 x 16 set screw (DIN 913) |
| `payload_gap` | 25.0 |
| `payload_plate` | (20.0, 160.0, -87.0, 87.0) |
| `payload_t` | 3.0 |
| `payload_rib` | (0.0, 0.0) |
| `payload_cable_slots` | [(95.0, 30.0), (95.0, -30.0)] |
| `payload_max_mass` | 0.35 |
| `tip_angle_min` | 15.0 |
| `uwb_nodes` | (40.0, 80.0, 20.0, 60.0) |
| `uwb_riser_xy` | (60.0, 40.0) |
| `shell_apertures` | [] |
| `clip` | (28.0, 10.0, 12.0, 8.0) |
| `vent_w` | 4.0 |
| `vents` | [((60.0, 128.0, 8.0), (140.0, 166.0)), ((96.0, 152.0, 8.0), (104.0, 120.0))] |
| `expansion_zones` | {'CH-X1': (28.0, 54.0, -50.0, 26.0, None, None, 'chassis grid (tap-ready)', 'rear-centre, between battery and MDD10A'), 'CH-X2': (142.0, 176.0, 45.0, 73.0, None, None, 'chassis grid (tap-ready)', 'front-left'), 'CH-X3': (158.0, 176.0, -73.0, -45.0, None, None, 'chassis grid (tap-ready)', 'front-right'), 'DK-X1': (-26.0, 22.0, -80.0, -52.0, None, None, 'deck grid', 'deck rear-right'), 'DK-X2': (-26.0, -10.0, 28.0, 80.0, None, None, 'deck grid', 'deck rear-left'), 'DK-X3': (122.0, 150.0, 28.0, 72.0, None, None, 'deck grid', 'deck front-left'), 'PL-X1': (22.0, 158.0, -84.0, 10.0, None, None, 'payload grid', 'payload plate, right/centre (LiDAR, RGB-D, antennas)'), 'PL-X2': (92.0, 158.0, 14.0, 74.0, None, None, 'payload grid', 'payload plate, front-left (beside the UWB adapter)')} |
