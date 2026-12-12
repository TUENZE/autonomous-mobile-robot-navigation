"""Rev F laser-cutting support: 2D profiles of the acrylic parts, DXF writer / reader, nesting, previews.

Every laser part is a prism (a 2D profile extruded through the sheet).  The profile is taken from the real B-rep face of
the generated solid (not re-derived from parameters), written as DXF R12 (layer CUT = red, closed POLYLINEs with arc
bulges + CIRCLEs; layer ENGRAVE = blue), then read back and compared with the face (V18).
"""
import math
import os
import FreeCAD as App
import Part
from params import LASER

V = App.Vector
ATOL = 1e-6

# axis -> rotation that maps the profile plane onto XY (proper rotations only, det = +1)
_MAP = {"z": App.Matrix(1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1),     # (x, y, z) -> (x, y, z)
        "x": App.Matrix(0, 1, 0, 0, 0, 0, 1, 0, 1, 0, 0, 0, 0, 0, 0, 1),     # (x, y, z) -> (y, z, x)
        "y": App.Matrix(1, 0, 0, 0, 0, 0, 1, 0, 0, -1, 0, 0, 0, 0, 0, 1)}    # (x, y, z) -> (x, z, -y)
_N = {"z": V(0, 0, 1), "x": V(1, 0, 0), "y": V(0, 1, 0)}


def flat_profile(shape, axis):
    """Return (face2d, thickness, offset, matrix): the profile face moved to the XY plane (z = 0, bbox min at the
    origin), the extent along the axis, and the transform used (for engrave paths)."""
    n = _N[axis]
    bb = shape.BoundBox
    lo = {"x": bb.XMin, "y": bb.YMin, "z": bb.ZMin}[axis]
    hi = {"x": bb.XMax, "y": bb.YMax, "z": bb.ZMax}[axis]
    cands = []
    for f in shape.Faces:
        if not isinstance(f.Surface, Part.Plane):
            continue
        if abs(abs(f.normalAt(0, 0).dot(n)) - 1.0) > 1e-7:
            continue
        c = f.BoundBox.Center
        if abs({"x": c.x, "y": c.y, "z": c.z}[axis] - hi) < 1e-6:
            cands.append(f)
    if len(cands) != 1:
        raise RuntimeError("profile face not unique (%d candidates)" % len(cands))
    f2 = cands[0].copy()
    f2.transformShape(_MAP[axis])                       # rigid rotation: keeps lines / circles analytic (exact arcs)
    f2 = f2.Faces[0] if f2.ShapeType != "Face" else f2
    b2 = f2.BoundBox
    off = V(-b2.XMin, -b2.YMin, -b2.ZMin)
    f2.translate(off)
    return f2, hi - lo, off, _MAP[axis]


def map_points(pts3d, matrix, off):
    out = []
    for p in pts3d:
        q = matrix.multVec(V(*p)) + off
        out.append((q.x, q.y))
    return out


# ---------------------------------------------------------------------------
# contours
# ---------------------------------------------------------------------------
def _traverse(w):
    """Ordered (edge, start point, end point) triples of a closed wire."""
    es = w.OrderedEdges
    vs = [v.Point for v in w.OrderedVertexes]
    out = []
    for i, e in enumerate(es):
        a = vs[i % len(vs)]
        b = vs[(i + 1) % len(vs)]
        p0, p1 = e.valueAt(e.FirstParameter), e.valueAt(e.LastParameter)
        if not (((p0 - a).Length < 1e-5 and (p1 - b).Length < 1e-5) or ((p1 - a).Length < 1e-5 and (p0 - b).Length < 1e-5)):
            raise RuntimeError("wire traversal mismatch at edge %d" % i)
        out.append((e, a, b))
    return out


