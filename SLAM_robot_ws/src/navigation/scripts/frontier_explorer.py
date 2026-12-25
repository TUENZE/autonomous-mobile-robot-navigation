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


def select_goal(costmap, rx, ry, visited):

    m = costmap.metadata
    res = m.resolution
    ox = m.origin.position.x
    oy = m.origin.position.y

    if m.size_x == 0 or m.size_y == 0 or res <= 0:
        return None

    grid = np.asarray(costmap.data, dtype=np.uint8).reshape(m.size_y, m.size_x)

    free = grid < 200
    unknown = grid == 255

    r = math.floor((ry - oy) / res)
    c = math.floor((rx - ox) / res)

    if not (0 <= r < m.size_y and 0 <= c < m.size_x):
        return None

    labels, _ = ndimage.label(free)

    if labels[r, c] == 0:
        rows, cols = np.nonzero(free)

        if len(rows) == 0:
            return None

        d2 = (rows - r) ** 2 + (cols - c) ** 2
        i = np.argmin(d2)

        if math.sqrt(d2[i]) * res > 0.35:
            return None

        r, c = rows[i], cols[i]

    reachable = labels == labels[r, c]

    frontier = reachable & ndimage.binary_dilation(unknown, border_value=1)

    if not frontier.any():
        return None

    distance, nearest = ndimage.distance_transform_edt(
        ~frontier, sampling=res, return_indices=True
    )

    known_clearance = ndimage.distance_transform_edt(
        np.pad(~unknown, 1, constant_values=False), sampling=res
    )[1:-1, 1:-1]

    rows, cols = np.indices(grid.shape)

    x = ox + (cols + 0.5) * res
    y = oy + (rows + 0.5) * res

    travel = np.hypot(x - rx, y - ry)

    candidates = (
        reachable
        & (distance >= 0.20)
        & (distance <= 0.80)
        & (known_clearance >= 0.25)
        & (travel >= 0.25)
    )

    for vx, vy in visited:
        candidates &= np.hypot(x - vx, y - vy) >= 0.35

    if not candidates.any():
        return None

    score = np.where(candidates, travel + 0.4 * distance + 0.002 * grid, np.inf)

    r, c = np.unravel_index(np.argmin(score), grid.shape)

    fr, fc = nearest[:, r, c]
    yaw = math.atan2(fr - r, fc - c)

    return float(x[r, c]), float(y[r, c]), yaw


def wait_ready(nav, tf_buffer):

    deadline = time.monotonic() + 30.0
    previous = nav.get_clock().now().nanoseconds

    while rclpy.ok() and time.monotonic() < deadline:
        rclpy.spin_once(nav, timeout_sec=0.2)

        now = nav.get_clock().now().nanoseconds

        if now > previous and tf_buffer.can_transform("map", "base_footprint", Time()):
            return True

        previous = now

    return False


def wait_task(nav, timeout):

    start = time.monotonic()

    while rclpy.ok() and not nav.isTaskComplete():
        if time.monotonic() - start > timeout:
            nav.get_logger().warning("Task watchdog timeout")
            nav.cancelTask()

            deadline = time.monotonic() + 10.0

            while rclpy.ok() and not nav.isTaskComplete():
                if time.monotonic() > deadline:
                    raise RuntimeError("Cancellation not confirmed")

            return False

    if not rclpy.ok():
        return False

    result = nav.getResult()

    if result != TaskResult.SUCCEEDED:
        response = nav.result_future.result()
        error_code = getattr(response.result, "error_code", None)

        nav.get_logger().warning(f"Task result: {result}, error code: {error_code}")

    return result == TaskResult.SUCCEEDED


def wait_map(nav, seconds=2.0):

    start = nav.get_clock().now()
    deadline = time.monotonic() + 60.0

    while rclpy.ok():
        elapsed = (nav.get_clock().now() - start).nanoseconds / 1e9

        if elapsed >= seconds:
            return

        if time.monotonic() > deadline:
            raise RuntimeError("Simulation clock stopped or too slow")

        rclpy.spin_once(nav, timeout_sec=0.2)


def main():

    rclpy.init(signal_handler_options=SignalHandlerOptions.NO)

    nav = BasicNavigator(node_name="frontier_explorer")

    tf_buffer = Buffer(node=nav)
    listener = TransformListener(tf_buffer, nav)

    visited = []
    active = False

    try:
        # Wait for simulation time and TF
        nav.get_logger().info("Waiting for clock and TF")

        if not wait_ready(nav, tf_buffer):
            nav.get_logger().error("Clock or TF unavailable")
            return

        # RTAB-Map instead of AMCL
        nav.waitUntilNav2Active(localizer="robot_localization")

        wait_map(nav)

        # Initial 360-degree scan
        nav.get_logger().info("Initial scan")

        active = bool(nav.spin(spin_dist=2.0 * math.pi, time_allowance=45))

        success = active and wait_task(nav, 120)
        active = False

        if not success:
            nav.get_logger().warning("Initial scan failed")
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
                rclpy.spin_once(nav, timeout_sec=0.5)
                continue

            rx = tf.transform.translation.x
            ry = tf.transform.translation.y

            target = select_goal(costmap, rx, ry, visited)

            if target is None:
                misses += 1

                if misses >= 3:
                    nav.get_logger().info("No reachable frontier")
                    break

                wait_map(nav)
                continue

            misses = 0

            x, y, yaw = target

            goal = PoseStamped()

            goal.header.frame_id = costmap.header.frame_id
            goal.header.stamp = nav.get_clock().now().to_msg()

            goal.pose.position.x = x
            goal.pose.position.y = y

            goal.pose.orientation.z = math.sin(yaw / 2)
            goal.pose.orientation.w = math.cos(yaw / 2)

            nav.get_logger().info(f"Exploring ({x:.2f}, {y:.2f})")

            active = bool(nav.goToPose(goal))

            success = active and wait_task(nav, 300)

            active = False
            visited.append((x, y))

            if success:
                nav.get_logger().info("Goal reached")
            else:
                nav.get_logger().warning("Goal failed")

            wait_map(nav)

    except KeyboardInterrupt:
        pass

    finally:
        if rclpy.ok():
            if active:
                nav.cancelTask()

            nav.destroy_node()
            rclpy.shutdown()


if __name__ == "__main__":
    main()

