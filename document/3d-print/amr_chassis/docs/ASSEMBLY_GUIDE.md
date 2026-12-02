# Assembly, disassembly, maintenance and safe commissioning (Rev E)

Fastener sizes and quantities: `BOM_AND_FASTENERS.md`. Exploded view: `output/renders/13_exploded_assembly.png`.
Cable routes: `CABLE_ROUTING.md`. Interfaces for later additions: `FUTURE_EXPANSION_GUIDE.md`.

## 0. Printing and first fit (owner decision 2026-12-02: no fit-test coupons)
1. E-mail the workshop from `print_submission/AMR_RevE_whole_vehicle/` (38 STL + PDF; text in `print_submission/README.md`).
   One STL is one physical piece. The coupons C1–C6 are not printed. Their STLs stay in `output/cad/stl/` if a fit test is
   ever needed.
2. **First fit of the motor mounts.** Without coupon C1, the first physical check of the motor interface is on the
   printed mount. Do it before fitting inserts or bolting the mount to the chassis. With one motor, check that:
   - the gearbox (Ø37) slides into the collar without force;
   - the 12 mm boss passes through the Ø14 hole with the **shaft at the bottom**, on the side with the slot in the
     collar;
   - all 6 × M3×8 screws go in by hand through the wall;
   - the shaft axis is 11.5 ± 0.3 mm above the flat underside of the mount. Measure from the underside to the bottom
     of the shaft and add 3.0 mm.

   If something does not fit, record the measured value in `src/params.py`, re-run `./run_pipeline.sh` and reprint the
   two mounts (about 70 g each).
3. Measure each castor's height before assembly (section 3) to choose the shims.

## 1. Post-processing and heat-set inserts
- Remove any elephant's foot from bores (motor collar Ø37.6, pivot bores) with a deburring tool.
- Heat-set inserts (M3 × 5.7) at 220–240 °C (PETG) / 200 °C (PLA), square to the surface:
  - chassis pillar tops (4) and pillar sides (4, horizontal); motor-mount flange tops (4 per mount);
    rocker-clevis bosses (2, **from the underside** of the chassis plate);
  - mast posts: one in the foot and one at the bottom of the hex socket of each post (8);
  - **chassis grid nodes you use** (the Ø4.0 grid holes are insert-ready): battery guides (-20, -20), (-20, 40), (0, -20),
    (0, 40); battery end stop (-20, 80), (0, 80); plate_llc (40, 40), (40, 60); plate_buck (100, 60), (120, 60);
    cable clips where you place them. Press these from the **top**; the 6 mm plate takes the full insert.
  - M2.5 × 4 inserts: MDD10A standoffs (4), Pi 5 standoffs on the deck (4).

## 2. Drive train (chassis upside down on a soft surface)
1. Slide each motor into its mount from the inboard side until the face seats on the wall. **Clock the motor so the
   output shaft is at the bottom.** The manufacturer drawing gives the shaft 7 ± 0.1 mm off the gearbox centre, midway
   between two of the six screw holes. With the shaft down it sits over the slot in the collar, and the gearbox axis is
   7 mm above the wheel axle, which gives maximum ground clearance. The motor fits only this way round; the left and
   right mounts are mirror images.
2. Fit **6 × M3×8** socket caps, without washers. Never use longer screws: they would reach 2.06–2.94 mm into the
   gearbox, and the manufacturer limit is 3 mm. Tighten snug, about 0.5 N·m: the heads bear on PETG.
3. Bolt each mount to the chassis: 4 × M3×10 from the top through the plate into the mount inserts.
4. Push the 12 mm hex adapter onto the D-shaft. Set its inner end **3.5 mm from the outer face of the mount wall**: use a
   3.5 mm drill shank as a feeler, or the depth rod of the calliper. Then turn the shaft so that the D-flat faces the
   set screws and tighten both. At this position both set screws sit fully on the 12 mm D-flat for every shaft within
   the manufacturer tolerances (V09). If the adapter is set at the old 1 mm-from-the-boss position, the inner set screw
   can land on the round part of the shaft.
5. Fit the wheel and the M4×8 + washer. Check that both wheels touch a flat surface together: both axles are at 32.5 mm
   and coaxial (V17).

## 3. Castor rocker and levelling
1. Put an M5 nut in each pad channel. Bolt each castor through its shim stack with 4 × M5 + washer. Bolts and nuts slide
   along the diagonal slots until they meet the castor plate slots (manufacturer pattern 41 × 41 mm); then tighten.
2. **Shim stack.** The rocker pads are designed for a 76 mm castor (catalogue drawing) **plus a nominal 3 mm shim**, so
   the standard build uses **one 3 mm shim under each castor**. Measure each castor (floor to the top face of the plate,
   unloaded). The stack is `79 − measured height`, rounded to 1 mm and made from the 1/2/3/5 mm shims: for example
   75.5 mm → 3.5 → 4 mm = 1 + 3. Castors from 68 to 79 mm can be levelled this way. Bolt length and washer count are in
   `BOM_AND_FASTENERS.md` table E.
