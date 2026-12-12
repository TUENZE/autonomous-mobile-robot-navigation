# Independent Mechanical Design Review — AMR chassis (wheelchair-accessibility survey robot)

| | |
|---|---|
| Project | Autonomous Robot for Assessing Wheelchair Accessibility (BEng FYP, Enze TU) |
| Item | Self-built differential-drive platform: printed chassis, motor mounts, castor rocker, electronics deck, stereo-camera bracket, removable enclosure |
| CAD system | FreeCAD 1.1.4 (headless `freecadcmd`), fully script-generated from `src/params.py` |
| Revision reviewed | **Rev A** (baseline, `revisions/RevA_initial/`) → corrected to **Rev B** (`revisions/RevB_2026-12-01/`) → **Rev C** (`revisions/RevC_2026-12-01/`, owner decisions, §4a) → **Rev D** (`revisions/RevD_2026-12-02/`, modular research platform, §4b) → **Rev E** (`revisions/RevE_2026-12-02/`, manufacturer-verified motor and castor interfaces, §4c; `REV_E_REVISION_REPORT.md`) → **Rev F** (current `src/`, `output/`: laser-cut acrylic plates + printed add-ons after the workshop's reply, §4d; `REV_F_REVISION_REPORT.md`) |
| Review date | 2026-12-01 (Rev A–C), 2026-12-02 (Rev D, Rev E, Rev F) |

## 1. Scope and starting point

The review brief assumed that CAD from another agent already existed. **No CAD, macros, FCStd, STEP, STL, DXF, drawings,
assumption registers or validation results existed anywhere in the repository** (checked: `document/3d-print/` held
only two workshop e-mail screenshots; there is no `AGENTS.md`/`CLAUDE.md`). The procurement spreadsheets
(`document/order/*.xlsx`), the proposal (`document/proposal/proposal.tex`), the 2026-11-26 supervisor meeting
transcript and the owner's hardware specification were the only design inputs.

The work was therefore done in two stages, and the first stage is kept for traceability:

1. **Rev A** — a complete parametric design built from the procurement list (preserved unchanged in `revisions/RevA_initial/`, with its own validation report).
2. **Independent review of Rev A.** This used automated geometry checks on the generated B-rep and STL files plus a manual engineering review. Every defect found was logged below, corrected, and re-verified in **Rev B**.

Context that drives the design:
- The proposal's purchased UGV01 tracked chassis was dropped because the supplier route was not accessible. The supervisor agreed a self-built 2-motor + 2-castor platform with a 3D-printed base (meeting 2026-11-26).
- Workshop rules (A. Ottway e-mail): **STL only, one piece per STL, X/Y/Z size + special instructions per piece**. Laser cutting is available through A. Woodruff.

## 2. Method (what was actually checked)

All checks run on the generated geometry (`src/validate.py`), not on parameter values. Re-run with `./run_pipeline.sh --repro`.

| ID | Check | Method |
|---|---|---|
| V01 | Solid validity | `isValid`, one closed solid per part; Rev F: the 4 instances of each repeated printed design are congruent |
| V02 | STL integrity | Binary STLs re-read from disk: watertight, manifold, no self-intersection, 1 shell, normals consistent, volume within 1 % of B-rep |
| V03 | Printer bed | Print-oriented bounding box of every printed part vs a standard 200 × 190 × 180 mm bed (Rev F; Rev B–E: 225 × 185 × 200) |
| V04 | Support-free printing | Outward mesh facets steeper than 45° and B-rep bridge spans, evaluated in print orientation |
| V05 | Static interference | Exact boolean intersection between every printed part, hardware body, packaging envelope, service zone and rotating envelope (94 candidate pairs) |
| V06 | Clearances | `distToShape` for 28 critical pairs (wheel, castor swivel, adapter, cover/fan, …) |
| V07 | Tool access | 66 tool corridors (hex key / screwdriver / spanner cylinders) for every fastener type, in the relevant maintenance state, plus battery slide-out and XT60 plug space |
| V08 | Hole conformance | Hole centres extracted from generated cylindrical faces and compared with the drawings (motor, Pi 5, MDD10A, CM3, baseline); Rev F: every screw axis crossing two or more parts (plates, add-ons, brackets) exists in each, coaxial < 0.01 mm |
| V09 | Drive train | Shaft/adapter/wheel axial stack-up with the MFR tolerances (Rev E): set screws on the D-flat, adapter-boss gap, shaft engagement, M3 thread depth with length/print tolerances, boss clearance; castor shim stack and levelling window |
| V10 | Mass / stability | Mass properties of every part, CG, wheel loads, tip-back, braking, 8° ramp, lateral tip, speed, step climbing |
| V11 | Optics | 66 × 41° FOV frustums of both cameras intersected with every robot solid; window margin analysis |
| V12 | Cooling / FPC | Vent open area over the Pi 5 fan, intake gap, camera FPC route length |
| V13 | Rocker | Rocker + castors rotated through the full articulation range (±3.7° in Rev D), then past the stop, against the chassis, clevis and pivot bolt |
| V14 | Structure | Beam- and plate-theory hand calculations of the governing load cases (chassis bending, motor mount, stall torque, rocker at the bore and slots, XT60 bracket, mast posts, insert pull-out); in-layer vs across-layer allowables for PETG; Rev F: acrylic at the thinnest sheet, static (crazing) stress limit, washer bearing / pull-through, tapped studs, payload plate. **Not FEA** |
| V15 | Expansion | Every reserved expansion envelope intersected with every part, body, envelope and sweep; reserved area per level |
| V16 | Ground clearance | Lowest point of every non-rolling part above the floor datum (wheel rolling radius); motor clocking study; worst-case estimate |
| V17 | Drive axes | Boss-clearance and gearbox-bore axes of both printed mounts, shaft / gearbox / wheel axes of the hardware models and the URDF wheel joints and motor collision geometry extracted and compared (coaxial, mirror-symmetric, shaft-down on both sides) |
| V18 | Laser parts (Rev F) | Each acrylic part is a pure 2D profile (volume = area × t); its DXF is read back and boolean-compared with the B-rep face; no sharp re-entrant corners; no merged (non-convex) internal cut-outs; ligament ≥ 2.0 mm; feature ≥ 1.8 mm; sheet fit; nesting |
| V19 | Fastener stack-ups (Rev F) | Every bolted joint: a standard screw length that satisfies engagement / no-bottoming / no-protrusion / nyloc rules with ±0.5 mm on every acrylic layer; studs; castor bolt table |
| R | Reproducibility | Two independent pipeline runs give byte-identical STL and DXF files (SHA-256) |

**Rev F result: V01–V19 PASS** (`output/validation/VALIDATION_REPORT.md`); reproducibility is re-checked in every
`--repro` run. Rev E: V01–V17 PASS. Rev D: V01–V16 PASS. Rev B and Rev C: V01–V13 PASS, reproducibility PASS.
Rev A result: V04 WARN, V05 FAIL (13 clashes), V07 FAIL (16 blocked), V10 FAIL (`revisions/RevA_initial/VALIDATION_REPORT.md`).

Two defects were also found in the validation tooling during the review and corrected:
- The overhang test double-flipped reversed faces.
- Envelope self-overlap was not whitelisted per component.

Both are logged as IR-25 so the evidence is not overstated.

## 3. Design summary (current state, Rev F)

- **Frame:** X forward, Y left, Z up. Origin on the floor below the drive-axle midpoint (`base_footprint`). Drive axle at
  Z = 32.5 (`base_link`). The 20 mm mounting grid is aligned to this origin.
- **Size:** chassis 222 × 180 mm; track 247.0 mm; overall width over the wheel screws 281.6 mm. Chassis underside
  Z = 95, chassis top 101, deck top 146, cover top 194, payload-plate top 222 mm.
- **Manufacturing (Rev F):**
  - flat plates are **laser-cut cast acrylic**: chassis 6 mm; deck, cover, payload plate, 4 enclosure panels and 6 small
    plates 3 mm; 3 / 6 mm shims;
  - the 3D parts are **printed**, and each fits a standard 200 × 190 mm bed;
  - standoffs and spacers are **standard parts**.
- **Drive:** rear-wheel drive with two castors at the front. A hard stop (ESP32 stop command / watchdog, dynamic
  braking) pitches load onto the castors instead of nose-diving. The robot cannot wheelie because it slips first.
- **Motor (MFR drawing, Rev E):** FIT0185 / GB37Y3530 with gearbox Ø37 and can Ø34.5. Output shaft Ø6 D (5.5 across
  the flat, flat 12 mm long). Boss Ø12 × 5.8 ± 0.3; face → tip 21.0 ± 0.5. Shaft **7 ± 0.1 mm eccentric**, bisecting
  two of the 6 × M3 holes on PCD 31.
- **Motor mount (printed):** 5.5 mm face wall with the 6 × M3 pattern at the MFR coordinates (V08 < 0.01 mm). Motor
  clocked **shaft-down**: gearbox axis 7 mm above the wheel axle. The collar is open along the underside and the mount is
  cut flat at the gearbox bottom (Z 21.0). Fixed by M3 × 10 + washer from the top through the acrylic into 4 inserts.
  The C1 gate is waived by the owner; the first fit check is done at assembly.
- **Wheel adapter:** inner end 3.5 mm from the mount wall (feeler), so both set screws sit fully on the D-flat for
  every shaft within the MFR tolerances.
- **Castor rocker (printed):** both W0960 castors on one PETG beam, pivoting on an M5 bolt in a printed clevis.
  - Castors at y = ±65 mm; roll stop ±3.7°.
  - The pad underside is a frozen datum at 79 mm = 76 + **3 mm nominal shim**.
  - The 1/2 mm printed and 3/6 mm acrylic shims level castors from 67 to 79 mm.
- **Chassis plate (6 mm acrylic):**
  - 20 mm grid of **tap-ready Ø2.4** holes: tap M3 where used, everything screws in from the top, and nothing protrudes
    into the rocker zone;
  - MDD10A on 4 × M2.5 × 8 standoffs;
  - 4 printed pillars on flush studs;
  - separate motor-power / encoder pass-throughs and 5 tie-anchor pairs;
  - battery on adjustable guide rails with an end stop (node (0, 80) + the rear-left motor-mount bolt).
- **Deck (3 mm acrylic):** Pi 5 + Active Cooler on M2.5 × 6 standoffs. The stereo bracket and the module plates sit on
  grid nodes. The deck is clamped between the pillars and the mast posts.
- **Mast posts and payload plate:** 4 printed Ø12 posts carry the cover and a removable 3 mm acrylic payload plate on 4
  printed 25 mm spacers. **Payload rating 0.35 kg** (V10 allows 0.42 kg with the conservative castor trail).
- **Stereo bracket:** one 4.5 mm planar datum plate carries both Camera Module 3 boards at a 120.000 mm baseline. Lens
  axis at Z = 171 mm, horizontal.
- **Enclosure:** 4 flat 3 mm acrylic panels on 4 printed corner blocks (one design): Ø16 camera windows, obround vents,
  battery opening and XT60 notch. The cover is screwed to the mast posts.
- **ROS:** URDF with continuous wheel joints on the CAD axle. Motor links carry collision cylinders on the gearbox axis.
  Castor collision spheres hang under the revolute rocker. V17 checks the URDF against the CAD.

## 4. Engineering issue register

Severity: Critical / High / Medium / Low. Status: **Resolved** (corrected in Rev B and verified), **Open** (needs measurement, procurement or a decision), **Accepted** (known limitation, justified).

| ID | Sev. | Affected | Evidence | Consequence | Correction | Verification | Status |
|---|---|---|---|---|---|---|---|
| IR-01 | High | Castors, chassis, traction | Rev A V10: CG at 53 % (Rev B 55 %) of the drive-axle → castor-contact distance; front castors carry 54–55 % of the weight; support was rigid 4-point | On a twisted floor the support rocks onto a diagonal that unloads one **drive** wheel → traction loss, wheel slip, encoder odometry errors (the EKF relies on wheel odometry) | Castors moved to a **pivoting rocker beam** + clevis + M5 pivot. The support becomes statically determinate (2 wheels + pivot). Roll stop ±3.9° | V10 (rocker logic), V13 roll sweep: free to ±3.8°, hard stop beyond | Resolved |
| IR-02 | High | Requirements / mobility | V10: castors leading need 10.6 N to push over a 5 mm step vs 8.1 N of drive traction (μ = 0.7); the driven wheel's self-climb limit is 5.9 mm | The proposal target "ten 15 mm step climbs" (written for the tracked UGV01) **cannot be met** by 65 mm wheels and 50 mm castors carrying 55 % of the load | No geometry fix with the purchased hardware. Revise the mobility specification to flat floors + 8° ramps (8° ramp verified: traction 10.5 N vs 4.3 N, tip-back 29°). Thresholds become measurement targets, not traversal targets (the proposal already says climbing is not an access criterion). Otherwise use ≥ 75 mm castors and ≥ 90 mm drive wheels | V10 step table | Open (requirement decision) |
| IR-03 | High | Safety, e-stop tower, cover | No e-stop in any procurement sheet; the proposal requires a latching emergency stop with manual re-arm | No compliant way to remove motor power; lab risk assessment not met | **Rev C, owner decision (2026-12-01): no hardware e-stop; the robot is stopped by an ESP32 command.** `estop_tower` and the cover/deck cut-outs were removed. Residual risk: a software stop depends on the firmware and the link. Mitigations: the XT60 battery plug on the side panel is a tool-free power disconnect; main fuse; an ESP32 watchdog is recommended (motors off when no valid command arrives within ≈ 200 ms, and PWM low during boot/reset). Note that the proposal text still mentions a latching e-stop | V05/V07 re-run without the e-stop | Accepted (owner decision, residual risk documented) |
| IR-04 | High | `rocker_beam` | The W0960 catalogue gives a 55 × 55 plate, 4 × 8 × 6 slots and ~76 mm height, but **no hole-centre pattern and no swivel offset**; 41 mm pitch and 56 mm swivel radius are assumed | Wrong pattern → beam unusable. Swivel radius > 58 mm → the two castors can touch when both turn inward | **Rev C, design made tolerant:** diagonal bolt slots + sliding nut channels in the pads (and in shim/C2) accept any square pattern of 36–46 mm. Conservative swivel radius 60 mm; with it V05/V06 failed (sweeps overlapped at 116 mm spacing), so the castors were moved to y = ±61 mm (122 mm, 2 mm sweep gap). Height: the braked twin W0995 is listed at 70.5 mm; a lower castor is levelled with `castor_pad_shim` | V05/V06 PASS with r = 60; V13 ±3.8° | Resolved (design). Rev E: 41 × 41 pattern and 76 mm height confirmed in the Penn Elcom documents (IR-39, IR-42) |
| IR-05 | High | `motor_mount_L/R` | Only body Ø37, 6 × M3 hexagon at 15.5 mm, and the shaft dimensions are published; no drawing. Some GB37-series gearboxes have an **eccentric** output shaft | An eccentric shaft would not pass the Ø16 boss hole; a gearbox other than 37.0 mm would not fit the Ø37.6 collar | **Rev C:** the DFRobot FIT0186 product photo (same GB37Y3530 gearbox face) shows an **off-centre** shaft. Mount, motor model and C1 now use separate gearbox and shaft axes: 7 mm offset (shaft below the gearbox centre), Ø14 boss clearance, hole phase 30°. One look at the real motor confirms offset (0 / ≈ 7 mm) and phase (0° / 30°) | V08 PCD 31.000 about the gearbox centre; V05–V09 PASS | **Closed in Rev E** (MFR drawing: 7 ± 0.1, bisecting two holes; IR-37) |
| IR-06 | High (if violated) | Motor mounting screws | DFRobot: ≤ 3 mm screw insertion into the gearbox | Longer screws reach the gear train → gearbox damage | Wall 5.5 mm + **M3×8 only** → 2.5 mm thread engagement (≥ 1.5 mm, ≤ 3 mm); stated in the BOM and assembly guide | V09 | Resolved (procedural control) |
| IR-07 | Medium | Procurement — cameras | The CM3 ships with a 15-pin cable for older Pis; the Pi 5 needs **22-pin→15-pin** cables, and none were ordered | Cameras cannot be connected | Buy 2 × Pi 5 camera cables. The routed length is 151 / 171 mm, so 200 mm works; **300 mm recommended** for service loops | V12 | Open (procurement) |
| IR-08 | Medium | Electrical protection | Only **one** inline ATO holder ordered, but 20 A and 5 A fuses ordered; holder leads are 16 AWG | The 5 A branch (buck/Pi) has no holder; a 20 A fuse may not protect 16 AWG wire bundled in an enclosure | Buy a second holder (5 A branch for the buck converter). Consider 15 A for the main fuse (2 × 7 A stall). Fuse zone and cable-tie grid reserved on the chassis | V05 fuse envelope | Open (electrical decision) |
| IR-09 | Medium | `chassis_plate` | The MDD10A drawing gives hole pitch "~78.74 × ~55.88", hole "~3 mm" | A pitch error forces a reprint of the largest part (≈ 8–10 h) | **Rev C:** 78.74 × 55.88 mm is exactly 3.100 × 2.200 in, i.e. a 0.1 in PCB grid, so the values are taken as MFR. M2.5 hardware still gives ±0.25 mm float in the ~3 mm holes | V08 78.740 × 55.880 | Resolved |
| IR-10 | Medium | `xt60_bracket` | XT60EW flange 27.10 × 12.10 × 16.70 known; **hole pitch, hole diameter and cut-out unverified** | Connector may not fit | Separate removable bracket + coupon **C3**. **Rev C, design made tolerant:** horizontal slots accept a 19–24 mm hole pitch with M2.5 screws (fits M2.5- and M3-size flange holes); cut-out 16.6 × 8.8 mm (XT60 housing ≈ 15.6 × 8.1 + clearance, inside the flange). Male panel on the robot side means the battery's shrouded contacts are the energised ones | V05/V07 (plug space clear) | Resolved (design) |
| IR-11 | Medium | Rev A layout | Rev A V07: **16 of 72** tool corridors blocked: deck screws under the SSD envelope and inside the shell corner/cover bosses, motor-mount bolts under battery rails, a cover screw under the UWB riser, XT60 bolts under the connector, camera screws (model) | Parts cannot be removed without dismantling others | Pillar layout reduced to 4 and moved; bay rails moved off x = ±16; UWB riser moved; XT60 foot holes moved to ±12 mm; clevis bolts placed beside the pivot head | V07 66/66 clear | Resolved |
| IR-12 | Medium | Rev A layout | Rev A V05: **13** clashes, including pillar root cones into the shell skin (30 mm³), the LLC plate inside the MDD10A envelope, and the MDD10A terminal service zone beyond the shell skin | Assembly impossible / wiring trapped | Features clipped to the shell inner skin −0.3 mm; MDD moved back 3 mm; LLC plate resized; envelopes start at the standoff tops | V05 0 clashes | Resolved |
| IR-13 | Medium | Deck, IMU (e-stop removed in Rev C) | Manual review: the e-stop tower sat on a ≈ 65 mm cantilevered deck corner; actuation load is ≈ 20–30 N, and the IMU sits on the same rear region | Deck flexes at every e-stop press; stiffness depends on layer adhesion | Tower moved 11 mm towards pillar (30, −81); 3 × 8 mm deck edge ribs (notched around the pillar screws) | V05/V07 | Closed (no e-stop on the deck since Rev C; ribs kept for stiffness) |
| IR-14 | Medium | Battery retention | Manual review: Rev A strap slots went through the bay walls, so the strap could not anchor the battery to the chassis | Battery can slide out under braking / tipping | Floor slots at the bay walls: the 20 mm hook-and-loop strap passes under the chassis plate. Rails keep the battery 5 mm above the bolt heads | V05/V07 (slide-out path clear) | Resolved |
| IR-15 | Medium | Rocker / castor bolts | Manual review: M5 bolt tips above the pad would hit the chassis before the 6 mm roll stop | Roll stop at the wrong place; impact load on the bolt tips | Nut pockets recessed 1.5 mm; **M5×12** castor bolts (tip 1 mm below the pad top) | V13 | Resolved |
| IR-16 | Medium | Manufacturing | Chassis, shell and cover are 222 × 180 mm; the workshop printer model is unknown | Will not fit a 200 × 200 printer | Confirm the bed with the workshop (≥ 230 × 190 needed: Ultimaker S3/S5, Prusa MK4, Bambu X1/P1). Fallback: laser-cut 5–6 mm plates from `output/cad/dxf/` (A. Woodruff) with M3 standoffs | V03 | Open (confirm with workshop) |
| IR-17 | Low | Pillar / shell fit | Rev A pillars touched the shell skin with zero clearance | Shell would not slide over a slightly oversized print | Pillars at |y| = 80.7 (0.3 mm gap) | V05/V06 | Resolved |
| IR-18 | Low | Height / CG | The W0960 is 76 mm tall → chassis underside at 92 mm, CG 96 mm above the floor | Taller robot and more material than necessary | Accepted: stability margins are large (tip-back 29°, lateral 36.9°, braking 4.5 m/s²). A lower-profile castor would save ≈ 40 mm of height | V10 | Accepted |
| IR-19 | Low | Speed | 83 rpm × Ø65 mm = 0.282 m/s at 12 V, 0.261 m/s at 11.1 V, no load | Loaded speed will be just under the 0.25 m/s proposal limit | Accept (it is a limit, not a requirement); measure on the floor | V10 | Accepted |
| IR-20 | Low | Stereo calibration | Both CM3 boards are on one planar datum; M2 self-tapping screws into printed bosses | Re-seating a board or pulling its FPC changes the extrinsics | Do not remove cameras after calibration; add FPC strain relief (tape/tie to the deck); re-calibrate after any disturbance; PETG bracket recommended | V08 baseline 120.000 mm, vertical offset 0.000 mm | Open (procedure) |
| IR-21 | Low | Wheel position | Wheel hex-socket depth and hub offset unverified; boss height 5.5 mm derived (21 − 15.5) | Wheel axial position may shift by a few mm; set-screw access depends on the boss height | 10 mm clearance from wheel to mount wall; set screws located between wall and wheel; measure and update `params.py` | V06, V09 | Open (measure) |
| IR-22 | Low | Unconfirmed modules | SSD connection, ESP32 and UWB models unknown | Mount positions may not suit the real boards | Universal plates on a fixed hole pattern + 10 mm grid + cable-tie slots; envelopes exactly as specified (120 × 45 × 25, 65 × 35 × 25, 60 × 50 × 25) | V05 | Accepted (parametric) |
| IR-23 | Low | Pi power | DFR0753 is a solder-pin module (dimension conflict: 17 × 10 × 3.3 vs 25 × 20 × 7.7 mm) | Mounting/cooling uncertain | Carrier on `plate_buck` (40 × 30 × 15 reservation), near the side vents | V05 | Open (measure) |
| IR-24 | Low | Documentation | The proposal still describes UGV01 + ESP32 tracked control; its footprint/payload numbers no longer apply | Examiners may see inconsistent specifications | Update the proposal/logbook with this platform and the revised mobility requirement (IR-02) | — | Open |
| IR-25 | Info | Validation tooling | During the review, the overhang test double-flipped reversed faces, and envelopes were tested against their own component | False warnings / false clashes (no hidden failures) | Fixed: mesh-facet normals; component-aware whitelisting with an explicit `DESIGNED_OVERLAP` list | Re-run | Resolved |

## 4a. Rev C changes (2026-12-01, owner decisions)

| Change | Reason | Verification |
|---|---|---|
| Hardware e-stop removed (`estop_tower` deleted; e-stop hole and notch removed from `top_cover` and `deck_plate`) | Owner: the robot is stopped by an ESP32 command (IR-03: residual risk and mitigations) | V01–V13 PASS |
| MDD10A hole pitch → MFR (3.100 × 2.200 in) | Inch-grid PCB, see IR-09 | V08 |
| Castor pads, shims and C2: diagonal slots for 36–46 mm square patterns; swivel radius 60 mm (conservative); castors at y = ±61 mm | Unknown W0960 pattern and swivel offset (IR-04) | V05/V06/V13 |
| XT60 bracket and C3: slots for a 19–24 mm pitch, M2.5 screws, cut-out 16.6 × 8.8 mm | Unknown flange-hole pitch (IR-10) | V05/V07 |
| Motor mount, motor model, C1: separate gearbox and shaft axes, 7 mm offset assumed | Product-photo evidence of an off-centre shaft (IR-05) | V05–V09 |
| Parts that are not structural: PLA or PETG | Gives the workshop a free choice of material | — |

## 4b. Rev D engineering review (2026-12-02): modular research platform

| ID | Sev. | Affected | Evidence | Consequence | Correction | Verification | Status |
|---|---|---|---|---|---|---|---|
| IR-26 | High | Castors | Rev C: 60 mm conservative swivel radius at y = ±61 → 2 mm sweep-to-sweep clearance | Castors can collide when both swivel inward if the real offset is slightly larger | Castors at y = ±65 (130 mm), pads widened (4 mm beyond the body side, below the chassis), beam printed diagonally (188 mm) | V06 10.0 mm (≥ 5 mm required); castor sweep ↔ wheel 40.9 mm; V13 ±3.7° | Resolved |
| IR-27 | Medium | Chassis plate | 4 mm plate, 20 % perforated: ≈ 0.4 mm static sag between the drive axle and the clevis (beam estimate) | Camera / IMU pose changes with load; layer adhesion at grid holes | 6 mm plate; every grid hole is insert-ready (Ø4.0) | V14: 0.10 mm static sag, SF 18.7 at 3 g | Resolved |
| IR-28 | Medium | Battery | Fixed bay walls and rails sized for one pack | Any other battery needs a new chassis | Two adjustable guide rails (±4 mm), adjustable end stop (±4 mm), straps under the battery through the guides; battery on 6 mm ledges clear of screw heads | V05, V07 (slide-out path, all screws) | Resolved |
| IR-29 | Medium | Expansion | No rigid external mounting; the 3 mm cover is cosmetic | External sensors would be mounted on a flexible lid | 4 mast posts on the pillar tops (studs clamp the deck), cover screwed to the posts, removable payload plate (20 mm grid) on integral legs; UWB moved to an adapter plate on it | V14 posts SF 25.7; V10 allowable payload 0.45 kg (design limit 0.4 kg, all tip angles ≥ 15°); V12 25 mm air gap | Resolved (Rev E: rating 0.35 kg, IR-41) |
| IR-30 | Medium | Chassis level | Castor height UNVERIFIED (catalogue 76 mm; braked W0995 listed at 70.5 mm); 1 mm error → 0.46° pitch | Geometric measurements biased by chassis pitch | Combinable shims 1/2/3/5 mm (0–11 mm) + bolt/washer table; taller castor → rocker or mounts only | Shim geometry V01–V04 | Rev E: window extended to both sides (IR-39); measure to choose the stack |
| IR-31 | Low | Wiring | One central motor slot carried both motor power and encoder cables | Motor PWM noise coupling into encoder lines | Separate power (right) and encoder (left) slots, 5 tie-anchor pairs, cable clips, routing rules | CABLE_ROUTING.md, V05 | Resolved |
| IR-32 | Low | Manufacturing control | Stale Rev B/C STL, STEP and SVG files remained in `output/` | An outdated part could be sent | Every stage deletes its old outputs; Rev C print files archived as a ZIP marked DO NOT PRINT | file listing after the run | Resolved |
| IR-33 | Info | Expansion area | Reserved footprint inside the enclosure ≈ 10 % (target 15–25 %) | Less internal space for future boards | The user-specified envelopes (MDD10A 95 × 75, Pi 5 100 × 70 + services) dominate; measure the boards and shrink them. Whole robot incl. payload plate ≈ 25 % | V15 | Accepted |
| IR-34 | High | Safety | Owner decision: no hardware e-stop | Software stop depends on firmware and link | Safe commissioning procedure (ASSEMBLY_GUIDE §9): XT60 power disconnect kept accessible, watchdog tests, speed limits; optional hardware listed for approval only | V07 (XT60 plug space) | Accepted (residual risk) |
| IR-35 | High | Motor mounts | Shaft eccentricity only from a product photo | Wrong eccentricity → wheel axis 7 mm out | Parameterised (`motor.shaft_offset`, `motor.hole_phase`); mounts BLOCKED – MEASUREMENT REQUIRED; coupon C1 READY FOR FIT TEST. L/R mirroring is valid only because the offset is clocked vertically (both patterns are symmetric about the vertical) | V08, V09 | **Closed in Rev E** (IR-37); physical fit gated by coupon C1 |
| IR-36 | Medium | Traction | Rev D mass 2.94 kg, CG 61 % of the wheelbase → drive wheels carry 39 %; descending 8° nose-down: traction 4.8 N vs 4.0 N needed (margin 1.2) | Wheel slip when braking downhill, worse with a forward payload | Mount payloads at the rear of the plate (x < 60) or low (CH-X1); limit deceleration on slopes in firmware; measure μ on the real floor | V10 | Accepted (operational limit) |

## 4c. Rev E engineering review (2026-12-02): manufacturer-verified motor and castor interfaces

Evidence per modified dimension: `REV_E_REVISION_REPORT.md`; source documents in `datasheets/`.

| ID | Sev. | Affected | Evidence | Consequence | Correction | Verification | Status |
|---|---|---|---|---|---|---|---|
| IR-37 | High | Motor mounts, motor model, C1 | DFRobot dimension drawing (37GB-3530-EN): eccentricity 7 ± 0.1, PCD 31 at 60°, shaft bisects two holes, boss Ø12 × 5.8 ± 0.3, face → tip 21.0 ± 0.5, D-flat 12, gearbox Ø37, can Ø34.5 | Rev D geometry was built on an assumption (photo) | Values entered as MFR. The Rev D mount pattern was already identical, now confirmed against the MFR coordinate table on both mounts. Can Ø35 → 34.5, encoder end Ø37 modelled, boss 5.5 → 5.8 | V08 (max deviation < 0.01 mm, both mounts), V17 | Resolved (drawing); physical fit by C1 |
| IR-38 | Medium | Wheel adapter | MFR: the D-flat is 12 mm long, measured back from the tip, so it starts 9.0 ± 0.5 (+0.2) mm from the face. The Rev D adapter (1 mm from a 5.5 mm boss) put set screw 1 at 9.25 mm | Inner set screw partly on the round shaft (−1.95 mm worst case): the wheel can slip under torque | Adapter located from the mount wall: 3.5 mm feeler gap. Set screws at 11.75 / 16.25 mm from the face | V09: ≥ 0.55 mm margin worst case (full M3 Ø on the flat); engagement 11.5–12.5 mm; adapter ↔ boss ≥ 2.9 mm | Resolved |
| IR-39 | Medium | Castor levelling | Rev D shims (0–11 mm) could only correct castors **shorter** than 76 mm; a taller castor needed a rocker reprint. The catalogue 76 mm is an untoleranced sketch | A +0.5 mm castor would leave the chassis pitched with no adjustment | Frozen pad datum 79 = 76 + 3 mm nominal shim (one 3 mm shim per castor). Window 68–79 mm (−8 / +3) by shims alone; measuring a castor never changes a printed part | V09 (shim 3 mm, residual 0, window), V13 | Resolved (design); measure to choose the stack |
| IR-40 | Medium | Ground clearance | Rev D: the mount's semicircular collar (R 24) reached Z 15.5, 5.5 mm below the gearbox (21.0) | Bracket was the lowest non-rolling point | Mount cut flat at the nominal gearbox bottom; collar open along the underside (6.7 mm slot). Shaft-down clocking confirmed optimal (shaft horizontal 14.0, shaft up 7.0) | V16: 21.0 mm (worst-case estimate 19.6 with a loaded tyre), V14 unchanged (SF ≥ 4.4) | Resolved |
| IR-41 | Medium | Payload rating | Chassis +3 mm (IR-39) raises the CG by 1.7 mm. The drawing implies a castor trail of 22.5 mm (assumes the kingpin at the plate centre); the stability check keeps the conservative 28 mm | Allowable payload at the conservative trail 0.39 kg (< 0.40 rating) | Payload rating 0.40 → **0.35 kg**. With the drawing-derived trail it would be 0.68 kg; not adopted until the trail is measured (MEASUREMENT_CHECKLIST #5) | V10 | Accepted (conservative); re-rate after measurement |
| IR-42 | Low | Castor sweep | Drawing: 75 mm side-view extent from the plate edge → plan sweep ≈ 48.8 mm (kingpin at the plate centre, wheel ≤ 22 mm) | The 60 mm design radius is conservative by about 11 mm | Kept at 60 mm (untoleranced sketch; STEP model not obtainable). Castor-castor gap 10.0 mm at 60 mm, ≈ 32 mm at 48.8 mm | V05, V06 | Accepted |
| IR-43 | Low | ROS model | Rev D URDF had wheel visuals only | Simulation / collision checking used no motor or castor geometry | Motor links (origin on the shaft, collision cylinder on the gearbox axis 7 mm above), wheel collision cylinders, castor collision spheres | V17 (wheel joints coaxial on the CAD axle, motor geometry = mounts) | Resolved |
| IR-44 | Info | Evidence | The official W0960 STEP model (3D ContentCentral 1531217) returned an error page; the Penn Elcom product page returned HTTP 403 | Castor plate thickness, kingpin position and trail are not verified | Not invented: kept UNVERIFIED / DERIVED with conservative design values; the user's catalogue values were confirmed against the Farnell-hosted Penn Elcom PDFs | — | Open (measure) |
| IR-02 | (update) | Mobility | Step climbing unchanged: castors leading need 13.4 N to pass 5 mm vs 7.8 N traction (conservative castor trail) | — | Pre-existing limitation (Rev A–D); not changed by Rev E | V10 | Open (requirement decision) |

## 4d. Rev F engineering review (2026-12-02): laser-cut acrylic + printed add-ons

Trigger: the 3D-print technician's reply. Flat plates are better laser-cut from acrylic with the protruding pieces made
separately, and the large parts wait for the one large-bed printer. Evidence and numbers: `REV_F_REVISION_REPORT.md`.

| ID | Sev. | Affected | Evidence | Consequence | Correction | Verification | Status |
|---|---|---|---|---|---|---|---|
| IR-45 | High | Manufacturing route | Workshop reply 2026-12-02 | Long delay; flat plates are poor FDM parts | 16 acrylic designs (DXF) + 16 printed designs; every printed part on a standard 200 × 190 bed; filament 1.41 kg → ≈ 0.47 kg | V03, V18 | Resolved |
| IR-46 | High | Chassis fixings | Heat-set inserts do not hold in acrylic; a head under the plate in the rocker zone would become the roll stop (≈ 3.1° instead of 3.7°) | Weak or failed fixings; reduced rocker travel | Tap-ready Ø2.4 grid (tap M3 where used); studs flush; clevis screws end in the plate; engagement limited to the thinnest plate | V13, V19, tap map | Resolved |
| IR-47 | Medium | Every bolted joint | Cast acrylic sheet varies by about ±10 % | Screws bottom out, protrude or engage too little | Joint table + solver: a standard length proven for ±0.5 mm per acrylic layer; generated `FASTENER_SCHEDULE.md` | V19 (16 + 2 joints, 2 studs, castor table) | Resolved |
| IR-48 | Medium | Acrylic parts | PMMA is notch-sensitive, brittle on impact and crazes under solvents / threadlocker / sustained stress | Cracks at holes or cut-outs | Rounded cut-outs (r 2), ligament ≥ 2 mm, washers everywhere, no solvents / threadlocker, static stress × Kt 3 ≤ 5 MPa | V14, V18 | Resolved (design); impact accepted (operating rule) |
| IR-49 | Medium | `plate_imu` (Rev D/E latent) | Zone ±24 mm excluded the intended (−20, ±20) grid nodes; the fallback holes had no grid holes under them | Plate could not be bolted down | Zone ±25.5 → fixing on (−20, ±20) + rest standoffs | V08 interface alignment | Resolved |
| IR-50 | Medium | Battery end stop (Rev D/E latent) | Node (−20, 80) is 4.5 mm from motor-mount bolt (−16, 82), so it had no grid hole; the end-stop foot and gusset sat on that bolt's head | One fixing only; physical clash | Node (0, 80) + open fork clamped by the motor-mount bolt (M3 × 14); gussets moved | V05 (bolt heads modelled), V07, V08 | Resolved |
| IR-53 | Medium | Acrylic cut-outs | Two cover fan vents ran into the payload cable slot (since Rev D); the first Rev F draft let rest holes of two small plates merge with tie slots | Thin cantilevered fingers / keyhole holes in a brittle material | Vents trimmed to a 3 mm ligament; tie slots kept ≥ 2 mm from every hole; V18 rejects any non-convex internal cut-out | V18, V12 (vent 649 mm², 72 %) | Resolved |
| IR-51 | Low | Material data | Sheet stock, kerf and tapped pull-out are assumptions; the cast-acrylic properties are typical values | Different stock → design re-run | Asked in the laser e-mail; the design is parametric (`LASER`); measurement items 2, 4, 8 | — | Open (confirm with the workshop) |
| IR-52 | Low | DXF files | Laser software varies | Import errors | DXF R12, mm, closed polylines with exact arc bulges, red / blue layers; round trip in V18; independent ezdxf 1.4.5 audit of all 21 files: 0 errors | V18 | Resolved |

## 5. Manufacturing release status (from `output/MANUFACTURING_MANIFEST.md`)

Rev F readiness classes (per part, computed by the pipeline):

**READY FOR CUTTING** (`print_submission/AMR_RevF_laser_cut/`: 3 sheet-layout DXF + PDF; the same 18 pieces also as
single-part DXF):
- 6 mm acrylic: chassis_plate, castor_shim_6mm (× 2);
- 3 mm acrylic: top_cover, deck_plate, payload_plate, panel_front / rear / left / right, plate_ssd, uwb_adapter_plate,
  plate_esp32, plate_buck, plate_imu, plate_llc, castor_shim_3mm (× 2).

**READY FOR PRINT** (`print_submission/AMR_RevF_3D_print/`: 35 STL + PDF):
- rocker_beam, stereo_camera_bracket, **motor_mount_L/R**, battery_guide_rear / front, rocker_clevis, xt60_bracket,
  battery_end_stop;
- mast_post, payload_spacer, pillar and corner_block (× 4 each);
- cable_clip (× 6);
- castor shims 1 mm and 2 mm (× 2 each).

**Owner decision (2026-12-02): no fit-test coupons.** The motor mounts' release gate (C1) is recorded as **waived** in
`params.py`, in the manifest and in the drawing title blocks. The first physical check of the motor interface is on the
printed mount at assembly (`ASSEMBLY_GUIDE.md` §0).

The acrylic thicknesses (3 / 6 mm) are a design assumption to be confirmed by the laser workshop. Every joint is proven
for ±0.5 mm, and a different stock means a parametric re-run.

**READY FOR FIT TEST:** coupons C1–C3, C5, C6 (generated in `output/cad/stl/`, not submitted).
**BLOCKED – MEASUREMENT REQUIRED:** none. **BLOCKED – DESIGN REVISION REQUIRED:** none.

Nothing has been cut, printed or physically fitted yet. Fit and strength are verified by computation only (V01–V19, beam
and plate theory, not FEA).

## 6. Deliverables

| Path | Content |
|---|---|
| `src/params.py` | Central hardware database (value + status + source) and all design parameters |
| `src/*.py` | Part generators, hardware models, validation, export, rendering |
| `print_submission/` | **What to send to the two workshops**: `AMR_RevF_3D_print/` (one binary STL per physical piece + PDF job sheet) and `AMR_RevF_laser_cut/` (sheet-layout DXF + PDF + single-piece DXF); `README.md` with release status and both e-mail texts |
| `output/cad/fcstd/AMR_chassis_assembly.FCStd` | Native FreeCAD assembly (groups: printed parts, hardware, envelopes) + parameter spreadsheet |
| `output/cad/fcstd/parts/*.FCStd`, `output/cad/step/*.step` | Native and STEP model of every part; `AMR_chassis_assembly.step` |
| `output/cad/stl/` | Binary STL of every design in print orientation (source of the workshop files) |
| `output/MANUFACTURING_MANIFEST.md/.csv` | Internal release record: X/Y/Z, material, infill, walls, orientation, supports, readiness class |
| `output/cad/dxf/` | Laser-cutting profile (DXF R12) of every acrylic design, written from the B-rep face (V18) |
| `output/drawings/*.svg` | A3 multi-view drawing per part with title block |
| `output/renders/*.png` | Renders of the real tessellated geometry |
| `output/validation/` | `VALIDATION_REPORT.md`, JSON evidence, `stl_sha256.txt` (reproducibility) |
| `docs/ASSUMPTION_REGISTER.md` | Auto-generated provenance of every dimension and the parts it blocks |
| `docs/MEASUREMENT_CHECKLIST.md`, `docs/BOM_AND_FASTENERS.md`, `docs/ASSEMBLY_GUIDE.md` | Verification, procurement and assembly |
| `docs/FASTENER_SCHEDULE.md` | Generated: every screw length (V19), standoff joints, studs, castor bolt table, insert count, M3 tap map, purchase list |
| `docs/DIMENSIONAL_VERIFICATION_REGISTER.md` | Requirement + hardware-dimension verification tables, readiness per part (generated) |
| `docs/COLLISION_CLEARANCE_REPORT.md`, `docs/MASS_AND_STABILITY.md` | Collision/clearance and mass/stability results (generated) |
| `docs/SENSOR_TF_TABLE.md`, `output/ros/amr_chassis.urdf` | REP-103 frame table and URDF (generated, nominal CAD) |
| `docs/FUTURE_EXPANSION_GUIDE.md`, `docs/EXPANSION_INTERFACES.md` | Expansion interfaces (guide + generated data) |
| `docs/CABLE_ROUTING.md`, `docs/KEY_PARAMETERS.md`, `docs/REVISION_HISTORY.md` | Cable routing, named parameters, revision history |
| `output/drawings/system/` | Interface drawings per level, ground-clearance side view, cable-routing view, chassis M3 tap map |
| `output/renders/13_exploded_assembly.png` | Exploded assembly view |
| `docs/REV_E_REVISION_REPORT.md`, `docs/REV_F_REVISION_REPORT.md`, `datasheets/` | Rev E / Rev F evidence and change reports + copies of the manufacturer drawings |
| `revisions/` | Rev A–E preserved (source + reports; Rev D and E also their docs); Rev C, D and E print files as DO-NOT-PRINT archives |

## 7. Limitations of this review

- Renders are flat-shaded matplotlib projections of the real mesh, not photorealistic. The STEP/FCStd files are the authoritative geometry.
- Strength was assessed by beam- and plate-theory hand calculation (V14; robot weight ≈ 28 N, dynamic factor 3, in-layer
  and across-layer allowables for printed PETG, typical cast-acrylic values with a 5 MPa long-term limit). **No FEA was
  run** and no physical load test has been done yet. The tapped-acrylic pull-out value is an estimate without test data.
- Thermal behaviour (Pi 5, MDD10A, buck converter in the enclosure) is not simulated; the vent areas and air gaps are checked
  geometrically only.
- Printed-part masses use a shell + infill estimate (±20 %).
- Datasheet pages from Penn Elcom (product page: HTTP 403), Cytron, Littelfuse and Multicomp could not be downloaded automatically, and the W0960 STEP model returned an error page. The DFRobot dimension drawing and the two Farnell-hosted Penn Elcom PDFs **were** obtained and read (Rev E). Values without a document are the owner's specification or are flagged UNVERIFIED.
- Rev E / Rev F fit is verified against manufacturer drawings and CAD only; **no part has been cut, printed or fitted**. The first physical check of the motor interface is the printed mount itself (coupons waived by the owner).
- Rev F: the laser workshop's acrylic stock, kerf and sheet tolerance are assumptions (`REV_F_REVISION_REPORT.md` §3); the DXF files were checked by the pipeline and by an independent library, not yet on the workshop's laser software.
