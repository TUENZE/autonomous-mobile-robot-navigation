# Mechanical collision and clearance report (auto-generated)

All values are computed on the generated B-rep solids by `src/validate.py` (exact boolean intersections and `distToShape` minimum distances). Packaging, service and rotating envelopes are modelled as solids.

## Method

- **Castor 360-degree swept volume:** a full cylinder of radius `castor.swivel_r` = 60 mm about each kingpin, from the floor to the underside of the castor plate. This is the envelope of the wheel and fork for every swivel angle, so a rotation sweep is not needed. The radius is conservative (estimated trail 28 mm + wheel radius 25 mm + 7 mm margin).
- **Driven wheels:** rotating envelope = wheel radius + 1.0 mm run-out, width + 1.0 mm bulge per side.
- **Rocker:** the beam and both castors are rotated through the full articulation range and past the stop (V13).
- **Tolerance allowance:** the required clearances below include allowance for print tolerance (+-0.3 mm), assembly error and bearing play; the castor-castor requirement is 5 mm.

## V05 static interference: 109 bounding-box-overlapping pairs evaluated with exact B-rep boolean; 0 clashes

- no clashes

## V06 minimum clearances: 31 clearance pairs meet their requirement

| Pair | Minimum distance | Requirement | Result |
|---|---|---|---|
| wheel_rot_L <-> motor_mount_L | 10.00 mm | >= 3.0 mm | OK |
| wheel_rot_R <-> motor_mount_R | 10.00 mm | >= 3.0 mm | OK |
| wheel_rot_L <-> chassis_plate | 31.34 mm | >= 3.0 mm | OK |
| wheel_rot_R <-> chassis_plate | 31.34 mm | >= 3.0 mm | OK |
| wheel_rot_L <-> enclosure_shell | 36.47 mm | >= 3.0 mm | OK |
| wheel_rot_R <-> enclosure_shell | 37.08 mm | >= 3.0 mm | OK |
| castor_swivel_L <-> castor_swivel_R | 10.00 mm | >= 5.0 mm | OK |
| castor_swivel_L <-> motor_mount_L | 41.12 mm | >= 3.0 mm | OK |
| castor_swivel_L <-> wheel_rot_L | 40.89 mm | >= 5.0 mm | OK |
| castor_swivel_R <-> wheel_rot_R | 40.89 mm | >= 5.0 mm | OK |
| castor_swivel_L <-> battery_guide_front | 60.42 mm | >= 3.0 mm | OK |
| castor_swivel_R <-> xt60_bracket | 25.01 mm | >= 3.0 mm | OK |
| castor_swivel_R <-> motor_mount_R | 41.12 mm | >= 3.0 mm | OK |
| castor_swivel_L <-> chassis_plate | 19.01 mm | >= 0.0 mm | OK |
| stereo_camera_bracket <-> enclosure_shell | 2.00 mm | >= 1.5 mm | OK |
| deck_plate <-> enclosure_shell | 1.00 mm | >= 0.3 mm | OK |
| top_cover <-> enclosure_shell | 0.00 mm | >= 0.0 mm | OK |
| top_cover <-> stereo_camera_bracket | 3.04 mm | >= 2.0 mm | OK |
| pi5 <-> top_cover | 20.40 mm | >= 10.0 mm | OK |
| adapter_rot_L <-> motor_mount_L | 1.00 mm | >= 0.5 mm | OK |
| adapter_rot_R <-> motor_mount_R | 1.00 mm | >= 0.5 mm | OK |
| motor_L <-> motor_mount_L | 0.01 mm | >= 0.0 mm | OK |
| battery <-> chassis_plate | 6.00 mm | >= 0.0 mm | OK |
| motor_env_L <-> motor_env_R | 4.00 mm | >= 2.0 mm | OK |
| motor_env_L <-> castor_swivel_L | 42.50 mm | >= 3.0 mm | OK |
| rocker_beam <-> chassis_plate | 6.00 mm | >= 6.0 mm | OK |
| rocker_beam <-> rocker_clevis | 0.50 mm | >= 0.4 mm | OK |
| rocker_beam <-> castor_swivel_L | 1.51 mm | >= 1.5 mm | OK |
| rocker_clevis <-> castor_swivel_L | 1.51 mm | >= 1.5 mm | OK |
| pivot_bolt <-> castor_swivel_L | 6.37 mm | >= 1.0 mm | OK |
| rocker_beam <-> motor_mount_L | 63.50 mm | >= 3.0 mm | OK |

## V13 rocker articulation: free to +-3.7 deg, hard stop on the chassis underside beyond

- roll -3.6 deg: free 
- roll -2.0 deg: free 
- roll +2.0 deg: free 
- roll +3.6 deg: free 
- roll +4.2 deg: contact with ['chassis_plate'] (expected: roll stop)

## V16 ground clearance: minimum 15.5 mm at motor_mount_L (castor/rocker region 74.5 mm)

- motor_mount_L              lowest point 15.5 mm above the floor
- motor_mount_R              lowest point 15.5 mm above the floor
- motor_L                    lowest point 21.0 mm above the floor
- motor_R                    lowest point 21.0 mm above the floor
- rocker_beam                lowest point 74.5 mm above the floor
- rocker_clevis              lowest point 74.5 mm above the floor
- pivot_bolt                 lowest point 75.2 mm above the floor
- chassis_plate              lowest point 92.0 mm above the floor
- battery_end_stop           lowest point 98.0 mm above the floor
- battery_guide_front        lowest point 98.0 mm above the floor
- Floor datum: drive-wheel rolling radius 32.5 mm (unloaded tyre; under load the clearance drops by the tyre deflection, ~1 mm estimated)
- Reference: 13 mm (1/2 in) is the largest accessible level change without a bevel; the robot's climbing limit is lower (V10), so clearance is not the limiting factor

See `output/drawings/system/ground_clearance_side_view.svg` for the dimensioned side view.

Limitations: structural deformation is not included in the clearance values (static sag of the chassis plate is < 0.3 mm, V14); cables are not modelled as solids - the cable-routing rules in `CABLE_ROUTING.md` keep them out of the wheel, castor and rocker volumes.
