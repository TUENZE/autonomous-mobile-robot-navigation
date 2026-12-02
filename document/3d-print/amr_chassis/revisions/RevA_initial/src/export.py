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


def export_parts(out):
    ensure(os.path.join(out, "stl"), os.path.join(out, "step"), os.path.join(out, "fcstd", "parts"),
           os.path.join(out, "workshop_stl"))
    reg = A.registry()
    shapes = dict(A.printed())
    shapes.update(A.extras())
    manifest = []
    for n, s in shapes.items():
        e = reg[n]
        po = A.print_oriented(s, e)
        stl = os.path.join(out, "stl", n + ".stl")
        write_stl(po, stl)
        s.exportStep(os.path.join(out, "step", n + ".step"))
        doc = App.newDocument(n)
        o = doc.addObject("Part::Feature", n)
        o.Shape = s
        o.Label = n
        doc.recompute()
        doc.saveAs(os.path.join(out, "fcstd", "parts", n + ".FCStd"))
        App.closeDocument(doc.Name)
        b = po.BoundBox
        kind = "production" if n in A.printed() else ("coupon" if n.startswith("C") else "optional")
        manifest.append(dict(name=n, file=n + ".stl", qty=e["qty"], kind=kind, bbox=(b.XLength, b.YLength, b.ZLength),
                             volume=s.Volume, material=e["mat"], orient=e["orient"], supports=e["supports"],
                             blockers=e["blockers"], sha256=sha256(stl)))
    return manifest


def release_status(entry):
    """Manufacturing release logic: a part is RELEASED only if no blocking input is UNVERIFIED/PROVISIONAL."""
    open_items = []
    for key in entry["blockers"]:
        a, b = key.split(".")
        p = HW[a][b]
        if p.status in ("UNVERIFIED", "PROVISIONAL", "DERIVED") or (key == "estop.purchased" and not p.v):
            open_items.append("%s (%s)" % (key, p.status if key != "estop.purchased" else "not purchased"))
    return ("HOLD - verify: " + "; ".join(open_items)) if open_items else "RELEASED for print", open_items


def workshop_package(out, manifest):
    """One STL per PHYSICAL piece (workshop rule) + manifest with bbox and instructions."""
    wdir = os.path.join(out, "workshop_stl")
    for f in os.listdir(wdir):
        os.remove(os.path.join(wdir, f))
    lines = []
    for m in manifest:
        status, _ = release_status(dict(blockers=m["blockers"]))
        m["status"] = status
        if m["kind"] == "optional":
            continue
        src = os.path.join(out, "stl", m["file"])
        for i in range(m["qty"]):
            fn = m["name"] + ("" if m["qty"] == 1 else "_%d_of_%d" % (i + 1, m["qty"])) + ".stl"
            with open(src, "rb") as a, open(os.path.join(wdir, fn), "wb") as b:
                b.write(a.read())
            lines.append((fn, m))
    # CSV + markdown
    csv = ["file,part,kind,X_mm,Y_mm,Z_mm,material,orientation,supports,release_status"]
    md = ["# Workshop print manifest", "",
          "Units: millimetres. One physical part per STL. Bounding boxes are given in the print orientation already "
          "applied to the STL (Z = build height). Default settings unless stated: 0.2 mm layers, 3 perimeters (1.2 mm), "
          "4 top / 4 bottom layers, infill as stated. **Do not scale.** No support material is required for any part.", "",
          "| # | STL file | X | Y | Z | Material | Infill | Orientation (already applied) | Supports | Status |",
          "|---|---|---|---|---|---|---|---|---|---|"]
    from validate import INFILL
    for i, (fn, m) in enumerate(lines, 1):
        x, y, z = m["bbox"]
        inf = "%d %%" % round(100 * INFILL.get(m["name"], 0.2))
        csv.append('%s,%s,%s,%.1f,%.1f,%.1f,"%s","%s",%s,"%s"' % (fn, m["name"], m["kind"], x, y, z, m["material"], m["orient"],
                                                                  m["supports"], m["status"]))
        md.append("| %d | `%s` | %.1f | %.1f | %.1f | %s | %s | %s | %s | %s |" % (i, fn, x, y, z, m["material"], inf, m["orient"],
                                                                                    m["supports"], m["status"]))
    md += ["", "Special instructions:", "",
           "* `enclosure_shell` is printed **upside down** (top rim on the bed). Footprint 222 x 180 mm needs a bed of at least "
           "230 x 190 mm (e.g. Ultimaker S3/S5, Prusa MK4, Bambu X1/P1). A brim is not required for PETG/PLA.",
           "* `chassis_plate`, `deck_plate`, `top_cover`: large flat parts - use a clean, levelled bed; PETG preferred for the chassis plate.",
           "* `motor_mount_L/R`, `castor_spacer_*`, `xt60_bracket`: PETG (temperature / creep near the motors), 50-60 % infill.",
           "* Heat-set inserts (M3 x 5.7, M2.5 x 4) are installed by the project owner after printing, not by the workshop.",
           "* Print the C1-C6 coupons FIRST and confirm fits before printing parts marked HOLD.", ""]
    with open(os.path.join(out, "MANUFACTURING_MANIFEST.csv"), "w") as f:
        f.write("\n".join(csv) + "\n")
    with open(os.path.join(out, "MANUFACTURING_MANIFEST.md"), "w") as f:
        f.write("\n".join(md) + "\n")
    return lines


