# Assembly, disassembly, maintenance and safe commissioning (Rev F)

Fastener sizes, quantities, the castor bolt table and the M3 tap map: `FASTENER_SCHEDULE.md` (generated, proven by V19).
Exploded view: `output/renders/13_exploded_assembly.png`. Cable routes: `CABLE_ROUTING.md`. Interfaces for later
additions: `FUTURE_EXPANSION_GUIDE.md`.

Rev F is built from three kinds of parts:
- laser-cut acrylic plates, marked **L** (from the laser technician);
- printed add-ons, marked **P** / **S** (from the 3D-print technician);
- standard standoffs, spacers and screws.

## 0. Manufacturing and first checks
1. Send the two packages in `print_submission/` (texts in its README):
   - `AMR_RevF_3D_print/` to Alex Ottway (35 STL + PDF);
   - `AMR_RevF_laser_cut/` to Adam Woodruff (3 sheet DXF + PDF).

   Coupons C1–C6 are not made (owner decision 2026-12-02).
2. **Acrylic as received:**
   - Keep the protective film on until assembly.
   - Measure the thickness of each sheet (`MEASUREMENT_CHECKLIST.md` item 2). The design assumes 3.0 / 6.0 mm ± 0.5 mm.
   - Never clean acrylic with solvents (acetone, alcohols, thinners): they craze it. Use mild soapy water.
3. **First fit of the motor mounts** (no C1 coupon). Do this before fitting inserts. With one motor, check that:
   - the gearbox (Ø37) slides into the collar without force;
   - the 12 mm boss passes through the Ø14 hole with the **shaft at the bottom**, on the side with the collar slot;
   - all 6 × M3×8 screws go in by hand through the wall;
   - the shaft axis is 11.5 ± 0.3 mm above the flat underside of the mount. Measure from the underside to the bottom of
     the shaft and add 3.0 mm.

   If something does not fit, record the measured value in `src/params.py`, re-run `./run_pipeline.sh` and reprint the
   two mounts (about 70 g each).
4. Measure each castor's height **and the shims you received** (section 3).

## 1. Post-processing
- **Printed parts:**
  - Remove any elephant's foot from the bores (motor collar Ø37.6, pivot bores) with a deburring tool.
  - Fit the M3 × 5.7 heat-set inserts at 220–240 °C (PETG) / 200 °C (PLA), square to the surface:
    - motor-mount flange tops: 4 per mount;
    - mast posts: one in the foot, one at the bottom of the hex socket;
    - pillars: one at each end;
    - corner blocks: 5 each (2 + 2 in the side faces, 1 in the bottom).

    **No inserts go into acrylic.**
- **Acrylic chassis (L01): tap M3 only the holes listed in `FASTENER_SCHEDULE.md` §H** (17 holes; drawing
  `output/drawings/system/chassis_tap_map.svg`), plus 2 per cable clip where you place it:
  - tap square, from the top, with a drop of water or cutting oil;
  - back the tap out every half turn;
  - try the first thread in an unused grid hole (checklist item 4);
  - an M3 screw must run in by hand.

### Boards on their adapter plates (on the bench, before the plates go on the robot)
Each small plate has a 10 mm grid of Ø3.3 holes and cable-tie slots along two edges; plate_imu has two M3 slots instead.
- **IMU (plate_imu):** 2 × M3 screw + nylon spacer + nut through the board's holes and the two slots, the board's X axis
  along the engraved arrow (robot forward).
- **Other boards (buck, LLC, ESP32, SSD, UWB):** where the board's holes line up with grid holes, use M3 (or M2.5) nylon
  standoffs and screws. Otherwise strap the board down with two 2.5 mm cable ties through the edge slots, on a strip of
  1–2 mm foam tape. Nothing conductive may touch the solder side.
- The ESP32, SSD and UWB models are not yet fixed (IR-22): check the real boards against their plates before the deck is
  assembled.

## 2. Chassis underside (chassis upside down on a soft surface)
1. **MDD10A standoffs first, while the chassis is still upright. The rocker blocks their screws later.** Put 4 × M2.5 × 8
   F-F standoffs on the chassis top at the MDD10A holes. Fix each one with an M2.5 × 10 + washer from the underside. Then
   turn the chassis over.
2. Slide each motor into its mount from the inboard side until the face seats on the wall. **Clock the motor so the output
   shaft is at the bottom.** The shaft is 7 ± 0.1 mm off the gearbox centre, midway between two screw holes, and sits over
   the slot in the collar. The left and right mounts are mirror images.
3. Fit **6 × M3×8** socket caps per motor, **without washers, never longer**. The thread reaches 2.06–2.94 mm into the
   gearbox; the manufacturer limit is 3 mm. Tighten snug, about 0.5 N·m.
