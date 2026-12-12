# Future Expansion Guide (Rev F)

The robot is a research platform: future experiments should need **a small new adapter part, not a new chassis**. This
guide describes every expansion interface. The interface data table (dimensions, node counts, clear heights, verification
status) is generated from the CAD in `EXPANSION_INTERFACES.md`; the dimensioned drawings are
`output/drawings/system/interfaces_{chassis,deck,payload}_level.svg`.

## 1. The universal mounting grid

| Property | Value |
|---|---|
| Pitch | **20 mm** in X and Y (`D["grid_pitch"]`, spreadsheet alias `grid_pitch_mm`) |
| Origin | every node is at (20·i, 20·j) in the robot frame: the grid is aligned to `base_link`, so a node position is also its TF offset |
| Chassis plate (6 mm cast acrylic) | Ø2.4 holes: **tap-ready**. Tap M3 any node you need, from the top. Thread engagement 3.5–5.5 mm: the screw must **never protrude below the plate** (the rocker swings there). Heat-set inserts do not work in acrylic |
| Deck (3 mm acrylic) and payload plate (3 mm acrylic) | Ø3.3 clearance holes, M3 + washer + nyloc underneath (both plates are removable, so the underside is reachable) |
| Edge distance | ≥ 9 mm from the plate edge on the chassis; ≥ 5.5 mm on the deck |
| Excluded areas | around the pillars / posts (Ø18), motor-mount bolts, MDD10A footprint, XT60 bracket, motor pass-throughs, Pi standoffs |
| Structural effect | Ø2.4 holes remove 12 % of a row's width; included in the chassis bending check (V14, thinnest sheet: SF 27, 0.07 mm static sag, static stress below the 5 MPa acrylic long-term limit) |

### Universal adapter plates ("grid modules")
A module spanning n × m pitches has the outline **(20n + 12) × (20m + 12) mm** and fixing holes at its four extreme grid
nodes. Rev F: the module is a 3 mm laser-cut acrylic plate on standard 6 mm parts: round nylon spacers at the fixing
nodes and F-F standoffs at the rest points of modules with only two nodes in a line. Existing modules: `plate_llc`, `plate_buck` (chassis), `plate_ssd`, `plate_esp32`, `plate_imu` (deck),
`uwb_adapter_plate` (payload). To make a new one, copy one of these in `src/parts.py` (`universal_plate(name, zone, level_z)`)
and give it a zone in `src/params.py`; the pipeline validates it (clashes, tool access, laser manufacturability V18,
fastener stack-ups V19) and writes its DXF automatically.

## 2. Reserved expansion envelopes (verified free in V15)

| Level | Zones | Clear height | Typical use |
|---|---|---|---|
| Chassis (Z 101–143) | CH-X1 rear-centre 26 × 76, CH-X2 front-left 34 × 28, CH-X3 front-right 18 × 28 | 41 mm | heavy or power items: extra DC-DC converters, motor/actuator controllers, second battery pack, USB hub |
| Deck (Z 146–191) | DK-X1 rear-right 48 × 28, DK-X2 rear-left 16 × 52, DK-X3 front-left 28 × 44 | 44 mm | microcontrollers, extra IMU, DAQ boards, communication modules |
| Payload plate (Z 222–342) | PL-X1 right/centre 136 × 94, PL-X2 front-left 66 × 60 | 120 mm (stability-limited) | 2D LiDAR, RGB-D camera, extra stereo pair, UWB antennas, environmental sensors |

Reserved area (V15): ≈ 9 % of the footprint inside the enclosure and ≈ 24 % of the whole robot including the payload
plate. Inside the enclosure the share is limited by the packaging envelopes specified for the current hardware (MDD10A
95 × 75, Pi 5 100 × 70 + service zones); measuring the real boards and shrinking those envelopes frees more space without
any redesign. The envelopes in the CAD are **reference volumes**: they are never treated as obstructions.

## 3. Interfaces

