# Mass distribution and stability assessment (auto-generated)

Result: **PASS** - m=2.95 kg, CG x=59.9 z=104.5 mm, CG at 62% of wheelbase, drive load 38%

Printed-part masses are estimated from the CAD volume with the print settings (walls x 0.45 mm + infill, density 1.25 g/cm3). Hardware masses carry the status of their source; a 180 g wiring/fastener allowance is included.

| Item | Mass (g) | X | Y | Z | Source / status |
|---|---|---|---|---|---|
| chassis_plate | 286.9 | 72 | 0 | 100 | CAD estimate |
| motor_mount_L | 69.8 | 0 | 84 | 67 | CAD estimate |
| motor_mount_R | 69.8 | -0 | -84 | 67 | CAD estimate |
| rocker_beam | 107.1 | 125 | -0 | 84 | CAD estimate |
| rocker_clevis | 12.2 | 122 | 0 | 90 | CAD estimate |
| deck_plate | 181.1 | 64 | 0 | 145 | CAD estimate |
| enclosure_shell | 234.9 | 70 | 3 | 147 | CAD estimate |
| top_cover | 148.2 | 69 | -0 | 192 | CAD estimate |
| stereo_camera_bracket | 42.8 | 170 | 0 | 161 | CAD estimate |
| payload_plate | 141.8 | 90 | 0 | 219 | CAD estimate |
| xt60_bracket | 7.7 | 54 | -84 | 111 | CAD estimate |
| battery_guide_rear | 10.2 | -27 | 12 | 108 | CAD estimate |
| battery_guide_front | 10.2 | 7 | 12 | 108 | CAD estimate |
| battery_end_stop | 3.8 | -10 | 76 | 108 | CAD estimate |
| plate_llc | 5.7 | 34 | 50 | 107 | CAD estimate |
| plate_buck | 8.4 | 114 | 58 | 107 | CAD estimate |
| plate_ssd | 21.6 | 18 | 12 | 154 | CAD estimate |
| plate_esp32 | 8.6 | 111 | -68 | 154 | CAD estimate |
| plate_imu | 5.0 | -20 | -0 | 153 | CAD estimate |
| uwb_adapter_plate | 9.8 | 60 | 40 | 230 | CAD estimate |
| cable_clip | 1.2 | 90 | -80 | 106 | CAD estimate |
| mast_post_1 | 5.7 | 48 | 81 | 168 | CAD estimate |
| mast_post_2 | 5.7 | 150 | 81 | 168 | CAD estimate |
| mast_post_3 | 5.7 | 30 | -81 | 168 | CAD estimate |
| mast_post_4 | 5.7 | 150 | -81 | 168 | CAD estimate |
| motor_L | 205.0 | 0 | 57 | 39 | MFR (DFRobot) |
| adapter_L | 9.1 | 0 | 118 | 33 | MFR (pololu specs) |
| wheel_L | 35.0 | -0 | 124 | 33 | UNVERIFIED (estimate) |
| m4_head_L | 2.0 | 0 | 138 | 32 | allowance (estimate) |
| castor_L | 202.0 | 110 | 65 | 39 | USER (owner, Penn Elcom product page (page not reachable from the design workstation)) |
| castor_shims_L | 6.9 | 125 | 65 | 78 | USER (owner, Penn Elcom product page (page not reachable from the design workstation)) |
| motor_R | 205.0 | 0 | -57 | 39 | MFR (DFRobot) |
| adapter_R | 9.1 | 0 | -118 | 33 | MFR (pololu specs) |
| wheel_R | 35.0 | -0 | -124 | 33 | UNVERIFIED (estimate) |
| m4_head_R | 2.0 | 0 | -138 | 32 | allowance (estimate) |
| castor_R | 202.0 | 110 | -65 | 39 | USER (owner, Penn Elcom product page (page not reachable from the design workstation)) |
| castor_shims_R | 6.9 | 125 | -65 | 78 | USER (owner, Penn Elcom product page (page not reachable from the design workstation)) |
| battery | 169.0 | -10 | 20 | 118 | DIST (Pimoroni) |
| mdd10a | 50.4 | 103 | 0 | 118 | USER (-) |
| pi5 | 71.0 | 86 | 7 | 160 | UNVERIFIED (Pi 5 8 GB) |
| camera_0 | 4.0 | 170 | 60 | 169 | allowance (estimate) |
| camera_1 | 4.0 | 170 | -60 | 169 | allowance (estimate) |
| llc_env | 3.0 | 35 | 50 | 122 | UNVERIFIED (-) |
| buck_env | 10.0 | 115 | 58 | 118 | UNVERIFIED (-) |
| fuse_env | 25.0 | 126 | -59 | 116 | UNVERIFIED (-) |
| ssd_env | 60.0 | 19 | 12 | 168 | UNVERIFIED (SSD + enclosure estimate) |
| esp32_env | 10.0 | 111 | -68 | 169 | UNVERIFIED (-) |
| imu_env | 1.0 | -20 | 0 | 166 | MFR (-) |
| xt60 | 4.0 | 54 | -84 | 117 | UNVERIFIED (-) |
| uwb_env | 20.0 | 60 | 40 | 244 | UNVERIFIED (-) |
| pivot_bolt | 12.0 | 126 | -0 | 83 | allowance (estimate) |
| wiring+fasteners allowance | 180.0 | 60 | 0 | 105 | allowance (estimate) |

