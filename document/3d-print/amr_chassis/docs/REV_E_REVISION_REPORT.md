# Rev E revision report — manufacturer-verified motor and castor interfaces

| | |
|---|---|
| Revision | Rev E (2026-12-02); previous revision archived in `revisions/RevD_2026-12-02/` (source, docs, reports, print files as `SUPERSEDED_print_submission_RevD_DO_NOT_PRINT.zip`) |
| Trigger | Owner cross-check of the purchased motor (DFRobot FIT0185, Farnell 3769947) and castor (Penn Elcom W0960, CPC TL12234) against manufacturer drawings and supplier documentation |
| Result | V01–V17 PASS on the generated geometry; STL reproducibility re-checked (`output/validation/`) |
| Physical validation | **None yet.** No part has been printed, fitted or load-tested. Every fit and strength statement below is computed from documents and CAD |

## 1. Evidence classes used in this report

| Class | Meaning | `params.py` status |
|---|---|---|
| **MFR (read)** | Taken from a manufacturer document that the designer obtained and read. A copy is in `datasheets/` | `MFR` |
| **Owner (MFR-backed)** | Supplied by the owner from a manufacturer or supplier page that the designer could not open; consistent with the documents that were read | `USER` |
| **Calculated** | Derived from the values above by a stated formula | `DERIVED` |
| **Assumption** | Design allowance or estimate, not a hardware fact | `PROVISIONAL` / `UNVERIFIED` |
| **Physical measurement** | Measured on the real part | none yet |

## 2. Source documents

| Document | Obtained? | Used for |
|---|---|---|
| DFRobot "37GB-3530-EN MOTOR" dimension drawing (`image.dfrobot.com/image/data/FIT0185/FIT0185_Dimension.PNG`) | **Yes**; copy: `datasheets/DFRobot_FIT0185_GB37Y3530_dimension_drawing.png` | All motor interface dimensions. Each value supplied by the owner was confirmed on the drawing |
| Go Lead GB37Y3530-131EN OEM specification (already in `datasheets/`) | Yes, but it has 10 pages: **P.2/11, the construction drawing, is missing** | Electrical data only. This explains why Rev B–D could not confirm the eccentricity |
| Penn Elcom castor catalogue p.204 (Farnell datasheet 2724147) | **Yes**; copies: `datasheets/PennElcom_W0960_castor_catalogue_p204_Farnell2724147.pdf` + 600 dpi crops of the W0960 views | Height 76, side-view extent 75, plate 55 × 55, slots 8 × 6, wheel Ø50, 40 kg |
| Penn Elcom R4000 brochure p.2 (Farnell 2793234) | **Yes**; copy: `datasheets/PennElcom_R4000_brochure_41x41_castor_pattern_Farnell2793234.pdf` | "41 mm × 41 mm hole patterns for 50 mm castors (W0960, W0995)" |
| Penn Elcom W0960 product page | **No** (HTTP 403) | Weight 202 g stays the owner's value |
| W0960 STEP model (3D ContentCentral id 1531217) | **No** (site error page) | Plate thickness, kingpin position, trail and the 360° swept envelope could **not** be verified independently; they are not invented (section 6) |
| Farnell / DFRobot product pages | Not needed: the drawing covers every motor dimension | — |

How the W0960 side view was read: the catalogue draws the castor lying on its side, with the plate vertical. The dimension
"76 / 3.0 in" runs from the plate face to the bottom of the wheel, so it is the **installed height**. "75 / 2.95 in" runs
from the plate edge to the far edge of the trailing wheel, so it is the **side-view extent**. This matches the owner's
reading.

## 3. Modified dimensions and their evidence

### 3.1 Motor (DFRobot FIT0185 = Go Lead GB37Y3530-12V-83R)

