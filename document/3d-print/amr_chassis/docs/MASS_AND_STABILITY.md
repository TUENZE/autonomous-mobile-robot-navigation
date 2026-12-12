# Mass distribution and stability assessment (auto-generated)

Result: **PASS** - m=2.89 kg, CG x=59.8 z=101.7 mm, CG at 62% of wheelbase, drive load 38%

Printed-part masses are estimated from the CAD volume with the print settings (walls x 0.45 mm + infill, density 1.25 g/cm3); laser-cut acrylic parts are solid (1.19 g/cm3, typical cast PMMA). Hardware masses carry the status of their source; a 180 g wiring / fastener / standoff allowance is included.

| Item | Mass (g) | X | Y | Z | Source / status |
|---|---|---|---|---|---|
| chassis_plate | 279.8 | 70 | 0 | 98 | CAD estimate |
| deck_plate | 121.7 | 68 | -0 | 145 | CAD estimate |
| top_cover | 138.6 | 69 | -0 | 192 | CAD estimate |
| payload_plate | 82.9 | 90 | 0 | 220 | CAD estimate |
| panel_front | 56.3 | 180 | 0 | 145 | CAD estimate |
| panel_rear | 57.7 | -40 | 0 | 146 | CAD estimate |
| panel_left | 64.3 | 67 | 88 | 147 | CAD estimate |
| panel_right | 55.3 | 76 | -88 | 151 | CAD estimate |
| plate_llc | 4.0 | 39 | 50 | 109 | CAD estimate |
| plate_buck | 6.1 | 115 | 58 | 108 | CAD estimate |
| plate_ssd | 19.5 | 19 | 12 | 154 | CAD estimate |
| plate_esp32 | 7.2 | 111 | -68 | 153 | CAD estimate |
| plate_imu | 3.8 | -20 | -0 | 154 | CAD estimate |
| uwb_adapter_plate | 8.4 | 60 | 40 | 229 | CAD estimate |
| motor_mount_L | 69.8 | 0 | 84 | 67 | CAD estimate |
| motor_mount_R | 69.8 | -0 | -84 | 67 | CAD estimate |
| rocker_beam | 107.1 | 125 | -0 | 84 | CAD estimate |
| rocker_clevis | 12.2 | 122 | 0 | 90 | CAD estimate |
| stereo_camera_bracket | 42.8 | 170 | 0 | 160 | CAD estimate |
| xt60_bracket | 7.7 | 54 | -84 | 111 | CAD estimate |
| battery_guide_rear | 10.2 | -27 | 12 | 108 | CAD estimate |
| battery_guide_front | 10.2 | 7 | 12 | 108 | CAD estimate |
| battery_end_stop | 3.8 | -11 | 76 | 108 | CAD estimate |
| cable_clip | 1.2 | 90 | -80 | 106 | CAD estimate |
| pillar_1 | 5.2 | 48 | 81 | 122 | CAD estimate |
| pillar_2 | 5.2 | 150 | 81 | 122 | CAD estimate |
| pillar_3 | 5.2 | 30 | -81 | 122 | CAD estimate |
| pillar_4 | 5.2 | 150 | -81 | 122 | CAD estimate |
| mast_post_1 | 5.7 | 48 | 81 | 168 | CAD estimate |
| mast_post_2 | 5.7 | 150 | 81 | 168 | CAD estimate |
| mast_post_3 | 5.7 | 30 | -81 | 168 | CAD estimate |
| mast_post_4 | 5.7 | 150 | -81 | 168 | CAD estimate |
| payload_spacer_1 | 3.3 | 48 | 81 | 206 | CAD estimate |
| payload_spacer_2 | 3.3 | 150 | 81 | 207 | CAD estimate |
| payload_spacer_3 | 3.3 | 30 | -81 | 206 | CAD estimate |
| payload_spacer_4 | 3.3 | 150 | -81 | 206 | CAD estimate |
| corner_block_1 | 10.0 | 173 | 82 | 146 | CAD estimate |
| corner_block_2 | 10.0 | 173 | -82 | 146 | CAD estimate |
| corner_block_3 | 10.0 | -33 | 82 | 146 | CAD estimate |
| corner_block_4 | 10.0 | -33 | -82 | 146 | CAD estimate |
| motor_L | 205.0 | 0 | 57 | 39 | MFR (DFRobot) |
| adapter_L | 9.1 | 0 | 118 | 33 | MFR (pololu specs) |
| wheel_L | 35.0 | -0 | 124 | 33 | UNVERIFIED (estimate) |
| m4_head_L | 2.0 | 0 | 138 | 32 | allowance (estimate) |
| castor_L | 202.0 | 110 | 65 | 39 | USER (owner, Penn Elcom product page (page not reachable from the design workstation)) |
| castor_shims_L | 9.2 | 125 | 65 | 78 | USER (owner, Penn Elcom product page (page not reachable from the design workstation)) |
| motor_R | 205.0 | 0 | -57 | 39 | MFR (DFRobot) |
| adapter_R | 9.1 | 0 | -118 | 33 | MFR (pololu specs) |
| wheel_R | 35.0 | -0 | -124 | 33 | UNVERIFIED (estimate) |
| m4_head_R | 2.0 | 0 | -138 | 32 | allowance (estimate) |
| castor_R | 202.0 | 110 | -65 | 39 | USER (owner, Penn Elcom product page (page not reachable from the design workstation)) |
| castor_shims_R | 9.2 | 125 | -65 | 78 | USER (owner, Penn Elcom product page (page not reachable from the design workstation)) |
| battery | 169.0 | -10 | 20 | 118 | DIST (Pimoroni) |
| mdd10a | 50.4 | 103 | 0 | 118 | USER (-) |
| pi5 | 71.0 | 86 | 7 | 159 | UNVERIFIED (Pi 5 8 GB) |
| camera_0 | 4.0 | 170 | 60 | 168 | allowance (estimate) |
| camera_1 | 4.0 | 170 | -60 | 168 | allowance (estimate) |
| llc_env | 3.0 | 39 | 50 | 122 | UNVERIFIED (-) |
| buck_env | 10.0 | 115 | 58 | 118 | UNVERIFIED (-) |
| fuse_env | 25.0 | 126 | -59 | 116 | UNVERIFIED (-) |
| ssd_env | 60.0 | 19 | 12 | 168 | UNVERIFIED (SSD + enclosure estimate) |
| esp32_env | 10.0 | 111 | -68 | 168 | UNVERIFIED (-) |
| imu_env | 1.0 | -20 | 0 | 165 | MFR (-) |
| xt60 | 4.0 | 54 | -84 | 117 | UNVERIFIED (-) |
| uwb_env | 20.0 | 60 | 40 | 244 | UNVERIFIED (-) |
| pivot_bolt | 12.0 | 126 | -0 | 83 | allowance (estimate) |
| wiring+fasteners allowance | 180.0 | 60 | 0 | 105 | allowance (estimate) |

