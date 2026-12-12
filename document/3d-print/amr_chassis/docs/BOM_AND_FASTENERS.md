# Bill of materials, fasteners and procurement gaps (Rev F)

Where to find the details:
- Sizes, processes and readiness of every part: `output/MANUFACTURING_MANIFEST.md`.
- Files to send to the two workshops: `print_submission/` (see its README).
- Every screw length, the castor bolt table, the M3 tap map and the **complete purchase list**: `FASTENER_SCHEDULE.md`.
  It is generated from the joint table and proven over the acrylic sheet tolerance by V19, so it is the authoritative
  list.

No emergency-stop hardware is part of this design (owner decision, 2026-12-01).

## A. Manufactured parts

### A1. Laser-cut, cast acrylic (DXF; laser technician: Adam Woodruff, electronics workshop)

| ID | Part | Sheet | Qty | Function |
|---|---|---|---|---|
| L01 | chassis_plate | 6 mm | 1 | Structural plate, 222 × 180 mm. Universal 20 mm grid of **tap-ready Ø2.4** holes (tap M3 where used, map in `FASTENER_SCHEDULE.md` §H); motor-mount bolt holes, MDD10A standoff holes, corner-block holes, motor power / encoder pass-throughs, tie anchors |
| L02 | castor_shim_6mm | 6 mm | 2 | Levelling shim |
| L03 | top_cover | 3 mm | 1 | Lid: fan vents and 2 payload cable slots; screwed to the 4 mast posts |
| L04 | deck_plate | 3 mm | 1 | Electronics deck, 20 mm M3 grid (Ø3.3), Pi 5 standoff holes, corner notches |
| L05 | payload_plate | 3 mm | 1 | Removable top expansion plate, 20 mm M3 grid |
| L06–L09 | panel_left / right / front / rear | 3 mm | 4 | Enclosure: camera windows (front), vents, battery opening and XT60 notch (right) |
| L10–L15 | plate_ssd, uwb_adapter_plate, plate_esp32, plate_buck, plate_imu, plate_llc | 3 mm | 6 | Universal adapter plates; plate_imu carries an engraved +X arrow |
| L16 | castor_shim_3mm | 3 mm | 2 | **Nominal build: one 3 mm shim under each castor** |

### A2. 3D-printed (STL; 3D-print technician: Alex Ottway)

| ID | Part | Qty | Material | Function |
|---|---|---|---|---|
| P01 | rocker_beam | 1 | PETG | Carries both castors (diagonal slots fit 36–46 mm patterns); pivots ±3.7° |
| P02 | stereo_camera_bracket | 1 | PETG (PLA ok) | Rigid 120 mm baseline datum for 2 × CM3, on 4 deck grid nodes |
| P03, P04 | motor_mount_L / _R | 1 + 1 | PETG | Face mount + Ø37.6 collar, open along the underside; gearbox axis 7 mm above the shaft (MFR, shaft-down). First fit check at assembly (`ASSEMBLY_GUIDE.md` §0) |
| P05, P06 | battery_guide_rear / _front | 1 + 1 | PETG | Adjustable battery rails (±4 mm), ledges, strap tunnels |
| P07 | rocker_clevis | 1 | PETG | Pivot lugs under the chassis |
| P08 | xt60_bracket | 1 | PETG | Removable 4 mm XT60EW panel with slots, gussets and tie anchor |
| P09 | battery_end_stop | 1 | PETG | Adjustable end stop (±4 mm). Rev F: fixed on node (0, 80) and by the rear-left motor-mount bolt through its fork |
| P10 | mast_post | 4 | PETG | Columns deck → cover; clamp the deck; carry the cover and the payload plate |
| P11 | payload_spacer | 4 | PETG | **Rev F** 25 mm tubes under the payload plate (replace its legs) |
| P12 | pillar | 4 | PETG | **Rev F** columns chassis → deck (replace the chassis pillars); 10 mm spanner flats |
| P13 | corner_block | 4 | PLA/PETG | **Rev F** joins the four acrylic panels; 5 inserts each |
| P14 | cable_clip | 6 | PLA/PETG | Cable saddles across two grid nodes |
| S1, S2 | castor_shim_1mm / _2mm | 2 + 2 | PETG | Fine levelling shims |

Printed filament ≈ **465 g** (Rev E: ≈ 1.41 kg). Acrylic: one 600 × 400 mm sheet of 3 mm (all 15 pieces, used extent 584 × 358 mm, about 80 % of the sheet) and
one 600 × 400 mm sheet of 6 mm (3 pieces in 281 × 180 mm, about 19 %). The 6 mm layout also fits a 300 × 200 mm
off-cut. The workshop supplies the 6 mm from its own stock (laser technician, 2026-12-04). The 3 mm sheet is included in the workshop's own bulk Tilgear order (laser technician and Mark Birkin, 2026-12-08), because a single-sheet order is below the supplier's GBP 50 minimum. The coupons C1–C6 are not made (owner decision 2026-12-02); their STLs stay in
`output/cad/stl/`.

## B. Purchased hardware already ordered (from `document/order/*.xlsx`)

