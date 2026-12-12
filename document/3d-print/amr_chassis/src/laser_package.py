"""Rev F laser-cutting submission (workshop reply 2026-12-02: flat parts -> laser-cut acrylic, contact: the electronics-
workshop laser technician).

    print_submission/AMR_RevF_laser_cut/
      AMR_RevF_laser_job_sheet.pdf                summary, how to cut, sheet layouts, one card per part
      AMR_RevF_acrylic_<t>mm_sheet<i>of<n>.dxf    the pieces already nested on LASER['sheet'] sheets  <- attach these
      single_part_files_same_pieces/<t>mm/        the SAME pieces, one per file (only if the technician prefers them)

Every DXF is written from the B-rep profile (laser.py) and read back here: each layout must contain exactly the pieces
listed, with the same total cut area.
"""
import os
import shutil
import subprocess
import tempfile
import assembly as A
import laser as L
from params import LASER
import print_package as PP

KEY = "AMR_RevF_laser_cut"
PDF = "AMR_RevF_laser_job_sheet.pdf"
SINGLE = "single_part_files_same_pieces"

NOTES = {
    "chassis_plate": "Main structural plate (the largest piece). The many 2.4 mm holes are tap holes: I tap them M3 by hand.",
    "deck_plate": "Electronics deck. The corner notches are intentional.",
    "top_cover": "Lid with fan vent slots and two cable slots.",
    "payload_plate": "Removable top plate with a 20 mm hole grid.",
    "panel_front": "Front enclosure panel with the two camera windows.",
    "panel_rear": "Rear enclosure panel.",
    "panel_left": "Left enclosure panel with vent slots.",
    "panel_right": "Right enclosure panel: vent slots, battery opening and connector notch (open at the bottom edge).",
    "plate_imu": "Small plate. The blue arrow is ENGRAVE only (light mark showing the forward direction): please do not cut it.",
    "castor_shim_3mm": "Castor levelling shim, 2 pieces.",
    "castor_shim_6mm": "Castor levelling shim, 2 pieces.",
}
SMALL = "Small mounting plate."


def _items(manifest):
    sel = [m for m in manifest if m.get("proc") == "LASER" and m["kind"] in ("production", "optional")]
    sel.sort(key=lambda m: (-m["sheet_t"], m["kind"] != "production", -m["bbox"][0] * m["bbox"][1]))
    out = []
    for i, m in enumerate(sel, 1):
        pr = A.laser_profile(m["name"])
        out.append(dict(id="L%02d" % i, name=m["name"], qty=m["qty"], t=m["sheet_t"], W=pr["W"], H=pr["H"],
                        face=pr["face"], contours=pr["contours"], engrave=pr["engrave"], readiness=m.get("readiness", ""),
                        hold=m.get("readiness", "").startswith("BLOCKED"), note=NOTES.get(m["name"], SMALL),
                        mass=LASER["density"] * pr["face"].Area * pr["t"] / 1000.0))
    return out


def _tex_card(it):
    rows = [("Sheet", r"\textbf{%s %g\,mm}" % (PP.tex(LASER["material"]), it["t"])),
            ("Size", r"\textbf{%.1f\,$\times$\,%.1f\,mm}" % (it["W"], it["H"])),
            ("Quantity", r"\textbf{%d}" % it["qty"]),
            ("Operations", "cut" + (r" + \textcolor{accent}{engrave (blue)}" if it["engrave"] else "")),
            ("Holes / cut-outs", "%d" % (len(it["contours"]) - 1)),
            ("Notes", PP.tex(it["note"]))]
    body = "\n".join(r"\textcolor{muted}{%s} & %s \\" % (a, b) for a, b in rows)
    return (r"\begin{tcolorbox}[enhanced,colback=white,colframe=accent,boxrule=0.7pt,arc=1.5mm,left=2.5mm,right=2.5mm,"
            r"top=1.5mm,bottom=1.5mm,colbacktitle=accent,fonttitle=\color{white},"
            r"title={\textbf{%s}\hspace{4mm}%s\hfill %g\,mm acrylic}]" % (it["id"], PP.tex(it["name"]), it["t"]) +
            r"\begin{minipage}[c]{0.46\linewidth}\centering\includegraphics[width=\linewidth,height=58mm,keepaspectratio]{%s}"
            r"\end{minipage}\hfill" % it["png"] +
            r"\begin{minipage}[c]{0.515\linewidth}\small\renewcommand{\arraystretch}{1.18}"
            r"\begin{tabularx}{\linewidth}{@{}>{\raggedright\arraybackslash}p{24mm}>{\raggedright\arraybackslash}X@{}}"
            + body + r"\end{tabularx}\end{minipage}\end{tcolorbox}")