4. Bolt each mount to the chassis from the top: **M3 × 10 + washer** into the mount inserts.
   - Fit 4 on the right mount and 3 on the left.
   - **The rear-left bolt (−16, +82) is fitted later, through the battery end stop** (section 4, step 2).
5. Push the 12 mm hex adapter onto the D-shaft and set its inner end **3.5 mm from the outer face of the mount wall**: use
   a 3.5 mm drill shank as a feeler. Turn the shaft so the D-flat faces the set screws and tighten both. At this position
   both screws sit on the 12 mm flat for every shaft within the manufacturer tolerances (V09).
6. Fit the wheel and the M4×8 + washer. Both wheels must touch a flat surface together; the axles are coaxial at 32.5 mm
   (V17).

## 3. Castor rocker and levelling
1. Put an M5 nut in each pad channel. Bolt each castor through its shim stack with 4 × M5 + washer. Slide the bolts along
   the diagonal slots to the castor plate slots (manufacturer pattern 41 × 41 mm), then tighten.
2. **Shim stack.** The rocker pads are designed for a 76 mm castor plus a **nominal 3 mm shim**, so the standard build
   uses **one 3 mm acrylic shim (L16) under each castor**.
   - Measure each castor: floor to the top face of its plate, unloaded.
   - The stack is `79 − measured height`, rounded to 1 mm. Build it from the 1 / 2 mm printed shims (S1, S2) and the
     3 / 6 mm acrylic shims (L16, L02). Example: 75.5 mm → 3.5 → 4 mm = 1 + 3.
   - **Measure the acrylic shims with the calliper and use the real thickness.** Cast sheet varies by about ±10 %.
   - Castors from 67 to 79 mm can be levelled this way. Bolt length and washers: `FASTENER_SCHEDULE.md` table E.
3. Bolt the clevis to the chassis with **2 × M3 × 10 + washer from below** into the tapped holes (96, ±8). The screw tips
   end inside the 6 mm plate.
4. Place the beam between the lugs and insert the M5 × 55 with a washer on each side. Tighten the nyloc only until the end
   float is gone: **the beam must swing freely** to the ±3.7° stops.

## 4. Chassis level (robot upright)
1. **Pillars:**
   - Screw an M3 × 12 set screw into each of the 4 tapped pillar holes from the top until it is **flush with the
     underside**. Check by finger: nothing may protrude, because the rocker swings below.
   - Spin a pillar (P12) onto each stud and tighten it snug with a 10 mm spanner on its flats.
2. **Battery guides and end stop:**
   - Each guide: 2 × M3 × 8 button + washer into its tapped nodes. Slide the guides until the battery fits with
     ≈ 0.5 mm per side, then tighten.
   - End stop: one M3 × 8 + washer into node (0, 80). Then fit the **M3 × 14 + washer through the fork of the end stop
     into the rear-left motor-mount insert (−16, 82)**. This bolt fixes the motor mount and the end stop together.
     Slide the stop until the battery's +Y end touches it.
3. MDD10A onto its standoffs with 4 × M2.5 × 5, screw terminals facing forward.
4. XT60 bracket:
   - XT60EW into the bracket with 2 × M2.5 × 10 + washer + nut (slide in the slots to the flange holes).
   - Bracket to the chassis with 2 × M3 × 10 + washer into the tapped holes.
   - Tie the leads to the bracket's tie anchor.
5. plate_llc and plate_buck:
   - fixing points: M3 × 14 + washer through the plate and a 6 mm nylon spacer into the tapped nodes;
   - rest points: an M3 × 6 F-F standoff screwed to the plate with M3 × 8 + washer.
6. Fuse holder(s) and leads with cable ties / cable clips. A clip takes 2 × M3 × 8 + washer into tapped nodes. Follow
   `CABLE_ROUTING.md`.
7. Motor **power** leads go up through the right-hand slot (y < 0), **encoder** cables through the left-hand slot (y > 0).
   Tie each bundle to the anchor pair beside its slot.

## 5. Deck (on the bench)
1. Pi 5 on 4 × M2.5 × 6 F-F standoffs: **M2.5 × 6 + washer from under the deck, M2.5 × 4 from the top** through the Pi.
   Do not use longer screws: the two would meet inside the 6 mm standoff.
2. Cameras on the stereo bracket (4 × M2 × 6 each). Bracket to the deck on nodes (160, ±20), (160, ±40) with
   4 × M3 × 16 + washer + nyloc under the deck. Connect the FPCs and tape / tie them to the deck for strain relief.
3. plate_ssd, plate_esp32, plate_imu (the arrow points forward):
   - fixing points: M3 × 20 + washer through the plate, a 6 mm nylon spacer and the deck, with a washer and nyloc
     underneath;
   - rest points: an M3 × 6 F-F standoff screwed to the plate.
