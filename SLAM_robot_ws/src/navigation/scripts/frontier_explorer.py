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


def seconds(nav):
    return nav.get_clock().now().nanoseconds * 1e-9


def wait_map(nav):

    start = seconds(nav)
    deadline = time.monotonic() + 60

    while rclpy.ok():
        rclpy.spin_once(nav, timeout_sec=0.1)

        now = seconds(nav)

        if start <= 0 or now < start:
            start = now

        if now - start >= 2.0:
            return

        if time.monotonic() > deadline:
            raise TimeoutError("Check /clock and Gazebo pause state")


def pose(nav, frame, x, y, yaw):

    p = PoseStamped()

    p.header.frame_id = frame
    p.header.stamp = nav.get_clock().now().to_msg()

    p.pose.position.x = float(x)
    p.pose.position.y = float(y)

    p.pose.orientation.z = math.sin(yaw / 2)
    p.pose.orientation.w = math.cos(yaw / 2)

    return p


def report(nav, label):

    reply = nav.result_future.result()

    code = getattr(reply.result, "error_code", None)
    msg = getattr(reply.result, "error_msg", "")

    nav.get_logger().error(
        f"{label} {nav.getResult().name} status={reply.status} code={code} {msg}"
    )


def run_task(nav, accepted, label, timeout):

    if not accepted:
        nav.get_logger().error(f"{label} rejected")
        return False

    deadline = time.monotonic() + timeout

    try:
        while rclpy.ok() and not nav.isTaskComplete():
            if time.monotonic() > deadline:
                raise TimeoutError(f"{label} timed out")

    except (KeyboardInterrupt, TimeoutError):
        if rclpy.ok():
            nav.cancelTask()

        raise

    if not rclpy.ok():
        return False

    if nav.getResult() == TaskResult.SUCCEEDED:
        return True

    report(nav, label)

    if nav.getResult() == TaskResult.CANCELED:
        raise RuntimeError(f"{label} canceled, exploration stopped")

    return False


def gain(grid, r, c, yaw, res):

    # Camera horizontal field of view: 1.2 rad
    angles = np.linspace(yaw - 0.6, yaw + 0.6, 61)[:, None]

    # Maximum observation distance: 3 m
    steps = np.arange(1, int(3.0 / res) + 1)

    rows = np.rint(r + np.sin(angles) * steps).astype(int)

    cols = np.rint(c + np.cos(angles) * steps).astype(int)

    h, w = grid.shape

    outside = (rows < 0) | (rows >= h) | (cols < 0) | (cols >= w)

    cells = grid[rows.clip(0, h - 1), cols.clip(0, w - 1)]

    # Stop each ray at the first obstacle
    blocked = np.logical_or.accumulate(outside | (cells == 254), axis=1)

    visible = (cells == 255) & ~blocked

    unknown_cells = np.unique(rows[visible] * w + cols[visible])

    return unknown_cells.size * res**2


