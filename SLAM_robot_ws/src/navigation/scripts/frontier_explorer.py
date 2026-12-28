#!/usr/bin/env python3

import math
import time
import numpy as np

from scipy import ndimage

import rclpy
from rclpy.time import Time
from rclpy.signals import SignalHandlerOptions

from geometry_msgs.msg import PoseStamped
from nav2_simple_commander.robot_navigator import BasicNavigator, TaskResult
from tf2_ros import Buffer, TransformListener, TransformException


def information_gain(grid, row, col, yaw, res):

    hfov = 1.2
    max_range = 3.0
    unknown_cells = set()

    for angle in np.linspace(yaw - hfov / 2, yaw + hfov / 2, 61):
        for step in range(1, int(max_range / res) + 1):
            r = round(row + step * math.sin(angle))
            c = round(col + step * math.cos(angle))

            if not (0 <= r < grid.shape[0] and 0 <= c < grid.shape[1]):
                break

            if grid[r, c] == 254:
                break

            if grid[r, c] == 255:
                unknown_cells.add((r, c))

    return len(unknown_cells) * res**2


def make_goal(nav, frame, x, y, yaw):

    goal = PoseStamped()

    goal.header.frame_id = frame
    goal.header.stamp = nav.get_clock().now().to_msg()

    goal.pose.position.x = float(x)
    goal.pose.position.y = float(y)

    goal.pose.orientation.z = math.sin(yaw / 2)
    goal.pose.orientation.w = math.cos(yaw / 2)

    return goal