# ---------------------------------------------------------------------------
def assembly_fcstd(out, massinfo=None):
    ensure(os.path.join(out, "fcstd"))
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
    except Exception:
        pass
    doc.recompute()
    path = os.path.join(out, "fcstd", "AMR_chassis_assembly.FCStd")
    doc.saveAs(path)
    import Import
    Import.export(objs + hw_objs, os.path.join(out, "step", "AMR_chassis_assembly.step"))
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
    """2D cutting profiles of the plate-type parts (section through the plate)."""
    ensure(os.path.join(out, "dxf"))
    specs = [("chassis_plate", D["z_base_bot"] + 1.0), ("deck_plate", D["z_deck_bot"] + 1.0),
             ("top_cover", D["z_shell_top"] + 1.5), ("castor_spacer_L", D["z_base_bot"] - 1.0)]
    files = []
    for n, z in specs:
        s = A.printed()[n]
        sec = s.slice(V(0, 0, 1), z)
        edges = []
        for w in sec:
            edges += w.Edges
        p = os.path.join(out, "dxf", n + "_profile.dxf")
        _dxf_from_edges(edges, p)
        files.append(p)
    return files


# ---------------------------------------------------------------------------
NUM = re.compile(r"-?\d+\.?\d*(?:e-?\d+)?")


def _svg_bounds(svg):
    xs, ys = [], []
    for d in re.findall(r'd="([^"]+)"', svg):
        nums = [float(n) for n in NUM.findall(d)]
        xs += nums[0::2]; ys += nums[1::2]
    for tag in re.findall(r"<(?:circle|ellipse)[^>]*>", svg):
        cx = re.search(r'cx="([-\d.e]+)"', tag); cy = re.search(r'cy="([-\d.e]+)"', tag)
        r = re.search(r' r[x]?="([-\d.e]+)"', tag)
        if cx and cy:
            rr = float(r.group(1)) if r else 0
            xs += [float(cx.group(1)) - rr, float(cx.group(1)) + rr]; ys += [float(cy.group(1)) - rr, float(cy.group(1)) + rr]
    if not xs:
        return 0, 0, 1, 1
    return min(xs), min(ys), max(xs), max(ys)


def drawings(out, manifest):
    import TechDraw
    ensure(os.path.join(out, "drawings"))
    reg = A.registry()
    shapes = dict(A.printed()); shapes.update(A.extras())
    W, Hh = 420.0, 297.0     # A3 landscape
    files = []
    mf = {m["name"]: m for m in manifest}
    for n, s in shapes.items():
        views = [("TOP (view from +Z)", V(0, 0, 1)), ("FRONT (view from +X)", V(1, 0, 0)), ("SIDE (view from +Y)", V(0, 1, 0)),
                 ("ISOMETRIC", V(1, 1, 1))]
        frags = []
        for title, d in views:
            try:
                svg = TechDraw.projectToSVG(s, d)
            except Exception as ex:
                svg = ""
            frags.append((title, svg))
        slots = [(15, 20, 190, 125), (215, 20, 190, 125), (15, 150, 190, 105), (215, 150, 190, 105)]
        body = []
        for (title, svg), (x0, y0, w, h) in zip(frags, slots):
            bx0, by0, bx1, by1 = _svg_bounds(svg)
            sw, sh_ = max(bx1 - bx0, 1e-3), max(by1 - by0, 1e-3)
            sc = min((w - 10) / sw, (h - 16) / sh_, 2.0)
            tx = x0 + 5 + (w - 10 - sw * sc) / 2 - bx0 * sc
            ty = y0 + 12 + (h - 16 - sh_ * sc) / 2 - by0 * sc
            body.append('<rect x="%g" y="%g" width="%g" height="%g" fill="none" stroke="#999" stroke-width="0.3"/>' % (x0, y0, w, h))
            body.append('<text x="%g" y="%g" font-size="4" font-family="Helvetica">%s  (scale %.2f:1)</text>' % (x0 + 3, y0 + 6, title, sc))
            body.append('<g transform="translate(%g,%g) scale(%g)" fill="none" stroke="#000" stroke-width="%g">%s</g>' % (tx, ty, sc, 0.25 / sc, svg))
        m = mf.get(n, {})
        bb = m.get("bbox", (0, 0, 0))
        st = m.get("status", "")
        e = reg[n]
        tb = ["Part: %s" % n, "Qty: %s   Material: %s" % (e["qty"], e["mat"]),
              "Print bbox X/Y/Z: %.1f x %.1f x %.1f mm   Orientation: %s" % (bb[0], bb[1], bb[2], e["orient"]),
              "Release: %s" % st, "Units mm | Robot frame X fwd, Y left, Z up | Holes: M2 %.1f, M2.5 %.1f, M3 %.1f, M5 %.1f clearance; "
              "M3 insert %.1f, M2.5 insert %.1f" % (FDM["clr_M2"], FDM["clr_M25"], FDM["clr_M3"], FDM["clr_M5"], FDM["insert_M3_d"], FDM["insert_M25_d"]),
              "Generated by amr_chassis/src (FreeCAD %s) - dimensions are those of the 3D model; see STEP for full geometry" % ".".join(App.Version()[:3])]
        tbs = "".join('<text x="15" y="%g" font-size="3.6" font-family="Helvetica">%s</text>' % (262 + 5.5 * i, t.replace("&", "&amp;").replace("<", "&lt;")) for i, t in enumerate(tb))
        svg = ('<svg xmlns="http://www.w3.org/2000/svg" width="420mm" height="297mm" viewBox="0 0 420 297">'
               '<rect width="420" height="297" fill="white"/><rect x="5" y="5" width="410" height="287" fill="none" stroke="#000" stroke-width="0.5"/>'
               + "".join(body) + '<line x1="5" y1="257" x2="415" y2="257" stroke="#000" stroke-width="0.4"/>' + tbs + "</svg>")
        p = os.path.join(out, "drawings", n + ".svg")
        with open(p, "w") as f:
            f.write(svg)
        files.append(p)
    return files
