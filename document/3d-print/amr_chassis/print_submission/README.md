# Workshop submission (auto-generated, do not edit)

Generated 11 December 2026 from design Rev F by `run_pipeline.sh`. Re-run the pipeline after any change in `src/params.py`; folders that have already been sent are never rebuilt: the pipeline only proves that the design still produces exactly those files (V20 and the package check).

Rev F follows the 3D-print technician's reply (2026-12-02): the flat plates are laser-cut from acrylic and only the 3D parts are printed. **Two packages, two technicians:**

| Folder | Send to | Contents | Status |
|---|---|---|---|
| `AMR_RevF_3D_print/` | 3D-print technician (Alex Ottway) | 35 STL + `AMR_RevF_3D_print_job_sheet.pdf` | **sent - identical to this build** |
| `AMR_RevF_laser_cut/` | laser-cutting technician (Adam Woodruff, electronics workshop) | 2 sheet-layout DXF + `AMR_RevF_laser_job_sheet.pdf` (+ `single_part_files_same_pieces/`: 18 single-piece DXF) | **sent 2026-12-03 - every DXF identical to this build** |

Both jobs have been sent; nothing to send. Status 2026-12-08: the laser technician cuts the 6 mm parts (chassis plate + 2 shims) from workshop stock; the 3 mm sheet comes with the workshop's bulk Tilgear order (agreed with Mark Birkin). The all-6 mm Rev G files e-mailed on 2026-12-08 are **not** to be cut (`revisions/RevG_2026-12-08/`).

Attachment size: about 2.1 MB of STL files plus the PDF.

## Laser-cut parts (acrylic)

| ID | Part | Sheet | Size (mm) | Qty | Readiness |
|---|---|---|---|---|---|
| L01 | `chassis_plate` | 6 mm | 222.0 x 180.0 | 1 | READY FOR CUTTING |
| L02 | `castor_shim_6mm` | 6 mm | 55.0 x 55.0 | 2 | READY FOR CUTTING |
| L03 | `top_cover` | 3 mm | 222.0 x 180.0 | 1 | READY FOR CUTTING |
| L04 | `deck_plate` | 3 mm | 212.0 x 172.0 | 1 | READY FOR CUTTING |
| L05 | `payload_plate` | 3 mm | 140.0 x 174.0 | 1 | READY FOR CUTTING |
| L06 | `panel_left` | 3 mm | 216.0 x 90.0 | 1 | READY FOR CUTTING |
| L07 | `panel_right` | 3 mm | 216.0 x 90.0 | 1 | READY FOR CUTTING |
| L08 | `panel_front` | 3 mm | 180.0 x 90.0 | 1 | READY FOR CUTTING |
| L09 | `panel_rear` | 3 mm | 180.0 x 90.0 | 1 | READY FOR CUTTING |
| L10 | `plate_ssd` | 3 mm | 49.0 x 120.0 | 1 | READY FOR CUTTING |
| L11 | `uwb_adapter_plate` | 3 mm | 52.0 x 52.0 | 1 | READY FOR CUTTING |
| L12 | `plate_esp32` | 3 mm | 62.0 x 35.0 | 1 | READY FOR CUTTING |
| L13 | `plate_buck` | 3 mm | 50.0 x 36.0 | 1 | READY FOR CUTTING |
| L14 | `plate_imu` | 3 mm | 24.0 x 51.0 | 1 | READY FOR CUTTING |
| L15 | `plate_llc` | 3 mm | 30.0 x 40.0 | 1 | READY FOR CUTTING |
| L16 | `castor_shim_3mm` | 3 mm | 55.0 x 55.0 | 2 | READY FOR CUTTING |

## 3D print: check against the workshop rules (Alex Ottway's e-mail, `document/3d-print/document/email1.jpg`)

| Rule | How this submission meets it |
|---|---|
| STL files only (no .step, no .zip) | only binary `.stl` files plus the PDF job sheet; nothing zipped |
| Only 1 piece per STL file; multiple files are OK | every file is one closed solid (V01/V02); parts needed more than once are separate files (`_1of6` ... `_6of6`, `_1of2`, `_2of2`) |
| X/Y/Z or bounding-box dimensions for each piece | in the PDF (one card per part) |
| Special instructions (way up, no support material ...) | every STL is already in print orientation; the PDF gives the face on the bed, material, infill and walls; no part needs support material (V04) |
| (reply 2026-12-02) flat parts better laser cut; large parts limited to one machine | all flat plates moved to the laser package; every printed part fits a standard 200 x 190 mm bed (V03) |

## Not included on purpose

- Fit-test coupons: owner decision 2026-12-02. Their STL files are still generated in `output/cad/stl/`.
- STEP / FCStd files: the workshops take STL (printing) and DXF (laser). They are in `output/cad/`.
- Superseded Rev E print files: `revisions/RevE_2026-12-02/SUPERSEDED_print_submission_RevE_DO_NOT_PRINT.zip`.
- Rev G (all 6 mm, not adopted): `revisions/RevG_2026-12-08/SUPERSEDED_RevG_laser_cut_DO_NOT_CUT.zip`.
