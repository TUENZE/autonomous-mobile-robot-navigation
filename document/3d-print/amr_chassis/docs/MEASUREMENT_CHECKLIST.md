# Physical measurement checklist (Rev F)

The motor and castor interface dimensions come from the manufacturer drawings:
- DFRobot FIT0185 dimension drawing;
- Penn Elcom catalogue p.204 and R4000 brochure;
- copies of all of them are in `datasheets/`.

Rev F adds laser-cut acrylic. Its sheet thickness, kerf and tapped-thread quality are assumptions until checked on the
real parts. **A manufacturer drawing or a typical datasheet value is not a physical measurement.** Each item below
confirms one assumption on the real part, and none of them has been done yet.

Use a calliper (0.02 mm) and a steel rule. Record each result in `src/params.py`: change the value and set its status to
`"USER"` (measured). Then run `./run_pipeline.sh --repro` and check that V01–V19 are still PASS.

Priority:
- **A** = first physical check of a critical interface.
- **B** = sets an adjustment (shims, adapter position) or a fastener length.
- **C** = improves envelopes or the analysis, or raises a conservative rating.

| # | Pri. | Measure / check | `params.py` key(s) | Affects | Coupon |
|---|---|---|---|---|---|
| 1 | **A** | **First fit of a printed motor mount on a real motor** (`ASSEMBLY_GUIDE.md` §0; coupon C1 waived by the owner on 2026-12-02). Check that the gearbox slides into the collar, the boss passes through the Ø14 hole with the shaft at the bottom, the 6 × M3×8 go in by hand, and the shaft axis is 11.5 ± 0.3 mm above the mount underside. | `motor.shaft_offset`, `motor.hole_phase`, `motor.hole_pcd`, `motor.body_d`, `motor.boss_d` (MFR) | A misfit means reprinting the two mounts (≈ 70 g each) | (C1 waived) |
| 2 | **A** | **Acrylic sheet thickness (Rev F)**: measure each cut part at 3 points. The design and every screw length (V19) assume 3.0 / 6.0 mm ± 0.5 mm. Outside that band, enter the measured values in `LASER["t_thin"]` / `LASER["t_thick"]` and re-run; the fastener schedule regenerates. | `LASER["t_thin"]`, `LASER["t_thick"]` (PROVISIONAL) | z-stack, every bolted joint, shim stack | — |
| 3 | **B** | **Castor W0960 height**: floor → top face of the mounting plate, unloaded, each castor. Shim stack = 79 − measured, rounded to 1 mm (nominal 3 mm), made from the 1 / 2 mm printed and 3 / 6 mm acrylic shims. **Measure the shims too**: acrylic thickness varies, so use the measured stack. Bolt length from `FASTENER_SCHEDULE.md` table E. Window 67–79 mm. | `castor.height` (MFR 76, catalogue sketch without tolerance) | chassis pitch: 0.56° per mm of residual error | — |
| 4 | **B** | **Tapped acrylic thread (Rev F)**: tap one unused grid hole M3 first. An M3 screw must go in by hand and hold at snug torque (≈ 0.4 N·m) without cracking. If the laser holes came out larger than ≈ 2.6 mm and the thread feels weak, tell the designer: `LASER["tap_M3"]` can be reduced and the chassis re-cut. | `LASER["tap_M3"]`, `LASER["tap_pullout"]` (estimate) | pillars, battery guides, small plates, clevis, XT60 bracket | — |
| 5 | B | Motor shaft: distance from the mounting face to the **start of the D-flat** (expected 9.0 mm; the design tolerates up to 9.7 mm) and to the shaft tip (21.0 ± 0.5). | `motor.shaft_plus_boss`, `motor.dflat_len` | adapter set-screw position (V09) | — |
| 6 | B | Castor plate thickness and slot centre spacing (MFR 41 × 41). The rocker slots accept 36–46 mm square patterns; the Rev F shims accept 39–43 mm. | `castor.plate_t`, `castor.hole_pitch` | bolt length table E, shims | C2 |
| 7 | **C** | **Castor trail**: horizontal distance from the kingpin axis to the wheel axle, and the wheel width. The drawing implies about 22.5 mm (kingpin assumed at the plate centre). Stability uses a conservative 28 mm, which limits the payload rating to 0.35 kg (V10 allows 0.42 kg). With 22.5 mm the allowable payload would be 0.71 kg. Set both keys to the measured value and re-run. If trail + 25 > 58 mm, tell the designer: the 60 mm sweep radius would be exceeded. | `castor.swivel_offset`, `castor.swivel_offset_max`, `castor.wheel_w`, `castor.swivel_r` | payload rating, castor spacing | — |
| 8 | C | Laser hole sizes (Rev F): one M3 clearance hole (drawn 3.3) and one M2.5 hole (drawn 2.8). Expected 0.1–0.2 mm larger (kerf). | `LASER["clr_M3"]`, `LASER["clr_M25"]` | fit of screws, hole positions | — |
| 9 | C | Motor: gearbox length "L" (depends on the ratio), total length including the encoder and cable exit. | `motor.gearbox_len`, `motor.body_len` | envelope only | — |
| 10 | C | XT60EW flange hole pitch, hole Ø, housing size. The bracket slots accept 19–24 mm with M2.5. | `xt60.hole_pitch`, `xt60.hole_d`, `xt60.cutout` | xt60_bracket (tolerance-designed) | C3 |
| 11 | C | MDD10A tallest component and PCB thickness. The hole pitch is MFR: 3.100 × 2.200 in. | `mdd10a.comp_h` | envelope | — |
| 12 | C | Wheel: hex socket depth, hub offset relative to the tyre faces, loaded rolling radius. | `wheel.hex_socket_depth`, `wheel.hub_outer_flush`, `wheel.d` | track width, ground datum | — |
| 13 | C | Battery pack L × W × H, lead exit side and lead length (the guides adjust ±4 mm). | `battery.*` | guide positions | — |
| 14 | C | Camera Module 3: lens-housing height above the PCB, rear connector height. | `cam.housing_h`, `cam.rear_h` | FOV margin | C5 |
| 15 | C | UWB module board size, mounting holes and antenna position (once the model is chosen). | `uwb.env` | uwb_adapter_plate | — |
| 16 | **B** | Printer fits: clearance-hole and insert-hole sizes on the workshop printer (printed parts only). | `FDM[...]` | every printed part | C6 |

