#!/usr/bin/env python3
"""Indoor simulation. Run the guard and explorer as separate ROS processes."""

import math
import sys
import time
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path

import numpy as np
import rclpy
from ament_index_python.packages import get_package_share_directory
from geometry_msgs.msg import PoseArray, PoseStamped, Twist
from nav2_simple_commander.robot_navigator import BasicNavigator, TaskResult
from rclpy.clock import Clock, ClockType
from rclpy.node import Node
from rclpy.logging import LoggingSeverity, get_logger
from rclpy.qos import qos_profile_sensor_data
from rclpy.signals import SignalHandlerOptions
from rclpy.time import Time
from scipy import ndimage as nd
from std_msgs.msg import String
from tf2_ros import Buffer, TransformException, TransformListener

WALL = 1.20  # Corridor walls at y = +/-1.20 m
TURN_RADIUS = 0.265  # Minimum clearance for rotation, including margin


def wrap(a):
    return math.atan2(math.sin(a), math.cos(a))


def yaw(q):
    return math.atan2(2 * (q.w * q.z + q.x * q.y), 1 - 2 * (q.y * q.y + q.z * q.z))


# 1. Simulation guard. Only this process sends velocity to Gazebo.
def boxes(path):
    world = ET.parse(path).find("world")
    if world.get("name") != "indoor_world":
        raise ValueError("Unexpected world")
    result = []
    for model in world.findall("model"):
        if model.findtext("static") != "true" or model.find("pose") is not None:
            raise ValueError("Unsupported model transform")
        for link in model.findall("link"):
            if link.find("pose") is not None:
                raise ValueError("Unsupported link transform")
            for c in link.findall("collision"):
                x, y, z, roll, pitch, angle = map(float, c.findtext("pose").split())
                a, b, h = map(float, c.findtext("geometry/box/size").split())
                if roll or angle or (pitch and c.get("name") != "incline_collision"):
                    raise ValueError("Unsupported collision rotation")
                if z + h / 2 > 0.005 and z - h / 2 < 0.22:
                    result.append((x, y, a / 2 + abs(pitch) * h, b / 2))
    if not result:
        raise ValueError("No obstacles loaded")
    return result


def limit(d, v, w):
    if not all(map(math.isfinite, (d, v, w))) or d < TURN_RADIUS:
        return 0.0, 0.0, "STOP"
    scale = max(1.0, abs(v) / 0.09, abs(w) / 0.28)
    v, w = v / scale, w / scale
    if v and d < 0.275 + abs(v) * 0.35 + v * v / 1.2:
        return 0.0, 0.0, "BRAKE"
    return v, w, "OK"


class Guard(Node):
    """Filter /cmd_vel using Gazebo pose and static obstacles at 40 Hz."""

    def __init__(self):
        super().__init__("sim_guard")
        sim = Path(get_package_share_directory("simulation"))
        self.obstacles = boxes(sim / "worlds/indoor_world.sdf")
        self.out = self.create_publisher(Twist, "/guard/drive", 1)
        self.status = self.create_publisher(String, "/guard/state", 1)
        self.create_subscription(Twist, "/cmd_vel", self.command, 1)
        self.create_subscription(
            PoseArray,
            "/world/indoor_world/dynamic_pose/info",
            self.observe,
            qos_profile_sensor_data,
        )
        self.cmd = Twist()
        self.tc = self.tp = self.ts = -math.inf
        self.count = None
        self.d = 0.0
        self.fault = self.last = ""
        self.create_timer(
            0.025, self.send, clock=Clock(clock_type=ClockType.STEADY_TIME)
        )

    def command(self, msg):
        self.cmd, self.tc = msg, time.monotonic()

    def observe(self, msg):
        if not msg.poses:
            self.tp = -math.inf
            return
        # indoor_world has one dynamic model, followed by its links.
        p = msg.poses[0]
        x, y, q = p.position.x, p.position.y, p.orientation
        if self.count is None:
            self.count = len(msg.poses)
            if math.hypot(x, y) > 0.15:
                self.fault = "BAD_SPAWN"
        if len(msg.poses) != self.count:
            self.fault = "SCENE_CHANGED"
        norm = q.x * q.x + q.y * q.y + q.z * q.z + q.w * q.w
        if not all(map(math.isfinite, (x, y, norm))) or abs(norm - 1) > 0.02:
            self.fault = "BAD_POSE"
        if 1 - 2 * (q.x * q.x + q.y * q.y) < math.cos(math.radians(12)):
            self.fault = "TILT"
        self.d = min(
            math.hypot(max(abs(x - a) - u, 0), max(abs(y - b) - v, 0))
            for a, b, u, v in self.obstacles
        )
        self.tp = time.monotonic()
        self.ts = msg.header.stamp.sec + msg.header.stamp.nanosec * 1e-9

    def send(self):
        t = time.monotonic()
        out = Twist()
        state = self.fault
        if not state:
            if (
                t - self.tp > 0.25
                or abs(self.get_clock().now().nanoseconds * 1e-9 - self.ts) > 0.25
            ):
                state = "NO_POSE"
            elif not self.out.get_subscription_count():
                state = "NO_BRIDGE"
            else:
                c = self.cmd if t - self.tc < 0.35 else Twist()
                out.linear.x, out.angular.z, state = limit(
                    self.d, c.linear.x, c.angular.z
                )
        self.out.publish(out)
        self.status.publish(String(data=state))
        if state != self.last:
            self.get_logger().info(f"Guard {state} clearance={self.d:.3f} m")
            self.last = state