## Loads, tipping, traction, payload

- Total mass 2885 g (laser-cut acrylic 906 g, printed 432 g, hardware 1548 g incl. 180 g wiring/fastener/standoff allowance)
- Centre of gravity: x=59.8 (ahead of drive axle), y=1.7, z=101.7 mm above floor
- [forward] castor contact x=97: drive wheels carry 38 % (10.9 N), castors 62 % (17.4 N)
- [reverse] castor contact x=148: drive wheels carry 59 % (16.8 N), castors 41 % (11.5 N)
- CG at 62 % of the drive-axle -> castor-contact distance. Rigid 4-point support would need < 45-50 % to keep both drive wheels loaded on a twisted floor -> NOT MET
- Castor rocker fitted: support is statically determinate (2 drive wheels + rocker pivot) -> both drive wheels stay loaded for any CG position; rocker absorbs +-8.3 mm floor twist between castors (roll stop 3.7 deg)
- Lateral stability inside the roll stop (triangle wheel-wheel-pivot): CG 28.2 mm from tipping line -> 15.5 deg; beyond the roll stop the 4-point polygon applies
- Tip-back (wheelie) needs a > g*x/z = 5.77 m/s2; traction limit mu*Nd/m = 2.63 m/s2 -> cannot tip (slips first)
- Pitch-forward under braking needs a > 3.59 m/s2 (castors ahead of CG) -> no nose-dive
- Static tip-back angle (facing uphill) = 30.4 deg (8 deg ramp requirement) OK
- Descending 8 deg nose-down: drive load 6.6 N; traction 4.6 N vs required 3.9 N OK
- Climbing 8 deg: torque per motor 0.08 N.m (rated 1.18 N.m) ; traction 10.4 N vs 4.8 N OK
- Lateral tip angle (narrowest side of support trapezoid) = 35.8 deg
- No-load speed 0.282 m/s at 12 V, 0.261 m/s at 11.1 V nominal (target 0.25 m/s) -> OK
- Step  5 mm, castors leading: push force 13.1 N vs drive traction 7.6 N -> NOT CLIMBABLE
- Step 10 mm, castors leading: push force 23.3 N vs drive traction 7.6 N -> NOT CLIMBABLE
- Step 15 mm, castors leading: push force 40.0 N vs drive traction 7.6 N -> NOT CLIMBABLE
- Driven wheel leading (reverse) self-climb limit h <= R(1-1/sqrt(1+mu^2)) = 5.9 mm
- Payload 0.20 kg on the top plate (CG z=282): total 3.09 kg, CG x=61.7 z=113.4; tip-back 28.6, forward 17.3, lateral 32.6 deg; drive load 36 % -> OK (>= 15 deg)
- Payload 0.35 kg on the top plate (CG z=282): total 3.24 kg, CG x=63.1 z=121.2; tip-back 27.5, forward 15.6, lateral 30.7 deg; drive load 35 % -> OK (>= 15 deg)
- Payload 1.00 kg on the top plate (CG z=282): total 3.89 kg, CG x=67.6 z=148.1; tip-back 24.5, forward 11.2, lateral 25.2 deg; drive load 30 % -> below 15 deg - not allowed
- Allowable payload on the top plate (CG 60 mm above the plate centre, every static tip angle >= 15 deg, conservative castor trail 28.0 mm): 0.42 kg (design value 0.35 kg). With the drawing-derived trail 22.5 mm it would be 0.71 kg - not adopted until the castor is measured. Mount heavy payloads towards the rear of the plate (x < 60) to raise this.

Assumptions: rubber on a sealed lab floor mu = 0.7 (conservative); static stability criterion: every static tip angle >= 15 deg (about twice the 8 deg design ramp). Future payloads are evaluated at the payload-plate centre, 60 mm above the plate. Heavy future components belong on the chassis level (CH-X1) or at the rear of the payload plate.
