# AMR chassis — parametric FreeCAD project

Self-built differential-drive platform for the wheelchair-accessibility survey robot. Every model, export, drawing,
render and check is generated from **one** parameter file, `src/params.py`.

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
│   ├── parts.py               printed parts, fit-test coupons, material / walls / print orientation, release blockers
│   ├── assembly.py            build cache
│   ├── validate.py            V01–V17 geometry, structural, stability, expansion, clearance and drive-axis checks
│   ├── reports.py             generated reports, readiness classes, TF table + URDF, system drawings
│   ├── export.py              FCStd / STEP / STL / DXF / part drawings / release manifest / assumption register
│   ├── print_package.py       workshop submission: renamed STLs, PDF job sheets, e-mail text
│   ├── render.py              renders incl. exploded view
│   ├── build.py               pipeline stages
│   └── style_assembly.FCMacro run inside the FreeCAD GUI to colour the assembly
├── docs/                      engineering documents (hand-written + generated, see below)
├── datasheets/                official drawings used (Pi 5, Active Cooler, CM3, Pololu 2687, MDD10A, GB37Y3530 spec;
│                              Rev E: DFRobot FIT0185 dimension drawing, Penn Elcom W0960 catalogue + 41×41 pattern brochure)
├── revisions/                 RevA_initial/, RevB_2026-12-01/, RevC_2026-12-01/, RevD_2026-12-02/ (source + reports;
│                              Rev C and Rev D print files archived as SUPERSEDED_…_DO_NOT_PRINT.zip)
├── output/                    generated engineering data (never edit by hand; stale files are removed every run)
│   ├── cad/fcstd/             AMR_chassis_assembly.FCStd (+ Design_Parameters spreadsheet with aliases) + parts/*.FCStd
│   ├── cad/step/ cad/stl/ cad/dxf/
│   ├── drawings/              A3 SVG drawing per part;  drawings/system/: interfaces per level, ground clearance, cable routing
│   ├── renders/               PNG renders (13 = exploded assembly)
│   ├── ros/amr_chassis.urdf   nominal frames (REP-103)
│   ├── validation/            VALIDATION_REPORT.md, validation_results.json, stl_sha256.txt
│   ├── logs/
│   └── MANUFACTURING_MANIFEST.md / .csv   readiness per part
└── print_submission/          ← what to e-mail to the 3D-print workshop (generated)
    ├── README.md              what to send, BLOCKED items, ready-to-paste e-mail text
    └── AMR_RevE_whole_vehicle/  38 STL + 1 PDF job sheet: every printed part incl. motor mounts and shims
                                 (owner decision 2026-12-02: no fit-test coupons; their STLs stay in output/cad/stl/)
```

## Documents

| Document | Kind |
|---|---|
| `docs/DESIGN_REVIEW_REPORT.md` | engineering review, issue register IR-01…IR-44, release status |
| `docs/REV_E_REVISION_REPORT.md` | Rev E: evidence for every modified dimension, checks, remaining uncertainties |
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

Levels (Z above the floor, Rev E): chassis underside 95, chassis top 101, deck top 147, cover top 194, payload-plate top 223,
camera axis 172. Track 247 mm; castors at x = 125, y = ±65 (pad underside 79 = 76 mm castor + 3 mm nominal shim).
Motors clocked shaft-down: gearbox axis 7 mm above the wheel axle; lowest non-rolling point 21.0 mm (V16).
