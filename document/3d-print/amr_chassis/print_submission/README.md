# Print submission (auto-generated, do not edit)

Generated 2 December 2026 from design Rev E by `run_pipeline.sh`. Re-run the pipeline after any change in `src/params.py`; this folder is rebuilt from scratch (sizes, pictures, PDF and e-mail text stay in sync with the CAD).

## What to send

| Folder | Contents | Status |
|---|---|---|
| `AMR_RevE_whole_vehicle/` | 38 STL + `AMR_whole_vehicle_job_sheet.pdf` | **READY to send** |

How to send: one new e-mail to the workshop, attach **every file in that folder** (all `.stl` files and the `.pdf`), do not zip, and paste the e-mail text below (it repeats the X/Y/Z size and the way up of every piece).

Attachment size: about 7.0 MB of STL files plus the PDF.

## Check against the workshop rules (Alex Ottway's e-mail, `document/3d-print/document/email1.jpg`)

| Rule | How this submission meets it |
|---|---|
| STL files only (no .step, no .zip) | only binary `.stl` files plus the PDF job sheet; nothing zipped |
| Only 1 piece per STL file; multiple files are OK | every file is one closed solid (V01/V02); parts needed more than once are separate files (`_1of6` ... `_6of6`, `_1of2`, `_2of2`) |
| X/Y/Z or bounding-box dimensions for each piece | in the PDF (one card per part) and in the e-mail text |
| Special instructions (way up, no support material ...) | every STL is already in print orientation; the PDF and the e-mail give the face on the bed, material, infill and walls; no part needs support material (V04) |

## Not included on purpose

- Fit-test coupons C1-C6: owner decision 2026-12-02, the whole vehicle is printed directly without them. Their STL files are still generated in `output/cad/stl/` if a fit test is wanted later.
- STEP / FCStd / DXF files: the workshop takes STL only. They are in `output/cad/`.

## E-mail text

### Whole vehicle