def _spare_text(items, sheets, by_t, W, H):
    """Largest free rectangle left on each layout sheet (strip beyond the used extent), for the technician's test cuts."""
    out = []
    for t in sorted(by_t, reverse=True):
        for k, (ux, uy) in enumerate(sheets[t + 1000.0]):
            a, b = (W - ux, H), (W, H - uy)
            fw, fh = max(a, b, key=lambda r: r[0] * r[1])
            big = max(by_t[t], key=lambda i: i["W"] * i["H"])
            room = sorted([fw - 2 * LASER["sheet_margin"], fh - 2 * LASER["sheet_margin"]])
            fits = room[0] >= min(big["W"], big["H"]) and room[1] >= max(big["W"], big["H"])
            out.append(r"%g\,mm sheet%s about %.0f\,$\times$\,%.0f\,mm free%s" % (
                t, (" %d" % (k + 1)) if len(sheets[t]) > 1 else "", fw, fh,
                (r" (room for a second %s)" % big["id"]) if fits else ""))
    return "; ".join(out)


def _offcut_text(by_t, sheets):
    """Thick layouts that also fit a common off-cut (see _offcut_size): say so on the job sheet."""
    out = []
    for t in sorted(by_t, reverse=True):
        if t < 5.0 or len(sheets[t]) != 1:
            continue
        oc = _offcut_size(by_t[t])
        ux, uy = sheets[t + 1000.0][0]
        if oc and ux <= oc[0] + 1e-6 and uy <= oc[1] + 1e-6:
            out.append(r" The %g\,mm layout also fits a %.0f\,$\times$\,%.0f\,mm off-cut." % (t, oc[0], oc[1]))
    return "".join(out)


def _tex(items, sheets, date, draft):
    s = PP.PREAMBLE % dict(
        watermark=(r"\usepackage[text={DRAFT},color={red!11},scale=1.15]{draftwatermark}" if draft else ""),
        batch="acrylic parts", rev=PP.REVISION, date=date, author=PP.tex(PP.SUBMITTER), sheetname="Laser-cutting job sheet",
        footnote="DXF R12, 1:1, red = cut, blue = engrave",
        status_short=(r"\textbf{\color{warn}DRAFT: not for cutting yet}" if draft else r"\textbf{\color{ok}Ready to cut}"))
    W, H = LASER["sheet"]
    by_t = {}
    for it in items:
        by_t.setdefault(it["t"], []).append(it)
    L_ = [r"{\fontsize{20}{24}\selectfont\bfseries Laser-cutting request: acrylic parts}\par\vspace{3mm}",
          r"\renewcommand{\arraystretch}{1.3}\begin{tabularx}{\linewidth}{@{}p{40mm}X@{}}\toprule",
          r"\textcolor{muted}{Student} & \textbf{%s} \\" % PP.tex(PP.SUBMITTER),
          r"\textcolor{muted}{Supervisor} & %s \\" % PP.tex(PP.SUPERVISOR),
          r"\textcolor{muted}{Project} & %s (%s) \\" % (PP.tex(PP.PROJECT_TITLE), PP.tex(PP.PROGRAMME)),
          r"\textcolor{muted}{Date, design revision} & %s, %s \\ \midrule" % (date, PP.REVISION),
          r"\textcolor{muted}{Material} & \textbf{%s}, %.0f\,$\times$\,%.0f\,mm sheets, %s. Only two thicknesses: %s. \\" % (
              PP.tex(LASER["material"]), W, H, PP.tex(LASER["stock"]), " and ".join(r"\textbf{%g\,mm}" % t for t in sorted(by_t))),
          ]
    for t in sorted(by_t, reverse=True):
        its = by_t[t]
        nsh = len(sheets[t])
        L_.append(r"\textcolor{muted}{%g\,mm acrylic} & \textbf{%d pieces} (%d different parts: %s) on %d sheet layout%s of "
                  r"%.0f\,$\times$\,%.0f\,mm (%s) \\" % (
                      t, sum(i["qty"] for i in its), len(its), ", ".join(i["id"] for i in its), nsh, "s" if nsh > 1 else "",
                      W, H, "; ".join(r"sheet %d uses %.0f\,$\times$\,%.0f\,mm" % (k + 1, u[0], u[1])
                                      for k, u in enumerate(sheets[t + 1000.0]))))
    big = max(items, key=lambda i: i["W"] * i["H"])
    L_ += [r"\textcolor{muted}{Largest piece} & %.0f\,$\times$\,%.0f\,mm (%s, %g\,mm) \\" % (big["W"], big["H"], big["id"], big["t"]),
           r"\textcolor{muted}{Files} & one DXF per sheet layout (AutoCAD R12, units mm, scale 1:1): "
           r"\textcolor{red}{red = cut through}, \textcolor{blue}{blue = engrave only} (one small arrow on part "
           r"%s). The same pieces are also available as one file per piece. \\" % (
               ", ".join(i["id"] for i in items if i["engrave"]) or "-"),
           r"\textcolor{muted}{Hole sizes} & drawn at the intended size; no kerf compensation needed. The 2.4\,mm holes are "
           r"tap holes (tapped M3 by hand afterwards), 3.3\,mm holes are M3 clearance, 2.8\,mm holes are M2.5 clearance. \\ \bottomrule\end{tabularx}\par\vspace{3mm}",
           r"{\small Each layout file fits on one %.0f\,$\times$\,%.0f\,mm sheet.%s Spare material for test cuts: %s. If the "
           r"cutter bed is smaller, please tell me its size: the layouts are generated by the design scripts and I can "
           r"re-arrange them.}\par\vspace{4mm}" % (W, H, _offcut_text(by_t, sheets), _spare_text(items, sheets, by_t, W, H))]
    s += "\n".join(L_) + "\n"
    s += r"{\Large\bfseries Sheet layouts}\par\vspace{1mm}{\small\color{muted}Each piece appears once per required copy. " \
         r"Dashed: %.0f\,$\times$\,%.0f\,mm sheet outline (not in the DXF).}\par\vspace{2mm}" % (W, H) + "\n"
    for t in sorted(by_t, reverse=True):
        for k, png in enumerate(sheets[t + 2000.0]):
            s += (r"\begin{center}{\small\bfseries %g\,mm acrylic, sheet %d of %d: \texttt{%s}}\par\smallskip"
                  r"\includegraphics[width=0.92\linewidth]{%s}\end{center}" % (
                      t, k + 1, len(sheets[t]), PP.tex(sheets[t + 3000.0][k]), png)) + "\n"
    s += r"\newpage{\Large\bfseries Part details}\par\vspace{1mm}{\small\color{muted}Red outline = cut, blue = engrave. " \
         r"Sizes are the outer dimensions of the flat piece.}\par\vspace{2mm}" + "\n"
    for it in items:
        s += _tex_card(it) + "\n" + r"\vspace{3mm}" + "\n"
    s += r"\end{document}" + "\n"
    return s


