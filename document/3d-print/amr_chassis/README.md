# AMR chassis — parametric FreeCAD project

Self-built differential-drive platform for the wheelchair-accessibility survey robot. Every model, export, drawing,
render and check is generated from **one** parameter file, `src/params.py`.

**Rev F (current):** the flat plates are laser-cut from 3 / 6 mm acrylic (DXF), the 3D parts are printed (STL, all
fit a standard printer), and standard standoffs / spacers replace the old printed bosses. This follows the 3D-print
technician's advice of 2026-12-02. Evidence and numbers: `docs/REV_F_REVISION_REPORT.md`. Both workshop packages have
been sent and are frozen (check V20). An all-6 mm variant (Rev G, 2026-12-08) was not adopted: `revisions/RevG_2026-12-08/`.

## Run

```bash
./run_pipeline.sh            # full build: models, exports, validation, drawings, print submission, renders (~25 min)
./run_pipeline.sh --repro    # same + rebuild in a temp dir and compare STL SHA-256 (reproducibility)
AMR_STAGES=export,validate,print ./run_pipeline.sh   # fast (~1 min): no drawings, no renders
```

Needs FreeCAD 1.1 (`/Applications/FreeCAD.app`, or set `FREECADCMD`); numpy and matplotlib come with FreeCAD's
Python. The PDF job sheets need `pdflatex` (MacTeX); without it the LaTeX source is left in `output/logs/`.

## Layout

```
amr_chassis/
├── README.md
├── run_pipeline.sh            ← the only entry point
├── src/                       source (the only place to edit)
│   ├── params.py              ← hardware database (value + MFR/DIST/USER/DERIVED/PROVISIONAL/UNVERIFIED + source),
│   │                            layout, grid, expansion zones, named key parameters
│   ├── cadlib.py              geometry helpers (rounded plates, teardrop holes, …)
│   ├── hardware.py            purchased-part models, packaging/service/rotating envelopes, expansion reference volumes
│   ├── parts.py               parts (process LASER or FDM), fit-test coupons, material / orientation, release blockers
│   ├── laser.py               2D profiles from the B-rep, DXF R12 writer / reader, acrylic checks, nesting, previews
│   ├── assembly.py            build cache
│   ├── validate.py            V01–V19 geometry, structural, stability, expansion, clearance, drive-axis, laser (V18)
│   │                            and fastener stack-up (V19) checks
│   ├── reports.py             generated reports, readiness classes, TF table + URDF, system drawings
│   ├── export.py              FCStd / STEP / STL / DXF / part drawings / release manifest / assumption register
│   ├── print_package.py       3D-print submission: renamed STLs, PDF job sheet, e-mail texts, README
│   ├── laser_package.py       laser submission: nested sheet DXFs, single-piece DXFs, PDF job sheet, e-mail text
│   ├── render.py              renders incl. exploded view
│   ├── build.py               pipeline stages
│   └── style_assembly.FCMacro run inside the FreeCAD GUI to colour the assembly
├── docs/                      engineering documents (hand-written + generated, see below)
├── datasheets/                official drawings used (Pi 5, Active Cooler, CM3, Pololu 2687, MDD10A, GB37Y3530 spec;
│                              Rev E: DFRobot FIT0185 dimension drawing, Penn Elcom W0960 catalogue + 41×41 pattern brochure)
├── revisions/                 RevA_initial/ … RevE_2026-12-02/ (source + reports; Rev C, D and E print files
│                              archived as SUPERSEDED_…_DO_NOT_PRINT.zip)
├── output/                    generated engineering data (never edit by hand; stale files are removed every run)
│   ├── cad/fcstd/             AMR_chassis_assembly.FCStd (+ Design_Parameters spreadsheet with aliases) + parts/*.FCStd
│   ├── cad/step/ cad/stl/ (printed parts) cad/dxf/ (laser profiles)
│   ├── drawings/              A3 SVG drawing per part;  drawings/system/: interfaces per level, ground clearance, cable
│   │                          routing, chassis M3 tap map
│   ├── renders/               PNG renders (13 = exploded assembly)
│   ├── ros/amr_chassis.urdf   nominal frames (REP-103)
│   ├── validation/            VALIDATION_REPORT.md, validation_results.json, stl_sha256.txt
│   ├── logs/
│   └── MANUFACTURING_MANIFEST.md / .csv   readiness per part
└── print_submission/          ← what to send to the workshops (generated)
    ├── README.md              what to send to whom, release status, both ready-to-paste e-mail texts
    ├── AMR_RevF_3D_print/     → 3D-print technician: 35 STL + PDF job sheet (sent; frozen, V20)
    └── AMR_RevF_laser_cut/    → laser technician: 2 nested sheet DXF (3 mm, 6 mm) + PDF job sheet (sent 2026-12-03;
                                 frozen, V20) (+ single_part_files_same_pieces/: the same 18 pieces, one per file)
```

## Documents

| Document | Kind |
|---|---|
| `docs/DESIGN_REVIEW_REPORT.md` | engineering review, issue register IR-01…IR-53, release status |
| `docs/REV_F_REVISION_REPORT.md` | Rev F: laser-cut acrylic + printed add-ons, process per part, checks, remaining uncertainties |
| `docs/REV_E_REVISION_REPORT.md` | Rev E: evidence for every modified dimension, checks, remaining uncertainties |
| `docs/FASTENER_SCHEDULE.md` | generated: every screw length (V19), castor bolt table, insert count, M3 tap map, purchase list |
| `docs/DIMENSIONAL_VERIFICATION_REGISTER.md` | generated: requirement + hardware-dimension verification, readiness per part |
| `docs/COLLISION_CLEARANCE_REPORT.md`, `docs/MASS_AND_STABILITY.md` | generated: clearances, castor sweeps, ground clearance; mass, CG, loads, tipping, payload |
| `docs/SENSOR_TF_TABLE.md` | generated: ROS frames (nominal CAD) |
| `docs/FUTURE_EXPANSION_GUIDE.md` + `docs/EXPANSION_INTERFACES.md` | expansion interfaces (guide + generated data) |
| `docs/BOM_AND_FASTENERS.md`, `docs/ASSEMBLY_GUIDE.md`, `docs/CABLE_ROUTING.md` | BOM + fastener schedule, assembly / maintenance / safe commissioning, cable routing |
| `docs/MEASUREMENT_CHECKLIST.md`, `docs/ASSUMPTION_REGISTER.md`, `docs/KEY_PARAMETERS.md`, `docs/REVISION_HISTORY.md` | measurements still needed, provenance (generated), named parameters (generated), revisions |

## Coordinate frame

X forward, Y left, Z up; units mm in the CAD, m in ROS. `base_footprint` is the floor point below the drive-axle midpoint;
`base_link` = (0, 0, 32.5). The 20 mm mounting grid is aligned to this origin, so a grid node's coordinates are its
nominal offset from `base_link`. All sensor frames: `docs/SENSOR_TF_TABLE.md` and `output/ros/amr_chassis.urdf`
(nominal CAD values; replace camera, IMU and UWB transforms with calibrated values).

Levels (Z above the floor, Rev F): chassis underside 95, chassis top 101, deck top 146, cover top 194, payload-plate top 222,
camera axis 171. Track 247 mm; castors at x = 125, y = ±65 (pad underside 79 = 76 mm castor + 3 mm nominal shim).
Motors clocked shaft-down: gearbox axis 7 mm above the wheel axle; lowest non-rolling point 21.0 mm (V16).