def contour_segments(w):
    """Closed wire -> ('circle', cx, cy, r) or ('poly', [(x, y, bulge), ...]) in the wire's XY plane."""
    es = w.Edges
    if len(es) == 1 and isinstance(es[0].Curve, Part.Circle) and es[0].isClosed():
        c = es[0].Curve
        return ("circle", c.Center.x, c.Center.y, c.Radius)
    verts = []
    for e, a, b in _traverse(w):
        cur = e.Curve
        if isinstance(cur, (Part.Line, Part.LineSegment)):
            verts.append((a.x, a.y, 0.0))
        elif isinstance(cur, Part.Circle):
            c = cur.Center
            pm = e.valueAt(0.5 * (e.FirstParameter + e.LastParameter))
            ua, um = a - c, pm - c
            cr = ua.x * um.y - ua.y * um.x
            ang = math.atan2(abs(cr), ua.x * um.x + ua.y * um.y)        # start -> mid (always <= pi)
            theta = 2.0 * ang
            verts.append((a.x, a.y, math.copysign(math.tan(theta / 4.0), cr)))
        else:                                                       # (not expected) fall back to short chords
            pts = e.discretize(Deflection=0.005)
            if (pts[0] - a).Length > 1e-5:
                pts = list(reversed(pts))
            for p in pts[:-1]:
                verts.append((p.x, p.y, 0.0))
    return ("poly", verts)


def face_contours(face):
    """[(kind, data, is_outer)] for the outer wire and every hole."""
    outer = face.OuterWire
    res = [contour_segments(outer) + (True,)]
    for w in face.Wires:
        if w.isSame(outer):
            continue
        res.append(contour_segments(w) + (False,))
    return res


def _bulge_mid(p0, p1, b):
    mx, my = (p0[0] + p1[0]) / 2.0, (p0[1] + p1[1]) / 2.0
    dx, dy = p1[0] - p0[0], p1[1] - p0[1]
    L = math.hypot(dx, dy)
    rx, ry = dy / L, -dx / L                                         # right-hand normal of the chord
    s = b * L / 2.0
    return (mx + rx * s, my + ry * s)


def contour_wire(kind, data):
    if kind == "circle":
        cx, cy, r = data
        return Part.Wire([Part.makeCircle(r, V(cx, cy, 0), V(0, 0, 1))])
    verts = data
    edges = []
    n = len(verts)
    for i in range(n):
        x0, y0, b = verts[i]
        x1, y1, _ = verts[(i + 1) % n]
        if abs(b) < 1e-12:
            edges.append(Part.LineSegment(V(x0, y0, 0), V(x1, y1, 0)).toShape())
        else:
            mx, my = _bulge_mid((x0, y0), (x1, y1), b)
            edges.append(Part.Arc(V(x0, y0, 0), V(mx, my, 0), V(x1, y1, 0)).toShape())
    return Part.Wire(edges)


def contours_face(contours):
    """Rebuild a face from contours (outer + holes)."""
    outer = [c for c in contours if c[2]]
    holes = [c for c in contours if not c[2]]
    if len(outer) != 1:
        raise RuntimeError("expected one outer contour, got %d" % len(outer))
    f = Part.Face(contour_wire(outer[0][0], outer[0][1:-1] if outer[0][0] == "circle" else outer[0][1]))
    hf = [Part.Face(contour_wire(h[0], h[1:-1] if h[0] == "circle" else h[1])) for h in holes]
    if hf:
        f = f.cut(hf)
    return f


# ---------------------------------------------------------------------------
# DXF R12 (AutoCAD 12) writer / reader - read by every common laser package
# ---------------------------------------------------------------------------
LAYERS = (("CUT", 1), ("ENGRAVE", 5))


def _hdr(W, H):
    L = ["0", "SECTION", "2", "HEADER",
         "9", "$ACADVER", "1", "AC1009",
         "9", "$INSUNITS", "70", "4",
         "9", "$MEASUREMENT", "70", "1",
         "9", "$EXTMIN", "10", "0.0", "20", "0.0", "30", "0.0",
         "9", "$EXTMAX", "10", "%.4f" % W, "20", "%.4f" % H, "30", "0.0",
         "0", "ENDSEC",
         "0", "SECTION", "2", "TABLES",
         "0", "TABLE", "2", "LTYPE", "70", "1",
         "0", "LTYPE", "2", "CONTINUOUS", "70", "0", "3", "Solid line", "72", "65", "73", "0", "40", "0.0",
         "0", "ENDTAB",
         "0", "TABLE", "2", "LAYER", "70", "%d" % len(LAYERS)]
    for name, col in LAYERS:
        L += ["0", "LAYER", "2", name, "70", "0", "62", "%d" % col, "6", "CONTINUOUS"]
    L += ["0", "ENDTAB", "0", "ENDSEC", "0", "SECTION", "2", "ENTITIES"]
    return L