def sample(mask, priority, stride):

    groups = {}

    for r, c in np.argwhere(mask):
        key = (r // stride, c // stride)

        if key not in groups or priority[r, c] < priority[groups[key]]:
            groups[key] = (r, c)

    return list(groups.values())


def grid_of(cm):

    m = cm.metadata

    return np.asarray(cm.data, dtype=np.uint8).reshape(m.size_y, m.size_x)


def local_check(nav, buf, frame):

    # Obtain local costmap
    cm = nav.getLocalCostmap()

    m = cm.metadata

    if not m.size_x or not m.size_y or m.resolution <= 0:
        raise RuntimeError("Local costmap is empty")

    grid = grid_of(cm)

    # Transform from global frame to local frame
    tf = buf.lookup_transform(cm.header.frame_id, frame, Time()).transform

    q = tf.rotation
    t = tf.translation

    co = 1 - 2 * (q.y * q.y + q.z * q.z)
    si = 2 * (q.w * q.z + q.x * q.y)

    def blocked(points):

        x, y = points.T

        # Global path coordinates -> local coordinates
        u = co * x - si * y + t.x - m.origin.position.x
        v = si * x + co * y + t.y - m.origin.position.y

        # Local coordinates -> grid indices
        c = np.floor(u / m.resolution).astype(int)
        r = np.floor(v / m.resolution).astype(int)

        inside = (r >= 0) & (r < m.size_y) & (c >= 0) & (c < m.size_x)

        costs = grid[r[inside], c[inside]]

        return np.any((costs == 253) | (costs == 254))

    return blocked


def select_goal(nav, buf, excluded):

    log = nav.get_logger()

    # Global costmap
    cm = nav.getGlobalCostmap()

    m = cm.metadata
    frame = cm.header.frame_id

    res = m.resolution

    if not m.size_x or not m.size_y or res <= 0:
        return None

    grid = grid_of(cm)

    # Robot position in global frame
    robot = buf.lookup_transform(frame, "base_footprint", Time()).transform.translation

    ox = m.origin.position.x
    oy = m.origin.position.y

    rr = math.floor((robot.y - oy) / res)
    cc = math.floor((robot.x - ox) / res)

    if not (0 <= rr < m.size_y and 0 <= cc < m.size_x):
        log.warning("Robot outside global costmap")
        return None

    log.info(f"Robot cost: {grid[rr, cc]}")

    # Frontier detection
    unknown = grid == 255

    frontier = (grid < 253) & ndimage.binary_dilation(unknown)

    if not frontier.any():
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

    travel = np.hypot(x - robot.x, y - robot.y)

    # Safe observation positions
    safe = (grid < 200) & (clearance >= 0.25) & (travel >= 0.25)

    # Exclude visited and temporarily failed goals
    for vx, vy in excluded:
        safe &= np.hypot(x - vx, y - vy) >= 0.35

    mask = safe & (dist >= 0.20) & (dist <= 0.80)

    priority = abs(dist - 0.4) + 0.002 * grid

    cells = sample(mask, priority, max(1, round(0.4 / res)))

    log.info(f"Candidate goals: {len(cells)}")

    def heading(r, c):

        fr, fc = nearest[:, r, c]

        return math.atan2(fr - r, fc - c)

    # Information gain estimation
    ranked = []

    for r, c in cells:
        a = heading(r, c)

        options = [(gain(grid, r, c, b, res), b) for b in (a - 0.6, a, a + 0.6)]

        g, yaw = max(options, key=lambda item: item[0])

        if g >= 0.10:
            ranked.append((g / (1 + travel[r, c]), g, r, c, yaw))

    ranked.sort(key=lambda item: item[0], reverse=True)

    # Local costmap validation
    blocked = local_check(nav, buf, frame)

    start = pose(nav, frame, robot.x, robot.y, 0.0)

    tested = set()
    skipped = 0

    def evaluate(r, c, yaw):

        nonlocal skipped

        tested.add((r, c))

        goal = pose(nav, frame, x[r, c], y[r, c], yaw)

        prev = nav.result_future

        path = nav.getPath(start, goal, planner_id="GridBased", use_start=False)

        if not path or not path.poses:
            if nav.result_future is not None and nav.result_future is not prev:
                report(nav, "ComputePathToPose")

            return None

        # Calculate cumulative path length
        pts = np.array(
            [(robot.x, robot.y)]
            + [(p.pose.position.x, p.pose.position.y) for p in path.poses]
        )

        lengths = np.linalg.norm(np.diff(pts, axis=0), axis=1).cumsum()

        # Check the first metre of the planned path
        if blocked(pts[1:][lengths <= 1.0]):
            skipped += 1

            return None

        return goal, lengths[-1]

    # Primary exploration strategy
    best = None
    score = -1.0
    valid = 0

    for _, g, r, c, yaw in ranked:
        result = evaluate(r, c, yaw)

        if result is None:
            continue

        goal, length = result

        value = g / (1 + length)

        if value > score:
            best = goal
            score = value

            log.info(f"Gain: {g:.2f} m^2 | Path: {length:.2f} m | Score: {score:.2f}")

        valid += 1

        if valid >= 5:
            break

    # Fallback exploration strategy
    if best is None:
        near = sample(safe & (travel <= 1.5), travel, max(1, round(0.2 / res)))

        near.sort(key=lambda rc: travel[rc] + 0.5 * dist[rc])

        for r, c in near:
            if (r, c) in tested:
                continue

            result = evaluate(r, c, heading(r, c))

            if result is not None:
                best = result[0]

                log.info("Using fallback goal")

                break

    if skipped:
        log.warning(f"Local cost 253/254 in first metre: {skipped} paths skipped")

    return best


def main():

    rclpy.init(signal_handler_options=SignalHandlerOptions.NO)

    nav = BasicNavigator(node_name="frontier_explorer")

    buf = Buffer(node=nav)

    listener = TransformListener(buf, nav)

    log = nav.get_logger()

    visited = []

    failed = {}

    misses = 0
    failures = 0

    try:
        nav.waitUntilNav2Active(localizer="robot_localization")

        wait_map(nav)

        # Initial 360-degree scan
        if not run_task(nav, nav.spin(2 * math.pi, 45), "Spin", 120):
            return

        while rclpy.ok():
            wait_map(nav)

            now = seconds(nav)

            # Remove expired failed goals
            failed = {xy: t for xy, t in failed.items() if t > now}

            try:
                goal = select_goal(nav, buf, visited + list(failed))

            except TransformException as exc:
                log.warning(f"TF: {exc}")

                continue

            if goal is None:
                # Wait for temporary exclusions to expire
                if failed:
                    continue

                misses += 1

                if misses >= 3:
                    log.warning("No eligible goal in three checks")

                    break

                continue

            misses = 0

            xy = (goal.pose.position.x, goal.pose.position.y)

            log.info(f"Exploring ({xy[0]:.2f}, {xy[1]:.2f})")

            goal.header.stamp = nav.get_clock().now().to_msg()

            success = run_task(nav, nav.goToPose(goal), "NavigateToPose", 300)

            if success:
                visited.append(xy)

                failures = 0

                log.info("Goal reached")

            else:
                # Temporarily exclude failed goals
                failed[xy] = seconds(nav) + 20.0

                failures += 1

                if failures >= 4:
                    log.error("Four consecutive failures. Check Nav2 logs.")

                    break

    except KeyboardInterrupt:
        pass

    except (TimeoutError, RuntimeError) as exc:
        log.error(str(exc))

    finally:
        listener.unregister()

        nav.destroy_node()

        if rclpy.ok():
            rclpy.shutdown()


if __name__ == "__main__":
    main()
