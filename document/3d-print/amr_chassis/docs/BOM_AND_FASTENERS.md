# Bill of materials, fastener schedule and procurement gaps (Rev E)

Sizes, materials, infill, walls and readiness of every printed part: `output/MANUFACTURING_MANIFEST.md`.
Files to e-mail: `print_submission/`. No emergency-stop hardware is part of this design (owner decision, 2026-12-01).

## A. Printed parts

| Part | Qty | Material | Function |
|---|---|---|---|
| chassis_plate | 1 | PETG (PLA+ ok) | 6 mm structural plate: 4 pillars, MDD10A standoffs, insert-ready 20 mm M3 grid, separate power / encoder pass-throughs, tie anchors |
| motor_mount_L / _R | 1 + 1 | PETG | 5.5 mm face wall (6 × M3 on the MFR PCD 31 pattern) + Ø37.6 gearbox collar, open along the underside; gearbox axis 7 mm above the shaft (MFR eccentricity, shaft-down). Printed with the whole vehicle (owner waived the C1 coupon gate, 2026-12-02); first fit check at assembly (`ASSEMBLY_GUIDE.md` §0) |
| rocker_beam | 1 | PETG | Carries both castors (diagonal slots fit 36–46 mm patterns, MFR 41 × 41 inside the range); pivots ±3.7° |
| rocker_clevis | 1 | PETG | Pivot lugs under the chassis |
| deck_plate | 1 | PLA/PETG | Electronics deck, Pi 5 standoffs, 20 mm M3 grid, edge ribs |
| mast_post_1…4 | 4 | PETG | Structural columns pillar → cover; clamp the deck; carry cover + payload plate |
| enclosure_shell | 1 | PLA/PETG | 3 mm skin with camera windows, vents, battery opening, optional parametric sensor apertures |
| top_cover | 1 | PLA/PETG | Lid with fan vents and two payload cable slots, screwed to the mast posts |
| payload_plate | 1 | PETG | Removable top expansion plate, 20 mm M3 grid, 4 integral legs on the posts |
| uwb_adapter_plate | 1 | PLA/PETG | 2 × 2 grid module carrying the UWB module on the payload plate |
| stereo_camera_bracket | 1 | PETG (PLA ok) | Rigid 120 mm baseline datum for 2 × CM3; replaceable module on 4 deck grid nodes |
| battery_guide_rear / _front | 1 + 1 | PETG | Adjustable battery rails (±4 mm), ledges, strap tunnels |
| battery_end_stop | 1 | PETG | Adjustable end stop (±4 mm) |
| xt60_bracket | 1 | PETG | Removable 4 mm XT60EW panel with slots, gussets and tie anchor |
| plate_llc / plate_buck / plate_ssd / plate_esp32 / plate_imu | 1 each | PLA or PETG (buck, IMU: PETG) | Universal adapter plates on grid nodes |
| cable_clip | 6 | PLA/PETG | Cable saddles across two grid nodes |
| castor_shim_1/2/3/5mm | 2 each | PETG | **Required**: one 3 mm shim per castor is the nominal build; combinable 0–11 mm for castor heights 68–79 mm |
| C1–C6 coupons | 1 each | as listed | **Not printed** (owner decision 2026-12-02); STLs kept in `output/cad/stl/` for an optional later fit test |

Estimated printed mass ≈ 1.41 kg (V10, includes the payload plate), so budget **≈ 1.6 kg of filament** including purge,
shims and coupons.

## B. Purchased hardware already ordered (from `document/order/*.xlsx`)