3. Bolt the clevis to the chassis with 2 × M3×10 from below. Place the beam between the lugs and insert the M5×55 with a
   washer each side. Tighten the nyloc only until the end float is gone; **the beam must swing freely** to the ±3.7° stops.

## 4. Chassis level (robot upright)
1. **Battery guides:** fit both guides with 2 × M3×8 button heads each (inserts in the grid nodes), slide them in the
   slots until the battery fits with ≈ 0.5 mm per side, tighten. Fit the end stop (2 × M3×8) and slide it until the
   battery's +Y end touches it.
2. MDD10A on its standoffs (4 × M2.5×6), screw terminals facing forward.
3. XT60 bracket: XT60EW in the bracket with 2 × M2.5×10 + washer + nut (slide in the slots to the flange holes);
   bracket to the chassis with 2 × M3×12 + nyloc. Tie the leads to the bracket's tie anchor.
4. plate_llc and plate_buck: M3×14 into the grid-node inserts (2 each, the other feet only rest).
5. Fuse holder(s) and leads with cable ties / `cable_clip`s on the grid, following `CABLE_ROUTING.md`.
6. Motor **power** leads up through the right-hand slot (y < 0), **encoder** cables through the left-hand slot (y > 0).
   Tie each bundle to the anchor pair beside its slot.

## 5. Deck (on the bench)
1. Pi 5 with Active Cooler on its standoffs (4 × M2.5×6).
2. Cameras on the stereo bracket (4 × M2×6 each). Bracket to the deck on grid nodes (160, ±20), (160, ±40) with
   4 × M3×12 + nyloc. Connect the FPCs and tape/tie them to the deck for strain relief.
3. plate_ssd, plate_esp32, plate_imu on their grid nodes with M3×20 + nyloc under the deck. The IMU arrow points forward.
4. **Deck onto the chassis:** screw an M3×16 set screw into each pillar-top insert (5 mm in), lower the deck over the four
   studs, and screw a **mast post** onto each stud. Tighten the posts with a 6 mm hex key in the post head
   (firm, not forced). The posts clamp the deck to the pillars.
5. Plug the deck ↔ chassis wiring through the deck slots.

## 6. Enclosure and payload plate
1. Lower the shell straight down; its bottom notches pass over the XT60 bracket. Fit 4 × M3×8 horizontally into the pillars.
2. Lay the cover on the shell (the skirt notches fit around the posts). Pass payload/UWB cables through the cover slots.
3. **With the payload plate:** place the plate (UWB adapter + UWB already mounted) on the cover so its legs sit over the
   posts, and fit 4 × M3×45 from the top through plate, legs and cover into the post-head inserts.
   **Without the payload plate:** fit the cover with 4 × M3×16 into the post heads.

## 7. Battery (no tools)
Slide the pack in from the right-hand opening (cable end outwards) onto the guide ledges, close the two straps (they pass
under the battery through both guides), and plug the battery XT60 into the panel connector. Removal is the reverse.
**Charge only off the robot, in a LiPo bag.**

## 8. Maintenance access (verified as tool corridors in V07)

| Task | What to remove |
|---|---|
| Battery swap | nothing (side opening) |
| Pi SD card, USB, GPIO, cameras, ESP32, MDD10A screw terminals (through the deck slot) | payload plate + cover (the same 4 screws) |
| Chassis-level wiring, fuse, buck, LLC | payload plate + cover, then the 4 mast posts (6 mm hex key) and the deck |
| Motor-mount bolts | as above + battery + battery end stop (2 screws) |
| Motor replacement | wheel, adapter, 6 face screws; the mount can stay on the chassis |
| Wheels, adapter set screws, castors, rocker pivot | nothing (from outside / underneath) |
| Enclosure shell | payload plate + cover + 4 side screws |
| Cameras | payload plate + cover; the stereo bracket can be unbolted as a module (4 screws) |

After any camera removal or bracket impact, **re-run the stereo calibration**. After any change of shims, posts or deck,
re-check the IMU and camera extrinsics.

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
   - ESP32 reset / brown-out: motors stay off during boot (PWM pins low by default);
   - explicit stop command from the operator's device → motors stop.
4. **Floor tests:** at walking speed only (< 0.3 m/s, mechanically limited to ≈ 0.26 m/s), in a cleared area, one
   operator dedicated to stopping the robot, nobody in the robot's path, never unattended while powered.
5. **Failure response:** if the robot does not respond to the stop command, lift the drive wheels or pull the battery plug.
6. Record the checks in the logbook (date, firmware version, stop-time measured).

Optional improvements that need the owner's approval (not part of this design, not purchased): an inline latching
switch or a hardware e-stop in the battery lead; 10 kΩ pull-down resistors on the MDD10A PWM inputs.