## Loads, tipping, traction, payload

- Total mass 2953 g (printed 1409 g, hardware 1543 g incl. 180 g wiring/fastener allowance)
- Centre of gravity: x=59.9 (ahead of drive axle), y=1.7, z=104.5 mm above floor
- [forward] castor contact x=97: drive wheels carry 38 % (11.1 N), castors 62 % (17.9 N)
- [reverse] castor contact x=148: drive wheels carry 59 % (17.2 N), castors 41 % (11.8 N)
- CG at 62 % of the drive-axle -> castor-contact distance. Rigid 4-point support would need < 45-50 % to keep both drive wheels loaded on a twisted floor -> NOT MET
- Castor rocker fitted: support is statically determinate (2 drive wheels + rocker pivot) -> both drive wheels stay loaded for any CG position; rocker absorbs +-8.3 mm floor twist between castors (roll stop 3.7 deg)
- Lateral stability inside the roll stop (triangle wheel-wheel-pivot): CG 28.1 mm from tipping line -> 15.1 deg; beyond the roll stop the 4-point polygon applies
- Tip-back (wheelie) needs a > g*x/z = 5.62 m/s2; traction limit mu*Nd/m = 2.63 m/s2 -> cannot tip (slips first)
- Pitch-forward under braking needs a > 3.48 m/s2 (castors ahead of CG) -> no nose-dive
- Static tip-back angle (facing uphill) = 29.8 deg (8 deg ramp requirement) OK
- Descending 8 deg nose-down: drive load 6.6 N; traction 4.6 N vs required 4.0 N OK
- Climbing 8 deg: torque per motor 0.08 N.m (rated 1.18 N.m) ; traction 10.7 N vs 4.9 N OK
- Lateral tip angle (narrowest side of support trapezoid) = 35.1 deg
- No-load speed 0.282 m/s at 12 V, 0.261 m/s at 11.1 V nominal (target 0.25 m/s) -> OK
- Step  5 mm, castors leading: push force 13.4 N vs drive traction 7.8 N -> NOT CLIMBABLE
- Step 10 mm, castors leading: push force 23.8 N vs drive traction 7.8 N -> NOT CLIMBABLE
- Step 15 mm, castors leading: push force 41.0 N vs drive traction 7.8 N -> NOT CLIMBABLE
- Driven wheel leading (reverse) self-climb limit h <= R(1-1/sqrt(1+mu^2)) = 5.9 mm
- Payload 0.20 kg on the top plate (CG z=283): total 3.15 kg, CG x=61.8 z=115.8; tip-back 28.1, forward 16.9, lateral 32.0 deg; drive load 36 % -> OK (>= 15 deg)
- Payload 0.35 kg on the top plate (CG z=283): total 3.30 kg, CG x=63.1 z=123.4; tip-back 27.1, forward 15.4, lateral 30.2 deg; drive load 35 % -> OK (>= 15 deg)
- Payload 1.00 kg on the top plate (CG z=283): total 3.95 kg, CG x=67.5 z=149.6; tip-back 24.3, forward 11.2, lateral 25.0 deg; drive load 30 % -> below 15 deg - not allowed
- Allowable payload on the top plate (CG 60 mm above the plate centre, every static tip angle >= 15 deg, conservative castor trail 28.0 mm): 0.39 kg (design value 0.35 kg). With the drawing-derived trail 22.5 mm it would be 0.68 kg - not adopted until the castor is measured. Mount heavy payloads towards the rear of the plate (x < 60) to raise this.

Assumptions: rubber on a sealed lab floor mu = 0.7 (conservative); static stability criterion: every static tip angle >= 15 deg (about twice the 8 deg design ramp). Future payloads are evaluated at the payload-plate centre, 60 mm above the plate. Heavy future components belong on the chassis level (CH-X1) or at the rear of the payload plate.
