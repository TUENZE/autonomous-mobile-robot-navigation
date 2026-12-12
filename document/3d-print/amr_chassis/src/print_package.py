"""Workshop submission: renamed STLs (one physical piece per file) + one PDF job sheet per batch (3D printing), and the
laser-cutting package (laser_package.py).

Workshop rules (technician e-mail, Nov 2026): STL files only (no STEP/ZIP), one piece per STL, X/Y/Z size and
special instructions (way up, supports, ...) for every piece.  Rev F (workshop reply 2026-12-02): flat plates are
laser-cut from acrylic (contact: the electronics-workshop laser technician), only the 3D parts are printed.
Regenerated on every pipeline run:

    print_submission/
      README.md                  for the student: what to send to whom, ready-to-paste e-mail texts
      AMR_RevF_3D_print/         -> 3D-print technician: every STL + the PDF job sheet
      AMR_RevF_laser_cut/        -> laser technician: sheet-layout DXFs + PDF (+ the same pieces as single-part DXFs)

A batch gets a DRAFT job sheet (watermark, BLOCKED marks) when any of its parts is not RELEASED
(export.release_status) or when this build's printability checks V01-V04 did not all PASS, so the sheet can never
present an unverified part as ready.
"""
import os
import shutil
import datetime
import subprocess
import tempfile
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import Mesh
import assembly as A
import export as E
from validate import infill_of, walls_of, printed_mass

SUBMITTER = "Enze TU"                                   # as on the logbook title page
SUPERVISOR = "Steve Greedy"                             # logbook title page
PROJECT_TITLE = "Autonomous Robot for Assessing Wheelchair Accessibility"
PROGRAMME = "BEng Electrical and Electronic Engineering, final-year project"
PROJECT = "BEng EEE final-year project - autonomous wheelchair-accessibility survey robot"
REVISION = "Rev F"
# Both packages have been sent (3D print to Alex; laser cut to Adam on 2026-12-03 14:19). They are never rebuilt: the
# pipeline only proves that the current design still produces exactly these files (and V20 that nobody edited them).
FROZEN_BATCHES = ("AMR_RevF_3D_print", "AMR_RevF_laser_cut")
LAYER = "0.2 mm layer height, 4 top + 4 bottom layers, walls (perimeters) as listed per part"

# Owner decision 2026-12-02: no fit-test coupons. Rev F (same day, workshop reply): the 3D-printed parts go to the
# 3D-print technician as ONE batch with ONE PDF; the flat parts are laser-cut (laser_package.py).
BATCHES = [
    dict(key="AMR_RevF_3D_print", kinds=("production", "optional"), title="Robot parts",
         pdf="AMR_RevF_3D_print_job_sheet.pdf", details_only=True,
         purpose="The 3D parts of the robot only: motor mounts, castor rocker, camera bracket, battery guides, XT60 "
                 "bracket, columns (pillars, mast posts, spacers), enclosure corner blocks, cable clips and the two thin "
                 "levelling shims. The flat plates are laser-cut separately."),
]
BATCH_PREFIXES = ("1_", "2_", "3_", "4_", "5_", "AMR_")   # stale batch folders (older layouts) are removed every run

# Material class -> (order, label, thumbnail RGB, LaTeX colour name)
MAT = {"petg": (0, "PETG", (0.30, 0.52, 0.76), "matpetg"),
       "petg_pref": (1, "PETG pref.", (0.30, 0.52, 0.76), "matpetg"),
       "any": (2, "PLA/PETG", (0.91, 0.58, 0.26), "matany")}


def mat_class(mat):
    return "petg" if mat == "PETG" else ("petg_pref" if mat.startswith("PETG") else "any")


# Plain-language "which way up" (the STL is already oriented; this confirms it for the technician)
ON_BED = {
    "chassis_plate": "Flat underside on bed, pillars up",
    "motor_mount_L": "Outer wall (6 small holes) on bed",
    "motor_mount_R": "Outer wall (6 small holes) on bed",
    "rocker_beam": "UPSIDE DOWN, diagonal: castor pads (nut channels) on bed",
    "rocker_clevis": "Flat mounting face on bed, lugs up",
    "deck_plate": "Flat underside on bed, standoffs up",
    "enclosure_shell": "UPSIDE DOWN: top rim on bed",
    "top_cover": "UPSIDE DOWN: outer face on bed, skirt up",
    "stereo_camera_bracket": "Front (lens-side) face on bed",
    "uwb_riser": "UPSIDE DOWN: platform on bed, legs up",
    "xt60_bracket": "Outer panel face on bed",
    "plate_llc": "UPSIDE DOWN: top face on bed, feet up",
    "plate_buck": "UPSIDE DOWN: top face on bed, feet up",
    "plate_ssd": "UPSIDE DOWN: top face on bed, feet up",
    "plate_esp32": "UPSIDE DOWN: top face on bed, feet up",
    "plate_imu": "UPSIDE DOWN: top face on bed, feet up",
    "payload_plate": "UPSIDE DOWN: top face on bed, rim and 4 legs up",
    "uwb_adapter_plate": "UPSIDE DOWN: top face on bed, feet up",
    "battery_guide_rear": "As installed: tabs and wall bottom on bed",
    "battery_guide_front": "As installed: tabs and wall bottom on bed",
    "battery_end_stop": "As installed: foot on bed",
    "cable_clip": "Flat base on bed, arch up",
    "pillar": "Standing on either end", "payload_spacer": "Standing on either end",
    "corner_block": "Lying on its side (as supplied)", "mast_post": "Standing: foot on bed",
    "mast_post_1": "Standing: foot on bed", "mast_post_2": "Standing: foot on bed",
    "mast_post_3": "Standing: foot on bed", "mast_post_4": "Standing: foot on bed",
    "castor_shim_1mm": "Flat on bed", "castor_shim_2mm": "Flat on bed", "castor_shim_3mm": "Flat on bed",
    "castor_shim_5mm": "Flat on bed",
    "C1_motor_face_coupon": "Face with the 6 small holes on bed",
    "C2_castor_pattern_coupon": "Flat on bed",
    "C3_xt60_panel_coupon": "Flat on bed",
    "C4_mdd10a_standoff_coupon": "Frame on bed, standoffs up",
    "C5_camera_mount_coupon": "Front (lens-side) face on bed",
    "C6_fdm_tolerance_coupon": "Flat on bed",
}

