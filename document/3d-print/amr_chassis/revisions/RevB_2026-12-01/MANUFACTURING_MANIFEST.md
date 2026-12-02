# Manufacturing release manifest (auto-generated, internal)

Units mm. One STL per design in `output/cad/stl/`, already in print orientation (Z = build height). This is the engineering record; the files to e-mail to the workshop are in `print_submission/`.

| # | Part | Kind | Qty | X | Y | Z | Material | Infill | Orientation (already applied) | Supports | Release status |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | `chassis_plate` | production | 1 | 222.0 | 180.0 | 46.0 | PETG (PLA+ acceptable) | 35 % | Underside on bed, pillars up | None | HOLD - verify: mdd10a.hole_px (MFR-APPROX); mdd10a.hole_py (MFR-APPROX) |
| 2 | `motor_mount_L` | production | 1 | 48.0 | 83.5 | 37.5 | PETG | 50 % | Outer wall face (6-hole face) on bed | None | HOLD - verify: motor.shaft_concentric (UNVERIFIED) |
| 3 | `motor_mount_R` | production | 1 | 48.0 | 83.5 | 37.5 | PETG | 50 % | Outer wall face (6-hole face) on bed | None | HOLD - verify: motor.shaft_concentric (UNVERIFIED) |
| 4 | `rocker_beam` | production | 1 | 75.0 | 175.0 | 11.5 | PETG | 50 % | UPSIDE DOWN: castor-pad top faces (nut pockets) on bed | None | HOLD - verify: castor.hole_pitch (UNVERIFIED); castor.rivet_d (UNVERIFIED); castor.swivel_r (PROVISIONAL) |
| 5 | `rocker_clevis` | production | 1 | 58.0 | 24.0 | 17.5 | PETG | 60 % | Mounting face on bed, lugs up | None | RELEASED for print |
| 6 | `deck_plate` | production | 1 | 212.0 | 172.0 | 12.0 | PLA or PETG | 20 % | Underside on bed, standoffs up | None | RELEASED for print |
| 7 | `enclosure_shell` | production | 1 | 222.0 | 180.0 | 90.0 | PLA or PETG | 20 % | UPSIDE DOWN: top rim on bed | None | RELEASED for print |
| 8 | `top_cover` | production | 1 | 222.0 | 180.0 | 7.0 | PLA or PETG | 20 % | Outer (top) face on bed, skirt up | None | HOLD - verify: estop.mushroom_d (PROVISIONAL); estop.purchased (not purchased) |
| 9 | `stereo_camera_bracket` | production | 1 | 37.0 | 150.0 | 21.0 | PETG (PLA acceptable) | 50 % | Lens-side face on bed | None | RELEASED for print |
| 10 | `estop_tower` | production | 1 | 40.0 | 40.0 | 47.0 | PLA or PETG | 20 % | Top (button) face on bed | None | HOLD - verify: estop.hole_d (PROVISIONAL); estop.body_depth (PROVISIONAL); estop.purchased (not purchased) |
| 11 | `uwb_riser` | production | 1 | 70.0 | 60.0 | 30.0 | PLA or PETG | 20 % | Platform top face on bed, legs up | None | RELEASED for print |
| 12 | `xt60_bracket` | production | 1 | 33.0 | 30.0 | 18.0 | PETG | 50 % | Outer panel face on bed | None | HOLD - verify: xt60.hole_pitch (UNVERIFIED); xt60.cutout (UNVERIFIED) |
| 13 | `plate_llc` | production | 1 | 30.0 | 40.0 | 9.0 | PLA or PETG | 20 % | Top face on bed, feet up | None | RELEASED for print |
| 14 | `plate_buck` | production | 1 | 50.0 | 36.0 | 9.0 | PETG | 20 % | Top face on bed, feet up | None | RELEASED for print |
| 15 | `plate_ssd` | production | 1 | 45.0 | 120.0 | 9.0 | PLA or PETG | 20 % | Top face on bed, feet up | None | RELEASED for print |
| 16 | `plate_esp32` | production | 1 | 65.0 | 35.0 | 9.0 | PLA or PETG | 20 % | Top face on bed, feet up | None | RELEASED for print |
| 17 | `plate_imu` | production | 1 | 30.0 | 35.0 | 9.0 | PLA or PETG | 20 % | Top face on bed, feet up | None | RELEASED for print |
| 18 | `castor_pad_shim_1mm` | optional | 4 | 55.0 | 55.0 | 1.0 | PETG | 20 % | Flat | None | HOLD - verify: castor.hole_pitch (UNVERIFIED) |
| 19 | `C1_motor_face_coupon` | coupon | 1 | 44.0 | 44.0 | 13.5 | PETG | 20 % | 6-hole face on bed | None | RELEASED for print |
| 20 | `C2_castor_pattern_coupon` | coupon | 1 | 67.0 | 67.0 | 2.0 | PLA or PETG | 20 % | Flat | None | RELEASED for print |
| 21 | `C3_xt60_panel_coupon` | coupon | 1 | 40.0 | 24.0 | 3.0 | PLA or PETG | 20 % | Flat | None | RELEASED for print |
| 22 | `C4_mdd10a_standoff_coupon` | coupon | 1 | 86.7 | 63.9 | 11.0 | PLA or PETG | 20 % | Frame on bed | None | RELEASED for print |
| 23 | `C5_camera_mount_coupon` | coupon | 1 | 29.0 | 32.0 | 7.0 | PLA or PETG | 20 % | Lens face on bed | None | RELEASED for print |
| 24 | `C6_fdm_tolerance_coupon` | coupon | 1 | 96.0 | 24.0 | 6.0 | PETG | 20 % | Flat | None | RELEASED for print |

HOLD = a dimension this part depends on is not yet verified against the real hardware. Clear it with `docs/MEASUREMENT_CHECKLIST.md`, then re-run `./run_pipeline.sh`.

