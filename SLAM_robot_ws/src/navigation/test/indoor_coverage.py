"""Offline planner benchmark. Simulate ideal 2D rays, without Gazebo or Nav2."""

import math
from pathlib import Path
import sys

import numpy as np
from nav_msgs.msg import OccupancyGrid
from scipy import ndimage as nd

SRC = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(SRC / "navigation/scripts"))
import frontier_explorer as explorer  # noqa: E402


def main():
    s = 0.05
    raw = OccupancyGrid()
    raw.info.width, raw.info.height = 360, 280
    raw.info.resolution = s
    raw.info.origin.position.x, raw.info.origin.position.y = -9.0, -7.0
    raw.data = [-1] * (360 * 280)
    seen = explorer.grid(raw)
    y, x = np.indices(seen.shape)
    x, y = (x - 180 + 0.5) * s, (y - 140 + 0.5) * s
    walls = np.zeros_like(seen, bool)
    for a, b, u, v in explorer.boxes(SRC / "simulation/worlds/indoor_world.sdf").T:
        walls |= (abs(x - a) < u) & (abs(y - b) < v)
    clearance = nd.distance_transform_edt(~walls) * s
    labels, _ = nd.label(clearance >= explorer.R + 0.71 * s)
    reachable = labels == labels[140, 180]

    def observe(px, py, yaw):
        # Left camera offset and binocular field of view. Stop at the first hit.
        d = np.arange(0, 3.2, s / 2)
        angle = yaw + np.linspace(-0.6, 0.48, 155)[:, None]
        cx = px + 0.196 * np.cos(yaw) - 0.06 * np.sin(yaw)
        cy = py + 0.196 * np.sin(yaw) + 0.06 * np.cos(yaw)
        j = np.floor((cx + d * np.cos(angle) + 9) / s).astype(int).clip(0, 359)
        i = np.floor((cy + d * np.sin(angle) + 7) / s).astype(int).clip(0, 279)
        hits = walls[i, j]
        visible = np.cumsum(hits, axis=1) - hits == 0
        seen[i[visible], j[visible]] = hits[visible] * 100
        seen[(x - px)**2 + (y - py)**2 < 0.26**2] = 0

    def turn(at, start, end):
        delta = explorer.wrap(end - start)
        for yaw in np.linspace(start, start + delta, int(abs(delta) / 0.2) + 2):
            observe(*at, yaw)

    pose = (0.0, 0.0, 0.0)
    for yaw in np.arange(0, math.tau, 0.2):
        observe(0, 0, yaw)
    maps = dict.fromkeys(("raw", "global", "local"), raw)
    target, history, rooms = None, [], set()
    distance = 0.0
    for step in range(300):
        # Only the partially observed grid is passed to the planner.
        best, peak = explorer.plan(maps, pose, (0, 0, 0), [pose[:2]], history, target)
        if best is None:
            break
        goal, path, angle, _, final = best
        j, i = np.floor((path + [9, 7]) / s).astype(int).T
        assert reachable[i, j].all(), "Planned path left the safe connected area"
        heading = pose[2]
        if len(path) == 1:
            angle += heading
        else:
            dx, dy = path[-1] - path[0]
            heading = math.atan2(dy, dx)
            turn(path[0], pose[2], heading)
            for p in path[::4]:
                observe(*p, heading)
            distance += np.linalg.norm(np.diff(path, axis=0), axis=1).sum()
        turn(path[-1], heading, angle)
        pose = (*path[-1], angle)
        if abs(pose[1]) > 1.4:
            rooms.add((int((pose[0] + 9) / 4.5), np.sign(pose[1])))
        target = None if final else goal
        if final:
            history.append(goal)
    print(f"Rooms entered {len(rooms)}/8, path {distance:.1f} m, steps {step}")
    known = np.count_nonzero(seen[reachable] >= 0)
    print(f"Known reachable centres {known}/{reachable.sum()} ({known / reachable.sum():.2%})")
    print(f"Known free floor {np.mean(seen[~walls] >= 0):.2%}, residual gain {peak:.2f} m²")
    assert best is None and len(rooms) == 7 and np.mean(seen[reachable] >= 0) > 0.98


if __name__ == "__main__":
    main()