NOTES = {
    "chassis_plate": "Main structural plate and one of the three largest parts. Please keep it flat: clean bed; "
                     "a brim is fine if corners tend to lift.",
    "motor_mount_L": "Left motor mount. L and R are mirror images, so they are two different files. The flat underside "
                     "with a slot along the round collar is intentional (ground clearance).",
    "motor_mount_R": "Right motor mount (mirror image of the left one).",
    "rocker_beam": "Printed upside down and turned 90 deg on purpose (188 mm long): the slotted nut channels need no support.",
    "rocker_clevis": "Small but highly loaded pivot part, so it uses 60 % infill.",
    "deck_plate": "Large flat part (electronics deck).",
    "enclosure_shell": "Tallest part (90 mm), with 3 mm walls. Printed upside down on purpose: the window and vent "
                       "openings only need short bridges (25 mm or less).",
    "top_cover": "Large thin lid (7 mm). Please keep it flat.",
    "stereo_camera_bracket": "Holds the two cameras exactly 120 mm apart, so flatness matters.",
    "uwb_riser": "Small platform for the radio-positioning module.",
    "xt60_bracket": "Battery-connector panel; PETG for plugging forces and heat.",
    "plate_buck": "PETG because it carries a warm DC-DC converter.",
    "plate_llc": "Small mounting plate.",
    "plate_ssd": "Small mounting plate.",
    "plate_esp32": "Small mounting plate.",
    "plate_imu": "Small mounting plate with an arrow that shows the forward direction.",
    "payload_plate": "Removable top expansion plate on 4 legs. Large flat part (140 x 174 mm): keep it flat.",
    "uwb_adapter_plate": "Small adapter plate for the radio-positioning (UWB) module.",
    "battery_guide_rear": "Battery guide rail; the slots make it adjustable. Strap tunnels are short bridges (22 mm).",
    "battery_guide_front": "Battery guide rail (mirror image of the rear one).",
    "battery_end_stop": "Adjustable battery end stop.",
    "cable_clip": "Cable clip; please print 6 (six identical files).",
    "mast_post": "Structural post (4 identical files). PETG, 60 % infill: it carries the top plate.",
    "pillar": "Column between the chassis plate and the deck (4 identical files). PETG, 60 % infill. The two flats are "
               "for a spanner.",
    "payload_spacer": "Spacer tube under the top plate (4 identical files). PETG, 60 % infill.",
    "corner_block": "Corner block of the enclosure (4 identical files). It joins the laser-cut panels. Printed lying on its "
                     "side so the screw holes need no support.",
    "castor_shim_": "Thin flat castor shim (1 mm and 2 mm, two of each). The 3 mm and 6 mm shims are laser-cut.",
    "C1_motor_face_coupon": "Slice of the real motor mount (same geometry, about 20 g): checks the motor screws, shaft "
                            "boss, gearbox fit and shaft position before the full mounts are sent. PETG, 5 walls, as the "
                            "real mounts.",
    "C2_castor_pattern_coupon": "2 mm test plate for the castor bolt pattern.",
    "C3_xt60_panel_coupon": "Test piece for the battery-connector cut-out and screw holes.",
    "C4_mdd10a_standoff_coupon": "Test frame for the motor-driver board standoffs.",
    "C5_camera_mount_coupon": "A cut-out of the camera bracket, to test the camera screw holes.",
    "C6_fdm_tolerance_coupon": "Strip of test holes for screws, nuts and heat-set inserts. Please print it in PETG on "
                               "the printer that will print the vehicle parts, so the fits are representative.",
}

# BLOCKED reasons in plain language (keyed by the HW group of the blocking parameter)
WHY = {"mdd10a": "the motor-driver board (MDD10A) hole positions",
       "motor": "the motor mounting-face dimensions",
       "castor": "the castor mounting-plate hole pattern and height",
       "xt60": "the XT60 battery-connector hole spacing and cut-out"}
CLEAR = {"mdd10a": "measure the board (MEASUREMENT_CHECKLIST item 4) or test with coupon C4",
         "motor": "confirm against the DFRobot FIT0185 drawing and coupon C1",
         "castor": "MEASUREMENT_CHECKLIST item 3, coupon C2",
         "xt60": "MEASUREMENT_CHECKLIST item 5, coupon C3"}


# ---------------------------------------------------------------------------
# Preview images: z-buffer rasteriser of the actual STL (correct occlusion, unlike painter's sorting)
# ---------------------------------------------------------------------------
def _load_stl(path):
    pts, fac = Mesh.Mesh(path).Topology
    return np.array([(p.x, p.y, p.z) for p in pts], float), np.array(fac, int)


