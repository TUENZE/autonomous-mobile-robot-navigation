"""Exporters: FCStd (native), STEP, binary STL (print-oriented), DXF (2D profiles),
SVG multi-view drawings, manufacturing manifest."""
import os
import re
import math
import hashlib
import FreeCAD as App
import Part
import Mesh
import MeshPart
import assembly as A
from params import HW, D, FDM, hw

V = App.Vector


def ensure(*dirs):
    for d in dirs:
        os.makedirs(d, exist_ok=True)


# ---------------------------------------------------------------------------
def write_stl(shape, path):
    m = MeshPart.meshFromShape(Shape=shape, LinearDeflection=0.02, AngularDeflection=0.2, Relative=False)
    m.write(path)          # FreeCAD writes binary STL for *.stl
    return m


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        h.update(f.read())
    return h.hexdigest()


def cad(out, *sub):
    """All native/neutral CAD exports live under output/cad/{fcstd,step,stl,dxf}."""
    return os.path.join(out, "cad", *sub)


def clean_dir(d, exts):
    """Remove previous outputs so a part that no longer exists can never be picked up by mistake."""
    if os.path.isdir(d):
        for f in os.listdir(d):
            if f.lower().endswith(exts):
                os.remove(os.path.join(d, f))


def export_parts(out):
    """FDM parts -> print-oriented binary STL; LASER parts (Rev F) -> single-part DXF profile (laser.py). Every part also
    -> STEP + FCStd in the robot frame."""
    import laser as L
    ensure(cad(out, "stl"), cad(out, "step"), cad(out, "fcstd", "parts"), cad(out, "dxf"))
    clean_dir(cad(out, "stl"), (".stl",))
    clean_dir(cad(out, "step"), (".step",))
    clean_dir(cad(out, "fcstd", "parts"), (".fcstd",))
    clean_dir(cad(out, "dxf"), (".dxf",))
    reg = A.registry()
    shapes = dict(A.printed())
    shapes.update(A.extras())
    manifest = []
    for n, s in shapes.items():
        e = reg[n]
        if e.get("proc") == "LASER":
            pr = A.laser_profile(n)
            path = cad(out, "dxf", n + ".dxf")
            L.write_dxf(path, [(pr["contours"], pr["engrave"])], pr["W"], pr["H"])
            fn, bbox = n + ".dxf", (pr["W"], pr["H"], pr["t"])
        else:
            po = A.print_oriented(s, e)
            path = cad(out, "stl", n + ".stl")
            write_stl(po, path)
            b = po.BoundBox
            fn, bbox = n + ".stl", (b.XLength, b.YLength, b.ZLength)
        s.exportStep(cad(out, "step", n + ".step"))
        doc = App.newDocument(n)
        o = doc.addObject("Part::Feature", n)
        o.Shape = s
        o.Label = n
        doc.recompute()
        doc.saveAs(cad(out, "fcstd", "parts", n + ".FCStd"))
        App.closeDocument(doc.Name)
        kind = "production" if n in A.printed() else ("coupon" if n.startswith("C") else "optional")
        manifest.append(dict(name=n, file=fn, proc=e.get("proc", "FDM"), qty=e["qty"], kind=kind, bbox=bbox,
                             volume=s.Volume, material=e["mat"], orient=e["orient"], supports=e["supports"],
                             sheet_t=e.get("sheet_t"), blockers=e["blockers"], gate=e.get("gate", ""), sha256=sha256(path)))
    return manifest


def release_status(entry):
    """Manufacturing release logic: a part is RELEASED only if no blocking input is UNVERIFIED/PROVISIONAL."""
    open_items = []
    for key in entry["blockers"]:
        a, b = key.split(".")
        p = HW[a][b]
        if p.status in ("UNVERIFIED", "PROVISIONAL", "DERIVED", "MFR-APPROX"):
            open_items.append("%s (%s)" % (key, p.status))
    return ("HOLD - verify: " + "; ".join(open_items)) if open_items else "RELEASED for print", open_items