```text
Subject: 3D print request - final-year project robot chassis - whole vehicle (38 STL files)

Hi Alex,

Following your guidelines, I have attached 38 STL files (one piece per file) for my final-year project robot, plus a PDF job sheet (AMR_whole_vehicle_job_sheet.pdf) with a picture, the X/Y/Z size, material, infill and the way up for every piece.

This is the complete set of printed parts for the robot. The three largest parts (chassis plate, enclosure shell, top cover) have a 222 x 180 mm footprint - could you confirm that your printer can take them, and that PETG is available for the parts marked PETG? If either is a problem, please let me know before printing and I will adapt the files.

For all pieces: 100 % scale, already in print orientation (please print as supplied), no support material, 0.2 mm layer height, 4 top + 4 bottom layers, walls (perimeters) as listed per part. Holes are sized for heat-set inserts; I will fit the inserts myself.

- AMR_P01_chassis_plate.stl: 222.0 x 180.0 x 48.0 mm, PETG (PLA+ acceptable), 35 % infill; flat underside on bed, pillars up
- AMR_P02_payload_plate.stl: 140.0 x 174.0 x 29.0 mm, PETG, 30 % infill; UPSIDE DOWN: top face on bed, rim and 4 legs up
- AMR_P03_rocker_beam.stl: 188.0 x 75.0 x 11.5 mm, PETG, 50 % infill; UPSIDE DOWN, diagonal: castor pads (nut channels) on bed
- AMR_P04_stereo_camera_bracket.stl: 37.0 x 146.0 x 22.0 mm, PETG (PLA acceptable), 50 % infill; front (lens-side) face on bed
- AMR_P05_motor_mount_L.stl: 48.0 x 74.0 x 37.5 mm, PETG, 50 % infill; outer wall (6 small holes) on bed
- AMR_P06_motor_mount_R.stl: 48.0 x 74.0 x 37.5 mm, PETG, 50 % infill; outer wall (6 small holes) on bed
- AMR_P07_battery_guide_rear.stl: 18.5 x 110.0 x 18.0 mm, PETG, 40 % infill; as installed: tabs and wall bottom on bed
- AMR_P08_battery_guide_front.stl: 18.5 x 110.0 x 18.0 mm, PETG, 40 % infill; as installed: tabs and wall bottom on bed
- AMR_P09_plate_buck.stl: 50.0 x 36.0 x 9.0 mm, PETG, 20 % infill; UPSIDE DOWN: top face on bed, feet up
- AMR_P10_rocker_clevis.stl: 58.0 x 24.0 x 17.5 mm, PETG, 60 % infill; flat mounting face on bed, lugs up
- AMR_P11_plate_imu.stl: 24.0 x 48.0 x 9.0 mm, PETG, 30 % infill; UPSIDE DOWN: top face on bed, feet up
- AMR_P12_xt60_bracket.stl: 33.0 x 30.0 x 18.0 mm, PETG, 50 % infill; outer panel face on bed
- AMR_P13_battery_end_stop.stl: 31.0 x 14.5 x 18.0 mm, PETG, 40 % infill; as installed: foot on bed
- AMR_P14_mast_post_1.stl: 12.0 x 12.0 x 44.0 mm, PETG, 60 % infill; standing: foot on bed
- AMR_P15_mast_post_2.stl: 12.0 x 12.0 x 44.0 mm, PETG, 60 % infill; standing: foot on bed
- AMR_P16_mast_post_3.stl: 12.0 x 12.0 x 44.0 mm, PETG, 60 % infill; standing: foot on bed
- AMR_P17_mast_post_4.stl: 12.0 x 12.0 x 44.0 mm, PETG, 60 % infill; standing: foot on bed
- AMR_P18_enclosure_shell.stl: 222.0 x 180.0 x 90.0 mm, PLA or PETG, 20 % infill; UPSIDE DOWN: top rim on bed
- AMR_P19_top_cover.stl: 222.0 x 180.0 x 7.0 mm, PLA or PETG, 20 % infill; UPSIDE DOWN: outer face on bed, skirt up
- AMR_P20_deck_plate.stl: 212.0 x 172.0 x 12.0 mm, PLA or PETG, 25 % infill; flat underside on bed, standoffs up
- AMR_P21_plate_ssd.stl: 49.0 x 120.0 x 9.0 mm, PLA or PETG, 20 % infill; UPSIDE DOWN: top face on bed, feet up
- AMR_P22_uwb_adapter_plate.stl: 52.0 x 52.0 x 9.0 mm, PLA or PETG, 20 % infill; UPSIDE DOWN: top face on bed, feet up
- AMR_P23_plate_esp32.stl: 62.0 x 35.0 x 9.0 mm, PLA or PETG, 20 % infill; UPSIDE DOWN: top face on bed, feet up
- AMR_P24_plate_llc.stl: 30.0 x 40.0 x 9.0 mm, PLA or PETG, 20 % infill; UPSIDE DOWN: top face on bed, feet up
- AMR_P25_cable_clip_1of6.stl ... AMR_P25_cable_clip_6of6.stl (6 identical files): 28.0 x 10.0 x 10.0 mm, PLA or PETG, 20 % infill; flat base on bed, arch up
- AMR_S1_castor_shim_1mm_1of2.stl ... AMR_S1_castor_shim_1mm_2of2.stl (2 identical files): 55.0 x 55.0 x 1.0 mm, PETG, 50 % infill; flat on bed
- AMR_S2_castor_shim_2mm_1of2.stl ... AMR_S2_castor_shim_2mm_2of2.stl (2 identical files): 55.0 x 55.0 x 2.0 mm, PETG, 50 % infill; flat on bed
- AMR_S3_castor_shim_3mm_1of2.stl ... AMR_S3_castor_shim_3mm_2of2.stl (2 identical files): 55.0 x 55.0 x 3.0 mm, PETG, 50 % infill; flat on bed
- AMR_S4_castor_shim_5mm_1of2.stl ... AMR_S4_castor_shim_5mm_2of2.stl (2 identical files): 55.0 x 55.0 x 5.0 mm, PETG, 50 % infill; flat on bed

Thanks,
Enze TU
```