def render_preview(stl_path, png_path, rgb, W=900, H=680, ss=2):
    P, F = _load_stl(stl_path)
    c = np.array([0.62, -1.0, 0.80]); c /= np.linalg.norm(c)          # towards the camera (front-right, above)
    r = np.cross(-c, [0.0, 0.0, 1.0]); r /= np.linalg.norm(r)
    u = np.cross(r, -c)
    x0, y0, _ = P.min(0); x1, y1, z1 = P.max(0)
    mg = 0.10 * max(x1 - x0, y1 - y0) + 4.0
    bed = (x0 - mg, x1 + mg, y0 - mg, y1 + mg)
    corners = np.array([[a, b, 0.0] for a in bed[:2] for b in bed[2:]])
    allp = np.vstack([P, corners])
    S = np.c_[allp @ r, allp @ u]
    smin, smax = S.min(0), S.max(0)
    Wi, Hi = W * ss, H * ss
    k = min(Wi * 0.90 / (smax[0] - smin[0]), Hi * 0.86 / (smax[1] - smin[1]))
    ox = (Wi - k * (smax[0] - smin[0])) / 2 - k * smin[0]
    oy = (Hi - k * (smax[1] - smin[1])) / 2 + k * smax[1]

    def px(Q):
        return np.c_[Q @ r * k + ox, oy - (Q @ u) * k]
    V, Dp = px(P), P @ c
    zbuf = np.full((Hi, Wi), -np.inf)
    fid = np.full((Hi, Wi), -1, int)
    T, TD = V[F], Dp[F]
    for i in range(len(F)):
        (ax, ay), (bx, by), (cx, cy) = T[i]
        area = (bx - ax) * (cy - ay) - (by - ay) * (cx - ax)
        if abs(area) < 1e-12:
            continue
        xa = max(int(np.floor(min(ax, bx, cx))), 0); xb = min(int(np.ceil(max(ax, bx, cx))), Wi - 1)
        ya = max(int(np.floor(min(ay, by, cy))), 0); yb = min(int(np.ceil(max(ay, by, cy))), Hi - 1)
        if xa > xb or ya > yb:
            continue
        X, Y = np.meshgrid(np.arange(xa, xb + 1) + 0.5, np.arange(ya, yb + 1) + 0.5)
        w0 = ((bx - X) * (cy - Y) - (by - Y) * (cx - X)) / area
        w1 = ((cx - X) * (ay - Y) - (cy - Y) * (ax - X)) / area
        w2 = 1.0 - w0 - w1
        ins = (w0 >= -1e-9) & (w1 >= -1e-9) & (w2 >= -1e-9)
        if not ins.any():
            continue
        d = w0 * TD[i, 0] + w1 * TD[i, 1] + w2 * TD[i, 2]
        zs = zbuf[ya:yb + 1, xa:xb + 1]
        upd = ins & (d > zs)
        zs[upd] = d[upd]
        fid[ya:yb + 1, xa:xb + 1][upd] = i
    # shading (flat, key light + head light)
    N = np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]])
    N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-12)
    N[(N @ c) < 0] *= -1
    L = -0.35 * r + 0.55 * u + 0.75 * c; L /= np.linalg.norm(L)
    inten = np.clip(0.34 + 0.56 * np.clip(N @ L, 0, 1) + 0.16 * np.clip(N @ c, 0, 1), 0, 1.08)
    img = np.ones((Hi, Wi, 3))
    part = fid >= 0
    img[part] = np.clip(np.outer(inten[fid[part]], rgb), 0, 1)
    # print bed with a 10 mm grid (ray / plane z = 0 intersection, orthographic)
    gx, gy = np.meshgrid((np.arange(Wi) + 0.5 - ox) / k, (oy - (np.arange(Hi) + 0.5)) / k)
    Q = gx[..., None] * r + gy[..., None] * u
    t = -Q[..., 2] / c[2]
    Bx, By = Q[..., 0] + t * c[0], Q[..., 1] + t * c[1]
    onbed = (~part) & (Bx >= bed[0]) & (Bx <= bed[1]) & (By >= bed[2]) & (By <= bed[3])
    lw = 1.3 / k
    g10 = (np.abs(Bx - np.round(Bx / 10) * 10) < lw) | (np.abs(By - np.round(By / 10) * 10) < lw)
    g50 = (np.abs(Bx - np.round(Bx / 50) * 50) < 1.4 * lw) | (np.abs(By - np.round(By / 50) * 50) < 1.4 * lw)
    edge = (np.minimum(np.abs(Bx - bed[0]), np.abs(Bx - bed[1])) < 2 * lw) | \
           (np.minimum(np.abs(By - bed[2]), np.abs(By - bed[3])) < 2 * lw)
    shade = np.full(Bx.shape, 0.925)
    shade[g10] = 0.85; shade[g50] = 0.76; shade[edge] = 0.55
    img[onbed] = shade[onbed][:, None]
    # feature lines: silhouette, depth jumps, creases > 30 deg
    Npx = np.zeros((Hi, Wi, 3)); Npx[part] = N[fid[part]]
    zb = np.where(part, zbuf, -1e9)
    ln = np.zeros((Hi, Wi), bool)
    for sl_a, sl_b in (((slice(None), slice(0, -1)), (slice(None), slice(1, None))),
                       ((slice(0, -1), slice(None)), (slice(1, None), slice(None)))):
        fa, fb = fid[sl_a], fid[sl_b]
        diff = fa != fb
        crease = (np.einsum("ijk,ijk->ij", Npx[sl_a], Npx[sl_b]) < np.cos(np.radians(30))) & (fa >= 0) & (fb >= 0)
        jump = np.abs(zb[sl_a] - zb[sl_b]) > (2.5 / k + 0.6)
        e = diff & (crease | jump | ((fa >= 0) != (fb >= 0)))
        ln[sl_a] |= e; ln[sl_b] |= e
    img[ln] = img[ln] * 0.25
    img = img.reshape(H, ss, W, ss, 3).mean(axis=(1, 3))
    # axis triad at the front-left bed corner
    fig = plt.figure(figsize=(W / 100, H / 100), dpi=100)
    ax = fig.add_axes([0, 0, 1, 1]); ax.imshow(img, interpolation="lanczos"); ax.set_axis_off()
    o = np.array([bed[0], bed[2], 0.0])
    Lw = 0.16 * max(bed[1] - bed[0], bed[3] - bed[2], z1)
    p0 = px(o[None])[0] / ss
    for vec, name, col in (((1, 0, 0), "X", "#c62828"), ((0, 1, 0), "Y", "#2e7d32"), ((0, 0, 1), "Z", "#1565c0")):
        p1 = px((o + Lw * np.array(vec, float))[None])[0] / ss
        ax.annotate("", xy=p1, xytext=p0, arrowprops=dict(arrowstyle="-|>", color=col, lw=2.2, mutation_scale=16))
        dv = (p1 - p0) / max(np.linalg.norm(p1 - p0), 1e-6)
        ax.text(*(p1 + 16 * dv), name, color=col, fontsize=15, fontweight="bold", ha="center", va="center")
    ax.text(W - 12, H - 12, "print bed (10 mm grid)", color="#666666", fontsize=11, ha="right", va="bottom")
    fig.savefig(png_path, dpi=100)
    plt.close(fig)


# ---------------------------------------------------------------------------
# LaTeX job sheet
# ---------------------------------------------------------------------------
_TEX = {"\\": r"\textbackslash{}", "&": r"\&", "%": r"\%", "$": r"\$", "#": r"\#", "_": r"\_", "{": r"\{", "}": r"\}",
        "~": r"\textasciitilde{}", "^": r"\textasciicircum{}"}


def tex(s):
    return "".join(_TEX.get(ch, ch) for ch in str(s))


def ttfile(fn):
    return r"\texttt{%s}" % tex(fn).replace(r"\_", r"\_\allowbreak{}")


def dims(b):
    return r"%.1f\,$\times$\,%.1f\,$\times$\,%.1f" % b


PREAMBLE = r"""\documentclass[10pt,a4paper]{article}
\usepackage[T1]{fontenc}
\usepackage[utf8]{inputenc}
\usepackage[scaled=0.95]{helvet}
\renewcommand{\familydefault}{\sfdefault}
\usepackage[scaled=0.92,varqu]{zi4}
\usepackage[a4paper,left=14mm,right=14mm,top=21mm,bottom=19mm,headsep=6mm,footskip=10mm]{geometry}
\usepackage{graphicx,array,tabularx,longtable,booktabs,amssymb,lastpage,fancyhdr,enumitem,textcomp}
\usepackage[table]{xcolor}
\usepackage[most]{tcolorbox}
\usepackage[hidelinks]{hyperref}
%(watermark)s
\definecolor{ink}{HTML}{1E2A33}\definecolor{muted}{HTML}{5F6B75}\definecolor{accent}{HTML}{1F5F8B}
\definecolor{matpetg}{HTML}{2F6FA8}\definecolor{matany}{HTML}{C9731E}\definecolor{rowalt}{HTML}{F2F5F8}
\definecolor{warn}{HTML}{B3261E}\definecolor{ok}{HTML}{2E7D32}\definecolor{boxbg}{HTML}{F5F8FA}
\color{ink}
\setlength{\parindent}{0pt}
\pagestyle{fancy}\fancyhf{}
\renewcommand{\headrulewidth}{0.4pt}\renewcommand{\footrulewidth}{0.4pt}
\fancyhead[L]{\small\textbf{AMR robot chassis}\ \textperiodcentered\ %(sheetname)s\ \textperiodcentered\ %(batch)s}
\fancyhead[R]{\small %(status_short)s}
\fancyfoot[L]{\footnotesize\color{muted}Units mm \textperiodcentered\ scale 100\,\%% \textperiodcentered\ %(footnote)s \textperiodcentered\ %(rev)s, %(date)s}
\fancyfoot[R]{\footnotesize\color{muted}Page \thepage\ of \pageref*{LastPage}}
\newcommand{\chip}[2]{\tikz[baseline=(c.base)]\node[fill=#1,text=white,rounded corners=1.2pt,inner xsep=3pt,inner ysep=1.6pt,font=\footnotesize\bfseries](c){#2};}
\hypersetup{pdftitle={AMR chassis - %(sheetname)s - %(batch)s},pdfauthor={%(author)s}}
\begin{document}
"""


