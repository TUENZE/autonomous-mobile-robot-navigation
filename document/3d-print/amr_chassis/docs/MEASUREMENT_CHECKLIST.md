# Physical measurement checklist (Rev E)

Rev E takes the motor and castor interface dimensions from the manufacturer drawings (DFRobot FIT0185 dimension drawing;
Penn Elcom catalogue p.204 and R4000 brochure; copies in `datasheets/`). **A manufacturer drawing is not a physical
measurement.** Each item below confirms one assumption on the real part; none of them has been done yet.

Use a calliper (0.02 mm) and a steel rule. Enter each result in `src/params.py`: change the value and set its status to
`"USER"` (measured). Then run `./run_pipeline.sh --repro` and check that V01–V17 are still PASS.

Priority:
- **A** = first physical check of a critical interface.
- **B** = sets an adjustment (shims, adapter position).
- **C** = improves envelopes / analysis or raises a conservative rating.

| # | Pri. | Measure / check | `params.py` key(s) | Affects | Coupon |
|---|---|---|---|---|---|
| 1 | **A** | **First fit of a printed motor mount on a real motor** (`ASSEMBLY_GUIDE.md` §0; coupon C1 waived by the owner 2026-12-02): gearbox slides into the collar; boss through the Ø14 hole with the shaft at the bottom; 6 × M3×8 go in by hand; shaft axis 11.5 ± 0.3 mm above the mount underside. | `motor.shaft_offset`, `motor.hole_phase`, `motor.hole_pcd`, `motor.body_d`, `motor.boss_d` (MFR) | A misfit means reprinting the two mounts (≈ 70 g each) | (C1 waived) |
| 2 | **B** | **Castor W0960 height:** floor → top face of the mounting plate, unloaded, each castor. Shim stack = 79 − measured, rounded to 1 mm (nominal 3 mm). Bolt length from `BOM_AND_FASTENERS.md` table E. Window 68–79 mm. | `castor.height` (MFR 76, catalogue sketch without tolerance) | chassis pitch: 0.56° per mm of residual error | — |
| 3 | B | Motor shaft: distance from the mounting face to the **start of the D-flat** (expected 9.0 mm; the design tolerates up to 9.7 mm) and to the shaft tip (21.0 ± 0.5). | `motor.shaft_plus_boss`, `motor.dflat_len` | adapter set-screw position (V09) | — |
| 4 | B | Castor plate thickness and slot centre spacing (MFR 41 × 41; slots accept 36–46 mm square patterns). | `castor.plate_t`, `castor.hole_pitch` | bolt length table E | C2 |
| 5 | **C** | **Castor trail:** horizontal distance kingpin axis → wheel axle, and wheel width. The drawing implies about 22.5 mm (kingpin assumed at the plate centre). Stability currently uses a conservative 28 mm, which limits the payload to 0.35 kg. A measured trail of 22.5 mm would allow 0.68 kg (computed in V10). Set both keys to the measured value and re-run. If trail + 25 > 58 mm, tell the designer: the 60 mm sweep radius would be exceeded. | `castor.swivel_offset`, `castor.swivel_offset_max`, `castor.wheel_w`, `castor.swivel_r` | payload rating, castor spacing | — |
| 6 | C | Motor: gearbox length "L" (depends on the ratio), total length including encoder and cable exit. | `motor.gearbox_len`, `motor.body_len` | envelope only | — |
| 7 | C | XT60EW flange hole pitch, hole Ø, housing size (bracket slots accept 19–24 mm with M2.5). | `xt60.hole_pitch`, `xt60.hole_d`, `xt60.cutout` | xt60_bracket (tolerance-designed) | C3 |
| 8 | C | MDD10A tallest component, PCB thickness (hole pitch is MFR: 3.100 × 2.200 in). | `mdd10a.comp_h` | envelope | C4 |
| 9 | C | Wheel: hex socket depth, hub offset relative to the tyre faces, loaded rolling radius. | `wheel.hex_socket_depth`, `wheel.hub_outer_flush`, `wheel.d` | track width, ground datum | — |
| 10 | C | Battery pack L × W × H, lead exit side and lead length (guides adjust ±4 mm). | `battery.*` | guide positions | — |
| 11 | C | Camera Module 3: lens-housing height above the PCB, rear connector height. | `cam.housing_h`, `cam.rear_h` | FOV margin | C5 |
| 12 | C | UWB module board size, mounting holes, antenna position (once the model is chosen). | `uwb.env` | uwb_adapter_plate | — |
| 13 | **B** | Printer fits: clearance-hole and insert-hole sizes on the workshop printer. | `FDM[...]` | every part | C6 |

## After assembly (experimental verification, not yet performed)
- **Chassis level:** with the battery fitted, put a digital inclinometer or spirit level on the deck. Target: pitch and
  roll within ±0.3°. Correct the pitch with the castor shims (1 mm ≈ 0.56°). Record the final shim stack in `params.py`.
- **Rocker:** the beam must swing freely to ±3.7° by hand, and all four wheels must touch a flat floor.
- **Wheel axes:** both drive wheels touch a flat surface together, with the axles coaxial (V17 nominal). Drive 2 m
  straight at low speed and record the drift; use it to calibrate the wheel-diameter difference for odometry.
- **Ground clearance:** check the 21.0 mm nominal at the motor mounts / gearboxes with a feeler block on a flat floor. The
  worst-case estimate is 19.6 mm with the tyre loaded.
- **Sensor extrinsics:** stereo calibration (baseline expected 120.0 mm), IMU–camera calibration, UWB antenna survey.
  Replace the nominal values in `docs/SENSOR_TF_TABLE.md` / the URDF with the calibrated ones.
