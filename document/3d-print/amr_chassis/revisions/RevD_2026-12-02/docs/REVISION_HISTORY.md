# Revision history

Every revision is preserved under `revisions/` (source + its validation report + its release manifest). Superseded print
files are kept only as `revisions/RevC_2026-12-01/SUPERSEDED_print_submission_RevC_DO_NOT_PRINT.zip`; the workshop
accepts STL files only, so the archived ZIP cannot be sent by mistake, and every pipeline run deletes stale STL / STEP /
FCStd / SVG files from `output/` and `print_submission/`.

| Rev | Date | Archive | Summary | Validation |
|---|---|---|---|---|
| A | 2026-12-01 | `revisions/RevA_initial/` | First parametric design from the procurement list | V04 WARN, V05 FAIL (13 clashes), V07 FAIL (16 blocked), V10 FAIL |
| B | 2026-12-01 | `revisions/RevB_2026-12-01/` | Independent review: castor rocker, layout corrections, workshop package (IR-01…IR-25) | V01–V13 PASS, reproducibility PASS |
| C | 2026-12-01 | `revisions/RevC_2026-12-01/` | Owner decisions: hardware e-stop removed; MDD10A pitch as MFR (inch grid); castor and XT60 slots; castors ±61 mm; off-centre motor shaft parameterised | V01–V13 PASS, reproducibility PASS |
| D | 2026-12-02 | current `src/` | Modular research platform: universal 20 mm grid (insert-ready 6 mm chassis), mast posts + payload plate, adjustable battery guides, castors ±65 mm + levelling shims, cable management, M3 clearance 3.4, structural / expansion / ground-clearance checks, reports, URDF | V01–V16 PASS, reproducibility checked in the final run |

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