GEOM_CHECKS = ("V01", "V02", "V03", "V04")
from params import FDM as _FDM
FDM_BED = _FDM["bed"]      # solid validity, STL watertight/1 shell, bed fit, support-free


def _status_box(batch, items, geom_fail):
    holds = [it for it in items if it["hold"]]
    if geom_fail:
        return (r"\begin{tcolorbox}[colback=warn!6,colframe=warn,boxrule=0.8pt,arc=1.5mm,left=3mm,right=3mm]"
                r"{\large\bfseries\color{warn}DRAFT: not ready to print yet}\par\smallskip "
                r"The automated printability check of this build did not pass (%s). Please do not print from this "
                r"sheet.\end{tcolorbox}" % tex(", ".join(geom_fail)))
    if holds:
        return (r"\begin{tcolorbox}[colback=warn!6,colframe=warn,boxrule=0.8pt,arc=1.5mm,left=3mm,right=3mm]"
                r"{\large\bfseries\color{warn}DRAFT: not ready to print yet}\par\smallskip "
                r"%d of the %d parts (marked \textbf{\color{warn}BLOCKED}) are waiting for a dimension check against the "
                r"real hardware by the student. Please do not print this batch from this sheet. A final sheet without "
                r"the DRAFT mark will follow.\end{tcolorbox}" % (len(holds), len(items)))
    return (r"\begin{tcolorbox}[colback=ok!6,colframe=ok,boxrule=0.8pt,arc=1.5mm,left=3mm,right=3mm]"
            r"{\large\bfseries\color{ok}Ready to print}\par\smallskip "
            r"Every file is one closed, watertight single piece. An automated geometry check confirmed that every "
            r"part fits the bed and prints without support (no overhang steeper than 45\textdegree, no bridge longer "
            r"than 25\,mm) in the supplied orientation.\end{tcolorbox}")


def _cover(batch, items, date, geom_fail):
    pieces = sum(it["qty"] for it in items)
    n = pieces                                                   # one piece per STL file
    big = max(items, key=lambda it: it["bbox"][0] * it["bbox"][1])
    tall = max(items, key=lambda it: it["bbox"][2])
    largest = [it for it in items if abs(it["bbox"][0] * it["bbox"][1] - big["bbox"][0] * big["bbox"][1]) < 1.0]
    mats = {}
    for it in items:
        mats.setdefault(it["mclass"], []).append(it)
    total_g = sum(it["mass"] * it["qty"] for it in items)
    L = []
    L.append(r"{\fontsize{26}{30}\selectfont\bfseries 3D print job sheet}\par\vspace{2mm}")
    L.append(r"{\Large\color{accent}AMR robot chassis: %s (%d STL files)}\par\vspace{5mm}" % (tex(batch["title"].lower()), n))
    def short(it):
        nm = it["name"][len(it["id"]) + 1:] if it["name"].startswith(it["id"] + "_") else it["name"]
        return r"\textbf{%s} %s" % (it["id"], tex(nm.replace("_", " ")))
    L.append(r"\renewcommand{\arraystretch}{1.3}\begin{tabularx}{\linewidth}{@{}p{36mm}X@{}}")
    L.append(r"\textcolor{muted}{Submitted by} & \textbf{%s}, %s \\" % (tex(SUBMITTER), tex(PROJECT)))
    L.append(r"\textcolor{muted}{Date, design revision} & %s, %s \\" % (date, REVISION))
    L.append(r"\textcolor{muted}{What this batch is} & %s \\" % tex(batch["purpose"]))
    L.append(r"\textcolor{muted}{Files} & %d STL files, \textbf{one piece per file}. Print \textbf{%d pieces in total} "
             r"(one of each file). \\" % (n, pieces))
    L.append(r"\textcolor{muted}{Largest footprint} & %s\,mm: %s \\" % (r"%.0f\,$\times$\,%.0f" % big["bbox"][:2],
                                                                     ", ".join(short(it) for it in largest)))
    L.append(r"\textcolor{muted}{Tallest part} & %.0f\,mm: %s \\" % (tall["bbox"][2], short(tall)))
    L.append(r"\end{tabularx}\par\vspace{4mm}")
    L.append(_status_box(batch, items, geom_fail))
    L.append(r"\vspace{2mm}")
    L.append(r"\begin{tcolorbox}[colback=boxbg,colframe=accent,boxrule=0.6pt,arc=1.5mm,left=3mm,right=3mm,"
             r"title={\bfseries How to print (applies to every part)},colbacktitle=accent,fonttitle=\color{white}]")
    L.append(r"\begin{enumerate}[leftmargin=6mm,itemsep=1.2mm,topsep=0mm]")
    L.append(r"\item \textbf{Scale 100\,\%, units mm.} Please do not scale or mirror the files.")
    L.append(r"\item \textbf{The orientation is already set in every STL.} Load each file as supplied and keep that "
             r"orientation (no rotating, no auto-orient). X, Y and Z in this sheet are the sizes in that orientation; "
             r"Z is the build height. The ``On the bed'' column confirms which face sits on the bed.")
    L.append(r"\item \textbf{No support material} for any part. Overhangs are 45\textdegree\ or less, bridges are 25\,mm "
             r"or less, and horizontal holes are teardrop-shaped.")
    lo, hi = min(it["infill"] for it in items), max(it["infill"] for it in items)
    L.append(r"\item \textbf{Settings:} %s. Infill %s. Any infill pattern and any colour." % (
        LAYER, (r"%d\,\%% for every part" % lo) if lo == hi else (r"as listed per part (%d to %d\,\%%)" % (lo, hi))))
    L.append(r"\item \textbf{Brim or raft:} not required. A brim is fine on the large flat parts if your printer tends to lift corners.")
    L.append(r"\item \textbf{Holes are sized for brass heat-set inserts and screws.} Please do not drill or fill them. "
             r"The student fits the inserts and all hardware after printing.")
    L.append(r"\end{enumerate}\end{tcolorbox}")
    L.append(r"\vspace{2mm}")
    L.append(r"\begin{tcolorbox}[colback=white,colframe=accent,boxrule=0.6pt,arc=1.5mm,left=3mm,right=3mm,"
             r"title={\bfseries Printer and material},colbacktitle=accent,fonttitle=\color{white}]")
    bed_line = (r"Largest footprint %.0f\,$\times$\,%.0f\,mm, so a bed of at least \textbf{%.0f\,$\times$\,%.0f\,mm} is needed"
                % (big["bbox"][0], big["bbox"][1], big["bbox"][0] + 8, big["bbox"][1] + 10))
    if big["bbox"][0] > 200 or big["bbox"][1] > 200:
        bed_line += r" (e.g. Ultimaker S3/S5, Prusa MK4, Bambu Lab X1/P1)"
    bed_line += r". Maximum build height %.0f\,mm." % tall["bbox"][2]
    L.append(bed_line + r"\par\smallskip")
    L.append(r"\renewcommand{\arraystretch}{1.25}\begin{tabularx}{\linewidth}{@{}l X r@{}}\toprule")
    L.append(r"\textbf{Material} & \textbf{Parts} & \textbf{Filament, approx.} \\ \midrule")
    for mc in sorted(mats, key=lambda m: MAT[m][0]):
        its = mats[mc]
        label = {"petg": "PETG (required)", "petg_pref": "PETG preferred (PLA+ is acceptable)", "any": "PLA or PETG (your choice)"}[mc]
        L.append(r"\chip{%s}{%s} & %s & %d\,g \\" % (MAT[mc][3], tex(label), ", ".join(it["id"] for it in its),
                                                     round(sum(i["mass"] * i["qty"] for i in its) / 5.0) * 5))
    L.append(r"\midrule & \textbf{Total} (estimate; the slicer figure will differ slightly) & \textbf{%d\,g} \\ \bottomrule" % (round(total_g / 5.0) * 5))
    L.append(r"\end{tabularx}\par\smallskip")
    if any(it["mclass"] != "any" for it in items):
        L.append(r"{\small If PETG is not available, please contact me before printing the PETG parts.}")
    L.append(r"\end{tcolorbox}")
    L.append(r"\vfill{\small\color{muted}Questions: please reply to the covering e-mail. Page 2 is a checklist of every "
             r"file; the following pages show each part on the print bed with its settings.}")
    L.append(r"\newpage")
    return "\n".join(L)