def release_manifest(out, manifest):
    """Engineering release record (internal): size, material, orientation and HOLD/RELEASED status of every
    printable design.  The workshop submission itself (renamed STLs + PDF job sheets) is built by
    print_package.py in ../print_submission/."""
    from validate import infill_of
    csv = ["part,process,kind,qty,file,X_mm,Y_mm,Z_mm,material,infill,walls,orientation,supports,readiness,release_gate,open_items"]
    md = ["# Manufacturing release manifest (auto-generated, internal)", "",
          "Units mm. Rev F: two processes. **FDM** = 3D printed: one STL per design in `output/cad/stl/`, already in print "
          "orientation (X / Y / Z = as printed, Z = build height). **LASER** = laser-cut acrylic: one DXF per design in "
          "`output/cad/dxf/` (X / Y = profile, Z = sheet thickness). This is the engineering record; the files for the "
          "workshops are in `print_submission/`.", "",
          "| # | Part | Process | Kind | Qty | X | Y | Z | Material | Infill | Walls | Orientation / form | Supports | Readiness | Release gate | Open items |",
          "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for i, m in enumerate(manifest, 1):
        m["status"], _ = release_status(m)
        x, y, z = m["bbox"]
        las = m.get("proc") == "LASER"
        inf = "-" if las else "%d %%" % round(100 * infill_of(m["name"]))
        wl = "-" if las else "%d" % A.registry()[m["name"]].get("walls", 3)
        rd = m.get("readiness", "")
        oi = "" if not rd.startswith("BLOCKED") else m.get("readiness_reason", "")
        gt = (("coupon %s - WAIVED by owner" % m["gate"]) if m["gate"] in D.get("waived_gates", {}) else ("coupon %s PASS" % m["gate"])) if m.get("gate") else "-"
        csv.append('%s,%s,%s,%d,%s,%.1f,%.1f,%.1f,"%s",%s,%s,"%s",%s,"%s","%s","%s"' % (
            m["name"], m.get("proc", "FDM"), m["kind"], m["qty"], m["file"], x, y, z, m["material"], inf, wl, m["orient"],
            m["supports"], rd, gt, oi))
        md.append("| %d | `%s` | %s | %s | %d | %.1f | %.1f | %.1f | %s | %s | %s | %s | %s | **%s** | %s | %s |" % (
            i, m["name"], m.get("proc", "FDM"), m["kind"], m["qty"], x, y, z, m["material"], inf, wl, m["orient"],
            m["supports"], rd, gt, oi))
    md += ["", "Readiness classes: READY FOR PRINT / READY FOR CUTTING; READY FOR FIT TEST (coupons); BLOCKED - MEASUREMENT "
           "REQUIRED (a critical input is not yet verified on the real hardware, see `docs/MEASUREMENT_CHECKLIST.md`); "
           "BLOCKED - DESIGN REVISION REQUIRED (a geometry check failed). Release gate: the part may be sent only after the "
           "named fit-test coupon has passed on the real hardware (motor mounts: C1, waived by the owner 2026-12-02). "
           "Re-run `./run_pipeline.sh` after any change.", ""]
    with open(os.path.join(out, "MANUFACTURING_MANIFEST.csv"), "w") as f:
        f.write("\n".join(csv) + "\n")
    with open(os.path.join(out, "MANUFACTURING_MANIFEST.md"), "w") as f:
        f.write("\n".join(md) + "\n")


# ---------------------------------------------------------------------------
def assembly_fcstd(out, massinfo=None):
    ensure(cad(out, "fcstd"), cad(out, "step"))
    doc = App.newDocument("AMR_Assembly")
    gp = doc.addObject("App::DocumentObjectGroup", "Printed_Parts")
    gh = doc.addObject("App::DocumentObjectGroup", "Purchased_Hardware")
    ge = doc.addObject("App::DocumentObjectGroup", "Envelopes_and_Keepouts")
    objs = []
    for n, s in A.printed().items():
        o = doc.addObject("Part::Feature", n); o.Shape = s; gp.addObject(o); objs.append(o)
    hw_objs = []
    for h in A.hardware():
        o = doc.addObject("Part::Feature", h["name"]); o.Shape = h["shape"]
        (gh if h["kind"] == "body" else ge).addObject(o)
        if h["kind"] == "body":
            hw_objs.append(o)
    try:
        sh = doc.addObject("Spreadsheet::Sheet", "Design_Parameters")
        r = 1
        sh.set("A1", "parameter"); sh.set("B1", "value"); sh.set("C1", "status / source")
        for grp, d in HW.items():
            for k, p in d.items():
                r += 1
                sh.set("A%d" % r, "'%s.%s" % (grp, k)); sh.set("B%d" % r, "'" + str(p.v)); sh.set("C%d" % r, "'%s - %s" % (p.status, p.source))
        for k, v in D.items():
            r += 1
            sh.set("A%d" % r, "'D.%s" % k); sh.set("B%d" % r, "'" + str(v)); sh.set("C%d" % r, "'design")
        # named key parameters with units (aliases usable in FreeCAD expressions, e.g. Design_Parameters.grid_pitch_mm)
        from params import PARAM_DOC
        from reports import _param_value
        r += 2
        sh.set("A%d" % r, "KEY PARAMETERS (alias = name with unit)")
        for alias, grp, key, desc in PARAM_DOC:
            r += 1
            val = _param_value(grp, key)
            sh.set("A%d" % r, "'" + alias); sh.set("C%d" % r, "'%s - %s" % (key, desc))
            if isinstance(val, (int, float)):
                sh.set("B%d" % r, "%s" % val)
                sh.setAlias("B%d" % r, alias)
            else:
                sh.set("B%d" % r, "'" + str(val))
    except Exception:
        pass
    doc.recompute()
    path = cad(out, "fcstd", "AMR_chassis_assembly.FCStd")
    doc.saveAs(path)
    import Import
    Import.export(objs + hw_objs, cad(out, "step", "AMR_chassis_assembly.step"))
    App.closeDocument(doc.Name)
    return path


# ---------------------------------------------------------------------------
def _dxf_from_edges(edges, path):
    L = ["0", "SECTION", "2", "ENTITIES"]

    def line(a, b):
        L.extend(["0", "LINE", "8", "0", "10", "%.4f" % a.x, "20", "%.4f" % a.y, "30", "0", "11", "%.4f" % b.x, "21", "%.4f" % b.y, "31", "0"])
    for e in edges:
        c = e.Curve
        if isinstance(c, Part.Line) or isinstance(c, Part.LineSegment):
            line(e.Vertexes[0].Point, e.Vertexes[-1].Point)
        elif isinstance(c, Part.Circle) and abs(abs(c.Axis.z) - 1) < 1e-6:
            if e.isClosed():
                L.extend(["0", "CIRCLE", "8", "0", "10", "%.4f" % c.Center.x, "20", "%.4f" % c.Center.y, "30", "0", "40", "%.4f" % c.Radius])
            else:
                a0, a1 = e.FirstParameter, e.LastParameter
                if c.Axis.z < 0:
                    a0, a1 = -a1, -a0
                p0 = e.valueAt(e.FirstParameter); p1 = e.valueAt(e.LastParameter)
                ang0 = math.degrees(math.atan2(p0.y - c.Center.y, p0.x - c.Center.x))
                ang1 = math.degrees(math.atan2(p1.y - c.Center.y, p1.x - c.Center.x))
                if c.Axis.z < 0:
                    ang0, ang1 = ang1, ang0
                L.extend(["0", "ARC", "8", "0", "10", "%.4f" % c.Center.x, "20", "%.4f" % c.Center.y, "30", "0",
                          "40", "%.4f" % c.Radius, "50", "%.4f" % ang0, "51", "%.4f" % ang1])
        else:
            pts = e.discretize(Deflection=0.01)
            for a, b in zip(pts[:-1], pts[1:]):
                line(a, b)
    L.extend(["0", "ENDSEC", "0", "EOF"])
    with open(path, "w") as f:
        f.write("\n".join(L) + "\n")


def export_dxf(out):
    """Rev F: the DXF files are the laser-cutting profiles written by export_parts (one per acrylic design)."""
    d = cad(out, "dxf")
    return sorted(os.path.join(d, f) for f in os.listdir(d) if f.endswith(".dxf")) if os.path.isdir(d) else []


# ---------------------------------------------------------------------------
def _view_matrix(d, up):
    z = V(*d).normalize()
    x = V(*up).cross(z).normalize()
    y = z.cross(x)
    return App.Matrix(x.x, x.y, x.z, 0, y.x, y.y, y.z, 0, z.x, z.y, z.z, 0, 0, 0, 0, 1)


def _project(shape, d, up):
    """Orthographic projection -> (visible polylines, hidden polylines) in screen mm (x right, y up)."""
    import TechDraw
    s2 = shape.copy()
    s2 = s2.transformGeometry(_view_matrix(d, up))
    res = TechDraw.project(s2, V(0, 0, 1))
    out = []
    for idx in (0, 2):
        polys = []
        c = res[idx] if idx < len(res) else None
        if c is not None and not c.isNull():
            for e in c.Edges:
                try:
                    pts = e.discretize(Deflection=0.03)
                except Exception:
                    continue
                polys.append([(p.x, p.y) for p in pts])
        out.append(polys)
    return out


HOLE_NAMES = {}


def _hole_table(shape):
    from params import LASER
    names = {FDM["clr_M2"]: "M2 clearance", FDM["clr_M25"]: "M2.5 clearance", FDM["clr_M3"]: "M3 clearance",
             FDM["clr_M4"]: "M4 clearance", FDM["clr_M5"]: "M5 clearance", FDM["insert_M3_d"]: "M3 heat-set insert",
             FDM["insert_M25_d"]: "M2.5 heat-set insert", FDM["selftap_M2_d"]: "M2 self-tap pilot", 5.6: "M5 pivot (free)",
             5.3: "M5 pivot (snug)", 37.6: "Motor gearbox collar", 14.0: "Motor boss clearance", 20.0: "Castor rivet recess",
             LASER["clr_M3"]: "M3 clearance (laser, drawn)", LASER["tap_M3"]: "M3 tap hole (laser, drawn; tap M3)",
             16.0: "Camera window"}
    groups = {}
    seen = set()
    for f in shape.Faces:
        sf = f.Surface
        if not isinstance(sf, Part.Cylinder):
            continue
        ax = sf.Axis
        c = sf.Center
        u, v = f.ParameterRange[0], f.ParameterRange[2]
        p = f.valueAt(u, v)
        n = f.normalAt(u, v)
        rel = p - c
        radial = rel - ax * rel.dot(ax)
        if n.dot(radial) >= 0:          # convex (boss) -> not a hole
            continue
        a = (round(abs(ax.x), 2), round(abs(ax.y), 2), round(abs(ax.z), 2))
        perp = c - ax * c.dot(ax)
        key = (round(2 * sf.Radius, 2), a, round(perp.x, 1), round(perp.y, 1), round(perp.z, 1))
        if key in seen:
            continue
        seen.add(key)
        axn = "X" if a[0] > 0.9 else "Y" if a[1] > 0.9 else "Z" if a[2] > 0.9 else "oblique"
        g = (key[0], axn)
        groups[g] = groups.get(g, 0) + 1
    rows = []
    for (dia, axn), nb in sorted(groups.items()):
        nm = min(names.items(), key=lambda kv: abs(kv[0] - dia))
        label = nm[1] if abs(nm[0] - dia) < 0.05 else ""
        rows.append("%3d x  dia %.2f  axis %s  %s" % (nb, dia, axn, label))
    return rows


def drawings(out, manifest):
    ensure(os.path.join(out, "drawings"))
    clean_dir(os.path.join(out, "drawings"), (".svg",))          # part drawings only; system drawings live in drawings/system
    reg = A.registry()
    shapes = dict(A.printed()); shapes.update(A.extras())
    files = []
    mf = {m["name"]: m for m in manifest}
    views = [("TOP (from +Z)", (0, 0, 1), (0, 1, 0)), ("FRONT (from +X)", (1, 0, 0), (0, 0, 1)),
             ("LEFT SIDE (from +Y)", (0, 1, 0), (0, 0, 1)), ("ISOMETRIC (front-left-top)", (1, 1, 0.8), (0, 0, 1))]
    slots = [(15, 12, 190, 128), (215, 12, 190, 128), (15, 146, 190, 104), (215, 146, 120, 104)]
    for n, s in shapes.items():
        body = []
        for (title, d, up), (x0, y0, w, h) in zip(views, slots):
            vis, hid = _project(s, d, up)
            pts = [p for pl in vis + hid for p in pl]
            if not pts:
                continue
            bx0 = min(p[0] for p in pts); bx1 = max(p[0] for p in pts)
            by0 = min(p[1] for p in pts); by1 = max(p[1] for p in pts)
            sw, sh_ = max(bx1 - bx0, 1e-3), max(by1 - by0, 1e-3)
            sc = min((w - 26) / sw, (h - 30) / sh_, 3.0)
            ox = x0 + 13 + (w - 26 - sw * sc) / 2
            oy = y0 + 14 + (h - 30 - sh_ * sc) / 2

            def T(p):
                return (ox + (p[0] - bx0) * sc, oy + (by1 - p[1]) * sc)
            body.append('<rect x="%g" y="%g" width="%g" height="%g" fill="none" stroke="#999" stroke-width="0.3"/>' % (x0, y0, w, h))
            body.append('<text x="%g" y="%g" font-size="3.8" font-family="Helvetica">%s   scale %.2f : 1</text>' % (x0 + 3, y0 + 5.5, title, sc))
            for pl in hid:
                body.append('<polyline fill="none" stroke="#777" stroke-width="0.18" stroke-dasharray="1.2,0.8" points="%s"/>' %
                            " ".join("%.2f,%.2f" % T(p) for p in pl))
            for pl in vis:
                body.append('<polyline fill="none" stroke="#000" stroke-width="0.35" points="%s"/>' % " ".join("%.2f,%.2f" % T(p) for p in pl))
            if not title.startswith("ISO"):
                ax0, ay1 = T((bx0, by0)); ax1, ay0 = T((bx1, by1))
                yd = ay1 + 6
                body.append('<line x1="%.2f" y1="%.2f" x2="%.2f" y2="%.2f" stroke="#c00" stroke-width="0.25" marker-start="url(#a)" marker-end="url(#a)"/>' % (ax0, yd, ax1, yd))
                body.append('<text x="%.2f" y="%.2f" font-size="3.2" fill="#c00" text-anchor="middle" font-family="Helvetica">%.1f</text>' % ((ax0 + ax1) / 2, yd - 1, sw))
                xd = ax1 + 6
                body.append('<line x1="%.2f" y1="%.2f" x2="%.2f" y2="%.2f" stroke="#c00" stroke-width="0.25" marker-start="url(#a)" marker-end="url(#a)"/>' % (xd, ay0, xd, ay1))
                body.append('<text x="%.2f" y="%.2f" font-size="3.2" fill="#c00" font-family="Helvetica" transform="rotate(-90 %.2f %.2f)" text-anchor="middle">%.1f</text>' % (xd - 1, (ay0 + ay1) / 2, xd - 1, (ay0 + ay1) / 2, sh_))
        holes = _hole_table(s)
        ht = ['<text x="340" y="%g" font-size="3.2" font-family="Helvetica">%s</text>' % (152 + 4.6 * i, t) for i, t in enumerate(["HOLE TABLE (unique holes)"] + holes[:20])]
        m = mf.get(n, {})
        bb = m.get("bbox", (0, 0, 0))
        e = reg[n]
        las = e.get("proc") == "LASER"
        tb = ["Part: %s      Qty: %s      Process: %s      Material: %s" % (n, e["qty"], "LASER CUT" if las else "3D PRINT (FDM)", e["mat"]),
              ("Profile %.1f x %.1f mm, sheet %.1f mm      DXF: output/cad/dxf/%s.dxf (red = cut, blue = engrave)" % (bb[0], bb[1], bb[2], n))
              if las else
              "As-printed bbox X/Y/Z: %.1f x %.1f x %.1f mm      Orientation: %s      Supports: %s" % (bb[0], bb[1], bb[2], e["orient"], e["supports"]),
              "Release: %s%s" % (m.get("readiness") or m.get("status", ""),
                                 ((" - release gate %s waived by the owner (2026-12-02): no fit test before printing" % m["gate"])
                                  if m["gate"] in D.get("waived_gates", {}) else
                                  (" - release gate: send only after fit-test coupon %s has PASSED on the real hardware" % m["gate"]))
                                 if m.get("gate") else ""),
              "Units mm | views in robot frame (X fwd, Y left, Z up) | third-angle-like independent views | red = overall size | dashed = hidden",
              "Source of truth: STEP/FCStd 3D model generated by amr_chassis/src (FreeCAD %s). Do not scale this sheet." % ".".join(App.Version()[:3])]
        tbs = "".join('<text x="15" y="%g" font-size="3.4" font-family="Helvetica">%s</text>' % (262 + 5.6 * i, t.replace("&", "&amp;").replace("<", "&lt;")) for i, t in enumerate(tb))
        svg = ('<svg xmlns="http://www.w3.org/2000/svg" width="420mm" height="297mm" viewBox="0 0 420 297">'
               '<defs><marker id="a" viewBox="0 0 6 6" refX="3" refY="3" markerWidth="3" markerHeight="3" orient="auto-start-reverse">'
               '<path d="M0,0 L6,3 L0,6 z" fill="#c00"/></marker></defs>'
               '<rect width="420" height="297" fill="white"/><rect x="5" y="5" width="410" height="287" fill="none" stroke="#000" stroke-width="0.5"/>'
               + "".join(body) + "".join(ht) + '<line x1="5" y1="256" x2="415" y2="256" stroke="#000" stroke-width="0.4"/>' + tbs + "</svg>")
        p = os.path.join(out, "drawings", n + ".svg")
        with open(p, "w") as f:
            f.write(svg)
        files.append(p)
    return files


# ---------------------------------------------------------------------------
def assumption_register(out_docs):
    """Auto-generated from params.HW so it can never drift from the CAD inputs."""
    import parts as P
    os.makedirs(out_docs, exist_ok=True)
    reg = A.registry()
    users = {}
    for n, e in reg.items():
        for b in e["blockers"]:
            users.setdefault(b, []).append(n)
    order = {"UNVERIFIED": 0, "MFR-APPROX": 1, "PROVISIONAL": 2, "DERIVED": 3, "DIST": 4, "USER": 5, "MFR": 6}
    md = ["# Hardware dimension & assumption register (auto-generated from `src/params.py`)", "",
          "Status: **MFR** manufacturer drawing/datasheet - **MFR-APPROX** manufacturer value given only as '~' - **DIST** "
          "distributor listing - **USER** owner's hardware specification - **DERIVED** calculated - **PROVISIONAL** design "
          "allowance - **UNVERIFIED** estimate that must be measured.", "",
          "Rows marked *blocks* hold the listed part(s) at **HOLD** in the manufacturing manifest until the value is "
          "measured and the status in `params.py` is changed to MFR/USER (measured).", "",
          "| Key | Value | Status | Source | Note | Blocks release of |", "|---|---|---|---|---|---|"]
    rows = []
    for g, d in HW.items():
        for k, p in d.items():
            rows.append((order.get(p.status, 9), "%s.%s" % (g, k), p))
    for _, key, p in sorted(rows, key=lambda r: (r[0], r[1])):
        v = p.v if not isinstance(p.v, float) else ("%g" % p.v)
        md.append("| `%s` | %s | %s | %s | %s | %s |" % (key, str(v).replace("|", "/"), p.status, p.source.replace("|", "/"),
                                                         p.note.replace("|", "/"), ", ".join(users.get(key, [])) or "-"))
    md += ["", "## Key design parameters (`params.D`)", "", "| Parameter | Value |", "|---|---|"]
    for k, v in D.items():
        md.append("| `%s` | %s |" % (k, str(v).replace("|", "/")))
    p = os.path.join(out_docs, "ASSUMPTION_REGISTER.md")
    with open(p, "w") as f:
        f.write("\n".join(md) + "\n")
    return p