| Item | Qty | Mechanical interface in this design |
|---|---|---|
| DFRobot FIT0185 (GB37Y3530-12V-83R) 12 V 83 rpm motor + encoder | 2 | motor_mount (6 × M3×8). Interface per the DFRobot dimension drawing (`datasheets/`) |
| Pololu #2687 12 mm hex adapter, 6 mm, extended | 1 pair | 2 × M3 set screws on the D-flat + M4×8 wheel screw (supplied) |
| Pi Hut MMP-1170 65 × 25 mm wheel, 12 mm hex | 1 pair | — |
| Penn Elcom W0960 50 mm swivel castor (CPC TL12234), 202 g, 40 kg per castor | 2 | rocker_beam (4 × M5 each through the 3 mm nominal shim; length per `FASTENER_SCHEDULE.md` table E) |
| Overlander 2646 3S 2200 mAh LiPo (XT60) | 1 | battery guides + 2 straps |
| Cytron MDD10A Rev 2.0 | 1 | 4 × M2.5 × 8 F-F standoffs on the chassis (Rev F) |
| DFRobot DFR0753 5 V/8 A buck | 1 | carrier PCB on plate_buck |
| Joy-it SEN-MPU6050 | 1 | plate_imu slots |
| Soldered 4-ch logic level converter | 1 | plate_llc |
| Littelfuse FHAC0001ZXJG inline ATO holder + 20 A / 5 A fuses | 1 + 10 | cable clips / ties on the chassis grid |
| Multicomp MP011787 XT60EW male panel | 1 | xt60_bracket (2 × M2.5) |
| Raspberry Pi Camera Module 3 | 2 | stereo bracket, 4 × M2×6 each |
| Raspberry Pi 5 Active Cooler | 1 | on the Pi |
| Raspberry Pi 5 (lab supplied), 27 W PSU (bench only, not on the robot), USB-A→C 0.5 m | — | deck, on 4 × M2.5 × 6 F-F standoffs (Rev F) |
| UWB module / antenna (model to be confirmed) | 1 | uwb_adapter_plate on the payload plate |

## C. Procurement gaps (not on any order sheet but required)

| Item | Qty | Why | Issue |
|---|---|---|---|
| **Cast clear acrylic sheet, 3 mm, Tilgear Standard Cast ASH640CLR, 600 × 400 mm** (£4.65 ex VAT, £5.58 inc VAT, plus delivery; price from tilgear.info, 2026-12-04) | 1 | Rev F laser-cut parts, all 15 pieces of 3 mm on one sheet. A single-sheet Tilgear order is below the GBP 50 minimum (Mark Birkin, 2026-12-08), so the sheet is **included in the workshop's bulk Tilgear order** (laser technician, 2026-12-08); the student's order form `document/order/EnzeTU_Tilgear_Order 1.xlsx` is not sent. **The 6 mm comes from the workshop's stock** (laser technician, 2026-12-04), so nothing is bought for it | Rev F |
| **Standoffs and spacers** (Rev F): M2.5 × 6 F-F (4), M2.5 × 8 F-F (4), M3 × 6 F-F (12), M3 × 6 round nylon spacers (18) | — | replace the printed standoffs and feet | Rev F |
| **M3 hand tap + tap wrench** | 1 | tapped acrylic chassis (17 holes + cable clips) | Rev F |
| Raspberry Pi 5 camera cable 22-pin → 15-pin, **300 mm** (200 mm minimum) | 2 | the CM3 standard cable does not fit the Pi 5 | IR-07 |
| Second inline ATO fuse holder | 1 | 5 A branch for the buck converter / Pi | IR-08 |
| Board fixings: M3 / M2.5 nylon standoff + screw kit, 2.5 mm cable ties, foam tape | — | holding the IMU, buck, LLC, ESP32, SSD and UWB boards on their adapter plates (`ASSEMBLY_GUIDE.md`, "Boards on their adapter plates"); not in the generated fastener list | — |
| M3 × 5.7 brass heat-set inserts | 44 (+10 spare) | printed parts only: motor mounts 8, mast posts 8, pillars 8, corner blocks 20. Rev F needs **no M2.5 inserts** and none in the chassis | — |
| Hook-and-loop battery strap 20 mm × 250 mm | 2 | through the guide strap tunnels, under and over the battery | IR-14 |
| 1–2 mm closed-cell foam tape | 1 strip | on the guide ledges (anti-vibration) | — |
| LiPo charger (balance) + LiPo-safe bag; JST-XH cell alarm (optional) | — | charging off the robot | — |
| Silicone wire 14 AWG (battery / motor) and 18–20 AWG (logic), crimps, cable ties 2.5–3.6 mm | — | wiring | — |

Optional, **needs owner approval** (not part of the design): an inline latching power switch or a hardware e-stop in the
battery lead; 10 kΩ pull-down resistors on the MDD10A PWM inputs.

## D. Fasteners

All fasteners are metric, A2 stainless or zinc-plated steel. **`FASTENER_SCHEDULE.md` (generated) holds the
authoritative list**: every joint, its proven screw length and engagement range, the standoff joints, the studs, the
castor bolt table E, the insert count, the tap map and the purchase totals.

Rules that matter for the acrylic parts:
- A flat washer goes under every head and nut that bears on acrylic.
- Tighten snug only: about 0.4 N·m for M3 into tapped acrylic, about 0.5 N·m into inserts.
- **No threadlocker and no solvent cleaners on acrylic**: both cause crazing.
- Never use a longer screw than listed for the tapped chassis. The tip must not come out under the plate, because the
  rocker swings there.

Rules that did not change:
- The motor face screws are **M3 × 8 without a washer, never longer** (MFR limit 3 mm into the gearbox, V09).
- The wheel adapter's inner end sits 3.5 mm from the mount wall, so both set screws land on the D-flat (V09).

One hex-key set (1.5, 2, 2.5, 3, 4, 6 mm), a 10 mm spanner and an M3 tap service the whole robot.