def _ent_circle(L, cx, cy, r, layer="CUT", col=1):
    L += ["0", "CIRCLE", "8", layer, "62", "%d" % col, "10", "%.4f" % cx, "20", "%.4f" % cy, "30", "0.0", "40", "%.4f" % r]


def _ent_poly(L, verts, layer="CUT", col=1, closed=True):
    L += ["0", "POLYLINE", "8", layer, "62", "%d" % col, "66", "1", "10", "0.0", "20", "0.0", "30", "0.0",
          "70", "1" if closed else "0"]
    for (x, y, b) in verts:
        L += ["0", "VERTEX", "8", layer, "62", "%d" % col, "10", "%.4f" % x, "20", "%.4f" % y, "30", "0.0"]
        if abs(b) > 1e-12:
            L += ["42", "%.8f" % b]
    L += ["0", "SEQEND", "8", layer]


def transform_contour(c, dx=0.0, dy=0.0, rot90=False, h=0.0):
    """Translate (and optionally rotate 90 deg CCW about the origin, then shift by the original height h) a contour."""
    def tp(x, y):
        if rot90:
            x, y = h - y, x
        return x + dx, y + dy
    if c[0] == "circle":
        x, y = tp(c[1], c[2])
        return ("circle", x, y, c[3], c[4])
    return ("poly", [tp(x, y) + (b,) for (x, y, b) in c[1]], c[2])


def write_dxf(path, pieces, W, H):
    """pieces: list of (contours, engrave_polylines). Every contour on CUT; engrave polylines on ENGRAVE."""
    L = _hdr(W, H)
    for contours, engr in pieces:
        for c in contours:
            if c[0] == "circle":
                _ent_circle(L, c[1], c[2], c[3])
            else:
                _ent_poly(L, c[1])
        for pl in engr:
            _ent_poly(L, [(x, y, 0.0) for (x, y) in pl], layer="ENGRAVE", col=5)
    L += ["0", "ENDSEC", "0", "EOF"]
    with open(path, "w", newline="\r\n") as f:                    # CR LF line ends: the safest choice for DXF readers
        f.write("\n".join(L) + "\n")


def read_dxf(path):
    """Minimal reader for the entities written above -> {layer: [contours]} (contour = ('circle', cx, cy, r) or
    ('poly', verts, closed))."""
    with open(path) as f:
        tok = [s.strip() for s in f.read().splitlines()]
    pairs = list(zip(tok[0::2], tok[1::2]))
    out = {}
    i = 0
    in_ent = False
    while i < len(pairs):
        code, val = pairs[i]
        if code == "2" and val == "ENTITIES":
            in_ent = True
        if in_ent and code == "0" and val == "CIRCLE":
            d = {}
            i += 1
            while pairs[i][0] != "0":
                d[pairs[i][0]] = pairs[i][1]
                i += 1
            out.setdefault(d.get("8", "0"), []).append(("circle", float(d["10"]), float(d["20"]), float(d["40"])))
            continue
        if in_ent and code == "0" and val == "POLYLINE":
            d = {}
            i += 1
            while pairs[i][0] != "0":
                d[pairs[i][0]] = pairs[i][1]
                i += 1
            verts = []
            while pairs[i][1] == "VERTEX":
                v = {}
                i += 1
                while pairs[i][0] != "0":
                    v[pairs[i][0]] = pairs[i][1]
                    i += 1
                verts.append((float(v["10"]), float(v["20"]), float(v.get("42", "0"))))
            if pairs[i][1] == "SEQEND":
                i += 1
            out.setdefault(d.get("8", "0"), []).append(("poly", verts, int(d.get("70", "0")) & 1 == 1))
            continue
        i += 1
    return out


