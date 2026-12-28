#!/usr/bin/env python3

import math
import time

import numpy as np
from scipy import ndimage

import rclpy
from rclpy.signals import SignalHandlerOptions
from rclpy.time import Time

from geometry_msgs.msg import PoseStamped
from nav2_simple_commander.robot_navigator import BasicNavigator, TaskResult
from tf2_ros import Buffer, TransformException, TransformListener


# Exploration parameters
NEAR = 2.0
NEAR_PATH = 2.5
DETOUR = 2.5

MODES = ("FORWARD", "LOCAL", "GLOBAL", "FALLBACK")


class RetryLater(Exception):
    pass


def now(nav):
    return nav.get_clock().now().nanoseconds * 1e-9


def wait_map(nav):

    start = now(nav)
    deadline = time.monotonic() + 60

    while rclpy.ok():
        rclpy.spin_once(nav, timeout_sec=0.1)

        t = now(nav)

        if start <= 0 or t < start:
            start = t

        if t - start >= 2.0:
            return

        if time.monotonic() > deadline:
            raise TimeoutError("Check /clock and Gazebo")

    raise KeyboardInterrupt


def pose(nav, frame, x, y, yaw):

    p = PoseStamped()

    p.header.frame_id = frame
    p.header.stamp = nav.get_clock().now().to_msg()

    p.pose.position.x = float(x)
    p.pose.position.y = float(y)

    p.pose.orientation.z = math.sin(yaw / 2)
    p.pose.orientation.w = math.cos(yaw / 2)

    return p


def failure(nav, label):

    reply = nav.result_future.result()

    code = getattr(reply.result, "error_code", 0)
    msg = getattr(reply.result, "error_msg", "")

    text = f"{label} status={reply.status} code={code} {msg}"

    if nav.getResult() == TaskResult.CANCELED:
        raise RuntimeError(f"{label} canceled")

    # Temporary TF, costmap and planning state errors
    if code in (102, 107, 202, 203, 204, 205, 207):
        raise RetryLater(text)

    # Unexpected errors
    if code not in (104, 105, 106, 206, 208):
        raise RuntimeError(text)

    nav.get_logger().warning(text)

    return code


def run(nav, accepted, label, timeout):

    if not accepted:
        raise RetryLater(f"{label} rejected")

    deadline = time.monotonic() + timeout

    try:
        while rclpy.ok() and not nav.isTaskComplete():
            if time.monotonic() > deadline:
                raise TimeoutError(f"{label} timed out")

    except (TimeoutError, KeyboardInterrupt):
        if rclpy.ok():
            nav.cancelTask()

        raise

    if not rclpy.ok():
        raise KeyboardInterrupt

    if nav.getResult() == TaskResult.SUCCEEDED:
        return 0

    return failure(nav, label)


def gain(grid, r, c, yaw, res):

    # Camera HFOV: 1.2 rad
    a = np.linspace(yaw - 0.6, yaw + 0.6, 61)[:, None]

    # Maximum observation range: 3 m
    steps = np.arange(1, int(3.0 / res) + 1)

    rr = np.rint(r + np.sin(a) * steps).astype(int)

    cc = np.rint(c + np.cos(a) * steps).astype(int)

    h, w = grid.shape

    outside = (rr < 0) | (rr >= h) | (cc < 0) | (cc >= w)

    cells = grid[rr.clip(0, h - 1), cc.clip(0, w - 1)]

    # Stop rays at obstacles
    blocked = np.logical_or.accumulate(outside | (cells == 254), axis=1)

    visible = (cells == 255) & ~blocked

    return np.unique(rr[visible] * w + cc[visible]).size * res**2