| Parameter | Rev D | Rev E | Evidence class | Source / formula | Used in |
|---|---|---|---|---|---|
| `motor.shaft_offset` (eccentricity) | 7.0 UNVERIFIED (photo) | **7.0 ± 0.1 MFR** | MFR (read) | drawing "7 ± 0.1" | mount, C1, motor model, URDF |
| `motor.hole_phase` | 30° UNVERIFIED | **30° MFR** | MFR (read) | drawing: holes at 0°, 60° … 300°, shaft offset at 90° (bisects two holes) | mount, C1 |
| `motor.hole_pcd` | 31 DERIVED | **31.0 MFR** | MFR (read) | drawing "Ø31.0", 60° | mount, C1 |
| `motor.hole_adjacent` | 15.5 MFR | 15.5 DERIVED | Calculated | 31 · sin 30° | documentation |
| `motor.body_d` (gearbox) | 37.0 DIST | **37.0 MFR** | MFR (read) | drawing "Ø37.0" | collar bore Ø37.6 |
| `motor.can_d` | 35.0 UNVERIFIED | **34.5 MFR** | MFR (read) | drawing "Ø34.5" | motor model |
| `motor.encoder_d` (new) | — | 37.0 MFR | MFR (read) | drawing, end view "Ø37.0" | motor model |
| `motor.can_len`, `motor.encoder_len` (new) | — | 30.8, < 15 MFR | MFR (read) | drawing "30.8", "L < 15" | motor model |
| `motor.body_len` | 73 UNVERIFIED | 71.8 DERIVED | Calculated | gearbox 26 (UNVERIFIED) + 30.8 + 15 | motor model, URDF (90 mm envelope governs) |
| `motor.boss_d` | 12 UNVERIFIED | **12.0 MFR** | MFR (read) | drawing "Ø12.0" | boss clearance Ø14 |
| `motor.boss_h` | 5.5 DERIVED | **5.8 ± 0.3 MFR** | MFR (read) | drawing "5.8 ± 0.3" | adapter gap check |
| `motor.shaft_plus_boss` | 21 DIST | **21.0 ± 0.5 MFR** | MFR (read) | drawing "21.0 ± 0.5" | adapter, set screws, engagement |
| `motor.shaft_exposed` | 15.5 MFR (product page) | 15.2 DERIVED | Calculated | 21.0 − 5.8 (14.4–16.0 with tolerances) | motor model |
| `motor.shaft_flat` | 5.5 UNVERIFIED | **5.5 MFR** | MFR (read) | drawing "5.5" | — |
| `motor.dflat_len` (new) | — | **12.0 MFR** (±0.2 assumed) | MFR (read); tolerance = assumption (ISO 2768-m) | drawing "12.0", measured back from the tip | set-screw check (V09) |
| `motor.hole_max_insert` | 3.0 MFR | 3.0 MFR | MFR (product page) | DFRobot caution | screw length |

The CAD face holes were measured on the generated solids of **both** mounts. They were compared with the owner's
coordinate table (origin at the gearbox centre, shaft at (0, 7)): (±15.5, 0), (±7.75, ±13.423). The motor is installed
rotated 180° (shaft down), so the drawing point (u, v) maps to (−u, −v). Maximum deviation is below 0.01 mm for all
holes and for the shaft (V08).

### 3.2 Castor (Penn Elcom W0960)