## After assembly (experimental verification, not yet performed)
- **Chassis level:** with the battery fitted, put a digital inclinometer or a spirit level on the deck. Target: pitch and
  roll within ±0.3°. Correct the pitch with the castor shims (1 mm ≈ 0.56°). Record the final shim stack in `params.py`.
- **Rocker:** the beam must swing freely to ±3.7° by hand, and all four wheels must touch a flat floor. Rev F: check that
  no screw head under the chassis touches the beam before the pad ends do.
- **Wheel axes:** both drive wheels touch a flat surface together, with the axles coaxial (V17 nominal). Drive 2 m
  straight at low speed and record the drift; use it to calibrate the wheel-diameter difference for odometry.
- **Ground clearance:** check the nominal 21.0 mm at the motor mounts / gearboxes with a feeler block on a flat floor. The
  worst-case estimate with the tyre loaded is 19.6 mm.
- **Acrylic (Rev F):** after the first test drives, inspect the screw holes in the chassis and panels for crazing (fine
  white cracks). If there is any, the screws are over-tightened or a solvent or threadlocker has touched the acrylic.
- **Sensor extrinsics:** stereo calibration (baseline expected 120.0 mm), IMU–camera calibration, UWB antenna survey.
  Replace the nominal values in `docs/SENSOR_TF_TABLE.md` / the URDF with the calibrated ones.