# 2. Global costmap, doorway detection and frontier selection.
def grid_of(cm):
    m = cm.metadata
    if not m.size_x or not m.size_y or m.resolution <= 0:
        raise RuntimeError("Empty costmap")
    return np.asarray(cm.data, dtype=np.uint8).reshape(m.size_y, m.size_x)


def sample(mask, score, stride):
    best = {}
    for r, c in np.argwhere(mask):
        key = (r // stride, c // stride)
        if key not in best or score[r, c] < score[best[key]]:
            best[key] = (r, c)
    return sorted(best.values(), key=lambda p: score[p])


def seen(history, x, y, a):
    return any(
        math.hypot(x - u, y - v) < 0.55 and abs(wrap(a - b)) < 0.85
        for u, v, b in history
    )


class Grid:
    def __init__(self, cm, robot, hints=False):
        if cm.header.frame_id != "map":
            raise RuntimeError("Expected global costmap in map")
        self.robot, self.hints = robot, hints
        self.reasons = Counter()
        data = grid_of(cm)
        self.res = s = cm.metadata.resolution
        origin = cm.metadata.origin.position
        # Pad by the camera range to include unknown space outside the map.
        pad = math.ceil(3 / s) + 1
        self.grid = g = np.pad(data, pad, constant_values=255)
        self.ox, self.oy = origin.x - pad * s, origin.y - pad * s
        r, c = np.indices(g.shape)
        self.x, self.y = self.ox + (c + 0.5) * s, self.oy + (r + 0.5) * s
        self.travel = np.hypot(self.x - robot[0], self.y - robot[1])
        self.free = (g < 183) & (nd.distance_transform_edt(g != 255) * s >= 0.25)

    def doors(self):
        for side in (1, -1):
            if self.hints:  # Diagnostic mode only
                for x in (2.25, -2.25, 6.75, -6.75):
                    if self.near((x, side), "LOOK"):
                        yield x, side
                continue
            # Find two doorposts on the wall. Never modify the navigation grid.
            offset = side * self.y[:, 0] - WALL
            wall = (self.grid[abs(offset) <= 0.14] == 254).any(axis=0)
            kernel = np.ones(max(2, round(0.15 / self.res)), bool)
            wall = nd.binary_opening(nd.binary_closing(wall, kernel), kernel)
            band = (offset >= -0.15) & (offset <= 0.30)
            if not band.any():
                continue
            free = (self.grid[band] < 253).all(axis=0)
            for (sl,) in nd.find_objects(nd.label(~wall)[0]):
                a, b = sl.start, sl.stop
                if a == 0 or b == wall.size or not 0.60 <= (b - a) * self.res <= 1.25:
                    continue
                if free[a:b].sum() * self.res >= 0.10:
                    yield float(self.x[0, sl].mean()), side

    def side_views(self, watched):
        # Observe an unseen stretch on either side from the known corridor.
        for side in (1, -1):
            band = abs(side * self.y[:, 0] - WALL) < 0.12
            if not band.any():
                continue
            unknown = (self.grid[band] == 255).mean(axis=0)
            width = max(1, round(0.75 / self.res))
            missing = nd.uniform_filter1d(unknown, width) > 0.55
            mask = self.free & missing & (abs(self.y) < 0.32) & (self.travel < 1.0)
            cells = sample(
                mask, self.travel + abs(self.y), max(1, round(0.40 / self.res))
            )
            for p in cells:
                x = float(self.x[p])
                if not any(v == side and abs(x - u) < 1.25 for u, v in watched):
                    yield x, float(self.y[p]), side * math.pi / 2
                    break

    def near(self, door, mode):
        x, side = door
        dx, h = abs(self.x - x), side * self.y
        angle = side * math.pi / 2
        if mode == "ENTER":
            mask = self.free & (dx <= 0.20) & (h >= WALL + 0.38) & (h <= WALL + 0.80)
            score = abs(h - WALL - 0.50) + 3 * dx + 0.002 * self.grid
        else:
            if mode == "EXIT":
                angle = -angle
            score = np.hypot(dx, h - (0.44 if mode == "EXIT" else 0.56))
            mask = self.free & (score < 0.52) & (abs(h) < WALL - 0.30)
            if mode == "LOOK":
                mask &= (dx <= 0.22) & (h > 0.22)
        cells = sample(mask, score, max(1, round(0.15 / self.res)))
        return [(float(self.x[p]), float(self.y[p]), angle) for p in cells[:12]]

    def views(self, door, history):
        """Return ranked viewpoints, known area and remaining frontier cells."""
        g, s = self.grid, self.res
        region = abs(self.y) < WALL + 0.25
        view = g.copy()
        if door:
            h = self.y * door[1]
            inside = (h > WALL + 0.04) & (g < 253)
            region = nd.binary_propagation(inside & (self.travel < 0.32), mask=inside)
            view[h <= WALL] = 254
        area = np.count_nonzero(region & (g < 253)) * s * s
        edge = region & (g < 253) & nd.binary_dilation(g == 255)
        if not edge.any():
            return [], area, 0
        dist, idx = nd.distance_transform_edt(~edge, sampling=s, return_indices=True)
        mask = region & self.free & (dist < 1.4)
        if not door:
            mask &= abs(self.y) < WALL - 0.26
        cells = sample(mask, abs(dist - 0.55) + 0.002 * g, max(1, round(0.42 / s)))
        choices = []
        # Count unique unknown cells visible in the stereo camera's field of view.
        steps = np.arange(1, int(3 / s) + 1)
        for r, c in cells:
            i, j = idx[:, r, c]
            a = math.atan2(i - r, j - c)
            x, y = float(self.x[r, c]), float(self.y[r, c])
            for b in (a, a - 0.6, a + 0.6):
                if seen(history, x, y, b):
                    continue
                rays = np.linspace(b - 0.6, b + 0.6, 61)[:, None]
                rr = r + np.rint(np.sin(rays) * steps).astype(int)
                cc = c + np.rint(np.cos(rays) * steps).astype(int)
                values = view[rr, cc]
                visible = (values == 255) & ~np.logical_or.accumulate(
                    values == 254, axis=1
                )
                gain = np.unique(rr[visible] * g.shape[1] + cc[visible]).size * s * s
                if gain >= 0.14:
                    choices.append((-gain / (0.9 + self.travel[r, c]), x, y, b))
        goals = []
        for _, x, y, a in sorted(choices):
            if not seen(goals, x, y, a):
                goals.append((x, y, a))
            if len(goals) >= 18:
                break
        return goals, area, int(edge.sum())

    def route(self, path, mode, door):
        def reject(reason):
            self.reasons[reason] += 1
            return None

        if not path or not path.poses:
            return reject("planner")
        pts = np.array([(p.pose.position.x, p.pose.position.y) for p in path.poses])
        if not np.isfinite(pts).all() or math.dist(pts[0], self.robot[:2]) > 0.20:
            return reject("start_mismatch")
        points = np.vstack((self.robot[:2], pts))
        arc = np.linalg.norm(np.diff(points, axis=0), axis=1).cumsum()
        crossing = mode in ("ENTER", "EXIT")
        if mode == "ENTER" and arc[-1] > 2.8:
            return reject("entry_detour")
        if crossing:
            dx, side = door
            if np.any(
                (abs(pts[:, 1] * side - WALL) <= 0.18) & (abs(pts[:, 0] - dx) > 0.42)
            ):
                return reject("wrong_door")

        # Check only the part sent to FollowPath, at half-cell spacing.
        k = np.searchsorted(arc, 1.36 if crossing else 0.85, side="right")
        final = k == len(pts)
        if not k or (not final and arc[k - 1] < 0.25):
            return reject("short_path")
        steps = np.linspace(
            0, arc[k - 1], max(2, math.ceil(2 * arc[k - 1] / self.res) + 1)
        )
        steps = np.unique(np.r_[steps, arc[:k]])
        xy = np.column_stack([np.interp(steps, np.r_[0, arc], v) for v in points.T])
        x, y = xy.T
        r = np.floor((y - self.oy) / self.res).astype(int)
        c = np.floor((x - self.ox) / self.res).astype(int)
        h, w = self.grid.shape
        if np.any((r < 0) | (r >= h) | (c < 0) | (c >= w)):
            return reject("bounds")
        cost = self.grid[r, c]
        if np.isin(cost, [253, 254]).any():
            return reject("global_obstacle")
        if cost[-1] == 255 or np.any((cost == 255) & (steps >= 0.18)):
            return reject("global_unknown")
        if mode in ("HALL", "LOOK") and np.any(abs(y) > WALL):
            return reject("hall_boundary")
        if mode == "ROOM" and np.any(y * door[1] < WALL + 0.04):
            return reject("room_boundary")
        if crossing and np.any((abs(y * side - WALL) <= 0.18) & (abs(x - dx) > 0.42)):
            return reject("wrong_door")
        if mode == "ENTER" and y[-1] * side < WALL + 0.28:
            return reject("too_shallow")
        if not final:
            vx, vy = pts[k] - pts[k - 1]
            path.poses = path.poses[: int(k)]
            q = path.poses[-1].pose.orientation
            a = math.atan2(vy, vx)
            q.z, q.w = math.sin(a / 2), math.cos(a / 2)
        return xy, final


# 3. Nav2 actions and safety checks.
class Explorer:
    def __init__(self, nav):
        self.n = nav
        self.log = get_logger("exploration")
        nav.get_logger().set_level(LoggingSeverity.WARN)
        self.hints = nav.declare_parameter("door_hints", False).value
        self.buf = Buffer(node=nav)
        self.listener = TransformListener(self.buf, nav)
        self.state, self.ts = "NO_GUARD", -math.inf
        nav.create_subscription(String, "/guard/state", self.guard, 1)
        self.scans = Counter()
        self.stuck = self.bad_start = 0
        self.detoured = False

    def guard(self, msg):
        self.state, self.ts = msg.data, time.monotonic()

    def check(self):
        if time.monotonic() - self.ts > 0.6 or self.state != "OK":
            raise RuntimeError(f"Guard stopped or stale: {self.state}")

    def robot(self):
        t = self.buf.lookup_transform("map", "base_footprint", Time()).transform
        return t.translation.x, t.translation.y, yaw(t.rotation)

    def snapshot(self):
        start = self.n.get_clock().now().nanoseconds
        deadline = time.monotonic() + 60
        while self.n.get_clock().now().nanoseconds - start < 2_000_000_000:
            rclpy.spin_once(self.n, timeout_sec=0.1)
            if time.monotonic() > deadline:
                raise TimeoutError("Check Gazebo and /clock")
        self.check()
        return Grid(self.n.getGlobalCostmap(), self.robot(), self.hints)

    def local_check(self):
        self.first_hit = ""
        cm = self.n.getLocalCostmap()
        g = grid_of(cm)
        m = cm.metadata
        tf = self.buf.lookup_transform(cm.header.frame_id, "map", Time()).transform
        a = yaw(tf.rotation)
        co, si = math.cos(a), math.sin(a)

        def blocked(points):
            x, y = points.T
            u = co * x - si * y + tf.translation.x - m.origin.position.x
            v = si * x + co * y + tf.translation.y - m.origin.position.y
            c = np.floor(u / m.resolution).astype(int)
            r = np.floor(v / m.resolution).astype(int)
            if np.any((c < 0) | (c >= m.size_x) | (r < 0) | (r >= m.size_y)):
                return "local_bounds"
            cost = g[r, c]
            hit = np.flatnonzero(cost >= 253)
            if hit.size:
                i = hit[0]
                if not self.first_hit:
                    self.first_hit = f"cost={cost[i]} at map=({x[i]:.2f},{y[i]:.2f})"
                return f"local_{cost[i]}"
            return None

        return blocked

    def pose(self, x, y, a):
        p = PoseStamped()
        p.header.frame_id = "map"
        p.header.stamp = self.n.get_clock().now().to_msg()
        p.pose.position.x, p.pose.position.y = float(x), float(y)
        p.pose.orientation.z, p.pose.orientation.w = math.sin(a / 2), math.cos(a / 2)
        return p

    def run(self, action, timeout):
        self.check()
        n = self.n
        if not action():
            self.log.warning("Nav2 action rejected")
            return False
        start = last = time.monotonic()
        try:
            anchor = self.robot()
            while not n.isTaskComplete():
                now, p = time.monotonic(), self.robot()
                if (
                    math.dist(anchor[:2], p[:2]) > 0.06
                    or abs(wrap(anchor[2] - p[2])) > 0.18
                ):
                    last, anchor = now, p
                if self.state == "BRAKE" or now - last > 10 or now - start > timeout:
                    self.log.warning(f"Cancel at {p} guard={self.state}")
                    n.cancelTask()
                    deadline = time.monotonic() + 3
                    while not n.isTaskComplete():
                        if time.monotonic() > deadline:
                            raise RuntimeError("Cancel not acknowledged")
                    return False
                self.check()
        except BaseException:
            n.cancelTask()
            raise
        if n.getResult() == TaskResult.SUCCEEDED:
            return True
        result = n.result_future.result().result
        self.last_error = result.error_code
        x, y, _ = self.robot()
        self.log.warning(
            f"Nav2 code={self.last_error} robot=({x:.2f},{y:.2f}) "
            f"{getattr(result, 'error_msg', '')}"
        )
        if self.last_error == 106:
            cm = n.getLocalCostmap()
            g = grid_of(cm)
            p = self.buf.lookup_transform(
                cm.header.frame_id, "base_footprint", Time()
            ).transform.translation
            r, c = np.where(g == 254)
            meta = cm.metadata
            dx = meta.origin.position.x + (c + 0.5) * meta.resolution - p.x
            dy = meta.origin.position.y + (r + 0.5) * meta.resolution - p.y
            nearest = np.hypot(dx, dy).min(initial=np.inf)
            self.log.warning(f"After 106: nearest local cost 254 = {nearest:.2f} m")
        return False

    def move(self, m, goals, mode, door=None):
        self.last_error, self.first_hit = 0, ""
        blocked = self.local_check()
        if blocked(np.array([m.robot[:2]])):
            self.bad_start += 1
            self.log.warning(f"LOCAL_START blocked or outside at {m.robot[:2]}")
            if self.bad_start >= 3:
                raise RuntimeError("LOCAL_START blocked on three snapshots")
            return "NONE", None
        self.bad_start = 0
        start = self.pose(*m.robot)
        rx, ry, angle = m.robot
        # If several global paths share a blocked start, try a short lateral goal.
        choices = list(goals[:8])
        original_count = len(choices)
        for index, goal in enumerate(choices):
            rclpy.spin_once(self.n, timeout_sec=0.01)
            self.check()
            final, detour = True, False
            if math.dist(goal[:2], (rx, ry)) < 0.16:
                turn = wrap(goal[2] - angle)
                ok = abs(turn) < 0.22 or self.run(lambda: self.n.spin(turn, 30), 50)
            else:
                path = self.n.getPath(start, self.pose(*goal), planner_id="GridBased")
                route = m.route(path, mode, door)
                if route is None:
                    continue
                points, final = route
                reason = blocked(points)
                if reason:
                    m.reasons[reason] += 1
                    if (
                        mode in ("HALL", "LOOK")
                        and not self.detoured
                        and len(choices) == original_count
                        and abs(ry) < WALL - 0.30
                    ):
                        direction = 1 if goals[0][0] > rx else -1
                        for dy in (0.45, -0.45, 0.65, -0.65):
                            if abs(ry + dy) < WALL - 0.35:
                                choices.append((rx + direction * 0.25, ry + dy, angle))
                    continue
                detour = index >= original_count
                if detour:
                    self.log.info(f"BYPASS {self.first_hit}")
                self.log.info(
                    f"{mode} step=({points[-1, 0]:.2f},{points[-1, 1]:.2f}) final={final}"
                )
                ok = self.run(
                    lambda: self.n.followPath(path, controller_id="FollowPath"), 90
                )
            if not ok:
                return "FAIL", goal
            self.stuck = 0
            self.detoured = detour
            if detour:
                return "STEP", goals[0]
            if mode == "ENTER" and final:
                x, y, _ = self.robot()
                if door[1] * y <= WALL + 0.15 or abs(x - door[0]) > 0.55:
                    self.log.warning(f"Entry unconfirmed at {(x, y)}")
                    return "FAIL", goal
                self.log.info(f"ENTERED robot=({x:.2f},{y:.2f})")
            return ("DONE" if final else "STEP"), goal

        if not goals:
            m.reasons["no_candidate"] += 1
        self.stuck += 1
        self.log.warning(
            f"{mode} robot=({rx:.2f},{ry:.2f}) rejects={dict(m.reasons)} {self.first_hit}"
        )
        if self.stuck >= 6:
            raise RuntimeError("Six rounds without an executable path")
        if (
            mode == "ENTER"
            and self.scans[door] < 2
            and abs(rx - door[0]) < 0.45
            and abs(ry) < WALL - 0.30
            and not any(k.startswith("local_") for k in m.reasons)
            and not m.reasons["global_obstacle"]
        ):
            offset = (0.38, -0.38)[self.scans[door]]
            self.scans[door] += 1
            turn = wrap(door[1] * math.pi / 2 + offset - angle)
            if 0.12 < abs(turn) <= 0.95:
                self.log.info(f"RELOOK {turn:.2f} rad")
                self.run(lambda: self.n.spin(turn, 15), 25)
        return "NONE", None

    # 4. A room visit always follows LOOK -> ENTER -> ROOM -> EXIT.
    def navigate(self, m, goals, mode, door):
        """Replan each short segment while keeping the chosen goal."""
        for _ in range(20):
            result, goal = self.move(m, goals, mode, door)
            if result != "STEP":
                return result == "DONE", goal
            m = self.snapshot()
            goals = [goal]
        return False, goal

    def approach(self, door, mode):
        for attempt in range(3):
            m = self.snapshot()
            goals = m.near(door, mode)
            shift = 2 * attempt
            ok, _ = self.navigate(m, goals[shift:] + goals[:shift], mode, door)
            if ok:
                return True
            if self.last_error == 106 and mode == "ENTER":
                # Never repeat the same failed crossing from the same pose.
                return False
        return False

    def explore_room(self, door, history):
        peak = depth = 0.0
        flat = failures = 0
        for _ in range(16):
            m = self.snapshot()
            goals, area, edges = m.views(door, history)
            depth = max(depth, m.robot[1] * door[1] - WALL)
            self.log.info(
                f"ROOM area={area:.2f} depth={depth:.2f} edges={edges} views={len(goals)}"
            )
            if depth < 1.0:
                # Prefer a known, reachable observation position farther inside.
                h = m.y * door[1] - WALL
                mask = m.free & (h >= 1.20) & (h <= 2.10) & (abs(m.x - door[0]) < 0.95)
                score = abs(h - 1.5) + abs(m.x - door[0]) + 0.002 * m.grid
                cells = sample(mask, score, max(1, round(0.35 / m.res)))
                inward = [
                    (float(m.x[p]), float(m.y[p]), door[1] * math.pi / 2) for p in cells
                ]
                goals = [g for g in inward if not seen(history, *g)][:3] + goals
            if not goals:
                # Confirm on a second map before marking a room complete.
                m = self.snapshot()
                goals, area2, edges2 = m.views(door, history)
                if not goals:
                    return (
                        depth >= 1.0 and edges == edges2 == 0 and min(area, area2) > 1.0
                    )
                area = area2
            if area > peak + 0.15:
                peak, flat = area, 0
            if flat >= 4 or failures >= 3:
                break
            ok, goal = self.navigate(m, goals, "ROOM", door)
            if goal:
                history.append(goal)
            if ok:
                flat += 1
                failures = 0
            else:
                failures += 1
        return False

    def visit(self, door, history):
        self.log.info(f"LOCK x={door[0]:.2f} side={door[1]}")
        entered = False
        if self.approach(door, "LOOK"):
            m = self.snapshot()
            nearby = [
                d for d in m.doors() if d[1] == door[1] and abs(d[0] - door[0]) < 0.48
            ]
            if nearby:
                door = min(nearby, key=lambda d: abs(d[0] - door[0]))
                source = "HINT" if self.hints else "CONFIRM"
                self.log.info(f"{source} x={door[0]:.2f} side={door[1]}")
                if abs(m.robot[0] - door[0]) <= 0.22 or self.approach(door, "LOOK"):
                    entered = self.approach(door, "ENTER")
            else:
                self.log.warning("Door not confirmed at close range")
        complete = entered and self.explore_room(door, history)
        self.log.info(f"{'CLEAR' if complete else 'DEFER'} {door}")
        if entered or abs(self.robot()[1]) > 0.90:
            if not self.approach(door, "EXIT"):
                raise RuntimeError("No safe exit")
        return complete

    def survey(self):
        """Prioritize new doors, then hall frontiers, then one retry per room."""
        self.n.waitUntilNav2Active(localizer="robot_localization")
        m = self.snapshot()
        if any(
            "bridge" in sub.node_name
            for sub in self.n.get_subscriptions_info_by_topic("/cmd_vel")
        ):
            raise RuntimeError("Bridge bypasses guard")
        blocked = self.local_check()
        if blocked(np.array([m.robot[:2]])):
            raise RuntimeError("LOCAL_START blocked before scan")
        self.log.info(f"Room exploration ready, door_hints={self.hints}")
        if not self.run(lambda: self.n.spin(2 * math.pi, 50), 85):
            raise RuntimeError("Initial scan failed")

        rooms, memory, hall, watched = {}, {}, [], []
        target = None
        idle = steps = 0
        while rclpy.ok():
            m = self.snapshot()
            x, y, _ = m.robot
            for u, side in m.doors():
                if not any(s == side and abs(u - v) < 1 for v, s in rooms):
                    rooms[u, side] = "new"
            pending = [d for d in rooms if rooms[d] == "new"]
            if not pending:
                if not self.hints and not idle:
                    sides = list(m.side_views(watched))
                    if sides:
                        goal = min(sides, key=lambda g: abs(wrap(g[2] - m.robot[2])))
                        side = 1 if goal[2] > 0 else -1
                        watched.append((goal[0], side))
                        self.log.info(f"SIDE x={goal[0]:.2f} side={side}")
                        self.navigate(m, [goal], "LOOK", None)
                        target, steps = None, 0
                        continue
                goals = [target] if target else m.views(None, hall)[0]
                if not goals or idle >= 3:
                    pending = [d for d in rooms if rooms[d] == "deferred"]
                    if not pending and idle >= 3:
                        break
            if pending:
                door = min(pending, key=lambda d: math.hypot(x - d[0], y - d[1] * WALL))
                if self.visit(door, memory.setdefault(door, [])):
                    rooms[door] = "clear"
                else:
                    rooms[door] = "deferred" if rooms[door] == "new" else "unresolved"
                target = None
                idle = steps = 0
                continue

            result, goal = self.move(m, goals, "HALL")
            if result == "STEP" and steps < 19:
                steps, target = steps + 1, goal
                continue
            if goal:
                hall.append(goal)
            steps, target = 0, None
            idle = 0 if result == "DONE" else idle + 1
        self.log.info(f"Survey stopped: {dict(Counter(rooms.values()))}")


def main():
    guard = "--guard" in sys.argv
    args = [a for a in sys.argv if a != "--guard"]
    rclpy.init(args=args, signal_handler_options=SignalHandlerOptions.NO)
    node = Guard() if guard else BasicNavigator(node_name="frontier_explorer")
    try:
        if guard:
            rclpy.spin(node)
        else:
            Explorer(node).survey()
    except KeyboardInterrupt:
        pass
    except (RuntimeError, TimeoutError, TransformException) as exc:
        node.get_logger().error(str(exc))
        return 1
    finally:
        if guard and rclpy.ok():
            for _ in range(5):
                node.out.publish(Twist())
                time.sleep(0.025)
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == "__main__":
    sys.exit(main())