| Parameter | Rev D | Rev E | Evidence class | Source / formula | Used in |
|---|---|---|---|---|---|
| `castor.height` | 76 USER ("approx.") | **76.0 MFR** | MFR (read) | catalogue p.204 side view "76 / 3.0 in" (plate face → wheel bottom) | shim stack, hardware model |
| `castor.side_env` (new) | — | **75.0 MFR** | MFR (read) | side view "75 / 2.95 in" (plate edge → trailing wheel edge) | trail / sweep derivation |
| `castor.plate` | 55 USER | **55 MFR** | MFR (read) | plate view "55 × 55" | shims, pads |
| `castor.hole_pitch` | 41 UNVERIFIED | **41 MFR** | MFR (read) | R4000 brochure "41 × 41 mm for W0960/W0995"; W0995 drawing "41 mm" | V07 corridors; slots accept 36–46 |
| `castor.slot_l / slot_w` | 8 / 6 USER | **8 / 6 MFR** | MFR (read) | "fixing slots 8 × 6 mm" | M5 bolts |
| `castor.wheel_d` | 50 MFR | 50 MFR | MFR (read) | catalogue | model, step analysis |
| `castor.load_kg` (new) | — | 40 MFR | MFR (read) | "carrying weight per wheel 40 kg" | margin: 2 × 40 kg ≫ 3.3 kg robot |
| `castor.mass` | 202 USER | 202 USER | Owner (MFR-backed) | Penn Elcom product page (403 for the designer) | V10 |
| `castor.swivel_offset` (trail) | 28 UNVERIFIED | **22.5 DERIVED** | Calculated + assumption | 75 − 55/2 − 25, **assumes the kingpin at the plate centre** | castor contact (V10 information only) |
| `castor.swivel_offset_max` (new) | — | 28.0 PROVISIONAL | Assumption | Rev D estimate kept as a conservative bound | V10 tipping and payload |
| `castor.swivel_r_drawing` (new) | — | 48.8 DERIVED | Calculated + assumption | √(47.5² + 11²), wheel width ≤ 22 | comparison only |
| `castor.swivel_r` (design sweep) | 60 PROVISIONAL | 60 PROVISIONAL (unchanged) | Assumption | 48.8 + 11 mm margin | V05, V06, collision report |
| `castor.wheel_w` | 20 UNVERIFIED | 22 UNVERIFIED | Assumption | W0997TP 50 mm wheel on the same page: tread 19 / hub 22 (not confirmed to be the W0960 wheel) | model only |
| `castor.plate_t` | 3 UNVERIFIED | 3 UNVERIFIED (unchanged) | Assumption | STEP model unavailable; the catalogue sketch is not used for scaling | bolt table E, rocker web |

### 3.3 Design parameters changed in response

| Parameter | Rev D | Rev E | Class | Reason |
|---|---|---|---|---|
| `D["castor_datum_h"]`, `D["castor_shim_nom"]` (new) | pad underside = castor.height = 76 | 76 (frozen) + **3 mm** nominal shim → pad underside **79** | Design decision | §4.3 |
| `D["z_base_bot"]` and every level above | 92 / 98 / 144 / 191 / 220 | **95 / 101 / 147 / 194 / 223** (chassis underside / top / deck / cover / payload plate) | Calculated | consequence of §4.3 |
| `D["rocker_web_zbot"]`, `D["rocker_pivot_z"]` | 74.5 / 80.25 (fixed numbers) | 77.5 / 83.25 = pad datum − plate 3 + 1.5 (+5.75) | Calculated | web stays 1.5 mm above the sweep with the tallest castor in the window and no shim |
| `D["mm_bottom_above_gearbox"]` (new) | mount underside Z 15.5 (R24 collar) | **0 → mount underside Z 21.0** = nominal gearbox bottom | Design decision | §4.1 |
| `D["adapter_wall_gap"]` (new) | adapter 1.0 mm from a 5.5 mm boss (Y 98.5) | **3.5 mm from the mount wall** (Y 101.0) | Design decision | §4.2 |
| Wheel centre / track | ±121.0 / 242.0 | **±123.5 / 247.0** | Calculated | consequence of §4.2 |
| `D["payload_max_mass"]` | 0.40 kg | **0.35 kg** | Design decision | §4.4 |
| Motor-mount blockers | shaft_offset, hole_phase, body_d | + hole_pcd, boss_d, shaft_plus_boss (all MFR) + release gate **C1** | Release rule | §5 |

## 4. Design changes

### 4.1 Motor clocking and ground clearance (complete mount geometry)
- **Clocking study (V16).** Gearbox Ø37, eccentricity 7, axle at Z 32.5:

  | Shaft position | Gearbox bottom |
  |---|---|
  | Down | **21.0 mm** |
  | Horizontal | 14.0 mm |
  | Up | 7.0 mm |

  Shaft-down (already used in Rev D) is optimal and is kept.