def sample_cells(mask, priority, res, spacing):

    stride = max(1, round(spacing / res))
    samples = {}

    for r, c in np.argwhere(mask):
        region = (r // stride, c // stride)

        if region not in samples or priority[r, c] < priority[samples[region]]:
            samples[region] = (r, c)

    return list(samples.values())


def get_path_length(nav, start, goal):

    previous_future = nav.result_future

    path = nav.getPath(start, goal, planner_id="GridBased", use_start=False)

    if path is None or not path.poses:
        future = nav.result_future

        if future is not None and future is not previous_future:
            response = future.result()

            if response is not None:
                result = response.result

                nav.get_logger().warning(
                    f"Goal ({goal.pose.position.x:.2f}, "
                    f"{goal.pose.position.y:.2f}) failed | "
                    f"Error code: {result.error_code} | "
                    f"{getattr(result, 'error_msg', '')}"
                )

        return None

    points = [(start.pose.position.x, start.pose.position.y)] + [
        (p.pose.position.x, p.pose.position.y) for p in path.poses
    ]

    return np.linalg.norm(np.diff(points, axis=0), axis=1).sum()


def select_goal(nav, costmap, rx, ry, visited):

    logger = nav.get_logger()

    m = costmap.metadata
    res = m.resolution
    ox = m.origin.position.x
    oy = m.origin.position.y

    if m.size_x == 0 or m.size_y == 0 or res <= 0:
        return None

    grid = np.asarray(costmap.data).reshape(m.size_y, m.size_x)

    free = grid < 253
    unknown = grid == 255

    # Detect all frontiers
    frontier = free & ndimage.binary_dilation(unknown)

    if not frontier.any():
        logger.info("No frontiers found")
        return None

    distance, nearest = ndimage.distance_transform_edt(
        ~frontier, sampling=res, return_indices=True
    )

    clearance = ndimage.distance_transform_edt(
        np.pad(~unknown, 1, constant_values=False), sampling=res
    )[1:-1, 1:-1]

    # Convert grid coordinates to world coordinates
    rows, cols = np.indices(grid.shape)

    x = ox + (cols + 0.5) * res
    y = oy + (rows + 0.5) * res

    travel = np.hypot(x - rx, y - ry)

    # Check robot's current cell
    robot_row = math.floor((ry - oy) / res)
    robot_col = math.floor((rx - ox) / res)

    if 0 <= robot_row < m.size_y and 0 <= robot_col < m.size_x:
        logger.info(f"Robot cost: {grid[robot_row, robot_col]}")

    # Safe observation positions
    safe = (grid < 200) & (clearance >= 0.25) & (travel >= 0.25)

    for vx, vy in visited:
        safe &= np.hypot(x - vx, y - vy) >= 0.35

    candidates = safe & (distance >= 0.20) & (distance <= 0.80)

    priority = abs(distance - 0.4) + 0.002 * grid

    samples = sample_cells(candidates, priority, res, spacing=0.4)

    logger.info(f"Candidate goals: {len(samples)}")

    # Estimate information gain
    ranked = []

    for r, c in samples:
        fr, fc = nearest[:, r, c]
        heading = math.atan2(fr - r, fc - c)

        best_gain = 0.0
        best_yaw = heading

        for yaw in [heading - 0.6, heading, heading + 0.6]:
            gain = information_gain(grid, r, c, yaw, res)

            if gain > best_gain:
                best_gain = gain
                best_yaw = yaw

        if best_gain < 0.10:
            continue

        score = best_gain / (1.0 + travel[r, c])

        ranked.append((score, best_gain, r, c, best_yaw))

    ranked.sort(key=lambda item: item[0], reverse=True)

    frame = costmap.header.frame_id

    start = make_goal(nav, frame, rx, ry, 0.0)

    best_goal = None
    best_score = -1.0
    valid_paths = 0
    tested = set()

    # Primary strategy: information gain
    for _, gain, r, c, yaw in ranked:
        tested.add((r, c))

        goal = make_goal(nav, frame, x[r, c], y[r, c], yaw)

        length = get_path_length(nav, start, goal)

        if length is None:
            continue

        score = gain / (1.0 + length)

        if score > best_score:
            best_score = score
            best_goal = goal

            logger.info(
                f"Gain: {gain:.2f} m^2 | Path: {length:.2f} m | Score: {score:.2f}"
            )

        valid_paths += 1

        if valid_paths >= 5:
            break

    if best_goal is not None:
        return best_goal

    # Fallback strategy: nearby reachable positions
    logger.warning("Using fallback exploration")

    fallback = safe & (travel <= 1.5)

    fallback_samples = sample_cells(fallback, travel, res, spacing=0.20)

    fallback_samples.sort(key=lambda cell: travel[cell] + 0.5 * distance[cell])

    for r, c in fallback_samples:
        if (r, c) in tested:
            continue

        fr, fc = nearest[:, r, c]
        yaw = math.atan2(fr - r, fc - c)

        goal = make_goal(nav, frame, x[r, c], y[r, c], yaw)

        if get_path_length(nav, start, goal) is not None:
            logger.info(f"Fallback goal: ({x[r, c]:.2f}, {y[r, c]:.2f})")

            return goal

    logger.warning("No reachable exploration goal")

    return None


def wait_task(nav, timeout):

    start = time.monotonic()

    while rclpy.ok() and not nav.isTaskComplete():
        if time.monotonic() - start > timeout:
            raise TimeoutError("Navigation task timed out")

    return rclpy.ok() and nav.getResult() == TaskResult.SUCCEEDED


def wait_map(nav):

    start = None
    deadline = time.monotonic() + 60

    while rclpy.ok():
        now = nav.get_clock().now().nanoseconds

        if now > 0 and start is None:
            start = now

        if start is not None and now - start >= 2e9:
            return

        if time.monotonic() > deadline:
            raise TimeoutError("Simulation clock timeout")

        rclpy.spin_once(nav, timeout_sec=0.2)


def main():

    rclpy.init(signal_handler_options=SignalHandlerOptions.NO)

    nav = BasicNavigator(node_name="frontier_explorer")

    tf_buffer = Buffer(node=nav)
    listener = TransformListener(tf_buffer, nav)

    logger = nav.get_logger()

    visited = []
    active = False

    try:
        nav.waitUntilNav2Active(localizer="robot_localization")
        wait_map(nav)

        # Initial 360-degree scan
        active = nav.spin(spin_dist=2 * math.pi, time_allowance=45)

        success = active and wait_task(nav, 120)
        active = False

        if not success:
            logger.warning("Initial scan failed")
            return

        wait_map(nav)

        misses = 0

        while rclpy.ok():
            costmap = nav.getGlobalCostmap()

            try:
                tf = tf_buffer.lookup_transform(
                    costmap.header.frame_id, "base_footprint", Time()
                )

            except TransformException:
                wait_map(nav)
                continue

            rx = tf.transform.translation.x
            ry = tf.transform.translation.y

            goal = select_goal(nav, costmap, rx, ry, visited)

            if goal is None:
                misses += 1

                if misses >= 3:
                    logger.info("Exploration stopped")
                    break

                wait_map(nav)
                continue

            misses = 0

            x = goal.pose.position.x
            y = goal.pose.position.y

            logger.info(f"Exploring ({x:.2f}, {y:.2f})")

            goal.header.stamp = nav.get_clock().now().to_msg()

            active = nav.goToPose(goal)
            success = active and wait_task(nav, 300)
            active = False

            visited.append((x, y))

            logger.info("Goal reached" if success else "Goal failed")

            wait_map(nav)

    except KeyboardInterrupt:
        pass

    except TimeoutError as error:
        logger.warning(str(error))

    finally:
        if active and rclpy.ok():
            nav.cancelTask()

        nav.destroy_node()

        if rclpy.ok():
            rclpy.shutdown()


if __name__ == "__main__":
    main()