def sample(mask, priority, stride):

    groups = {}

    for r, c in np.argwhere(mask):
        key = (r // stride, c // stride)

        if key not in groups or priority[r, c] < priority[groups[key]]:
            groups[key] = (r, c)

    return list(groups.values())


def grid_of(cm):

    m = cm.metadata

    if not m.size_x or not m.size_y or m.resolution <= 0:
        raise RetryLater("Empty costmap")

    return np.asarray(cm.data, dtype=np.uint8).reshape(m.size_y, m.size_x)


def local_check(nav, buf, frame):

    cm = nav.getLocalCostmap()

    grid = grid_of(cm)

    m = cm.metadata

    # Transform global frame into local costmap frame
    tf = buf.lookup_transform(cm.header.frame_id, frame, Time()).transform

    q = tf.rotation
    t = tf.translation

    co = 1 - 2 * (q.y * q.y + q.z * q.z)
    si = 2 * (q.w * q.z + q.x * q.y)

    def blocked(points):

        x, y = points.T

        u = co * x - si * y + t.x - m.origin.position.x

        v = si * x + co * y + t.y - m.origin.position.y

        c = np.floor(u / m.resolution).astype(int)
        r = np.floor(v / m.resolution).astype(int)

        valid = (r >= 0) & (r < m.size_y) & (c >= 0) & (c < m.size_x)

        if not valid.all():
            return True

        return np.isin(grid[r, c], [253, 254]).any()

    return blocked


def priority_of(dx, dy, yaw, focus):

    # Euclidean distance
    d = math.hypot(dx, dy)

    # Global exploration
    if d > NEAR:
        return 2, 1.0

    # Continue exploring the previous observation direction
    if focus is not None:
        forward = dx * math.cos(focus) + dy * math.sin(focus)

        # Within +/- 60 degrees
        if forward >= 0.5 * d:
            progress = 0.5 + 0.5 * min(forward, 1.0)

            alignment = 0.8 + 0.2 * math.cos(yaw - focus)

            return 0, progress * alignment

    # Local exploration
    return 1, 1.0


def select_goal(nav, buf, visited, zones, focus):

    log = nav.get_logger()

    # Obtain global costmap
    cm = nav.getGlobalCostmap()

    grid = grid_of(cm)

    m = cm.metadata
    frame = cm.header.frame_id

    res = m.resolution

    # Robot position
    robot = buf.lookup_transform(frame, "base_footprint", Time()).transform.translation

    rx = robot.x
    ry = robot.y

    ox = m.origin.position.x
    oy = m.origin.position.y

    rr = math.floor((ry - oy) / res)
    cc = math.floor((rx - ox) / res)

    if not (0 <= rr < m.size_y and 0 <= cc < m.size_x):
        raise RetryLater("Robot outside global costmap")

    # Discard old focus if robot has moved too far
    if focus is not None and math.hypot(rx - focus[0], ry - focus[1]) > 0.65:
        focus = None

    direction = None if focus is None else focus[2]

    # Frontier detection
    unknown = grid == 255

    frontier = (grid < 253) & ndimage.binary_dilation(unknown)

    if not frontier.any():
        log.info("No frontiers")

        return None

    dist, nearest = ndimage.distance_transform_edt(
        ~frontier, sampling=res, return_indices=True
    )

    clearance = ndimage.distance_transform_edt(
        np.pad(~unknown, 1, constant_values=False), sampling=res
    )[1:-1, 1:-1]

    # Grid coordinates -> world coordinates
    rows, cols = np.indices(grid.shape)

    x = ox + (cols + 0.5) * res
    y = oy + (rows + 0.5) * res

    travel = np.hypot(x - rx, y - ry)

    # Safe observation positions
    safe = (grid < 200) & (clearance >= 0.25) & (travel >= 0.25)

    # Exclude successfully visited positions
    for vx, vy in visited:
        safe &= np.hypot(x - vx, y - vy) >= 0.35

    # Exclude temporarily failed regions
    for vx, vy, radius, _ in zones:
        safe &= np.hypot(x - vx, y - vy) > radius

    def heading(r, c):

        fr, fc = nearest[:, r, c]

        return math.atan2(fr - r, fc - c)

    # Candidate generation
    mask = safe & (dist >= 0.20) & (dist <= 0.80)

    priority = abs(dist - 0.4) + 0.002 * grid

    cells = sample(mask, priority, max(1, round(0.4 / res)))

    ranked = []

    # Estimate information gain and exploration priority
    for r, c in cells:
        a = heading(r, c)

        views = [(gain(grid, r, c, b, res), b) for b in (a, a - 0.6, a + 0.6)]

        g, yaw = max(views, key=lambda v: v[0])

        if g >= 0.10:
            level, weight = priority_of(x[r, c] - rx, y[r, c] - ry, yaw, direction)

            utility = g * weight

            ranked.append((level, -utility / (1 + travel[r, c]), r, c, yaw, utility, g))

    # Priority level first, estimated score second
    ranked.sort()

    log.info(f"Robot cost={grid[rr, cc]} candidates={len(ranked)} zones={len(zones)}")

    # Local costmap validation
    blocked = local_check(nav, buf, frame)

    if blocked(np.array([[rx, ry]])):
        raise RetryLater("Check robot cell in local costmap and TF")

    start = pose(nav, frame, rx, ry, 0.0)

    tested = set()

    # Planner, detour and local collision rejection counts
    rejects = [0, 0, 0]

    def evaluate(r, c, yaw):

        tested.add((r, c))

        goal = pose(nav, frame, x[r, c], y[r, c], yaw)

        previous = nav.result_future

        path = nav.getPath(start, goal, planner_id="GridBased", use_start=False)

        if path is None:
            if nav.result_future is None or nav.result_future is previous:
                raise RetryLater("Planning request rejected")

            failure(nav, "ComputePathToPose")

            rejects[0] += 1

            return None

        if not path.poses:
            rejects[0] += 1

            return None

        # Calculate cumulative path length
        pts = np.array(
            [(rx, ry)] + [(p.pose.position.x, p.pose.position.y) for p in path.poses]
        )

        arc = np.r_[0.0, np.linalg.norm(np.diff(pts, axis=0), axis=1).cumsum()]

        length = arc[-1]

        # Reject excessive detours
        if length > DETOUR * travel[r, c] + 0.5:
            rejects[1] += 1

            return None

        # Interpolate the first metre of the path
        s = np.linspace(0, min(1.0, length), 41)

        first = np.column_stack([np.interp(s, arc, v) for v in pts.T])

        # Reject paths blocked by the local costmap
        if blocked(first):
            rejects[2] += 1

            return None

        return goal, length

    # Evaluate ranked candidates
    best = None

    key = (4, 0.0)

    counts = [0, 0, 0]

    for level, _, r, c, yaw, utility, g in ranked:
        if level > key[0] or counts[level] >= 5:
            break

        result = evaluate(r, c, yaw)

        if result is None:
            continue

        goal, length = result

        # Reclassify nearby goals with long paths
        if length > NEAR_PATH and level < 2:
            level = 2

        else:
            counts[level] += 1

        score = utility / (1 + length)

        if (level, -score) < key:
            key = (level, -score)

            best = (goal, yaw, level, length)

            log.info(f"Gain={g:.2f} m2 path={length:.2f} m score={score:.2f}")

    # Fallback exploration
    if best is None:
        near = sample(safe & (travel <= 1.5), travel, max(1, round(0.2 / res)))

        near.sort(key=lambda rc: travel[rc] + 0.5 * dist[rc])

        for r, c in near:
            if (r, c) in tested:
                continue

            yaw = heading(r, c)

            result = evaluate(r, c, yaw)

            if result is not None and result[1] <= NEAR_PATH:
                best = (result[0], yaw, 3, result[1])

                break

    log.info(f"Skipped: planner={rejects[0]} detour={rejects[1]} local={rejects[2]}")

    return best


def main():

    rclpy.init(signal_handler_options=SignalHandlerOptions.NO)

    nav = BasicNavigator(node_name="frontier_explorer")

    buf = Buffer(node=nav)

    listener = TransformListener(buf, nav)

    log = nav.get_logger()

    # Exploration memory
    visited = []

    zones = []

    attempts = []

    focus = None

    misses = 0
    retries = 0

    try:
        nav.waitUntilNav2Active(localizer="robot_localization")

        wait_map(nav)

        # Initial 360-degree scan
        if run(nav, nav.spin(2 * math.pi, 45), "Spin", 120):
            return

        while rclpy.ok():
            wait_map(nav)

            t = now(nav)

            # Remove expired exclusion zones
            zones = [z for z in zones if z[3] > t]

            try:
                result = select_goal(nav, buf, visited, zones, focus)

                if result is None:
                    retries = 0

                    # Wait for temporary zones to expire
                    if any(math.isfinite(z[3]) for z in zones):
                        continue

                    misses += 1

                    if misses >= 3:
                        log.warning("No eligible goal in three checks")

                        break

                    continue

                misses = 0

                goal, yaw, level, length = result

                x = goal.pose.position.x
                y = goal.pose.position.y

                log.info(f"{MODES[level]} ({x:.2f}, {y:.2f}) path={length:.2f} m")

                goal.header.stamp = nav.get_clock().now().to_msg()

                code = run(nav, nav.goToPose(goal), "NavigateToPose", 300)

            except (RetryLater, TransformException) as exc:
                retries += 1

                log.warning(f"Retry {retries}/5 without excluding goal: {exc}")

                if retries >= 5:
                    raise RuntimeError("Check Nav2, TF and /clock")

                continue

            retries = 0

            # Navigation succeeded
            if code == 0:
                visited.append((x, y))

                attempts.clear()

                zones = [z for z in zones if math.isfinite(z[3])]

                # Remember observation position and direction
                focus = (x, y, yaw)

                log.info("Goal reached")

            # Navigation failed
            else:
                if code in (206, 208):
                    radius = 1.10
                    delay = 90

                else:
                    radius = 0.60
                    delay = 30

                # Detect repeated failures in the same region
                repeat = any(math.hypot(x - a, y - b) <= radius for a, b in attempts)

                attempts.append((x, y))

                expiry = math.inf if repeat else now(nav) + delay

                zones.append((x, y, radius, expiry))

                until = "until next success" if repeat else f"for {delay} s"

                log.warning(f"Cooldown r={radius:.2f} m {until}")

    except KeyboardInterrupt:
        pass

    except (RuntimeError, TimeoutError, RetryLater) as exc:
        log.error(str(exc))

    finally:
        listener.unregister()

        nav.destroy_node()

        if rclpy.ok():
            rclpy.shutdown()


if __name__ == "__main__":
    main()