- **Bracket.** In Rev D the mount's semicircular collar (radius 24 about the gearbox axis) reached **Z 15.5**, 5.5 mm
  below the gearbox. Rev E cuts the whole mount flat at the nominal gearbox bottom (Z 21.0). The collar becomes a
  C-shape with a 6.7 mm slot along its underside. The face wall keeps 3.4 mm of material below the lower screw holes,
  and the screw heads (Ø5.5) bear fully on it.
- **Result (V16).** The lowest non-rolling point is 21.0 mm (mounts and gearboxes, both sides). Worst-case estimate:

  | Item | mm |
  |---|---|
  | Nominal | 21.0 |
  | Eccentricity tolerance | −0.1 |
  | M3 clearance-hole float | −0.2 |
  | Gearbox Ø, assumed | −0.1 |
  | Loaded tyre deflection, estimated | −1.0 |
  | **Worst case (not measured)** | **19.6** |

- **Structure (V14).** The motor-mount checks are unchanged: the face wall SF is 19.1, and the motor-mount chassis
  inserts (SF 4.4) remain the governing item. The removed material lies below the gearbox and is not in the load path
  of the face screws or the flange inserts.

### 4.2 Adapter, set screws, engagement (V09, with the MFR tolerances)
- The D-flat starts 21.0 − 12.0 = 9.0 mm from the motor face. With tolerances it starts at most
  9.0 + 0.5 + 0.2 = 9.7 mm from the face, and the tip is at least 20.5 mm from the face.
- **Rev D position.** The adapter was 1 mm from a 5.5 mm boss, which put set screw 1 at 9.25 mm. That is only 0.25 mm
  inside the nominal flat start and **−1.95 mm** (off the flat) in the worst case, so the screw could bear on the round
  part of the shaft.
- **Rev E position.** The adapter is located 3.5 mm from the mount-wall outer face (adapter entry 9.0 mm from the motor
  face). The set screws sit at 11.75 and 16.25 mm from the face. With the whole M3 diameter required on the flat, the
  worst-case margins are **0.55 mm** to the flat start and **2.75 mm** to the tip.
- **Engagement and clearance:**
  - shaft engagement in the adapter: 12.0 mm nominal (11.5–12.5), against a design rule of 2 × D nominal and 1.75 × D
    worst case; bore depth 28;
  - adapter ↔ boss: ≥ 2.9 mm (boss at its tallest);
  - adapter ↔ wall: 3.5 mm.
- **M3 face screws (M3 × 8, no washer).** Thread depth 2.5 mm nominal, **2.06–2.94 mm** including the ISO 4762 length
  tolerance (±0.29) and ±0.15 mm on the printed wall. The manufacturer limit is 3.0 mm. Never use longer screws.
- **Boss clearance.** The hole is Ø14 for a Ø12 boss: 1.0 mm radial nominal and **0.60 mm** worst case (eccentricity
  ±0.1, M3 float 0.2, print 0.1).
- **Collar.** Ø37.6 bore for the Ø37.0 gearbox: 0.3 mm per side.
- **Wheel clearances (V06):**
  - wheel envelope ↔ mount: 12.5 mm;
  - wheel ↔ chassis: 35.2 mm;
  - wheel ↔ shell: 40.3 mm;
  - castor sweep ↔ wheel: 42.0 mm.

### 4.3 Castor levelling with tolerance in both directions (V09, V13)
- **The Rev D problem.** The pad underside was at 76 = the castor height, so the 1/2/3/5 mm shims (0–11 mm) could only
  raise a castor that is **shorter** than 76 mm. A castor even 0.5 mm taller would leave the chassis pitched, and the
  only fix was a rocker reprint. The 76 mm value comes from an untoleranced catalogue sketch, so either sign is
  possible.
- **The Rev E datum.** The pad underside is frozen at **79 mm = 76 + 3 mm nominal shim**, and the standard build uses
  **one 3 mm shim per castor**. The stack is `79 − measured height`. With one shim of each size per castor (two of each
  are printed), castor heights **68–79 mm** (−8 / +3 mm) are levelled without a reprint, in 1 mm steps (residual
  ≤ 0.5 mm → ≤ 0.28° pitch). A measured castor height never changes a printed part. A castor taller than 79 mm would
  need a datum change: the rocker, clevis and mounts are reprinted.