def _offcut_size(its):
    """Smallest common offcut size (from a short list) that takes all these pieces on one sheet."""
    pcs = [("%s#%d" % (it["name"], q), it["W"], it["H"]) for it in its for q in range(it["qty"])]
    for W, H in ((250.0, 200.0), (300.0, 200.0), (300.0, 250.0), (300.0, 300.0), (400.0, 300.0)):
        try:
            if len(L.nest(pcs, W, H, LASER["sheet_margin"], LASER["part_gap"])) == 1:
                return W, H
        except RuntimeError:
            pass
    return None


def _email(items, sheets):
    """Reply to the laser technician's 2026-12-03 message (usual cutters down, a smaller cutter in use, the student
    supplies the acrylic). The first request (2026-12-02) has been sent; this one sends the re-nested files and asks
    only one question (owner decision 2026-12-03): a workshop offcut for the thick parts, which use a small part of a
    600 x 400 sheet. The cutter bed is not asked about: the workshop chose the 600 x 400 stock."""
    W, H = LASER["sheet"]
    ts = sorted({it["t"] for it in items}, reverse=True)
    lay = " and ".join("%d of %g mm" % (len(sheets[t]), t) for t in ts)
    thick = [t for t in ts if t >= 5.0]
    lines = ["Subject: Re: Laser cutting request - final-year project robot chassis", "",
             "Hi Adam,", "",
             "Thanks for the update. I'll order the acrylic from Tilgear through Mark, in %.0f x %.0f mm sheets. I've "
             "re-arranged the files to suit: each DXF now fits on one %.0f x %.0f mm sheet (%s). The updated files and job "
             "sheet are attached; please use these instead of the earlier ones." % (W, H, W, H, lay)]
    if thick:
        t6 = thick[0]
        its6 = sorted([i for i in items if i["t"] == t6], key=lambda i: -i["W"] * i["H"])
        oc = _offcut_size(its6)
        if oc:
            label = {"chassis_plate": "base plate", "castor_shim_6mm": "shim"}
            what = " and ".join("%s %.0f x %.0f mm %s%s" % ("one" if i["qty"] == 1 else "two" if i["qty"] == 2 else str(i["qty"]),
                                                          i["W"], i["H"], label.get(i["name"], i["name"]),
                                                          "" if i["qty"] == 1 else "s") for i in its6)
            big, mg = its6[0], LASER["sheet_margin"]
            lines += ["", "One quick question: do you have a %g mm offcut I could use? The %g mm parts are only %s, so a "
                      "whole %.0f x %.0f mm sheet would be mostly wasted. All %d pieces fit on a %.0f x %.0f mm piece. If "
                      "your offcuts are smaller, the %s needs about %.0f x %.0f mm, and the %ss can be cut from any small "
                      "scrap. If you have one, I'll only buy the 3 mm sheet." % (
                          t6, t6, what, W, H, sum(i["qty"] for i in its6), oc[0], oc[1],
                          label.get(big["name"], big["name"]), big["W"] + 2 * mg, big["H"] + 2 * mg,
                          label.get(its6[-1]["name"], its6[-1]["name"]))]
    lines += ["", "Thanks,", PP.SUBMITTER.split()[0]]
    return "\n".join(lines)


