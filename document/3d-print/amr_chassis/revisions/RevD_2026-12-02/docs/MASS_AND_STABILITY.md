# Mass distribution and stability assessment (auto-generated)

Result: **PASS** - m=2.94 kg, CG x=59.1 z=102.8 mm, CG at 61% of wheelbase, drive load 39%

Printed-part masses are estimated from the CAD volume with the print settings (walls x 0.45 mm + infill, density 1.25 g/cm3). Hardware masses carry the status of their source; a 180 g wiring/fastener allowance is included.

| Item | Mass (g) | X | Y | Z | Source / status |
|---|---|---|---|---|---|
| chassis_plate | 286.9 | 72 | 0 | 97 | CAD estimate |
| motor_mount_L | 69.5 | -0 | 84 | 64 | CAD estimate |
| motor_mount_R | 69.5 | -0 | -84 | 64 | CAD estimate |
| rocker_beam | 107.1 | 125 | 0 | 81 | CAD estimate |
| rocker_clevis | 12.2 | 122 | 0 | 87 | CAD estimate |
| deck_plate | 181.1 | 64 | 0 | 142 | CAD estimate |
| enclosure_shell | 234.6 | 69 | 3 | 144 | CAD estimate |
| top_cover | 148.2 | 69 | -0 | 189 | CAD estimate |
| stereo_camera_bracket | 42.8 | 170 | 0 | 158 | CAD estimate |
| payload_plate | 141.8 | 90 | 0 | 216 | CAD estimate |
| xt60_bracket | 7.7 | 54 | -84 | 108 | CAD estimate |
| battery_guide_rear | 10.2 | -27 | 12 | 105 | CAD estimate |
| battery_guide_front | 10.2 | 7 | 12 | 105 | CAD estimate |
| battery_end_stop | 3.8 | -10 | 76 | 105 | CAD estimate |
| plate_llc | 5.7 | 34 | 50 | 104 | CAD estimate |
| plate_buck | 8.4 | 114 | 58 | 104 | CAD estimate |
| plate_ssd | 21.6 | 18 | 12 | 151 | CAD estimate |
| plate_esp32 | 8.6 | 111 | -68 | 151 | CAD estimate |
| plate_imu | 5.0 | -20 | -0 | 150 | CAD estimate |
| uwb_adapter_plate | 9.8 | 60 | 40 | 227 | CAD estimate |
| cable_clip | 1.2 | 90 | -80 | 103 | CAD estimate |
| mast_post_1 | 5.7 | 48 | 81 | 165 | CAD estimate |
| mast_post_2 | 5.7 | 150 | 81 | 165 | CAD estimate |
| mast_post_3 | 5.7 | 30 | -81 | 165 | CAD estimate |
| mast_post_4 | 5.7 | 150 | -81 | 165 | CAD estimate |
| motor_L | 205.0 | 0 | 57 | 39 | MFR (DFRobot) |
| adapter_L | 9.1 | 0 | 116 | 33 | MFR (pololu specs) |
| wheel_L | 35.0 | -0 | 121 | 33 | UNVERIFIED (estimate) |
| m4_head_L | 2.0 | 0 | 136 | 32 | allowance (estimate) |
| castor_L | 202.0 | 107 | 65 | 40 | USER (catalogue) |
| motor_R | 205.0 | 0 | -57 | 39 | MFR (DFRobot) |
| adapter_R | 9.1 | 0 | -116 | 33 | MFR (pololu specs) |
| wheel_R | 35.0 | -0 | -121 | 33 | UNVERIFIED (estimate) |
| m4_head_R | 2.0 | 0 | -136 | 32 | allowance (estimate) |
| castor_R | 202.0 | 107 | -65 | 40 | USER (catalogue) |
| battery | 169.0 | -10 | 20 | 116 | DIST (Pimoroni) |
| mdd10a | 50.4 | 103 | 0 | 115 | USER (-) |
| pi5 | 71.0 | 86 | 7 | 157 | UNVERIFIED (Pi 5 8 GB) |
| camera_0 | 4.0 | 170 | 60 | 166 | allowance (estimate) |
| camera_1 | 4.0 | 170 | -60 | 166 | allowance (estimate) |
| llc_env | 3.0 | 35 | 50 | 120 | UNVERIFIED (-) |
| buck_env | 10.0 | 115 | 58 | 114 | UNVERIFIED (-) |
| fuse_env | 25.0 | 126 | -59 | 113 | UNVERIFIED (-) |
| ssd_env | 60.0 | 19 | 12 | 166 | UNVERIFIED (SSD + enclosure estimate) |
| esp32_env | 10.0 | 111 | -68 | 166 | UNVERIFIED (-) |
| imu_env | 1.0 | -20 | 0 | 163 | MFR (-) |
| xt60 | 4.0 | 54 | -84 | 114 | UNVERIFIED (-) |
| uwb_env | 20.0 | 60 | 40 | 242 | UNVERIFIED (-) |
| pivot_bolt | 12.0 | 126 | -0 | 80 | allowance (estimate) |
| wiring+fasteners allowance | 180.0 | 60 | 0 | 105 | allowance (estimate) |