def _table(batch, items, draft):
    L = [r"{\Large\bfseries Parts list}\par\vspace{1mm}"
         r"{\small\color{muted}One row per STL file. X\,$\times$\,Y\,$\times$\,Z in mm, in the supplied print orientation. "
         r"No support material for any part. Tick the box when the part is printed.}\par\vspace{2mm}",
         r"\setlength{\tabcolsep}{3pt}\renewcommand{\arraystretch}{1.0}",
         r"\begin{longtable}{@{}c c c >{\raggedright\arraybackslash}p{%s} r c c >{\raggedright\arraybackslash}p{%s} %s@{}}"
         % ("37mm" if draft else "41mm", "35mm" if draft else "43mm", "c" if draft else ""),
         r"\toprule \textbf{Done} & \textbf{ID} & \textbf{Preview} & \textbf{STL file} & \textbf{X\,$\times$\,Y\,$\times$\,Z} & "
         r"\textbf{Material} & \textbf{Infill / walls} & \textbf{On the bed} %s\\ \midrule\endhead"
         % (r"& \textbf{Status} " if draft else ""),
         r"\bottomrule\endfoot"]
    for i, it in enumerate(items):
        if i % 2:
            L.append(r"\rowcolor{rowalt}")
        st = (r"& \textbf{\color{warn}BLOCKED}" if it["hold"] else r"& \color{ok}ready") if draft else ""
        L.append(r"\Large$\square$ & \textbf{%s} & \raisebox{-0.5\height}{\includegraphics[height=11mm]{%s}} & "
                 r"{\footnotesize %s} & {\footnotesize %s} & \chip{%s}{%s} & {\small %d\,\%% / %d} & {\footnotesize %s} %s\\[0.6mm]"
                 % (it["id"], it["png"], ttfile(it["file"]) if it["qty"] == 1 else
                    (ttfile(it["base"] + "_1of%d ... _%dof%d.stl" % (it["qty"], it["qty"], it["qty"])) + r" \textbf{(%d files)}" % it["qty"]),
                    dims(it["bbox"]), MAT[it["mclass"]][3], tex(MAT[it["mclass"]][1]), it["infill"], it["walls"], tex(it["on_bed"]), st))
    L.append(r"\end{longtable}")
    legend = {"petg": r"\chip{matpetg}{PETG} required", "petg_pref": r"\chip{matpetg}{PETG pref.} PETG preferred, PLA+ OK",
              "any": r"\chip{matany}{PLA/PETG} either, your choice"}
    used = sorted({it["mclass"] for it in items}, key=lambda m: MAT[m][0])
    L.append(r"\vspace{1mm}{\footnotesize Material: " + r"\quad ".join(legend[m] for m in used) + "}")
    L.append(r"\newpage")
    return "\n".join(L)


def _card(it, draft):
    col = MAT[it["mclass"]][3]
    rows = [(r"Size X\,$\times$\,Y\,$\times$\,Z", r"\textbf{%s\,mm}" % dims(it["bbox"])),
            ("Quantity", r"\textbf{%d}" % it["qty"]),
            ("Material", r"\textbf{%s}" % tex(it["material"])),
            ("Infill", r"\textbf{%d\,\%%}" % it["infill"]),
            ("Walls", r"\textbf{%d perimeters}" % it["walls"]),
            ("On the bed", r"\textbf{%s}" % tex(it["on_bed"])),
            ("Supports", r"\textbf{None}"),
            ("Filament, approx.", r"%d\,g" % (round(it["mass"] / 5.0) * 5 if it["mass"] >= 5 else max(1, round(it["mass"])))),
            ("Notes", tex(it["note"]))]
    if draft and it["hold"]:
        rows.append(("Status", r"\textbf{\color{warn}BLOCKED - measurement required: do not print yet.} {\color{warn}Waiting for the student's check of %s.}"
                     % tex(it["why"])))
    body = "\n".join(r"\textcolor{muted}{%s} & %s \\" % (a, b) for a, b in rows)
    return (r"\begin{tcolorbox}[enhanced,colback=white,colframe=%s,boxrule=0.7pt,arc=1.5mm,left=2.5mm,right=2.5mm,top=1.5mm,"
            r"bottom=1.5mm,colbacktitle=%s,fonttitle=\color{white},"
            r"title={\textbf{%s}\hspace{4mm}\texttt{%s}\hfill %s}]" % (col, col, it["id"], tex(it["file"]), tex(it["material"])) +
            r"\begin{minipage}[c]{0.46\linewidth}\centering\includegraphics[width=\linewidth,height=66mm,keepaspectratio]{%s}"
            r"\end{minipage}\hfill" % it["png"] +
            r"\begin{minipage}[c]{0.515\linewidth}\small\renewcommand{\arraystretch}{1.18}"
            r"\begin{tabularx}{\linewidth}{@{}>{\raggedright\arraybackslash}p{20mm}>{\raggedright\arraybackslash}X@{}}"
            + body + r"\end{tabularx}\end{minipage}\end{tcolorbox}")