def dxf_face(path):
    """Rebuild the cut profile face from a single-part DXF: the contour with the largest area is the outline."""
    ents = read_dxf(path).get("CUT", [])
    faces = []
    for c in ents:
        if c[0] == "circle":
            faces.append(Part.Face(contour_wire("circle", c[1:])))
        else:
            if not c[2]:
                raise RuntimeError("open polyline in %s" % path)
            faces.append(Part.Face(contour_wire("poly", c[1])))
    faces.sort(key=lambda f: -f.Area)
    f = faces[0]
    if len(faces) > 1:
        f = f.cut(faces[1:])
    return f, len(ents)


# ---------------------------------------------------------------------------
# manufacturability checks (V18)
# ---------------------------------------------------------------------------
def _signed_area(w):
    pts = w.discretize(Deflection=0.01)
    a = 0.0
    for p, q in zip(pts, pts[1:] + pts[:1]):
        a += p.x * q.y - q.x * p.y
    return 0.5 * a


def sharp_reentrant_corners(face, tol_deg=2.0):
    """Sharp (non-tangent) corners where the material angle exceeds 180 deg - crack starters in acrylic."""
    bad = []
    for w in face.Wires:
        outer = w.isSame(face.OuterWire)
        if len(w.Edges) == 1:
            continue
        ccw = _signed_area(w) > 0
        tr = _traverse(w)
        tans = []
        for e, a, b in tr:
            fwd = (e.valueAt(e.FirstParameter) - a).Length < 1e-5
            t0 = e.tangentAt(e.FirstParameter) if fwd else e.tangentAt(e.LastParameter) * -1
            t1 = e.tangentAt(e.LastParameter) if fwd else e.tangentAt(e.FirstParameter) * -1
            tans.append((V(t0).normalize(), V(t1).normalize(), b))
        for i in range(len(tans)):
            _t0, t_end, p = tans[i]
            t_start = tans[(i + 1) % len(tans)][0]
            cr = t_end.x * t_start.y - t_end.y * t_start.x
            ang = math.degrees(math.atan2(cr, t_end.x * t_start.x + t_end.y * t_start.y))
            if abs(ang) < tol_deg:
                continue
            turn = ang if ccw else -ang
            if (outer and turn < 0) or ((not outer) and turn > 0):
                bad.append((round(p.x, 2), round(p.y, 2)))
    return bad


def nonconvex_holes(face):
    """Internal cut-outs that are not convex. Every intended cut-out (circle, obround slot, rounded rectangle) is convex, so
    a non-convex one means two features merged (e.g. a screw hole running into a tie slot)."""
    bad = []
    for w in face.Wires:
        if w.isSame(face.OuterWire) or len(w.Edges) == 1:
            continue
        pts = w.discretize(Deflection=0.01)
        n = len(pts)
        signs = set()
        for i in range(n):
            a, b, c = pts[i - 1], pts[i], pts[(i + 1) % n]
            cr = (b.x - a.x) * (c.y - b.y) - (b.y - a.y) * (c.x - b.x)
            if abs(cr) > 1e-6:
                signs.add(cr > 0)
        if len(signs) > 1:
            bb = w.BoundBox
            bad.append((round(bb.Center.x, 1), round(bb.Center.y, 1)))
    return bad