- **Bolts.** The nominal build uses M5 × 16 with one extra washer (`BOM_AND_FASTENERS.md` table E, rule unchanged:
  ≥ 80 % nut engagement, tip ≥ 1 mm below the pad top).
- **Contact and articulation.** Ground-contact residual is 0.00 mm after shimming. The rocker swings freely to ±3.7°
  with a hard stop on the chassis beyond (V13). The web clears the castor sweep by 4.5 mm nominal and by 1.5 mm with the
  tallest castor and no shim.
- **Cost.** Every level above the rocker rises by 3 mm: the camera axis moves from 169 to 172 mm, the CG rises 1.7 mm,
  and the chassis underside is 3 mm higher.

### 4.4 Stability and payload (V10)
- **Mass and loads.** 2.95 kg; CG x 59.9 / z 104.5 mm. Forward castor contact uses the conservative 28 mm trail,
  so the drive wheels carry 38 %. Tip-back is 29.8°, the lateral tip angle 35.1° (15.1° inside the rocker roll stop),
  and pitch-forward under braking needs 3.5 m/s².
- **Ramps.** 8° up: traction 10.7 N vs 4.9 N needed. 8° down: 4.6 N vs 4.0 N needed (as in Rev D, the operational limit
  IR-36 still applies).
- **Payload.** At the conservative trail the allowable top-plate payload (CG 60 mm above the plate centre, every static
  tip angle ≥ 15°) is **0.39 kg**, so the rating is reduced from 0.40 to **0.35 kg**. With the drawing-derived trail of
  22.5 mm it would be 0.68 kg. That figure is **not adopted**, because it rests on a catalogue sketch plus the
  kingpin-at-centre assumption. Measuring the trail (MEASUREMENT_CHECKLIST #5) is the way to raise the rating.
- **Step climbing.** Unchanged and still a limitation (IR-02): castors leading need 13.4 N to pass 5 mm against 7.8 N of
  traction.

### 4.5 Castor sweeps and collisions (V05, V06)
- **Design envelope.** A full Ø120 cylinder (r = 60) about each kingpin, from the floor to the castor-plate underside.
  The gap between the two castors is **10.0 mm** (requirement ≥ 5).
- **Drawing-implied sweep** (r ≈ 48.8, if the kingpin is at the plate centre): the gap would be about 32 mm.
- **Other pairs:** castor sweep ↔ drive wheel 42.0 mm; castor sweep ↔ rocker web 4.5 mm; castor sweep ↔ motor mount
  41.1 mm.
- **Interference.** V05 shows 0 clashes over 109 evaluated pairs, including the new nominal shim stacks.

### 4.6 Coaxiality and model consistency (new V17)
The following were extracted from the generated geometry and compared:
- the boss-clearance axis and the gearbox-bore axis of both printed mounts;
- the shaft, gearbox and wheel-envelope axes of both purchased-hardware models;
- the URDF wheel joints, joint axes and motor collision cylinders.

Results:
- **Wheel axes.** Both drive axes lie on (x 0, z 32.5) in every model. The wheel joints are at y = ±123.5 mm with axis
  (0 1 0) on both sides. The wheel envelopes are mirror-symmetric.
- **Motors.** Both are clocked shaft-down, with the gearbox axis +7.0 mm above the shaft in the mounts, the hardware
  models and the URDF.
- **URDF additions:** `left/right_motor_link` (origin on the output shaft at the mounting face, collision cylinder
  r 18.5 on the gearbox axis), wheel collision cylinders, and `left/right_castor_link` (collision sphere r 25 under the
  revolute rocker).
- **Mirroring.** L and R mounts can be mirrored because the MFR pattern is symmetric about the vertical through the
  gearbox centre when the eccentricity is clocked vertically (V08 confirms both mounts against the MFR table).

### 4.7 Other checks re-run
- **V07 tool access:** 83 corridors clear, including the motor face screws (wheel off), the adapter set screws (wheel on,
  now 3.5 mm further out) and the castor M5 bolts from below at the MFR 41 mm pattern.
- **Cable routing:** unchanged. Motor bundles go straight down inside the motor envelope; nothing passes through the new
  collar slot (`CABLE_ROUTING.md`).
- **Expansion:** V15 shows all 8 zones free. The interfaces are unchanged; only their Z values rise by 3 mm, and the
  payload rating changes to 0.35 kg.
- **Structure:** V14 lowest SF 4.4 (motor-mount inserts, unchanged).
- **Optics:** V11 camera FOV clear; baseline 120.000 mm.

## 5. Readiness changes (justified by the new evidence only)

| Part | Rev D | Rev E | Justification |
|---|---|---|---|
| motor_mount_L / R | BLOCKED – MEASUREMENT REQUIRED | **READY FOR PRINT**; release gate C1 **waived by the owner** (2026-12-02), printed with the whole vehicle | Every blocking input is now MFR from a drawing the designer read. The drawing is not a physical fit, so the mounts are released only after coupon C1 has passed on a real motor |
| C1_motor_face_coupon | READY FOR FIT TEST (generic disc) | READY FOR FIT TEST: **a 20 g slice of the real `motor_mount_L`** (same function, same parameters) | Low-material physical check of the exact mount geometry: screws, boss, gearbox, shaft-down clocking, 11.5 mm underside → axis |
| rocker_beam, rocker_clevis, all other vehicle parts | READY FOR PRINT | READY FOR PRINT (geometry regenerated at the new datum) | Castor inputs are now MFR; levelling is adjustable |
| castor shims (S1–S4) | optional | **required** (two 3 mm shims), others for adjustment | Nominal build uses a 3 mm stack |

**Owner decision (2026-12-02):** no fit-test coupons. The whole vehicle (38 STL: vehicle parts, both motor mounts, shims) goes to the workshop as one batch with one PDF (`print_submission/AMR_RevE_whole_vehicle/`). The C1 gate is recorded as waived, not removed.

No part is BLOCKED. The job sheet is not a DRAFT. Rev D's print files are archived as DO_NOT_PRINT, and the older batch folders have been removed from `print_submission/`.

## 6. Remaining uncertainties (not resolved by Rev E)

| Item | Status | Effect | How to close |
|---|---|---|---|
| Physical fit of the motor interface | Not tested (coupon waived) | Misfit → reprint both mounts (≈ 70 g each) | First fit of the printed mount (`ASSEMBLY_GUIDE.md` §0) |
| Hole / insert fits on the workshop printer | Not tested (C6 waived) | Inserts may need more or less heat; clearance holes may need a drill pass | Check the first part received |
| Real castor height (catalogue sketch, no tolerance) | Not measured | Shim stack choice only (window 68–79 mm) | Measure each castor |
| Castor plate thickness, kingpin position, trail, wheel width, 360° swept envelope | Not verifiable: STEP model unavailable, sketch not scaled | Design keeps 3 mm plate, 28 mm trail for stability, 60 mm sweep | Measure (MEASUREMENT_CHECKLIST #4, #5); a measured trail can raise the payload rating |
| D-flat length tolerance | Assumed ±0.2 (ISO 2768-m) | Set-screw margin 0.55 mm | Measure the flat start from the face (≤ 9.7 mm expected) |
| Gearbox length "L" (ratio dependent) | Estimate 26 mm | Envelope only (90 mm reservation) | Measure |
| Tyre deflection under load | Estimated 1 mm | Ground clearance worst case | Feeler-block check after assembly |
| Printed-part strength and stiffness | Beam theory only, **no FEA**, no load test | Lowest SF 4.4 (calculated) | Inspect after the first runs |
| Step climbing with 50 mm castors | Not climbable above about 5 mm (calculated, pre-existing IR-02) | Mobility specification | Requirement decision |