def _summary(batch, items, date):
    """Short summary table at the top of the details-only job sheet (owner request 2026-12-02)."""
    pieces = sum(it["qty"] for it in items)
    big = max(items, key=lambda it: it["bbox"][0] * it["bbox"][1])
    tall = max(items, key=lambda it: it["bbox"][2])
    total_g = round(sum(it["mass"] * it["qty"] for it in items) / 5.0) * 5
    multi = [it for it in items if it["qty"] > 1]
    L = [r"{\fontsize{20}{24}\selectfont\bfseries 3D print request: %s}\par\vspace{3mm}" % tex(batch["title"].lower()),
         r"\renewcommand{\arraystretch}{1.3}\begin{tabularx}{\linewidth}{@{}p{40mm}X@{}}\toprule",
         r"\textcolor{muted}{Student} & \textbf{%s} \\" % tex(SUBMITTER),
         r"\textcolor{muted}{Supervisor} & %s \\" % tex(SUPERVISOR),
         r"\textcolor{muted}{Project} & %s (%s) \\" % (tex(PROJECT_TITLE), tex(PROGRAMME)),
         r"\textcolor{muted}{Date, design revision} & %s, %s \\ \midrule" % (date, REVISION),
         r"\textcolor{muted}{Pieces to print} & \textbf{%d pieces = %d STL files} (one piece per file) \\" % (pieces, pieces),
         r"\textcolor{muted}{Different parts} & \textbf{%d}%s \\" % (len(items), (" (%s)" % ", ".join(
             r"%s %s $\times$\,%d" % (it["id"], tex(it["name"].replace("_", " ")), it["qty"]) for it in multi)) if multi else ""),
         r"\textcolor{muted}{Largest part} & %.0f\,$\times$\,%.0f\,mm footprint (bed of at least %.0f\,$\times$\,%.0f\,mm needed) \\" % (
             big["bbox"][0], big["bbox"][1], big["bbox"][0] + 8, big["bbox"][1] + 10),
         r"\textcolor{muted}{Tallest part} & %.0f\,mm (%s) \\" % (tall["bbox"][2], tall["id"]),
         r"\textcolor{muted}{All parts} & scale 100\,\%%; already in print orientation (print as supplied); \textbf{no support material}; %s \\" % tex(LAYER),
         r"\textcolor{muted}{Filament, approx.} & %d\,g in total \\" % total_g,
         r"\textcolor{muted}{Not in this job} & the flat plates (chassis, deck, cover, panels, small plates) are laser-cut from acrylic separately (%s) \\ \bottomrule\end{tabularx}\par\vspace{3mm}" % REVISION]
    mats = {}
    for it in items:
        mats.setdefault(it["mclass"], []).append(it)
    L.append(r"\renewcommand{\arraystretch}{1.25}\begin{tabularx}{\linewidth}{@{}l X r r@{}}\toprule")
    L.append(r"\textbf{Material} & \textbf{Parts} & \textbf{Pieces} & \textbf{Filament} \\ \midrule")
    for mc in sorted(mats, key=lambda m: MAT[m][0]):
        its = mats[mc]
        label = {"petg": "PETG (required)", "petg_pref": "PETG preferred (PLA+ is acceptable)", "any": "PLA or PETG (your choice)"}[mc]
        L.append(r"\chip{%s}{%s} & %s & %d & %d\,g \\" % (MAT[mc][3], tex(label), ", ".join(it["id"] for it in its),
                                                           sum(i["qty"] for i in its), round(sum(i["mass"] * i["qty"] for i in its) / 5.0) * 5))
    L.append(r"\bottomrule\end{tabularx}\par")
    L.append(r"{\small If PETG is not available, or the largest parts do not fit your printer, please contact me before printing.}"
             r"\par\vspace{6mm}")
    return "\n".join(L)


def job_sheet_tex(batch, items, date, geom_fail=()):
    draft = any(it["hold"] for it in items) or bool(geom_fail)
    s = PREAMBLE % dict(
        watermark=(r"\usepackage[text={DRAFT},color={red!11},scale=1.15]{draftwatermark}" if draft else ""),
        batch=tex(batch["title"]), rev=REVISION, date=date, author=tex(SUBMITTER), sheetname="3D print job sheet",
        footnote="one piece per STL file",
        status_short=(r"\textbf{\color{warn}DRAFT: not for printing yet}" if draft else r"\textbf{\color{ok}Ready to print}"))
    if not batch.get("details_only"):                # owner 2026-12-02: the workshop PDF holds only the part details
        s += _cover(batch, items, date, geom_fail) + "\n" + _table(batch, items, draft) + "\n"
    else:                                            # ... preceded by a short summary table
        s += _summary(batch, items, date) + "\n"
    s += r"{\Large\bfseries Part details}\par\vspace{1mm}{\small\color{muted}Each picture shows the part exactly as it "
    s += r"sits on the print bed (the STL orientation). Red, green and blue arrows are the printer X, Y and Z axes.}\par\vspace{2mm}" + "\n"
    for i, it in enumerate(items):
        s += _card(it, draft) + "\n"
        s += r"\vspace{3mm}" + "\n"                 # cards are unbreakable boxes: LaTeX moves a card that does not fit
    s += r"\end{document}" + "\n"
    return s


def _pdflatex():
    for p in (shutil.which("pdflatex"), "/Library/TeX/texbin/pdflatex", "/usr/local/texlive/2025/bin/universal-darwin/pdflatex"):
        if p and os.path.exists(p):
            return p
    return None


# ---------------------------------------------------------------------------
def _items(out, manifest, kinds):
    if isinstance(kinds, str):
        kinds = (kinds,)
    items = []
    for kind in kinds:
        items += _items_kind(out, manifest, kind)
    return items


