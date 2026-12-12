# Mechanical collision and clearance report (auto-generated)

All values are computed on the generated B-rep solids by `src/validate.py` (exact boolean intersections and `distToShape` minimum distances). Packaging, service and rotating envelopes are modelled as solids.

## Method

- **Castor 360-degree swept volume:** a full cylinder of radius `castor.swivel_r` = 60 mm about each kingpin, from the floor to the underside of the castor plate. This is the envelope of the wheel and fork for every swivel angle, so a rotation sweep is not needed. The radius is conservative: the W0960 catalogue drawing (75 mm side-view extent, 55 mm plate) implies about 48.8 mm if the kingpin is at the plate centre; 60 mm keeps an 11 mm margin because the sketch is not toleranced and the STEP model could not be obtained.
- **Driven wheels:** rotating envelope = wheel radius + 1.0 mm run-out, width + 1.0 mm bulge per side.
- **Rocker:** the beam and both castors are rotated through the full articulation range and past the stop (V13).
- **Tolerance allowance:** the required clearances below include allowance for print tolerance (+-0.3 mm), assembly error and bearing play; the castor-castor requirement is 5 mm.

## V05 static interference: 129 bounding-box-overlapping pairs evaluated with exact B-rep boolean; 0 clashes

- no clashes

## V06 minimum clearances: 46 clearance pairs meet their requirement

| Pair | Minimum distance | Requirement | Result |
|---|---|---|---|
| wheel_rot_L <-> motor_mount_L | 12.50 mm | >= 3.0 mm | OK |
| wheel_rot_R <-> motor_mount_R | 12.50 mm | >= 3.0 mm | OK |
| wheel_rot_L <-> chassis_plate | 35.23 mm | >= 3.0 mm | OK |
| wheel_rot_R <-> chassis_plate | 35.23 mm | >= 3.0 mm | OK |
| wheel_rot_L <-> panel_left | 40.31 mm | >= 3.0 mm | OK |
| wheel_rot_R <-> panel_right | 40.88 mm | >= 3.0 mm | OK |
| castor_swivel_L <-> castor_swivel_R | 10.00 mm | >= 5.0 mm | OK |
| castor_swivel_L <-> motor_mount_L | 41.12 mm | >= 3.0 mm | OK |
| castor_swivel_L <-> wheel_rot_L | 41.97 mm | >= 5.0 mm | OK |
| castor_swivel_R <-> wheel_rot_R | 41.97 mm | >= 5.0 mm | OK |
| castor_swivel_L <-> battery_guide_front | 61.72 mm | >= 3.0 mm | OK |
| castor_swivel_R <-> xt60_bracket | 28.01 mm | >= 3.0 mm | OK |
| castor_swivel_R <-> motor_mount_R | 41.12 mm | >= 3.0 mm | OK |
| castor_swivel_L <-> chassis_plate | 22.01 mm | >= 0.0 mm | OK |
| stereo_camera_bracket <-> panel_front | 2.00 mm | >= 1.5 mm | OK |
| stereo_camera_bracket <-> corner_block_1 | 4.00 mm | >= 1.5 mm | OK |
| stereo_camera_bracket <-> corner_block_2 | 4.00 mm | >= 1.5 mm | OK |
| deck_plate <-> panel_left | 1.00 mm | >= 0.3 mm | OK |
| deck_plate <-> panel_right | 1.00 mm | >= 0.3 mm | OK |
| deck_plate <-> panel_front | 2.00 mm | >= 0.3 mm | OK |
| deck_plate <-> panel_rear | 2.00 mm | >= 0.3 mm | OK |
| deck_plate <-> corner_block_1 | 0.59 mm | >= 0.4 mm | OK |
| deck_plate <-> corner_block_4 | 0.59 mm | >= 0.4 mm | OK |
| top_cover <-> panel_front | 0.00 mm | >= 0.0 mm | OK |
| top_cover <-> stereo_camera_bracket | 8.04 mm | >= 2.0 mm | OK |
| battery_end_stop <-> corner_block_3 | 2.50 mm | >= 1.0 mm | OK |
| battery_guide_rear <-> corner_block_4 | 37.00 mm | >= 1.0 mm | OK |
| pi5 <-> top_cover | 21.40 mm | >= 10.0 mm | OK |
| adapter_rot_L <-> motor_mount_L | 3.50 mm | >= 0.5 mm | OK |
| adapter_rot_R <-> motor_mount_R | 3.50 mm | >= 0.5 mm | OK |
| motor_L <-> motor_mount_L | 0.01 mm | >= 0.0 mm | OK |
| battery <-> chassis_plate | 6.00 mm | >= 0.0 mm | OK |
| motor_env_L <-> motor_env_R | 4.00 mm | >= 2.0 mm | OK |
| motor_env_L <-> castor_swivel_L | 42.50 mm | >= 3.0 mm | OK |
| rocker_beam <-> chassis_plate | 6.00 mm | >= 6.0 mm | OK |
| rocker_beam <-> rocker_clevis | 0.50 mm | >= 0.4 mm | OK |
| rocker_beam <-> castor_swivel_L | 4.51 mm | >= 1.5 mm | OK |
| rocker_clevis <-> castor_swivel_L | 4.51 mm | >= 1.5 mm | OK |
| pivot_bolt <-> castor_swivel_L | 8.52 mm | >= 1.0 mm | OK |
| rocker_beam <-> motor_mount_L | 63.50 mm | >= 3.0 mm | OK |
| rocker_beam <-> mdd10a_screws_below | 3.75 mm | >= 1.0 mm | OK |
| rocker_beam <-> clevis_screws_below | 10.51 mm | >= 1.0 mm | OK |
| castor_swivel_L <-> corner_screws_below | 19.86 mm | >= 1.0 mm | OK |
| castor_swivel_L <-> mdd10a_screws_below | 19.76 mm | >= 1.0 mm | OK |
| nuts_under_deck <-> mdd10a_terminal_service | 0.35 mm | >= 0.0 mm | OK |
| nuts_under_deck <-> battery | 4.40 mm | >= 2.0 mm | OK |