## Loads, tipping, traction, payload

- Total mass 2938 g (printed 1408 g, hardware 1530 g incl. 180 g wiring/fastener allowance)
- Centre of gravity: x=59.1 (ahead of drive axle), y=1.8, z=102.8 mm above floor
- [forward] castor contact x=97: drive wheels carry 39 % (11.2 N), castors 61 % (17.6 N)
- [reverse] castor contact x=153: drive wheels carry 61 % (17.7 N), castors 39 % (11.1 N)
- CG at 61 % of the drive-axle -> castor-contact distance. Rigid 4-point support would need < 45-50 % to keep both drive wheels loaded on a twisted floor -> NOT MET
- Castor rocker fitted: support is statically determinate (2 drive wheels + rocker pivot) -> both drive wheels stay loaded for any CG position; rocker absorbs +-8.3 mm floor twist between castors (roll stop 3.7 deg)
- Lateral stability inside the roll stop (triangle wheel-wheel-pivot): CG 28.4 mm from tipping line -> 15.5 deg; beyond the roll stop the 4-point polygon applies
- Tip-back (wheelie) needs a > g*x/z = 5.64 m/s2; traction limit mu*Nd/m = 2.68 m/s2 -> cannot tip (slips first)
- Pitch-forward under braking needs a > 3.61 m/s2 (castors ahead of CG) -> no nose-dive
- Static tip-back angle (facing uphill) = 29.9 deg (8 deg ramp requirement) OK
- Descending 8 deg nose-down: drive load 6.9 N; traction 4.8 N vs required 4.0 N OK
- Climbing 8 deg: torque per motor 0.08 N.m (rated 1.18 N.m) ; traction 10.8 N vs 4.9 N OK
- Lateral tip angle (narrowest side of support trapezoid) = 35.6 deg
- No-load speed 0.282 m/s at 12 V, 0.261 m/s at 11.1 V nominal (target 0.25 m/s) -> OK
- Step  5 mm, castors leading: push force 13.2 N vs drive traction 7.9 N -> NOT CLIMBABLE
- Step 10 mm, castors leading: push force 23.4 N vs drive traction 7.9 N -> NOT CLIMBABLE
- Step 15 mm, castors leading: push force 40.3 N vs drive traction 7.9 N -> NOT CLIMBABLE
- Driven wheel leading (reverse) self-climb limit h <= R(1-1/sqrt(1+mu^2)) = 5.9 mm
- Payload 0.2 kg on the top plate (CG z=280): total 3.14 kg, CG x=61.1 z=114.1; tip-back 28.2, forward 17.5, lateral 32.5 deg; drive load 37 % -> OK (>= 15 deg)
- Payload 0.4 kg on the top plate (CG z=280): total 3.34 kg, CG x=62.8 z=124.0; tip-back 26.9, forward 15.4, lateral 30.1 deg; drive load 35 % -> OK (>= 15 deg)
- Payload 1.0 kg on the top plate (CG z=280): total 3.94 kg, CG x=67.0 z=147.8; tip-back 24.4, forward 11.5, lateral 25.4 deg; drive load 31 % -> below 15 deg - not allowed
- Allowable payload on the top plate (CG 60 mm above the plate centre, every static tip angle >= 15 deg): 0.45 kg (design value 0.40 kg). Mount heavy payloads towards the rear of the plate (x < 60) to raise this.

Assumptions: rubber on a sealed lab floor mu = 0.7 (conservative); static stability criterion: every static tip angle >= 15 deg (about twice the 8 deg design ramp). Future payloads are evaluated at the payload-plate centre, 60 mm above the plate. Heavy future components belong on the chassis level (CH-X1) or at the rear of the payload plate.