def build(out, print_dir, manifest, log=print, results=(), date=""):
    items = _items(manifest)
    res = {r["id"]: r["status"] for r in results}
    geom_fail = [v for v in ("V01", "V18", "V19") if res.get(v) != "PASS"]
    draft = any(it["hold"] for it in items) or bool(geom_fail)
    bdir = os.path.join(print_dir, KEY)
    if os.path.isdir(bdir):
        shutil.rmtree(bdir)
    os.makedirs(bdir)
    W, H = LASER["sheet"]
    mg, gap = LASER["sheet_margin"], LASER["part_gap"]
    sheets = {}                                 # t -> [file], t+1000 -> used extents, t+2000 -> pngs, t+3000 -> names
    tmp = tempfile.mkdtemp(prefix="amr_laser_")
    try:
        byname = {it["name"]: it for it in items}
        for t in sorted({it["t"] for it in items}, reverse=True):
            its = [it for it in items if it["t"] == t]
            # single-part files (one piece per file, like the 3D-print rule)
            sd = os.path.join(bdir, SINGLE, "%gmm" % t)
            os.makedirs(sd, exist_ok=True)
            for it in its:
                for q in range(it["qty"]):
                    fn = "AMR_%s_%s%s.dxf" % (it["id"], it["name"], "" if it["qty"] == 1 else "_%dof%d" % (q + 1, it["qty"]))
                    L.write_dxf(os.path.join(sd, fn), [(it["contours"], it["engrave"])], it["W"], it["H"])
                    f2, n2 = L.dxf_face(os.path.join(sd, fn))
                    if abs(f2.Area - it["face"].Area) > 1e-3 * it["face"].Area or n2 != len(it["contours"]):
                        raise RuntimeError("single-part DXF read-back mismatch: " + fn)
            # nested sheet layouts
            pieces = [("%s#%d" % (it["name"], q), it["W"], it["H"]) for it in its for q in range(it["qty"])]
            placed = L.nest(pieces, W, H, mg, gap)
            for sheet in placed:                                    # independent check of the nesting result
                rects = []
                for key, x, y, r in sheet:
                    it = byname[key.split("#")[0]]
                    pw, ph = (it["H"], it["W"]) if r else (it["W"], it["H"])
                    if x < mg - 1e-6 or y < mg - 1e-6 or x + pw > W - mg + 1e-6 or y + ph > H - mg + 1e-6:
                        raise RuntimeError("nesting: %s outside the sheet" % key)
                    for (a0, b0, a1, b1) in rects:
                        if x < a1 + gap - 1e-6 and a0 < x + pw + gap - 1e-6 and y < b1 + gap - 1e-6 and b0 < y + ph + gap - 1e-6:
                            raise RuntimeError("nesting: %s overlaps another piece" % key)
                    rects.append((x, y, x + pw, y + ph))
            files, used, pngs, names = [], [], [], []
            for k, sheet in enumerate(placed):
                content, area, ncont = [], 0.0, 0
                ux = uy = 0.0
                for key, x, y, r in sheet:
                    it = byname[key.split("#")[0]]
                    cons = [L.transform_contour(c, x, y, r, it["H"]) for c in it["contours"]]
                    eng = []
                    for pl in it["engrave"]:
                        eng.append([((it["H"] - py) + x, px + y) if r else (px + x, py + y) for (px, py) in pl])
                    content.append((cons, eng))
                    area += it["face"].Area
                    ncont += len(it["contours"])
                    pw, ph = (it["H"], it["W"]) if r else (it["W"], it["H"])
                    ux, uy = max(ux, x + pw), max(uy, y + ph)
                name = "AMR_RevF_acrylic_%gmm_sheet%dof%d.dxf" % (t, k + 1, len(placed))
                path = os.path.join(bdir, name)
                L.write_dxf(path, content, W, H)
                ents = L.read_dxf(path).get("CUT", [])
                if len(ents) != ncont:
                    raise RuntimeError("sheet layout %s: %d contours read back, %d expected" % (name, len(ents), ncont))
                files.append(path)
                used.append((ux + mg, uy + mg))
                png = "sheet_%g_%d.png" % (t, k + 1)
                faces = {kk.split("#")[0]: byname[kk.split("#")[0]]["face"] for kk, _x, _y, _r in sheet}
                sizes = {kk.split("#")[0]: (byname[kk.split("#")[0]]["W"], byname[kk.split("#")[0]]["H"]) for kk, _x, _y, _r in sheet}
                labels = {kk.split("#")[0]: byname[kk.split("#")[0]]["id"] for kk, _x, _y, _r in sheet}
                sheet_nohash = [(kk.split("#")[0], xx, yy, rr) for kk, xx, yy, rr in sheet]
                L.render_sheet(sheet_nohash, faces, sizes, os.path.join(tmp, png), W, H, labels)
                pngs.append(png)
                names.append(name)
            sheets[t], sheets[t + 1000.0], sheets[t + 2000.0], sheets[t + 3000.0] = files, used, pngs, names
        for it in items:
            it["png"] = it["id"] + ".png"
            L.render_part(it["face"], it["engrave"], os.path.join(tmp, it["png"]))
        with open(os.path.join(tmp, "sheet.tex"), "w") as f:
            f.write(_tex(items, sheets, date, draft))
        ok = False
        pdflatex = PP._pdflatex()
        if pdflatex:
            for _ in range(2):
                r = subprocess.run([pdflatex, "-interaction=nonstopmode", "-halt-on-error", "sheet.tex"], cwd=tmp,
                                   stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
            ok = r.returncode == 0 and os.path.exists(os.path.join(tmp, "sheet.pdf"))
        if ok:
            shutil.copyfile(os.path.join(tmp, "sheet.pdf"), os.path.join(bdir, PDF))
        else:
            shutil.copytree(tmp, os.path.join(out, "logs", "laser_job_sheet"), dirs_exist_ok=True)
            log("WARNING: laser job sheet PDF not built; LaTeX source kept in output/logs/laser_job_sheet")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    nfiles = sum(len(sheets[t]) for t in sheets if t < 1000)
    npieces = sum(it["qty"] for it in items)
    log("laser batch", KEY, npieces, "pieces on", nfiles, "sheet layouts", "DRAFT" if draft else "READY")
    return dict(key=KEY, draft=draft, items=items, sheets=sheets, email=_email(items, sheets),
                contents="%d sheet-layout DXF + `%s` (+ `%s/`: %d single-piece DXF)" % (nfiles, PDF, SINGLE, npieces))


def readme_lines(lz):
    items, sheets = lz["items"], lz["sheets"]
    L_ = ["How to send the laser job: reply to Adam Woodruff's e-mail of 2026-12-03 (electronics workshop), attach the "
          "**%s** and the **%d sheet-layout DXF files** in `%s/` (not the `%s/` subfolder - it holds the same pieces "
          "again, one per file, only send it if he asks). They replace the 600 x 300 mm layouts sent on 2026-12-02 (same "
          "pieces, re-arranged for the %.0f x %.0f mm sheets being ordered)." % (
              PDF, sum(len(sheets[t]) for t in sheets if t < 1000), KEY, SINGLE, LASER["sheet"][0], LASER["sheet"][1]), "",
          "## Laser-cut parts (acrylic)", "",
          "| ID | Part | Sheet | Size (mm) | Qty | Readiness |", "|---|---|---|---|---|---|"]
    for it in items:
        L_.append("| %s | `%s` | %g mm | %.1f x %.1f | %d | %s |" % (it["id"], it["name"], it["t"], it["W"], it["H"], it["qty"],
                                                                     it["readiness"]))
    L_.append("")
    return L_
