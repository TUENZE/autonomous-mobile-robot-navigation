# Cable routing (Rev F)

Drawing: `output/drawings/system/cable_routing_top_view.svg` (generated from `CABLE_ROUTES` in `src/reports.py`).

## Principles
1. **Power and signal are separated.** Power wiring (battery, XT60, fuse, MDD10A supply and motor leads, buck converter)
   runs on the **right half** of the chassis level (y < 0) and along the front. Signal wiring (encoders, ESP32 ↔ MDD10A
   PWM/DIR, I²C, UART, USB) runs on the **left half** (y > 0) and on the deck. Where they must cross, they cross at 90°.
2. **Separate pass-throughs to the motors:** motor power through the right-hand stadium slot at (19, −11), encoder
   cables through the left-hand slot at (19, +11). Both have a cable-tie anchor pair next to them (strain relief):
   (19, −26) and (19, +26).
3. **Nothing enters a swept volume.** No cable may hang below the chassis plate except the two motor bundles, which go
   straight down into the motor-mount collar region (x ±24 mm, inside the motor envelope). Rev E: the collar is open along
   its underside (6.7 mm slot) - do not route any cable through that slot; it is level with the gearbox bottom (21 mm above the floor). The castor sweep (r 60 mm about
   (125, ±65)), the rocker articulation and the wheel envelopes are kept free; tie the motor bundles to the anchors so they
   cannot drop into the wheel.
4. **Strain relief at every connector that is unplugged in service:** XT60 (tie anchor on the bracket foot), battery lead
   (strap + anchor (54, −64)), MDD10A terminals (anchors (150, ±30)), camera FPCs (tape/tie to the deck), Pi USB-C and
   USB/Ethernet (service loop in the 35 mm service envelope).
5. **Service loops:** leave 60–80 mm of slack on every deck ↔ chassis cable so the deck can be lifted 60 mm and turned
   aside without unplugging, and on payload ↔ deck cables so the payload plate can be lifted off and set beside the robot.
6. **Edges:** all pass-throughs are stadium slots with no sharp corners (chassis motor slots, deck slots, cover and
   payload cable slots). Add a split grommet or a wrap of tape where a bundle rests on a slot edge.

## Routes

| Route | Type | Path |
|---|---|---|
| Battery → XT60 panel | power | battery lead (−Y end) → anchor (54, −64) → XT60 rear |
| XT60 → main fuse → MDD10A B+/B− | power | along y ≈ −60 → fuse zone (96–156, −74…−44) → MDD10A front terminals |
| 5 A branch → buck converter | power | fuse zone → right front → round the MDD10A front → plate_buck (115, 58) |
| MDD10A M1/M2 → motors | power | front terminals → along y ≈ −36 → right-hand motor slot (19, −11) → motors |
| Encoders → ESP32 (deck) | signal | left-hand slot (19, +11) → left side → deck slot (120–136, 34–48) → ESP32 |
| ESP32 PWM/DIR → MDD10A header | signal | deck slot (120–136, −48…−34) → MDD10A logic header (right edge) |
| Buck 5 V → Pi 5 USB-C | power | plate_buck → deck slot (120–136, 34–48) → Pi USB-C (short, ≥ 18 AWG) |
| Cameras → Pi 5 CSI | signal | FPCs under the stereo-bracket foot → Pi CSI connectors (300 mm cables) |
| UWB / payload sensors → Pi or ESP32 | signal | payload cable slots (95, ±30) through plate and cover → deck |

## Spare capacity
- Deck slots (45–55, ±10), (120–136, ±34…48) and the MDD10A access slot are sized for 3–4 more USB/I²C/UART cables each.
- Every grid node on the deck and payload plate (Ø3.3, acrylic) takes a 2.5–3.6 mm cable tie or a `cable_clip`
  (12 × 8 mm channel, bolts across two nodes). On the chassis the grid holes are Ø2.4 tap holes (Rev F), too small for
  ties: use the tie-anchor slot pairs or a `cable_clip` screwed into two tapped nodes (M3 × 8 + washer).
- Rev F: acrylic slot edges are smooth (laser-cut) but harder than PETG; still add a grommet or tape where a bundle
  rests on an edge and vibrates.
- The payload cable slots (30 × 10 mm) take a USB-C, an Ethernet patch lead and a 4-core sensor cable together.
- Recommended colour discipline: red/black power, white/grey signal, separate bundles.
