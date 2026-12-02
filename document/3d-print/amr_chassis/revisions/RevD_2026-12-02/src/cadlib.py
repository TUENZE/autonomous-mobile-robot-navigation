"""Small geometry helper library on top of FreeCAD Part (OpenCASCADE)."""
import math
import FreeCAD as App
import Part

V = App.Vector


def box(x0, x1, y0, y1, z0, z1):
    x0, x1 = min(x0, x1), max(x0, x1)
    y0, y1 = min(y0, y1), max(y0, y1)
    z0, z1 = min(z0, z1), max(z0, z1)
    return Part.makeBox(x1 - x0, y1 - y0, z1 - z0, V(x0, y0, z0))


def cyl_z(r, x, y, z0, z1):
    return Part.makeCylinder(r, z1 - z0, V(x, y, min(z0, z1)), V(0, 0, 1))


def cyl_y(r, x, z, y0, y1):
    return Part.makeCylinder(r, abs(y1 - y0), V(x, min(y0, y1), z), V(0, 1, 0))


def cyl_x(r, y, z, x0, x1):
    return Part.makeCylinder(r, abs(x1 - x0), V(min(x0, x1), y, z), V(1, 0, 0))


def cyl_axis(r, p0, p1):
    p0, p1 = V(*p0), V(*p1)
    d = p1 - p0
    return Part.makeCylinder(r, d.Length, p0, d.normalize())


def cone_z(r0, r1, x, y, z0, z1):
    return Part.makeCone(r0, r1, z1 - z0, V(x, y, z0), V(0, 0, 1))


def polygon_prism_z(pts, z0, z1):
    pts3 = [V(p[0], p[1], z0) for p in pts] + [V(pts[0][0], pts[0][1], z0)]
    f = Part.Face(Part.makePolygon(pts3))
    return f.extrude(V(0, 0, z1 - z0))


def hex_z(af, x, y, z0, z1, rot=0.0):
    r = af / math.sqrt(3.0)
    pts = [(x + r * math.cos(math.radians(rot + 60 * i)), y + r * math.sin(math.radians(rot + 60 * i))) for i in range(6)]
    return polygon_prism_z(pts, z0, z1)


def rrect_face(x0, x1, y0, y1, r, z=0.0):
    """Rounded-rectangle face in the XY plane at height z."""
    r = min(r, (x1 - x0) / 2 - 1e-3, (y1 - y0) / 2 - 1e-3)
    if r <= 0.01:
        return Part.Face(Part.makePolygon([V(x0, y0, z), V(x1, y0, z), V(x1, y1, z), V(x0, y1, z), V(x0, y0, z)]))
    e = []
    e.append(Part.LineSegment(V(x0 + r, y0, z), V(x1 - r, y0, z)).toShape())
    e.append(Part.ArcOfCircle(Part.Circle(V(x1 - r, y0 + r, z), V(0, 0, 1), r), -math.pi / 2, 0).toShape())
    e.append(Part.LineSegment(V(x1, y0 + r, z), V(x1, y1 - r, z)).toShape())
    e.append(Part.ArcOfCircle(Part.Circle(V(x1 - r, y1 - r, z), V(0, 0, 1), r), 0, math.pi / 2).toShape())
    e.append(Part.LineSegment(V(x1 - r, y1, z), V(x0 + r, y1, z)).toShape())
    e.append(Part.ArcOfCircle(Part.Circle(V(x0 + r, y1 - r, z), V(0, 0, 1), r), math.pi / 2, math.pi).toShape())
    e.append(Part.LineSegment(V(x0, y1 - r, z), V(x0, y0 + r, z)).toShape())
    e.append(Part.ArcOfCircle(Part.Circle(V(x0 + r, y0 + r, z), V(0, 0, 1), r), math.pi, 1.5 * math.pi).toShape())
    return Part.Face(Part.Wire(Part.__sortEdges__(e)))


def rrect_prism(x0, x1, y0, y1, r, z0, z1):
    return rrect_face(x0, x1, y0, y1, r, z0).extrude(V(0, 0, z1 - z0))


def slot_z(x0, y0, x1, y1, w, z0, z1):
    """Stadium (obround) slot between two centre points."""
    r = w / 2.0
    s = cyl_z(r, x0, y0, z0, z1).fuse(cyl_z(r, x1, y1, z0, z1))
    L = math.hypot(x1 - x0, y1 - y0)
    if L > 1e-6:
        a = math.degrees(math.atan2(y1 - y0, x1 - x0))
        b = box(0, L, -r, r, z0, z1)
        b.rotate(V(0, 0, 0), V(0, 0, 1), a)
        b.translate(V(x0, y0, 0))
        s = s.fuse(b)
    return s


def teardrop(r, p0, p1, up):
    """Horizontal hole (in print frame) with a 45 deg roof pointing along 'up'
    (vector in model frame, perpendicular to the hole axis). Self-supporting."""
    p0, p1, up = V(*p0), V(*p1), V(*up).normalize()
    ax = (p1 - p0)
    L = ax.Length
    axn = V(ax).normalize()
    c = Part.makeCylinder(r, L, p0, axn)
    side = axn.cross(up).normalize()
    k = r * math.sqrt(2.0)
    a = p0 + side * (r / math.sqrt(2)) + up * (r / math.sqrt(2))
    b = p0 - side * (r / math.sqrt(2)) + up * (r / math.sqrt(2))
    tip = p0 + up * k
    tri = Part.Face(Part.makePolygon([a, tip, b, p0, a]))
    roof = tri.extrude(axn * L)
    return c.fuse(roof)


def fuse(shapes):
    shapes = [s for s in shapes if s is not None]
    s = shapes[0]
    if len(shapes) > 1:
        s = s.fuse(shapes[1:])
    return s.removeSplitter()


def cut(shape, tools):
    tools = [t for t in tools if t is not None]
    if not tools:
        return shape
    return shape.cut(tools).removeSplitter()


def single_solid(shape):
    """Return the shape as one Solid (largest) and the number of solids found."""
    sols = shape.Solids
    if len(sols) == 1:
        return sols[0], 1
    big = max(sols, key=lambda s: s.Volume)
    return big, len(sols)


def mirror_y(shape):
    return shape.mirror(V(0, 0, 0), V(0, 1, 0))


def bb_dims(shape):
    b = shape.BoundBox
    return (b.XLength, b.YLength, b.ZLength)