def _items_kind(out, manifest, kind):
    shapes = dict(A.printed()); shapes.update(A.extras())
    sel = [m for m in manifest if m["kind"] == kind and m.get("proc", "FDM") == "FDM"]      # Rev F: printed parts only
    reg = A.registry()
    extra = {}
    for m in sel:                                    # Rev F: congruent instances are printed as copies of instance 1 (V01)
        if reg[m["name"]].get("same_as"):
            extra[reg[m["name"]]["same_as"]] = extra.get(reg[m["name"]]["same_as"], 0) + m["qty"]
    sel = [m for m in sel if not reg[m["name"]].get("same_as")]
    if kind == "production":
        sel.sort(key=lambda m: (mat_class(m["material"]) == "any", -round(m["bbox"][0] * m["bbox"][1], -1)))
    items = []
    for i, m in enumerate(sel, 1):
        pid = {"production": "P%02d" % i, "optional": "S%d" % i}.get(kind, m["name"].split("_")[0])
        label = m["name"][:-2] if m["name"] in extra else m["name"]
        base = ("AMR_" + m["name"]) if kind == "coupon" else ("AMR_%s_%s" % (pid, label))
        status, open_items = E.release_status(m)
        groups = []
        for o in open_items:
            g = o.split(".")[0]
            if g not in groups:
                groups.append(g)
        mass, _ = printed_mass(m["name"], shapes[m["name"]], density=1.27)
        items.append(dict(id=pid, name=label, base=base, file=base + ".stl", qty=m["qty"] + extra.get(m["name"], 0), bbox=tuple(m["bbox"]),
                          material=m["material"], mclass=mat_class(m["material"]),
                          infill=round(100 * infill_of(m["name"])), walls=walls_of(m["name"]),
                          on_bed=ON_BED.get(label) or ON_BED.get(m["name"]) or next((v for k, v in ON_BED.items() if k.endswith("_")
                                                                and m["name"].startswith(k)), m["orient"]),
                          note=NOTES.get(label) or NOTES.get(m["name"]) or next((v for k, v in NOTES.items() if k.endswith("_")
                                                             and m["name"].startswith(k)), ""),
                          hold=m.get("readiness", "").startswith("BLOCKED"), readiness=m.get("readiness", ""), groups=groups,
                          why=" and ".join(WHY.get(g, g) for g in groups), status=status, mass=mass,
                          src=E.cad(out, "stl", m["file"])))
    return items


def _email(batch, items, draft):
    """Concise reply to the 3D-print technician (owner preference 2026-12-02: short e-mails)."""
    n = sum(it["qty"] for it in items)
    big = max(items, key=lambda it: max(it["bbox"][:2]))
    total_g = round(sum(it["mass"] * it["qty"] for it in items) / 5.0) * 5          # same rounding as the PDF summary
    lines = ["Subject: Re: 3D print request - final-year project robot (revised: %d small parts)" % n, "",
             "Hi Alex,", "",
             "Thanks for the advice. I have redesigned the robot as you suggested: the flat plates are now laser-cut from "
             "acrylic (I will contact Adam Woodruff about those), and only the 3D parts are left for printing.", "",
             "Please disregard my previous files. The revised job is attached: %d STL files (one piece per file) and a PDF "
             "job sheet with the size, material, infill and orientation of every piece." % n, "",
             "- The largest part is %.0f x %.0f mm, so it fits a standard printer (no large-bed machine needed)."
             % tuple(sorted(big["bbox"][:2], reverse=True)),
             "- All parts are already in print orientation and need no support material.",
             "- About %d g of filament in total, mostly PETG." % total_g, "",
             "Many thanks,", SUBMITTER]
    return "\n".join(lines)


