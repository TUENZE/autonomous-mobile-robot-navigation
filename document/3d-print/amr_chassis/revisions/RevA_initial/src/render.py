"""Off-screen renders of the real tessellated CAD geometry (matplotlib, flat-shaded)."""
import os
import math
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
import FreeCAD as App
import assembly as A

LIGHT = np.array([0.4, -0.5, 0.75]); LIGHT = LIGHT / np.linalg.norm(LIGHT)


def tris_of(shape, tol=0.6):
    pts, tri = shape.tessellate(tol)
    if not tri:
        return np.zeros((0, 3, 3))
    P = np.array([[p.x, p.y, p.z] for p in pts])
    T = np.array(tri)
    return P[T]


def _collection(items, view_dir):
    polys, cols = [], []
    for tris, col, alpha in items:
        if len(tris) == 0:
            continue
        n = np.cross(tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0])
        ln = np.linalg.norm(n, axis=1, keepdims=True); ln[ln == 0] = 1
        n = n / ln
        shade = 0.35 + 0.65 * np.abs(n @ LIGHT)
        c = np.clip(np.array(col)[None, :] * shade[:, None], 0, 1)
        rgba = np.concatenate([c, np.full((len(c), 1), alpha)], axis=1)
        polys.append(tris); cols.append(rgba)
    return np.concatenate(polys), np.concatenate(cols)


def draw(items, path, elev, azim, title, lims=None, size=(12, 9)):
    fig = plt.figure(figsize=size, dpi=110)
    ax = fig.add_subplot(111, projection="3d")
    polys, cols = _collection(items, None)
    pc = Poly3DCollection(polys, facecolors=cols, edgecolors="none", linewidths=0)
    ax.add_collection3d(pc)
    allp = polys.reshape(-1, 3)
    mn, mx = allp.min(0), allp.max(0)
    if lims:
        mn, mx = np.array(lims[0]), np.array(lims[1])
    c = (mn + mx) / 2; r = (mx - mn).max() / 2
    ax.set_xlim(c[0] - r, c[0] + r); ax.set_ylim(c[1] - r, c[1] + r); ax.set_zlim(c[2] - r, c[2] + r)
    ax.set_box_aspect((1, 1, 1))
    ax.view_init(elev=elev, azim=azim)
    ax.set_xlabel("X fwd [mm]"); ax.set_ylabel("Y left [mm]"); ax.set_zlabel("Z [mm]")
    ax.set_title(title, fontsize=11)
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


def render_all(out):
    os.makedirs(os.path.join(out, "renders"), exist_ok=True)
    pr = A.printed()
    hw = A.hardware()
    from assembly import PART_COLORS
    printed_items = {n: (tris_of(s), PART_COLORS.get(n, (0.6, 0.7, 0.85)), 1.0) for n, s in pr.items()}
    hw_body = [(tris_of(h["shape"]), h["color"], 1.0) for h in hw if h["kind"] == "body"]
    env = [(tris_of(h["shape"], 1.5), h["color"], 0.18) for h in hw if h["kind"] in ("envelope",) and not h["name"].endswith("_service")]
    full = list(printed_items.values()) + hw_body
    no_shell = [v for k, v in printed_items.items() if k not in ("enclosure_shell", "top_cover", "uwb_riser")] + hw_body
    no_deck = [v for k, v in printed_items.items() if k not in ("enclosure_shell", "top_cover", "uwb_riser", "deck_plate",
                                                                "plate_ssd", "plate_esp32", "plate_imu", "estop_tower",
                                                                "stereo_camera_bracket")]
    no_deck += [(tris_of(h["shape"]), h["color"], 1.0) for h in hw if h["kind"] == "body" and h["name"] not in
                ("pi5", "camera_0", "camera_1", "estop")]
    files = []
    jobs = [("01_assembly_iso_front_left.png", full, 22, -50, "Complete assembly (enclosure + cover fitted)"),
            ("02_assembly_iso_rear_right.png", full, 22, 130, "Complete assembly - rear right (battery door, XT60, e-stop)"),
            ("03_internal_deck_level.png", no_shell, 28, -55, "Enclosure and cover hidden - deck level (Pi 5, stereo bracket, e-stop tower)"),
            ("04_internal_chassis_level.png", no_deck, 35, -60, "Deck hidden - chassis level (battery bay, MDD10A, XT60, motor mounts)"),
            ("05_side_view.png", full, 0, -90, "Side elevation (from left, -Y view)"),
            ("06_front_view.png", full, 0, 0, "Front elevation (camera windows)"),
            ("07_top_view.png", no_shell, 90, -90, "Plan view without enclosure"),
            ("08_underside.png", full, -35, -60, "Underside (motor mounts, castor spacers, grid)"),
            ("09_envelopes_overlay.png", no_shell + env, 28, -55, "Packaging / service envelopes (translucent) on deck & chassis")]
    for fn, items, el, az, t in jobs:
        p = os.path.join(out, "renders", fn)
        draw(items, p, el, az, t)
        files.append(p)
    # drive-train close-up
    dt = [printed_items["motor_mount_L"], printed_items["chassis_plate"]] + \
         [(tris_of(h["shape"], 0.3), h["color"], 1.0) for h in hw if h["kind"] == "body" and h["name"].endswith("_L")
          and h["name"].split("_")[0] in ("motor", "wheel", "adapter", "m4")]
    p = os.path.join(out, "renders", "10_drive_train_closeup.png")
    draw(dt, p, 15, -30, "Left drive train: motor mount, FIT0185, Pololu 2687 adapter, 65 mm wheel",
         lims=((-45, 40, 0), (45, 150, 90)))
    files.append(p)
    # print-oriented parts sheet
    reg = A.registry()
    allp = dict(pr); allp.update(A.extras())
    names = list(allp.keys())
    cols_ = 5
    rows_ = int(math.ceil(len(names) / cols_))
    fig = plt.figure(figsize=(cols_ * 4, rows_ * 3.6), dpi=90)
    for i, n in enumerate(names):
        ax = fig.add_subplot(rows_, cols_, i + 1, projection="3d")
        s = A.print_oriented(allp[n], reg[n])
        tr = tris_of(s, 0.5)
        polys, cc = _collection([(tr, PART_COLORS.get(n, (0.55, 0.7, 0.9)), 1.0)], None)
        ax.add_collection3d(Poly3DCollection(polys, facecolors=cc, edgecolors="none"))
        b = s.BoundBox
        r = max(b.XLength, b.YLength, b.ZLength) / 2
        cx, cy, cz = (b.XMin + b.XMax) / 2, (b.YMin + b.YMax) / 2, (b.ZMin + b.ZMax) / 2
        ax.set_xlim(cx - r, cx + r); ax.set_ylim(cy - r, cy + r); ax.set_zlim(cz - r, cz + r)
        ax.set_box_aspect((1, 1, 1)); ax.view_init(25, -60); ax.set_axis_off()
        ax.set_title("%s\n%.0f x %.0f x %.0f mm (as printed)" % (n, b.XLength, b.YLength, b.ZLength), fontsize=8)
    fig.tight_layout()
    p = os.path.join(out, "renders", "11_parts_in_print_orientation.png")
    fig.savefig(p); plt.close(fig)
    files.append(p)
    return files