| Item | Qty | Mechanical interface in this design |
|---|---|---|
| DFRobot FIT0185 (GB37Y3530-12V-83R) 12 V 83 rpm motor + encoder | 2 | motor_mount (6 × M3×8). Interface per the DFRobot dimension drawing (`datasheets/`) |
| Pololu #2687 12 mm hex adapter, 6 mm, extended | 1 pair | 2 × M3 set screws on the D-flat + M4×8 wheel screw (supplied) |
| Pi Hut MMP-1170 65 × 25 mm wheel, 12 mm hex | 1 pair | — |
| Penn Elcom W0960 50 mm swivel castor (CPC TL12234), 202 g, 40 kg per castor | 2 | rocker_beam (4 × M5 each through the 3 mm nominal shim; length per table E) |
| Overlander 2646 3S 2200 mAh LiPo (XT60) | 1 | battery guides + 2 straps |
| Cytron MDD10A Rev 2.0 | 1 | chassis standoffs, 4 × M2.5×6 |
| DFRobot DFR0753 5 V/8 A buck | 1 | carrier PCB on plate_buck |
| Joy-it SEN-MPU6050 | 1 | plate_imu slots |
| Soldered 4-ch logic level converter | 1 | plate_llc |
| Littelfuse FHAC0001ZXJG inline ATO holder + 20 A / 5 A fuses | 1 + 10 | cable clips / ties on the chassis grid |
| Multicomp MP011787 XT60EW male panel | 1 | xt60_bracket (2 × M2.5) |
| Raspberry Pi Camera Module 3 | 2 | stereo bracket, 4 × M2×6 each |
| Raspberry Pi 5 Active Cooler | 1 | on the Pi |
| Raspberry Pi 5 (lab supplied), 27 W PSU (bench only, not on the robot), USB-A→C 0.5 m | — | deck |
| UWB module / antenna (model to be confirmed) | 1 | uwb_adapter_plate on the payload plate |

## C. Procurement gaps (not on any order sheet but required)

| Item | Qty | Why | Issue |
|---|---|---|---|
| Raspberry Pi 5 camera cable 22-pin → 15-pin, **300 mm** (200 mm minimum) | 2 | CM3 standard cable does not fit the Pi 5 | IR-07 |
| Second inline ATO fuse holder | 1 | 5 A branch for the buck converter / Pi | IR-08 |
| M3 × 5.7 brass heat-set inserts | 44 (+10 spare) | pillar tops 4, pillar sides 4, motor mounts 8, clevis 2, mast posts 8, chassis grid nodes 18 (battery 6, plates 4, clips 8) | — |
| M2.5 × 4 brass heat-set inserts | 8 (+4 spare) | Pi 5 ×4, MDD10A ×4 | — |
| Hook-and-loop battery strap 20 mm × 250 mm | 2 | Through the guide strap tunnels, under and over the battery | IR-14 |
| 1–2 mm closed-cell foam tape | 1 strip | On the guide ledges (anti-vibration) | — |
| LiPo charger (balance) + LiPo-safe bag; JST-XH cell alarm (optional) | — | Charging off-robot | — |
| Silicone wire 14 AWG (battery/motor) and 18–20 AWG (logic), crimps, cable ties 2.5–3.6 mm | — | Wiring | — |

Optional, **needs owner approval** (not part of the design): inline latching power switch or hardware e-stop in the battery
lead; 10 kΩ pull-down resistors on the MDD10A PWM inputs.

## D. Fastener schedule (all metric, A2 stainless or zinc-plated steel)

