# Revision history

Every revision is preserved under `revisions/` (source + its validation report + its release manifest; Rev D also its
`docs/`). Superseded print files are kept only as `revisions/RevC_2026-12-01/SUPERSEDED_print_submission_RevC_DO_NOT_PRINT.zip`
and `revisions/RevD_2026-12-02/SUPERSEDED_print_submission_RevD_DO_NOT_PRINT.zip`. The workshop accepts STL files only,
so an archived ZIP cannot be sent by mistake. Every pipeline run deletes stale STL / STEP / FCStd / SVG files from
`output/` and every stale batch folder from `print_submission/` (Rev E removed the old `3_levelling_shims/`).

| Rev | Date | Archive | Summary | Validation |
|---|---|---|---|---|
| A | 2026-12-01 | `revisions/RevA_initial/` | First parametric design from the procurement list | V04 WARN, V05 FAIL (13 clashes), V07 FAIL (16 blocked), V10 FAIL |
| B | 2026-12-01 | `revisions/RevB_2026-12-01/` | Independent review: castor rocker, layout corrections, workshop package (IR-01…IR-25) | V01–V13 PASS, reproducibility PASS |
| C | 2026-12-01 | `revisions/RevC_2026-12-01/` | Owner decisions: hardware e-stop removed; MDD10A pitch as MFR (inch grid); castor and XT60 slots; castors ±61 mm; off-centre motor shaft parameterised | V01–V13 PASS, reproducibility PASS |
| D | 2026-12-02 | `revisions/RevD_2026-12-02/` | Modular research platform: universal 20 mm grid (insert-ready 6 mm chassis), mast posts + payload plate, adjustable battery guides, castors ±65 mm + levelling shims, cable management, M3 clearance 3.4, structural / expansion / ground-clearance checks, reports, URDF | V01–V16 PASS, reproducibility PASS |
| E | 2026-12-02 | current `src/` | Manufacturer-verified motor (DFRobot dimension drawing) and castor (Penn Elcom catalogue) interfaces; open-bottom motor mounts flush with the gearbox (ground clearance 15.5 → 21.0 mm); adapter set screws on the D-flat; frozen castor datum + 3 mm nominal shim (window 68–79 mm); C1 = slice of the real mount, motor mounts gated by C1; URDF with motor/castor collision geometry; new V17; payload rating 0.35 kg | V01–V17 PASS (see `REV_E_REVISION_REPORT.md`) |

## Rev E change list

| Change | Reason | Evidence |
|---|---|---|
| Motor values → MFR: eccentricity 7 ± 0.1, phase 30° (shaft between two holes), PCD 31, boss Ø12 × 5.8 ± 0.3, face → tip 21.0 ± 0.5, D-flat 5.5 / 12 long, gearbox Ø37, can Ø34.5, encoder Ø37 | Owner cross-check + DFRobot dimension drawing obtained and read | `datasheets/DFRobot_FIT0185_GB37Y3530_dimension_drawing.png`; V08 vs the MFR coordinate table |
| Motor mount cut flat at the nominal gearbox bottom; collar open along the underside | Ground clearance limited by the motor, not the bracket (15.5 → 21.0 mm) | V16, V14 |
| Wheel adapter located 3.5 mm from the mount wall (was 1 mm from the boss) | With the MFR D-flat (12 mm from the tip) the Rev D position could put set screw 1 off the flat | V09 |
| Castor values → MFR (76 mm, 55 × 55, 41 × 41, 8 × 6 slots, 40 kg); trail 22.5 / sweep 48.8 mm DERIVED | Penn Elcom catalogue p.204 + R4000 brochure (Farnell-hosted PDFs) | `datasheets/PennElcom_*`; STEP model not obtainable |
| Rocker pad datum frozen at 79 mm = 76 + 3 mm nominal shim; chassis and every level +3 mm | Shims could not correct a castor taller than 76 mm | V09 window 68–79 mm, V13 |
| Payload rating 0.40 → 0.35 kg | CG +1.7 mm; conservative 28 mm castor trail kept | V10 (0.39 kg allowable) |
| Coupon C1 = 20 g slice of the real `motor_mount_L` with a release gate on the motor mounts. **Later the same day the owner waived the coupons**: the whole vehicle is submitted as one batch (`print_submission/AMR_RevE_whole_vehicle/`, 38 STL + PDF) | Owner decisions 2026-12-02 | Manifest "Release gate" column; job sheets |
| URDF: motor links (collision cylinder on the gearbox axis), wheel collisions, castor spheres; V17 drive-axis check | Coaxial wheel axes and consistent motor orientation / joints / collision geometry | V17 |

## Rev D change list

| Change | Reason |
|---|---|
| Chassis plate 4 → 6 mm, grid holes Ø4.0 insert-ready | Stiffness (sag 0.10 mm static) and a universal fixing at any node without bosses |
| 4 mast posts on the pillar tops (M3 × 16 studs clamp the deck), cover screwed to the posts | Rigid load path for payloads and a stiffer enclosure; shell corner bosses removed |
| Removable payload plate with 20 mm grid; UWB on an adapter plate on it; `uwb_riser` removed | External sensor expansion (LiDAR, RGB-D, antennas) without loading the cover |
| Battery: fixed bay → two adjustable guide rails (±4 mm) + adjustable end stop, straps under the battery | Other battery sizes without reprinting the chassis |
| Castors y ±61 → ±65 mm, rocker pads widened, beam printed diagonally | Castor sweep clearance 2 → 10 mm at the conservative 60 mm swivel radius |
| Castor shims 1/2/3/5 mm (2 each) + bolt table | Levelling for the unverified castor height without reprints |
| Separate motor-power and encoder pass-throughs, 5 tie-anchor pairs, cable clips, routing rules | Cable management and EMI separation |
| XT60 bracket panel 3 → 4 mm, end gussets, tie anchor | Plug insertion load and strain relief |
| Module plates fixed on grid nodes; stereo bracket feet on grid nodes | Standard interfaces instead of component-specific holes |
| M3 printed clearance 3.3 → 3.4 mm | Workshop-printer tolerance margin |
| Per-part wall (perimeter) counts | 5 walls on structural parts |
| New checks V14 (structure), V15 (expansion envelopes), V16 (ground clearance); payload stability limit in V10 | Engineering verification requested for Rev D |
| Generated reports: verification register, collision/clearance, mass/stability, TF table + URDF, key parameters, expansion data, system drawings, exploded view | Traceable deliverables that cannot drift from the CAD |
| Readiness classes READY FOR PRINT / READY FOR FIT TEST / BLOCKED – MEASUREMENT / BLOCKED – DESIGN REVISION | Manufacturing release per part |