def min_web(face, limit):
    """Smallest material ligament between two contours (outline included). Only pairs whose bounding boxes are within
    `limit` + 1 mm of each other are measured exactly."""
    ws = list(face.Wires)
    best = (1e9, None)
    boxes = [w.BoundBox for w in ws]
    for i in range(len(ws)):
        for j in range(i + 1, len(ws)):
            a, b = boxes[i], boxes[j]
            outer_pair = ws[i].isSame(face.OuterWire) or ws[j].isSame(face.OuterWire)
            if not outer_pair:
                gx = max(0.0, max(a.XMin, b.XMin) - min(a.XMax, b.XMax))
                gy = max(0.0, max(a.YMin, b.YMin) - min(a.YMax, b.YMax))
                if math.hypot(gx, gy) > limit + 1.0:
                    continue
            else:
                inner = b if ws[i].isSame(face.OuterWire) else a
                ob = a if ws[i].isSame(face.OuterWire) else b
                gap = min(inner.XMin - ob.XMin, ob.XMax - inner.XMax, inner.YMin - ob.YMin, ob.YMax - inner.YMax)
                if gap > limit + 1.0:
                    continue
            d = ws[i].distToShape(ws[j])[0]
            if d < best[0]:
                p = ws[i].distToShape(ws[j])[1][0][0]
                best = (d, (round(p.x, 1), round(p.y, 1)))
    return best


def min_feature(face):
    """Smallest cut feature: hole diameter / slot width (2 x smallest arc radius, or the smaller bbox side)."""
    m = 1e9
    for w in face.Wires:
        if w.isSame(face.OuterWire):
            continue
        rs = [e.Curve.Radius for e in w.Edges if isinstance(e.Curve, Part.Circle)]
        b = w.BoundBox
        cand = min([2 * r for r in rs] + [min(b.XLength, b.YLength)])
        m = min(m, cand)
    return m


# ---------------------------------------------------------------------------
# nesting (shelf first-fit, 90 deg rotation allowed)
# ---------------------------------------------------------------------------
def nest(items, W, H, margin, gap):
    """items: [(key, w, h)] -> sheets: [[(key, x, y, rot90)]] ; raises if a piece cannot fit an empty sheet.
    Deterministic: runs the shelf packer and a MaxRects packer under several piece orders and keeps the layout with
    the fewest sheets, then the smallest used extent (so the spare off-cut is as large as possible). The layout is then
    compacted: the sheet is shrunk (width, height, both) by bisection while the sheet count stays the same, so a layout
    made for a full sheet also fits the smallest off-cut that holds it."""
    dims = {k: (w, h) for k, w, h in items}

    def score(sheets):
        ext, turned = 0.0, 0
        for sh in sheets:
            ux = max(x + (dims[k][1] if r else dims[k][0]) for k, x, y, r in sh)
            uy = max(y + (dims[k][0] if r else dims[k][1]) for k, x, y, r in sh)
            ext += ux * uy
            turned += (ux >= uy) != (W >= H)       # tie-break: used area in the same orientation as the sheet
        return (len(sheets), round(ext, 6), turned)

    def best(w_, h_):
        c = _nest_candidates(items, w_, h_, margin, gap)
        return min(c, key=score) if c else None    # min() keeps the first of equal scores -> deterministic

    top = best(W, H)
    if top is None:
        big = max(items, key=lambda it: it[1] * it[2])
        raise RuntimeError("piece %s (%.0f x %.0f) does not fit a %.0f x %.0f sheet" % (big[0], big[1], big[2], W, H))
    n = len(top)
    found = [top]

    def shrink(w0, h0, axis):
        lo = max(min(w_, h_) for _, w_, h_ in items) + 2 * margin - 1.0
        hi = (w0, h0)[axis]
        keep = None
        while hi - lo > 1.0:
            mid = float(int((lo + hi) / 2.0))
            r = best(mid, h0) if axis == 0 else best(w0, mid)
            if r is not None and len(r) == n:
                hi, keep = mid, r
            else:
                lo = mid
        return hi, keep

    wmin, r_w = shrink(W, H, 0)
    hmin, r_h = shrink(W, H, 1)
    _, r_wh = shrink(wmin, H, 1)
    found += [r for r in (r_w, r_h, r_wh) if r is not None]
    return min(found, key=score)


def _nest_candidates(items, W, H, margin, gap):
    cands = []
    try:
        cands.append(_nest_shelf(items, W, H, margin, gap))
    except RuntimeError:
        pass
    orders = [lambda it: (-it[1] * it[2], it[0]), lambda it: (-max(it[1], it[2]), it[0]),
              lambda it: (-(it[1] + it[2]), it[0]), lambda it: (-min(it[1], it[2]), it[0])]
    for rule in ("bssf", "bl"):
        for key in orders:
            r = _nest_maxrects(sorted(items, key=key), W, H, margin, gap, rule)
            if r is not None:
                cands.append(r)
    return cands


