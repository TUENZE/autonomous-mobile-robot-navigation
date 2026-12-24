#!/usr/bin/env python3

import math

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

    grid = np.asarray(
        costmap.data, dtype=np.uint8
    ).reshape(m.size_y, m.size_x)

    # Identify free and unknown cells
    free = grid < 200
    unknown = grid == 255

    # Robot position in the grid
    r = math.floor((ry - oy) / res)
    c = math.floor((rx - ox) / res)

    if not (0 <= r < m.size_y and 0 <= c < m.size_x):
        return None

    # Connected free regions
    labels, _ = ndimage.label(free)

    if labels[r, c] == 0:

        rows, cols = np.nonzero(free)

        if len(rows) == 0:
            return None

        d2 = (rows - r)**2 + (cols - c)**2

        i = np.argmin(d2)

        if math.sqrt(d2[i]) * res > 0.35:
            return None

        r, c = rows[i], cols[i]

    reachable = labels == labels[r, c]

    # Frontier detection
    frontier = reachable & ndimage.binary_dilation(
        unknown, border_value=1
    )

    if not frontier.any():
        return None

    # Distance to nearest frontier
    distance, nearest = ndimage.distance_transform_edt(
        ~frontier,
        sampling=res,
        return_indices=True
    )

    # Distance to unknown space
    known_clearance = ndimage.distance_transform_edt(
        np.pad(~unknown, 1, constant_values=False),
        sampling=res
    )[1:-1, 1:-1]

    # Convert grid coordinates to map coordinates
    rows, cols = np.indices(grid.shape)

    x = ox + (cols + 0.5) * res
    y = oy + (rows + 0.5) * res

    travel = np.hypot(x - rx, y - ry)

    # Candidate exploration goals
    candidates = (
        reachable
        & (distance >= 0.20)
        & (distance <= 0.80)
        & (known_clearance >= 0.25)
        & (travel >= 0.25)
    )

    # Avoid repeatedly visiting the same position
    for vx, vy in visited:

        candidates &= np.hypot(
            x - vx, y - vy
        ) >= 0.35

    if not candidates.any():
        return None

    # Goal selection
    score = np.where(
        candidates,
        travel + 0.4 * distance + 0.002 * grid,
        np.inf
    )

    r, c = np.unravel_index(
        np.argmin(score),
        grid.shape
    )

    # Face the nearest frontier
    fr, fc = nearest[:, r, c]

    yaw = math.atan2(fr - r, fc - c)

    return float(x[r, c]), float(y[r, c]), yaw


def wait_task(nav, timeout):

    start = nav.get_clock().now()

    while rclpy.ok() and not nav.isTaskComplete():

        elapsed = (
            nav.get_clock().now() - start
        ).nanoseconds / 1e9

        if elapsed > timeout:

            nav.cancelTask()

            while rclpy.ok() and not nav.isTaskComplete():
                pass

            return False

    return nav.getResult() == TaskResult.SUCCEEDED


def wait_map(nav, seconds=2.0):

    start = nav.get_clock().now()

    while rclpy.ok():

        elapsed = (
            nav.get_clock().now() - start
        ).nanoseconds / 1e9

        if elapsed >= seconds:
            break

        rclpy.spin_once(nav, timeout_sec=0.2)


def main():

    rclpy.init(signal_handler_options=SignalHandlerOptions.NO)

    nav = BasicNavigator(
        node_name="frontier_explorer"
    )

    tf_buffer = Buffer()
    listener = TransformListener(tf_buffer, nav)

    visited = []
    active = False

    try:

        # Initial 360-degree scan
        nav.get_logger().info("Initial scan")

        active = bool(nav.spin(
            spin_dist=2.0 * math.pi,
            time_allowance=45
        ))

        if not active or not wait_task(nav, 50):

            nav.get_logger().warning("Initial scan failed")
            return

        active = False

        wait_map(nav)

        misses = 0

        while rclpy.ok():

            costmap = nav.getGlobalCostmap()

            # Current robot position
            try:

                tf = tf_buffer.lookup_transform(
                    costmap.header.frame_id,
                    "base_footprint",
                    Time()
                )

            except TransformException:

                rclpy.spin_once(nav, timeout_sec=0.5)
                continue

            rx = tf.transform.translation.x
            ry = tf.transform.translation.y

            # Select the next exploration goal
            target = select_goal(
                costmap, rx, ry, visited
            )

            if target is None:

                misses += 1

                if misses >= 3:

                    nav.get_logger().info(
                        "No reachable frontier. Exploration stopped."
                    )

                    break

                wait_map(nav)
                continue

            misses = 0

            x, y, yaw = target

            # Construct navigation goal
            goal = PoseStamped()

            goal.header.frame_id = costmap.header.frame_id
            goal.header.stamp = nav.get_clock().now().to_msg()

            goal.pose.position.x = x
            goal.pose.position.y = y

            goal.pose.orientation.z = math.sin(yaw / 2)
            goal.pose.orientation.w = math.cos(yaw / 2)

            nav.get_logger().info(
                f"Exploring ({x:.2f}, {y:.2f})"
            )

            # Send goal to Nav2
            active = bool(nav.goToPose(goal))

            success = active and wait_task(nav, 120)

            active = False

            visited.append((x, y))

            if success:

                nav.get_logger().info("Goal reached")

            else:

                nav.get_logger().info(
                    "Goal failed. Trying another goal."
                )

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