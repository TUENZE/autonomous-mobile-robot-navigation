# Physical measurement checklist (Rev D)

Use a calliper (0.02 mm) and a steel rule. Enter each result in `src/params.py`: change the value and set its status to
`"USER"` (measured) or `"MFR"` (matches an official drawing). Then run `./run_pipeline.sh --repro`, check that V01–V16 are
still PASS, and that the part's readiness in `output/MANUFACTURING_MANIFEST.md` has changed to **READY FOR PRINT** (the
vehicle job sheet in `print_submission/2_vehicle_parts/` loses its DRAFT mark when no part is BLOCKED).

Priority: **A = blocks printing**, **B = sets an adjustment (shims, bolt length)**, **C = improves envelopes / analysis**.

| # | Pri. | Measure | `params.py` key(s) | Affects | Coupon |
|---|---|---|---|---|---|
| 1 | **A** | **Motor output end:** is the 6 mm shaft in the centre of the round 37 mm gearbox face or off-centre? If off-centre: distance shaft centre → face centre (≈ 7 mm expected) and whether one of the 6 screw holes lies in line with the shaft (phase 0°) or the shaft sits between two holes (phase 30°). A straight-on photo with a ruler is enough. Also the gearbox OD. | `motor.shaft_offset`, `motor.hole_phase`, `motor.body_d` | motor_mount_L/R (BLOCKED until done) | C1 |
| 2 | **B** | **Castor W0960 height**: floor → top of the mounting plate, unloaded, on a flat surface (catalogue 76 mm; the braked W0995 is listed at 70.5 mm). Shim stack = 76 − measured (round to 1 mm); bolt length from `BOM_AND_FASTENERS.md` table E. If taller than 76 mm, see table E. | `castor.height` | chassis pitch: 0.46° per mm of error | — |
| 3 | B | Castor plate thickness (bolt length) and hole/slot centre spacing (slots accept 36–46 mm square patterns) | `castor.plate_t`, `castor.hole_pitch` | bolt length, slot check | C2 |
| 4 | B | Castor swivel offset (kingpin axis → wheel axle, horizontal) and wheel width. If offset + 25 mm > 58 mm, tell the designer: the 60 mm sweep radius would be exceeded | `castor.swivel_offset`, `castor.wheel_w`, `castor.swivel_r` | castor spacing (10 mm sweep gap at 60 mm) | — |
| 5 | C | Motor: boss Ø and height above the mounting face, exposed shaft length, gearbox length, total length incl. encoder and cable exit | `motor.boss_d`, `motor.boss_h`, `motor.shaft_exposed`, `motor.gearbox_len`, `motor.body_len` | wheel position, envelope | — |
| 6 | C | XT60EW flange hole pitch, hole Ø, housing size (bracket slots accept 19–24 mm with M2.5) | `xt60.hole_pitch`, `xt60.hole_d`, `xt60.cutout` | xt60_bracket (tolerance-designed) | C3 |
| 7 | C | MDD10A tallest component, PCB thickness (hole pitch is MFR: 3.100 × 2.200 in) | `mdd10a.comp_h` | envelope | C4 |
| 8 | C | Wheel: hex socket depth, hub offset relative to the tyre faces, loaded rolling radius | `wheel.hex_socket_depth`, `wheel.hub_outer_flush`, `wheel.d` | track width, ground datum | — |
| 9 | C | Battery pack L × W × H, lead exit side and lead length (guides adjust ±4 mm in width and length) | `battery.*` | guide positions | — |
| 10 | C | Camera Module 3: lens-housing height above the PCB, rear connector height | `cam.housing_h`, `cam.rear_h` | FOV margin | C5 |
| 11 | C | UWB module board size, mounting holes, antenna position (once the model is chosen) | `uwb.env` | uwb_adapter_plate | — |
| 12 | **B** | Printer fits: clearance-hole and insert-hole sizes on the workshop printer | `FDM[...]` | every part | C6 |

## After assembly (experimental verification)
- **Chassis level:** with the battery fitted, put a digital inclinometer / spirit level on the deck. Target pitch and roll
  within ±0.3°. Correct pitch with the castor shims (1 mm ≈ 0.46°). Record the final shim stack in `params.py`.
- **Rocker:** the beam must swing freely to ±3.7° by hand; all four wheels must touch a flat floor.
- **Wheel axes:** both drive wheels touch a flat surface together; drive 2 m straight at low speed and record the drift
  (wheel-diameter difference calibration for odometry).
- **Ground clearance:** check the 15.5 mm at the motor mounts with a feeler block on a flat floor.
- **Sensor extrinsics:** stereo calibration (baseline expected 120.0 mm), IMU–camera calibration, UWB antenna survey; replace
  the nominal values in `docs/SENSOR_TF_TABLE.md` / the URDF with the calibrated ones.