def _nest_maxrects(items, W, H, margin, gap, rule):
    """MaxRects bin packing (Jylanki 2010) with 90 deg rotation. Each piece occupies (w + gap) x (h + gap) in a bin of
    (W - 2 margin + gap) x (H - 2 margin + gap), which keeps every piece >= gap apart and >= margin from the edge.
    rule 'bssf' = best short side fit, 'bl' = bottom-left. Returns None if a piece does not fit an empty sheet."""
    BW, BH = W - 2 * margin + gap, H - 2 * margin + gap
    eps = 1e-9
    sheets = []                                    # each: dict(free=[[x, y, w, h]], placed=[])

    def fits(fr, iw, ih):
        return iw <= fr[2] + eps and ih <= fr[3] + eps

    for key, w, h in items:
        best = None
        for si, sh in enumerate(sheets + [None]):
            frees = sh["free"] if sh is not None else [[0.0, 0.0, BW, BH]]
            for fr in frees:
                for (pw, ph, r) in ((w, h, False), (h, w, True)):
                    iw, ih = pw + gap, ph + gap
                    if not fits(fr, iw, ih):
                        continue
                    if rule == "bssf":
                        s = (min(fr[2] - iw, fr[3] - ih), max(fr[2] - iw, fr[3] - ih), fr[1], fr[0], r)
                    else:
                        s = (fr[1] + ih, fr[0], r)
                    if best is None or s < best[0]:
                        best = (s, si, fr[0], fr[1], iw, ih, r)
            if best is not None:
                break                              # first sheet (in order) that takes the piece
        if best is None:
            return None
        _, si, x, y, iw, ih, r = best
        if si == len(sheets):
            sheets.append(dict(free=[[0.0, 0.0, BW, BH]], placed=[]))
        sh = sheets[si]
        sh["placed"].append((key, margin + x, margin + y, r))
        new = []
        for fr in sh["free"]:
            if x >= fr[0] + fr[2] - eps or x + iw <= fr[0] + eps or y >= fr[1] + fr[3] - eps or y + ih <= fr[1] + eps:
                new.append(fr)
                continue
            if x > fr[0] + eps:
                new.append([fr[0], fr[1], x - fr[0], fr[3]])
            if x + iw < fr[0] + fr[2] - eps:
                new.append([x + iw, fr[1], fr[0] + fr[2] - x - iw, fr[3]])
            if y > fr[1] + eps:
                new.append([fr[0], fr[1], fr[2], y - fr[1]])
            if y + ih < fr[1] + fr[3] - eps:
                new.append([fr[0], y + ih, fr[2], fr[1] + fr[3] - y - ih])
        pruned = []
        for i, a in enumerate(new):                # drop free rectangles contained in another one
            if any(j != i and b[0] <= a[0] + eps and b[1] <= a[1] + eps and a[0] + a[2] <= b[0] + b[2] + eps and
                   a[1] + a[3] <= b[1] + b[3] + eps and (a != b or j < i) for j, b in enumerate(new)):
                continue
            pruned.append(a)
        sh["free"] = pruned
    return [sh["placed"] for sh in sheets]


