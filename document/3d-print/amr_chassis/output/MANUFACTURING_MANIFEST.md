# Manufacturing release manifest (auto-generated, internal)

Units mm. Rev F: two processes. **FDM** = 3D printed: one STL per design in `output/cad/stl/`, already in print orientation (X / Y / Z = as printed, Z = build height). **LASER** = laser-cut acrylic: one DXF per design in `output/cad/dxf/` (X / Y = profile, Z = sheet thickness). This is the engineering record; the files for the workshops are in `print_submission/`.

| # | Part | Process | Kind | Qty | X | Y | Z | Material | Infill | Walls | Orientation / form | Supports | Readiness | Release gate | Open items |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | `chassis_plate` | LASER | production | 1 | 222.0 | 180.0 | 6.0 | cast acrylic (PMMA) 6 mm | - | - | flat sheet (2D profile, DXF) | - | **READY FOR CUTTING** | - |  |
| 2 | `deck_plate` | LASER | production | 1 | 212.0 | 172.0 | 3.0 | cast acrylic (PMMA) 3 mm | - | - | flat sheet (2D profile, DXF) | - | **READY FOR CUTTING** | - |  |
| 3 | `top_cover` | LASER | production | 1 | 222.0 | 180.0 | 3.0 | cast acrylic (PMMA) 3 mm | - | - | flat sheet (2D profile, DXF) | - | **READY FOR CUTTING** | - |  |
| 4 | `payload_plate` | LASER | production | 1 | 140.0 | 174.0 | 3.0 | cast acrylic (PMMA) 3 mm | - | - | flat sheet (2D profile, DXF) | - | **READY FOR CUTTING** | - |  |
| 5 | `panel_front` | LASER | production | 1 | 180.0 | 90.0 | 3.0 | cast acrylic (PMMA) 3 mm | - | - | flat sheet (2D profile, DXF) | - | **READY FOR CUTTING** | - |  |
| 6 | `panel_rear` | LASER | production | 1 | 180.0 | 90.0 | 3.0 | cast acrylic (PMMA) 3 mm | - | - | flat sheet (2D profile, DXF) | - | **READY FOR CUTTING** | - |  |
| 7 | `panel_left` | LASER | production | 1 | 216.0 | 90.0 | 3.0 | cast acrylic (PMMA) 3 mm | - | - | flat sheet (2D profile, DXF) | - | **READY FOR CUTTING** | - |  |
| 8 | `panel_right` | LASER | production | 1 | 216.0 | 90.0 | 3.0 | cast acrylic (PMMA) 3 mm | - | - | flat sheet (2D profile, DXF) | - | **READY FOR CUTTING** | - |  |
| 9 | `plate_llc` | LASER | production | 1 | 30.0 | 40.0 | 3.0 | cast acrylic (PMMA) 3 mm | - | - | flat sheet (2D profile, DXF) | - | **READY FOR CUTTING** | - |  |
| 10 | `plate_buck` | LASER | production | 1 | 50.0 | 36.0 | 3.0 | cast acrylic (PMMA) 3 mm | - | - | flat sheet (2D profile, DXF) | - | **READY FOR CUTTING** | - |  |
| 11 | `plate_ssd` | LASER | production | 1 | 49.0 | 120.0 | 3.0 | cast acrylic (PMMA) 3 mm | - | - | flat sheet (2D profile, DXF) | - | **READY FOR CUTTING** | - |  |
| 12 | `plate_esp32` | LASER | production | 1 | 62.0 | 35.0 | 3.0 | cast acrylic (PMMA) 3 mm | - | - | flat sheet (2D profile, DXF) | - | **READY FOR CUTTING** | - |  |
| 13 | `plate_imu` | LASER | production | 1 | 24.0 | 51.0 | 3.0 | cast acrylic (PMMA) 3 mm | - | - | flat sheet (2D profile, DXF) | - | **READY FOR CUTTING** | - |  |
| 14 | `uwb_adapter_plate` | LASER | production | 1 | 52.0 | 52.0 | 3.0 | cast acrylic (PMMA) 3 mm | - | - | flat sheet (2D profile, DXF) | - | **READY FOR CUTTING** | - |  |
| 15 | `motor_mount_L` | FDM | production | 1 | 48.0 | 74.0 | 37.5 | PETG | 50 % | 5 | Outer wall face (6-hole face) on bed | None | **READY FOR PRINT** | coupon C1 - WAIVED by owner |  |
| 16 | `motor_mount_R` | FDM | production | 1 | 48.0 | 74.0 | 37.5 | PETG | 50 % | 5 | Outer wall face (6-hole face) on bed | None | **READY FOR PRINT** | coupon C1 - WAIVED by owner |  |
| 17 | `rocker_beam` | FDM | production | 1 | 188.0 | 75.0 | 11.5 | PETG | 50 % | 5 | UPSIDE DOWN and turned 90 deg: castor-pad top faces (nut channels) on bed | None | **READY FOR PRINT** | - |  |
| 18 | `rocker_clevis` | FDM | production | 1 | 58.0 | 24.0 | 17.5 | PETG | 60 % | 5 | Mounting face on bed, lugs up | None | **READY FOR PRINT** | - |  |
| 19 | `stereo_camera_bracket` | FDM | production | 1 | 37.0 | 146.0 | 22.0 | PETG (PLA acceptable) | 50 % | 5 | Lens-side face on bed | None | **READY FOR PRINT** | - |  |
| 20 | `xt60_bracket` | FDM | production | 1 | 33.0 | 30.0 | 18.0 | PETG | 50 % | 5 | Outer panel face on bed | None | **READY FOR PRINT** | - |  |
| 21 | `battery_guide_rear` | FDM | production | 1 | 18.5 | 110.0 | 18.0 | PETG | 40 % | 4 | As installed: tabs and wall bottom on bed | None | **READY FOR PRINT** | - |  |
| 22 | `battery_guide_front` | FDM | production | 1 | 18.5 | 110.0 | 18.0 | PETG | 40 % | 4 | As installed: tabs and wall bottom on bed | None | **READY FOR PRINT** | - |  |
| 23 | `battery_end_stop` | FDM | production | 1 | 31.0 | 14.5 | 18.0 | PETG | 40 % | 4 | As installed: foot on bed | None | **READY FOR PRINT** | - |  |
| 24 | `cable_clip` | FDM | production | 6 | 28.0 | 10.0 | 10.0 | PLA or PETG | 20 % | 3 | As installed: base on bed | None | **READY FOR PRINT** | - |  |
| 25 | `pillar_1` | FDM | production | 1 | 10.0 | 12.0 | 42.0 | PETG | 60 % | 5 | Standing: either end on bed | None | **READY FOR PRINT** | - |  |
| 26 | `pillar_2` | FDM | production | 1 | 10.0 | 12.0 | 42.0 | PETG | 60 % | 5 | Standing: either end on bed | None | **READY FOR PRINT** | - |  |
| 27 | `pillar_3` | FDM | production | 1 | 10.0 | 12.0 | 42.0 | PETG | 60 % | 5 | Standing: either end on bed | None | **READY FOR PRINT** | - |  |
| 28 | `pillar_4` | FDM | production | 1 | 10.0 | 12.0 | 42.0 | PETG | 60 % | 5 | Standing: either end on bed | None | **READY FOR PRINT** | - |  |
| 29 | `mast_post_1` | FDM | production | 1 | 12.0 | 12.0 | 45.0 | PETG | 60 % | 5 | Standing: foot on bed | None | **READY FOR PRINT** | - |  |
| 30 | `mast_post_2` | FDM | production | 1 | 12.0 | 12.0 | 45.0 | PETG | 60 % | 5 | Standing: foot on bed | None | **READY FOR PRINT** | - |  |
| 31 | `mast_post_3` | FDM | production | 1 | 12.0 | 12.0 | 45.0 | PETG | 60 % | 5 | Standing: foot on bed | None | **READY FOR PRINT** | - |  |
| 32 | `mast_post_4` | FDM | production | 1 | 12.0 | 12.0 | 45.0 | PETG | 60 % | 5 | Standing: foot on bed | None | **READY FOR PRINT** | - |  |
| 33 | `payload_spacer_1` | FDM | production | 1 | 12.0 | 12.0 | 25.0 | PETG | 60 % | 5 | Standing: either end on bed | None | **READY FOR PRINT** | - |  |
| 34 | `payload_spacer_2` | FDM | production | 1 | 12.0 | 12.0 | 25.0 | PETG | 60 % | 5 | Standing: either end on bed | None | **READY FOR PRINT** | - |  |
| 35 | `payload_spacer_3` | FDM | production | 1 | 12.0 | 12.0 | 25.0 | PETG | 60 % | 5 | Standing: either end on bed | None | **READY FOR PRINT** | - |  |
| 36 | `payload_spacer_4` | FDM | production | 1 | 12.0 | 12.0 | 25.0 | PETG | 60 % | 5 | Standing: either end on bed | None | **READY FOR PRINT** | - |  |
| 37 | `corner_block_1` | FDM | production | 1 | 90.0 | 10.0 | 10.0 | PLA or PETG | 40 % | 4 | Lying on its side (face 'a' on bed) | None | **READY FOR PRINT** | - |  |
| 38 | `corner_block_2` | FDM | production | 1 | 10.0 | 90.0 | 10.0 | PLA or PETG | 40 % | 4 | Lying on its side (face 'a' on bed) | None | **READY FOR PRINT** | - |  |
| 39 | `corner_block_3` | FDM | production | 1 | 10.0 | 90.0 | 10.0 | PLA or PETG | 40 % | 4 | Lying on its side (face 'a' on bed) | None | **READY FOR PRINT** | - |  |
| 40 | `corner_block_4` | FDM | production | 1 | 90.0 | 10.0 | 10.0 | PLA or PETG | 40 % | 4 | Lying on its side (face 'a' on bed) | None | **READY FOR PRINT** | - |  |
| 41 | `castor_shim_1mm` | FDM | optional | 2 | 55.0 | 55.0 | 1.0 | PETG | 50 % | 3 | Flat | None | **READY FOR PRINT** | - |  |
| 42 | `castor_shim_2mm` | FDM | optional | 2 | 55.0 | 55.0 | 2.0 | PETG | 50 % | 3 | Flat | None | **READY FOR PRINT** | - |  |
| 43 | `castor_shim_3mm` | LASER | optional | 2 | 55.0 | 55.0 | 3.0 | cast acrylic (PMMA) 3 mm | - | - | flat sheet (2D profile, DXF) | - | **READY FOR CUTTING** | - |  |
| 44 | `castor_shim_6mm` | LASER | optional | 2 | 55.0 | 55.0 | 6.0 | cast acrylic (PMMA) 6 mm | - | - | flat sheet (2D profile, DXF) | - | **READY FOR CUTTING** | - |  |
| 45 | `C1_motor_face_coupon` | FDM | coupon | 1 | 48.0 | 42.5 | 13.5 | PETG | 20 % | 5 | 6-hole face on bed | None | **READY FOR FIT TEST** | - |  |
| 46 | `C2_castor_pattern_coupon` | FDM | coupon | 1 | 67.0 | 67.0 | 2.0 | PLA or PETG | 20 % | 3 | Flat | None | **READY FOR FIT TEST** | - |  |
| 47 | `C3_xt60_panel_coupon` | FDM | coupon | 1 | 40.0 | 24.0 | 4.0 | PLA or PETG | 20 % | 3 | Flat | None | **READY FOR FIT TEST** | - |  |
| 48 | `C5_camera_mount_coupon` | FDM | coupon | 1 | 29.0 | 30.0 | 7.0 | PLA or PETG | 20 % | 3 | Lens face on bed | None | **READY FOR FIT TEST** | - |  |
| 49 | `C6_fdm_tolerance_coupon` | FDM | coupon | 1 | 96.0 | 24.0 | 6.0 | PETG | 20 % | 3 | Flat | None | **READY FOR FIT TEST** | - |  |

Readiness classes: READY FOR PRINT / READY FOR CUTTING; READY FOR FIT TEST (coupons); BLOCKED - MEASUREMENT REQUIRED (a critical input is not yet verified on the real hardware, see `docs/MEASUREMENT_CHECKLIST.md`); BLOCKED - DESIGN REVISION REQUIRED (a geometry check failed). Release gate: the part may be sent only after the named fit-test coupon has passed on the real hardware (motor mounts: C1, waived by the owner 2026-12-02). Re-run `./run_pipeline.sh` after any change.

