# Revision history

Every revision is preserved under `revisions/` (source + its validation report + its release manifest; Rev D and Rev E
also their `docs/`). Superseded print files are kept only as ZIP archives:
- `revisions/RevC_2026-12-01/SUPERSEDED_print_submission_RevC_DO_NOT_PRINT.zip`
- `revisions/RevD_2026-12-02/SUPERSEDED_print_submission_RevD_DO_NOT_PRINT.zip`
- `revisions/RevE_2026-12-02/SUPERSEDED_print_submission_RevE_DO_NOT_PRINT.zip`
- `revisions/RevG_2026-12-08/SUPERSEDED_RevG_laser_cut_DO_NOT_CUT.zip` (Rev G, all 6 mm, not adopted)

`revisions/RevF_2026-12-08/` is a snapshot of Rev F taken before Rev G. It also holds the SHA-256 lists of the two
packages that were sent and `RevF_laser_cut_as_sent_2026-12-03.zip`; check V20 proves the folders in
`print_submission/` are still exactly those files.

The workshops accept STL (printing) and DXF (laser) files only, so an archived ZIP cannot be sent by mistake. Every
pipeline run deletes stale STL / STEP / FCStd / DXF / SVG files from `output/` and every stale batch folder from
`print_submission/`. Rev F removed `AMR_RevE_whole_vehicle/`.

| Rev | Date | Archive | Summary | Validation |
|---|---|---|---|---|
| A | 2026-12-01 | `revisions/RevA_initial/` | First parametric design from the procurement list | V04 WARN, V05 FAIL (13 clashes), V07 FAIL (16 blocked), V10 FAIL |
| B | 2026-12-01 | `revisions/RevB_2026-12-01/` | Independent review: castor rocker, layout corrections, workshop package (IR-01…IR-25) | V01–V13 PASS, reproducibility PASS |
| C | 2026-12-01 | `revisions/RevC_2026-12-01/` | Owner decisions: hardware e-stop removed; MDD10A pitch as MFR (inch grid); castor and XT60 slots; castors ±61 mm; off-centre motor shaft parameterised | V01–V13 PASS, reproducibility PASS |
| D | 2026-12-02 | `revisions/RevD_2026-12-02/` | Modular research platform: universal 20 mm grid (insert-ready 6 mm chassis), mast posts + payload plate, adjustable battery guides, castors ±65 mm + levelling shims, cable management, M3 clearance 3.4, structural / expansion / ground-clearance checks, reports, URDF | V01–V16 PASS, reproducibility PASS |
| E | 2026-12-02 | `revisions/RevE_2026-12-02/` | Manufacturer-verified motor (DFRobot dimension drawing) and castor (Penn Elcom catalogue) interfaces; open-bottom motor mounts flush with the gearbox (ground clearance 15.5 → 21.0 mm); adapter set screws on the D-flat; frozen castor datum + 3 mm nominal shim (window 68–79 mm); C1 = slice of the real mount, motor mounts gated by C1; URDF with motor/castor collision geometry; new V17; payload rating 0.35 kg | V01–V17 PASS (see `REV_E_REVISION_REPORT.md`) |
| F | 2026-12-02 | current `src/` | Workshop reply: flat plates laser-cut from 3 / 6 mm acrylic (DXF), protruding features as printed add-ons (pillars, payload spacers, enclosure corner blocks) or standard standoffs; tap-ready acrylic chassis grid; 4-panel enclosure; every printed part on a standard 200 × 190 mm bed; shim set 1/2/3/6; four latent Rev D/E defects corrected (plate_imu holes, end-stop node, end stop on a bolt head, cover vents merged into a cable slot) | V01–V19 PASS (see `REV_F_REVISION_REPORT.md`) |
| G | 2026-12-08 | `revisions/RevG_2026-12-08/` (**not adopted**) | All laser-cut parts 6 mm, designed because a single 3 mm sheet was below the supplier's GBP 50 minimum; printed parts kept identical. The same day the workshop offered to include the 3 mm sheet in its bulk Tilgear order, so the owner kept Rev F (lighter: 2.89 vs 3.37 kg; CG 101.7 vs 109.2 mm; standard screws). Rev F became current again; new check V20 freezes both sent packages | V01–V20 PASS (Rev G and restored Rev F) |

## Rev F change list

| Change | Reason | Evidence |
|---|---|---|
| Chassis, deck, cover, payload plate, 4 enclosure panels, 6 small plates, 3 / 6 mm shims → laser-cut cast acrylic (DXF) | Workshop: flat parts are better laser cut; the large-bed printer is the bottleneck | V18 (2D profile, DXF round trip, acrylic-safe geometry); ezdxf audit 0 errors |
| Pillars, payload-plate legs, shell → printed pillars, payload spacers, corner blocks (4 each, one design) | "fix any protruding pieces on afterwards" | V01 congruence, V08 65 mating axes coaxial |
| Pi 5 / MDD10A standoffs, small-plate feet → standard M2.5 / M3 standoffs and spacers | no protruding features on acrylic; no inserts in acrylic | V05, V19 |
| Chassis grid Ø4.0 insert-ready → Ø2.4 tap-ready; screws from the top only; nothing protrudes into the rocker zone | heat-set inserts do not work in acrylic; a screw head would become the roll stop | V13, V19, `FASTENER_SCHEDULE.md` §H tap map |
| Deck 4 → 3 mm (deck top 147 → 146, camera axis 172 → 171) | two acrylic stocks only (3 / 6 mm) | V11, V12 |
| Sheet layouts re-nested on 600 × 400 mm (2026-12-03): 1 sheet of 3 mm + 1 of 6 mm, previously 3 layouts of 600 × 300 mm; MaxRects packer and compaction added (the 6 mm layout also fits a 300 × 200 mm off-cut) | the student buys the 3 mm acrylic (Tilgear 600 × 400 mm stock); the workshop supplies the 6 mm (2026-12-04) | V18; independent re-check 0 errors; identical across two runs |
| Every screw length computed and proven for ±0.5 mm sheet; generated fastener schedule + purchase list | acrylic sheet tolerance; no guessed lengths | V19 |
| `plate_imu` zone ±24 → ±25.5 (holes on the grid nodes); battery end stop on node (0, 80) + fork on the motor-mount bolt; gussets moved | latent Rev D/E defects found by the new V08 alignment check and the bolt-head model | V05, V07, V08 |
| Printed bed reference 225 × 185 → 200 × 190 mm | standard printer only | V03 |
| `plate_llc` +4 mm X; zones CH-X2/3, DK-X1/2 trimmed | deck nylocs and corner blocks | V05, V15 |
| Two cover fan vents trimmed (3 mm ligament to the payload cable slot); small-plate tie slots kept clear of holes | merged cut-outs leave fragile acrylic fingers / keyholes | V18 merged-cut-out rule, V12 |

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