| ID | Interface | Use / restrictions |
|---|---|---|
| IF-GRID-CH | chassis grid | Mass ≤ 300 g per zone (good: low CG). Keep the battery slide-out path (x −30…10, y < −40) and the XT60 plug space clear. Power cables only on the right half (`CABLE_ROUTING.md`). |
| IF-GRID-DK | deck grid | Mass ≤ 150 g per zone. Do not cover the Pi 5 fan intake or the cover vents. Signal-level devices preferred. |
| IF-PAYLOAD | payload plate on 4 mast posts | Total ≤ **0.35 kg** with its CG ≤ 60 mm above the plate (Rev F: V10 allows 0.42 kg at the plate centre with every static tip angle ≥ 15°, using the conservative 28 mm castor trail; Rev E lowered the rating from 0.4 kg because the chassis rose 3 mm. Measuring the castor trail can raise it, see `MEASUREMENT_CHECKLIST.md` #7). Heavier payloads go towards the rear (x < 60) or onto the chassis level. Rigid: loads go plate → spacers → posts → pillars → chassis, bypassing the cover and the deck. 360° unobstructed above the plate (LiDAR); the stereo cameras' FOV is unaffected by anything on the plate. Cables through the two 30 × 10 mm slots at (95, ±30). |
| IF-MAST | mast post heads | Each post head has an M3 insert under a 6 mm hex socket. A taller sensor mast can replace the payload spacers: design a part that bolts to the four post heads (pattern = pillar positions (48, 80.7), (150, 80.7), (30, −80.7), (150, −80.7)). |
| IF-STEREO | stereo bracket on deck nodes (160, ±20), (160, ±40) | The bracket is the camera adapter module: a different camera pair needs only a new bracket with the same 4 feet. It is a rigid datum: no adjustable joints; recalibrate after any change. |
| IF-UWB | `uwb_adapter_plate` (2 × 2 module) at (40…80, 20…60) on the payload plate | Antenna ≥ 30 mm from the metal mast screws, ≈ 130 mm above the battery, away from the motors. Replace the adapter for a different UWB board; additional antennas go on PL-X1/PL-X2. |
| IF-BATT | battery guides + end stop | Width 33 ± 8 mm (guide slots ±4 mm each side), length 101 ± 4 mm (end-stop slot), height ≤ 34 mm under the deck. Another pack size: reprint the two guides (≈ 9 g each) with a new `battery.w`. Keep the battery low and between the drive axle and the castors. |
| IF-SHELL | parametric panel apertures | `D["shell_apertures"] = [("front", y, z, d), ...]` adds round holes to the acrylic panels for ToF / ultrasonic sensors or antennas; only that panel is re-cut (minutes on the laser). Mount the sensor itself on the grid behind the aperture. |
| IF-PLATES | universal adapter plates | Any n × m module anywhere on any grid (section 1). |

## 4. Rules for adding a component
1. Pick a zone with enough footprint and height (`EXPANSION_INTERFACES.md`).
2. Check the mass rule for that level; anything above 150 g on the payload plate needs a V10 re-run (add it to
   `hardware.py` with its mass and CG).
3. Design a grid module or bracket in `src/parts.py`, add an envelope for the device in `src/hardware.py`, and run
   `./run_pipeline.sh`: V05 (clashes), V07 (tool access), V04 / V18 (printability / laser), V10 (stability), V15 (zone
   still free for others), V19 (screw lengths) must stay PASS.
4. Route its cables by the rules in `CABLE_ROUTING.md`, add its frame to `docs/SENSOR_TF_TABLE.md` / the URDF (grid
   nodes give the nominal offset directly), and calibrate it.
5. Sensors that need a clear view: on the payload plate (360°), behind a panel aperture (front/rear/side), or next to the
   stereo bracket (front). Nothing may enter the stereo FOV (V11) or the castor / wheel sweeps (V06).

## 5. What is deliberately not provided
- No reserved hard-point for an emergency-stop button (owner decision); the payload plate and grid are general-purpose.
- No component-specific mounts for sensors that have not been selected; use the grid and the envelopes above.