4. **Deck onto the chassis:**
   - Screw an M3 × 16 set screw 5 mm into each pillar-top insert.
   - Lower the deck over the four studs.
   - Spin a **mast post** onto each stud and tighten it with a 6 mm hex key in the post head (firm, not forced). The posts
     clamp the deck to the pillars.
5. Plug the deck ↔ chassis wiring through the deck slots.

## 6. Enclosure, cover and payload plate
1. **Corner blocks (P13):**
   - The 4 blocks are identical. Each block has two pairs of side inserts: one pair 14 mm and 76 mm above its bottom, the
     other 44 mm and 66 mm.
   - Place a block in each corner and fix it loosely with an M3 × 12 button + washer from under the chassis.
2. **Panels:**
   - Front and rear (L08, L09; full 180 mm width) go outside; left and right (L06, L07) fit between them. The right panel
     has the battery opening and the XT60 notch, which fits around the XT60 bracket. The front panel has the camera
     windows.
   - Turn each block until both insert pairs face the panel holes. Fit 4 × M3 × 8 button + washer per panel (16 in
     total).
   - Tighten all panel screws, then the 4 block screws under the chassis.
3. **Cover:**
   - Lay the cover (L03) on the panels. Pass the payload / UWB cables through the cover slots.
   - **With the payload plate:** stand a payload spacer (P11) on the cover over each post, lay the payload plate (L05,
     with the UWB adapter + UWB already mounted) on the spacers, and fit 4 × M3 × 45 + washer from the top into the
     post-head inserts.
   - **Without the payload plate:** 4 × M3 × 16 button + washer into the post heads.

## 7. Battery (no tools)
1. Slide the pack in from the right-hand opening, cable end outwards, onto the guide ledges.
2. Close the two straps; they pass under the battery through both guides.
3. Plug the battery XT60 into the panel connector.

Removal is the reverse. **Charge only off the robot, in a LiPo bag.**

## 8. Maintenance access (verified as tool corridors in V07)

| Task | What to remove |
|---|---|
| Battery swap | nothing (side opening) |
| Pi SD card, USB, GPIO, cameras, ESP32, MDD10A screw terminals (through the deck slot) | payload plate + cover (the same 4 screws) |
| Chassis-level wiring, fuse, buck, LLC | payload plate + cover, then the 4 mast posts (6 mm hex key) and the deck |
| Motor-mount bolts | as above + battery. The rear-left bolt also releases the battery end stop |
| Motor replacement | wheel, adapter, 6 face screws; the mount can stay on the chassis |
| Wheels, adapter set screws, castors, rocker pivot | nothing (from outside / underneath) |
| One enclosure panel | its 4 screws (the cover can stay) |
| MDD10A standoff screws (rarely) | rocker beam + clevis |
| Cameras | payload plate + cover; the stereo bracket can be unbolted as a module (4 screws) |

After any camera removal or bracket impact, **re-run the stereo calibration**. After any change of shims, posts or the
deck, re-check the IMU and camera extrinsics.

**Acrylic care:**
- Tighten snug only, about 0.4 N·m into tapped acrylic.
- No threadlocker anywhere near acrylic.
- Inspect the screw holes for crazing (fine white cracks) after the first runs.
- Acrylic is brittle on impact: avoid collisions at speed during tests.

## 9. Safe commissioning (no hardware emergency stop)

The owner decided (2026-12-01) not to fit a hardware emergency-stop button; the robot is stopped by an ESP32 command.
**A software stop is not equivalent to a hardware emergency stop**: it depends on the firmware, the link and the
controller being healthy. The procedure below limits the risk; it does not remove it.

1. **Power isolation:** the battery XT60 on the right side panel is the only power disconnect. Keep it reachable at all
   times (nothing may be mounted within 40 mm of the panel; checked in V07). Pulling the battery plug removes all power.
2. **First power-up on a stand:** chassis on a block, both wheels off the ground, battery plug within reach, PWM limited
   to ≈ 20 % in firmware.
3. **Verify the firmware stop functions before every test session:**
   - command timeout: stop sending commands → both motors stop within the watchdog time (recommended ≤ 200 ms);
   - ESP32 reset / brown-out: the motors stay off during boot (PWM pins low by default);
   - explicit stop command from the operator's device → the motors stop.
4. **Floor tests:** at walking speed only (< 0.3 m/s; ≈ 0.26 m/s is the mechanical limit), in a cleared area, with one
   operator dedicated to stopping the robot, nobody in the robot's path, and never unattended while powered.
5. **Failure response:** if the robot does not respond to the stop command, lift the drive wheels or pull the battery plug.
6. Record the checks in the logbook (date, firmware version, stop time measured).

Optional improvements that need the owner's approval (not part of this design, not purchased): an inline latching
switch or a hardware e-stop in the battery lead; 10 kΩ pull-down resistors on the MDD10A PWM inputs.