## V13 rocker articulation: free to +-3.7 deg, hard stop on the chassis underside beyond

- roll -3.6 deg: free 
- roll -2.0 deg: free 
- roll +2.0 deg: free 
- roll +3.6 deg: free 
- roll +4.2 deg: contact with ['chassis_plate'] (expected: roll stop)

## V16 ground clearance: minimum 21.0 mm at motor_mount_L (castor/rocker region 77.5 mm)

- motor_mount_L              lowest point 21.0 mm above the floor
- motor_mount_R              lowest point 21.0 mm above the floor
- motor_L                    lowest point 21.0 mm above the floor
- motor_R                    lowest point 21.0 mm above the floor
- rocker_beam                lowest point 77.5 mm above the floor
- rocker_clevis              lowest point 77.5 mm above the floor
- pivot_bolt                 lowest point 78.2 mm above the floor
- clevis_screws_below        lowest point 86.5 mm above the floor
- mdd10a_screws_below        lowest point 92.8 mm above the floor
- corner_screws_below        lowest point 92.8 mm above the floor
- Motor clocking study (gearbox dia 37, eccentricity 7.0, axle Z 32.5): shaft DOWN (chosen) -> gearbox bottom 21.0 mm; shaft horizontal -> 14.0 mm; shaft UP -> 7.0 mm
- Complete motor-mount geometry: lowest point 21.00 mm (Rev D 15.5 mm: semicircular collar 24 mm radius); gearbox body 21.00 mm -> the printed bracket no longer reduces the clearance below the motor itself
- Worst-case estimate at the motors: 21.00 - 0.1 (eccentricity) - 0.2 (M3 hole float) - 0.1 (gearbox dia, assumed) - 1.0 (tyre deflection, estimated) = 19.6 mm (not physically verified)
- Floor datum: drive-wheel rolling radius 32.5 mm (unloaded tyre; under load the clearance drops by the tyre deflection, ~1 mm estimated)
- Reference: 13 mm (1/2 in) is the largest accessible level change without a bevel; the robot's climbing limit is lower (V10), so clearance is not the limiting factor

## V17 drive-axis coaxiality and model consistency: both wheel axes on (x 0, z 32.5) in the mounts, hardware models and URDF; motors clocked shaft-down (gearbox axis +7.0 mm) on both sides

- motor_mount_L: boss-clearance axis at (x 0, z 32.50), gearbox bore axis at (x 0, z 39.50) OK
- motor_mount_R: boss-clearance axis at (x 0, z 32.50), gearbox bore axis at (x 0, z 39.50) OK
- motor_L / wheel_L models: shaft axis on the axle yes, gearbox axis +7.0 mm above it yes, wheel axis yes
- motor_R / wheel_R models: shaft axis on the axle yes, gearbox axis +7.0 mm above it yes, wheel axis yes
- Wheel envelopes mirror-symmetric about the XZ plane: yes (wheel centres y = +-123.50 mm)
- URDF wheel joints: left (0.0, 123.5, 0.0), right (0.0, -123.5, 0.0) mm from base_link (z 32.5), axes 0 1 0 / 0 1 0 -> coaxial on the CAD axle: yes
- URDF left_motor_link: origin = output shaft at the mounting face (y +92.0), collision cylinder r 18.5 on the gearbox axis +7.0 mm above the shaft -> consistent
- URDF right_motor_link: origin = output shaft at the mounting face (y -92.0), collision cylinder r 18.5 on the gearbox axis +7.0 mm above the shaft -> consistent

See `output/drawings/system/ground_clearance_side_view.svg` for the dimensioned side view.

Limitations: structural deformation is not included in the clearance values (static sag of the chassis plate is < 0.3 mm, V14); cables are not modelled as solids - the cable-routing rules in `CABLE_ROUTING.md` keep them out of the wheel, castor and rocker volumes.