def _nest_shelf(items, W, H, margin, gap):
    """Shelf first-fit packer (the Rev F original)."""
    order = sorted(items, key=lambda it: -max(it[1], it[2]) * min(it[1], it[2]))
    sheets = []                                    # each: dict(shelves=[[y, h, xcursor]], placed=[])
    for key, w, h in order:
        placed = False
        for sh in sheets:
            for shelf in sh["shelves"]:
                for (pw, ph, r) in ((w, h, False), (h, w, True)):
                    if ph <= shelf[1] + 1e-9 and shelf[2] + pw <= W - margin + 1e-9:
                        sh["placed"].append((key, shelf[2], shelf[0], r))
                        shelf[2] += pw + gap
                        placed = True
                        break
                if placed:
                    break
            if placed:
                break
            y_next = (sh["shelves"][-1][0] + sh["shelves"][-1][1] + gap) if sh["shelves"] else margin
            for (pw, ph, r) in sorted(((w, h, False), (h, w, True)), key=lambda o: o[1]):
                if y_next + ph <= H - margin + 1e-9 and margin + pw <= W - margin + 1e-9:
                    sh["shelves"].append([y_next, ph, margin + pw + gap])
                    sh["placed"].append((key, margin, y_next, r))
                    placed = True
                    break
            if placed:
                break
        if not placed:
            for (pw, ph, r) in sorted(((w, h, False), (h, w, True)), key=lambda o: o[1]):
                if margin + ph <= H - margin + 1e-9 and margin + pw <= W - margin + 1e-9:
                    sheets.append(dict(shelves=[[margin, ph, margin + pw + gap]], placed=[(key, margin, margin, r)]))
                    placed = True
                    break
        if not placed:
            raise RuntimeError("piece %s (%.0f x %.0f) does not fit a %.0f x %.0f sheet" % (key, w, h, W, H))
    return [sh["placed"] for sh in sheets]


# ---------------------------------------------------------------------------
# previews
# ---------------------------------------------------------------------------
def _path_of(face, dx=0.0, dy=0.0, rot90=False, h=0.0):
    from matplotlib.path import Path
    verts, codes = [], []
    for w in face.Wires:
        pts = w.discretize(Deflection=0.05)
        for k, p in enumerate(pts):
            x, y = (h - p.y, p.x) if rot90 else (p.x, p.y)
            verts.append((x + dx, y + dy))
            codes.append(Path.MOVETO if k == 0 else Path.LINETO)
        codes[-1] = Path.CLOSEPOLY
    return Path(verts, codes)


def render_part(face, engr, png, title=None):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import PathPatch
    b = face.BoundBox
    fig = plt.figure(figsize=(6.4, 6.4 * max(0.25, min(1.6, b.YLength / max(b.XLength, 1e-6)))), dpi=150)
    ax = fig.add_axes([0.02, 0.02, 0.96, 0.96])
    ax.add_patch(PathPatch(_path_of(face), facecolor="#cfe3f3", edgecolor="#c62828", lw=0.9))
    for pl in engr:
        xs = [p[0] for p in pl] + [pl[0][0]]
        ys = [p[1] for p in pl] + [pl[0][1]]
        ax.plot(xs, ys, color="#1565c0", lw=1.0)
    m = 0.03 * max(b.XLength, b.YLength)
    ax.set_xlim(-m, b.XLength + m)
    ax.set_ylim(-m, b.YLength + m)
    ax.set_aspect("equal")
    ax.set_axis_off()
    fig.savefig(png, dpi=150, transparent=False, facecolor="white")
    plt.close(fig)


def render_sheet(placed, faces, sizes, png, W, H, labels):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import PathPatch, Rectangle
    fig = plt.figure(figsize=(9.0, 9.0 * H / W + 0.2), dpi=150)
    ax = fig.add_axes([0.01, 0.01, 0.98, 0.98])
    ax.add_patch(Rectangle((0, 0), W, H, facecolor="#f4f6f8", edgecolor="#555555", lw=1.0, ls="--"))
    for key, x, y, r in placed:
        f = faces[key]
        w, h = sizes[key]
        ax.add_patch(PathPatch(_path_of(f, x, y, r, h), facecolor="#cfe3f3", edgecolor="#c62828", lw=0.5))
        pw, ph = (h, w) if r else (w, h)
        ax.text(x + pw / 2, y + ph / 2, labels[key], ha="center", va="center", fontsize=7, color="#1e2a33",
                fontweight="bold", bbox=dict(facecolor="white", alpha=0.75, edgecolor="none", pad=0.6))
    ax.set_xlim(-5, W + 5)
    ax.set_ylim(-5, H + 5)
    ax.set_aspect("equal")
    ax.set_axis_off()
    fig.savefig(png, dpi=150, facecolor="white")
    plt.close(fig)