def build(out, print_dir, manifest, log=print, results=()):
    date = datetime.date.today().strftime("%-d %B %Y")
    res = {r["id"]: r["status"] for r in results}
    geom_fail = ["%s %s" % (v, res.get(v, "not run")) for v in GEOM_CHECKS if res.get(v) != "PASS"]
    os.makedirs(print_dir, exist_ok=True)
    for d in os.listdir(print_dir):                  # current and stale batch folders (older revisions) are rebuilt / removed
        if d.startswith(BATCH_PREFIXES) and d not in FROZEN_BATCHES and os.path.isdir(os.path.join(print_dir, d)):
            shutil.rmtree(os.path.join(print_dir, d), ignore_errors=True)
    pdflatex = _pdflatex()
    summary = []
    for b in BATCHES:
        items = _items(out, manifest, b["kinds"])
        bdir = os.path.join(print_dir, b["key"])
        if b["key"] in FROZEN_BATCHES and os.path.isdir(bdir):
            from collections import Counter
            have = Counter(E.sha256(os.path.join(bdir, f)) for f in os.listdir(bdir) if f.lower().endswith(".stl"))
            need = Counter(E.sha256(it["src"]) for it in items for _ in range(it["qty"]))
            same = have == need
            summary.append((b, items, not same))
            log("print batch", b["key"], "FROZEN (already sent):", "identical to this build" if same else "DIFFERS")
            if not same:
                log("WARNING: the submitted print job differs from the parts generated now")
            continue
        os.makedirs(bdir)
        for it in items:                              # workshop rule: one physical piece per STL file
            for q in range(it["qty"]):
                fn = it["file"] if it["qty"] == 1 else "%s_%dof%d.stl" % (it["base"], q + 1, it["qty"])
                shutil.copyfile(it["src"], os.path.join(bdir, fn))
                if E.sha256(os.path.join(bdir, fn)) != E.sha256(it["src"]):
                    raise RuntimeError("STL copy mismatch: " + fn)
        draft = any(it["hold"] for it in items) or bool(geom_fail)
        tmp = tempfile.mkdtemp(prefix="amr_sheet_")
        try:
            for it in items:
                it["png"] = it["id"] + ".png"
                render_preview(it["src"], os.path.join(tmp, it["png"]), MAT[it["mclass"]][2])
            texsrc = job_sheet_tex(b, items, date, geom_fail)
            with open(os.path.join(tmp, "sheet.tex"), "w") as f:
                f.write(texsrc)
            ok = False
            if pdflatex:
                for _ in range(2):                    # second pass resolves "page x of y"
                    r = subprocess.run([pdflatex, "-interaction=nonstopmode", "-halt-on-error", "sheet.tex"], cwd=tmp,
                                       stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
                ok = r.returncode == 0 and os.path.exists(os.path.join(tmp, "sheet.pdf"))
            if ok:
                shutil.copyfile(os.path.join(tmp, "sheet.pdf"), os.path.join(bdir, b["pdf"]))
            else:
                os.makedirs(os.path.join(out, "logs"), exist_ok=True)
                shutil.copytree(tmp, os.path.join(out, "logs", "job_sheet_" + b["key"]), dirs_exist_ok=True)
                log("WARNING: PDF job sheet for %s not built (pdflatex %s); LaTeX source kept in output/logs/"
                    % (b["key"], "missing" if not pdflatex else "failed"))
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
        summary.append((b, items, draft))
        if geom_fail:
            log("WARNING: printability checks not all PASS (%s): job sheets marked DRAFT" % ", ".join(geom_fail))
        log("print batch", b["key"], sum(it["qty"] for it in items), "files", "DRAFT" if draft else "READY")
    import laser_package as LP
    if LP.KEY in FROZEN_BATCHES and os.path.isdir(os.path.join(print_dir, LP.KEY)):
        # build into a scratch folder and compare every DXF with the files that were sent
        tmpd = tempfile.mkdtemp(prefix="amr_laser_check_")
        try:
            laser = LP.build(out, tmpd, manifest, lambda *a: None, results, date)

            def dxfs(root):
                return {os.path.relpath(os.path.join(dp, f), root): E.sha256(os.path.join(dp, f))
                        for dp, _, fs in os.walk(root) for f in fs if f.lower().endswith(".dxf")}
            same = dxfs(os.path.join(tmpd, LP.KEY)) == dxfs(os.path.join(print_dir, LP.KEY))
        finally:
            shutil.rmtree(tmpd, ignore_errors=True)
        laser["frozen"], laser["same"] = True, same
        log("laser batch", LP.KEY, "FROZEN (sent 2026-12-03):", "every DXF identical to this build" if same else "DIFFERS")
        if not same:
            log("WARNING: the laser files that were sent differ from the parts generated now")
    else:
        laser = LP.build(out, print_dir, manifest, log, results, date)
    _readme(print_dir, summary, date, laser)


def _readme(print_dir, summary, date, laser=None):
    import laser_package as LP
    L = ["# Workshop submission (auto-generated, do not edit)", "",
         "Generated %s from design %s by `run_pipeline.sh`. Re-run the pipeline after any change in `src/params.py`; "
         "folders that have already been sent are never rebuilt: the pipeline only proves that the design still produces "
         "exactly those files (V20 and the package check)." % (date, REVISION), "",
         "Rev F follows the 3D-print technician's reply (2026-12-02): the flat plates are laser-cut from acrylic and only the "
         "3D parts are printed. **Two packages, two technicians:**", "",
         "| Folder | Send to | Contents | Status |", "|---|---|---|---|"]
    for b, items, draft in summary:
        nh = sum(it["hold"] for it in items)
        if b["key"] in FROZEN_BATCHES:
            st = "**DIFFERS from the parts generated now - check V20**" if draft else "**sent - identical to this build**"
        else:
            st = ("**DRAFT**: %d part(s) BLOCKED - MEASUREMENT REQUIRED" % nh) if draft else "**READY to send**"
        L.append("| `%s/` | 3D-print technician (Alex Ottway) | %d STL + `%s` | %s |" % (
            b["key"], sum(it["qty"] for it in items), b["pdf"], st))
    if laser:
        if laser.get("frozen"):
            st = "**sent 2026-12-03 - every DXF identical to this build**" if laser["same"] else \
                "**DIFFERS from the parts generated now - check before cutting**"
        else:
            st = "**DRAFT**" if laser["draft"] else "**READY to send**"
        L.append("| `%s/` | laser-cutting technician (Adam Woodruff, electronics workshop) | %s | %s |" % (
            laser["key"], laser["contents"], st))
    if summary[0][0]["key"] in FROZEN_BATCHES and laser and laser.get("frozen"):
        L += ["", "Both jobs have been sent; nothing to send. Status 2026-12-08: the laser technician cuts the 6 mm parts "
              "(chassis plate + 2 shims) from workshop stock; the 3 mm sheet comes with the workshop's bulk Tilgear order "
              "(agreed with Mark Birkin). The all-6 mm Rev G files e-mailed on 2026-12-08 are **not** to be cut "
              "(`revisions/RevG_2026-12-08/`).", ""]
    else:
        L += ["", "How to send the 3D-print job: reply to Alex's e-mail, attach **every file in `%s/`** (all `.stl` files "
              "and the `.pdf`), do not zip." % summary[0][0]["key"], ""]
    for b, items, draft in summary:
        mb = sum(os.path.getsize(it["src"]) * it["qty"] for it in items) / 1e6
        L += ["Attachment size: about %.1f MB of STL files plus the PDF." % mb, ""]
    if laser:
        L += LP.readme_lines(laser)[2:] if laser.get("frozen") else LP.readme_lines(laser)
    L += ["## 3D print: check against the workshop rules (Alex Ottway's e-mail, `document/3d-print/document/email1.jpg`)", "",
          "| Rule | How this submission meets it |", "|---|---|",
          "| STL files only (no .step, no .zip) | only binary `.stl` files plus the PDF job sheet; nothing zipped |",
          "| Only 1 piece per STL file; multiple files are OK | every file is one closed solid (V01/V02); parts needed more than "
          "once are separate files (`_1of6` ... `_6of6`, `_1of2`, `_2of2`) |",
          "| X/Y/Z or bounding-box dimensions for each piece | in the PDF (one card per part) |",
          "| Special instructions (way up, no support material ...) | every STL is already in print orientation; the PDF gives "
          "the face on the bed, material, infill and walls; no part needs support material (V04) |",
          "| (reply 2026-12-02) flat parts better laser cut; large parts limited to one machine | all flat plates moved to the "
          "laser package; every printed part fits a standard %.0f x %.0f mm bed (V03) |" % FDM_BED[:2], ""]
    for b, items, draft in summary:
        holds = [it for it in items if it["hold"]]
        if holds:
            L += ["## BLOCKED items (measurement required) in `%s/`" % b["key"], "",
                  "| ID | File | Waiting for | How to clear |", "|---|---|---|---|"]
            for it in holds:
                L.append("| %s | `%s` | %s | %s |" % (it["id"], it["file"], it["why"], "; ".join(CLEAR.get(g, g) for g in it["groups"])))
            L.append("")
    L += ["## Not included on purpose", "",
          "- Fit-test coupons: owner decision 2026-12-02. Their STL files are still generated in `output/cad/stl/`.",
          "- STEP / FCStd files: the workshops take STL (printing) and DXF (laser). They are in `output/cad/`.",
          "- Superseded Rev E print files: `revisions/RevE_2026-12-02/SUPERSEDED_print_submission_RevE_DO_NOT_PRINT.zip`.",
          "- Rev G (all 6 mm, not adopted): `revisions/RevG_2026-12-08/SUPERSEDED_RevG_laser_cut_DO_NOT_CUT.zip`.", ""]
    if any(b["key"] not in FROZEN_BATCHES for b, _i, _d in summary) or (laser and not laser.get("frozen")):
        L += ["## E-mail texts", ""]
    for b, items, draft in summary:
        if b["key"] in FROZEN_BATCHES:
            continue                                  # already sent
        L += ["### To Alex Ottway (3D printing)%s" % (" - DRAFT: do not send until the BLOCKED items are cleared" if draft else ""),
              "", "```text", _email(b, items, draft), "```", ""]
    if laser and not laser.get("frozen"):
        L += ["### To Adam Woodruff (laser cutting): reply to his message of 2026-12-03", "", "```text", laser["email"], "```", ""]
    with open(os.path.join(print_dir, "README.md"), "w") as f:
        f.write("\n".join(L))