| Fastener | Qty | Location | Note |
|---|---|---|---|
| **M3 × 8** socket cap, **no washer** | 12 | Motor face → motor_mount | **Never longer**: 5.5 mm wall → 2.5 mm thread in the gearbox, 2.06–2.94 mm with ISO 4762 length and print tolerances (limit 3 mm, DFRobot) |
| M3 × 10 socket cap | 8 | Motor mount → chassis (from the top into the mount inserts) | |
| M3 × 10 socket cap | 2 | Rocker clevis → chassis (from below into inserts) | |
| M5 × 55 socket cap + M5 nyloc + 2 × M5 washer | 1 | Rocker pivot | Snug only; the beam must swing freely |
| M5 socket/button + M5 hex nut + M5 washer (DIN 125, 1.0 mm) | 8 + 8 + 8 (+ washers per table E) | Castors → rocker beam (nuts in the sliding channels) | Length per table E; nominal build (3 mm shim): **M5 × 16 + 1 extra washer** |
| **M3 × 16 set screw (DIN 913)** | 4 | Pillar insert → deck → mast-post foot insert | 5 mm into each insert |
| M3 × 45 socket cap | 4 | Payload plate + legs + cover → post-head inserts | M3 × 16 when the payload plate is not fitted |
| M3 × 8 button head | 4 | Enclosure → pillar side inserts (horizontal) | |
| M3 × 12 + M3 nyloc | 4 | Stereo bracket → deck grid (160, ±20/±40) | |
| M3 × 12 + M3 nyloc | 2 | XT60 bracket → chassis | |
| M2.5 × 10 + M2.5 nut + 2 washers | 2 | XT60EW flange → bracket slots | Washer (OD ≥ 5 mm) bridges the 2.8 mm slot |
| M3 × 8 button head | 6 | Battery guides (4) and end stop (2) → chassis grid inserts | Head 1.65 mm < 6 mm ledge height |
| M3 × 14 socket cap | 4 | plate_llc (2) and plate_buck (2) → chassis grid inserts | |
| M3 × 20 + M3 nyloc | 10 | plate_ssd (4), plate_esp32 (4), plate_imu (2) → deck | |
| M3 × 16 + M3 nyloc | 4 | uwb_adapter_plate → payload plate | |
| M3 × 8 button head (chassis) / M3 × 12 + nyloc (deck) | 12 | Cable clips (2 each) | |
| M2.5 × 6 pan/socket | 8 | Pi 5 and MDD10A | |
| M2 × 6 self-tapping (plastite) or M2 × 6 machine screw | 8 | Camera Module 3 boards | Boss holes reusable a few times |
| M4 × 8 + washer (supplied with Pololu 2687) | 2 | Wheels | |
| M3 set screws (supplied with Pololu 2687) | 4 | Adapters, on the D-flat | Adapter inner end **3.5 mm from the mount wall** (feeler): both screws on the 12 mm flat for all MFR tolerances |

Standard sizes in use: M2 (cameras), M2.5 (Pi, MDD10A, XT60), M3 (everything structural and every expansion interface),
M4 (wheels), M5 (castors, pivot). One hex-key set (1.5, 2, 2.5, 3, 4, 6 mm) services the whole robot.

## E. Castor bolt length vs shim stack

Rev E: the rocker pad underside is at 79 mm = 76 mm catalogue castor height + **3 mm nominal shim**, so the stack is
`s = 79 − measured castor height` (rounded to 1 mm). Rule: the bolt passes the castor plate (3 mm, UNVERIFIED), the shim stack s and the 10 mm pad; the nut must be ≥ 80 %
engaged and the tip must stay ≥ 1 mm below the pad top (otherwise it reaches the chassis before the roll stop does).
Acceptable length under the head: 10.4 + s ≤ L − washers ≤ 12.0 + s (mm). Re-check if the castor plate is not 3 mm.

| Shim stack s (mm) | Shims | Bolt | Washers under the head |
|---|---|---|---|
| 0 | — | M5 × 12 | 0 |
| 1 | 1 | M5 × 12 | 0 |
| 2 | 2 | M5 × 16 | 2 |
| **3 (nominal, catalogue 76 mm castor)** | **3 (or 1 + 2)** | **M5 × 16** | **1** |
| 4 | 1 + 3 | M5 × 16 | 0 |
| 5 | 5 (or 2 + 3) | M5 × 16 | 0 |
| 6 | 1 + 5 | M5 × 20 | 2 |
| 7 | 2 + 5 | M5 × 20 | 1 |
| 8 | 3 + 5 | M5 × 20 | 0 |
| 9 | 1 + 3 + 5 | M5 × 20 | 0 |
| 10 | 2 + 3 + 5 | M5 × 25 | 3 |
| 11 | 1 + 2 + 3 + 5 | M5 × 25 | 2 |

Window: castor heights **68–79 mm** (−8 / +3 mm about the catalogue 76 mm) are levelled with shims only, without
reprinting anything. Only a castor taller than 79 mm needs a change: lower `D["castor_datum_h"]` (or `D["castor_shim_nom"]`)
and re-run the pipeline. That moves the chassis datum, so the rocker beam, the clevis and the motor mounts are reprinted.
The chassis, deck, shell and cover keep their geometry.
