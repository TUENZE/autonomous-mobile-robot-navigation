#!/usr/bin/env python3
"""ROS 2 Jazzy. Run normally to explore, or with --guard for the Gazebo safety node."""

import math
import sys
import time
import xml.etree.ElementTree as ET
from collections import deque
from pathlib import Path

import numpy as np
import rclpy
from ament_index_python.packages import get_package_share_directory
from geometry_msgs.msg import PoseArray, PoseStamped, Twist
from nav_msgs.msg import OccupancyGrid, Path as Route
from nav2_simple_commander.robot_navigator import BasicNavigator, TaskResult
from rclpy.clock import Clock, ClockType
from rclpy.node import Node
from rclpy.logging import get_logger, LoggingSeverity
from rclpy.qos import DurabilityPolicy, QoSProfile, qos_profile_sensor_data
from rclpy.signals import SignalHandlerOptions
from rclpy.time import Time
from rtabmap_msgs.msg import Info
from scipy import ndimage as nd
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import dijkstra
from sensor_msgs.msg import PointCloud2
from std_msgs.msg import String
from tf2_ros import Buffer, TransformException, TransformListener

R, V, W = 0.265, 0.09, 0.28
GAIN, STEP = 0.20, 0.85  # m², m


class Blocked(RuntimeError):
    """No safe progress. Do not label this as complete."""


def wrap(a):
    return (a + math.pi) % math.tau - math.pi


def yaw(q):
    return math.atan2(2 * (q.w * q.z + q.x * q.y), 1 - 2 * (q.y * q.y + q.z * q.z))


def stamp(msg):
    t = msg.header.stamp
    return t.sec + t.nanosec * 1e-9


# All grids use OccupancyGrid. Unknown = -1, Nav2 collision = 99 or 100.
def grid(msg):
    m = msg.info
    if (
        not m.width
        or not m.height
        or not 0.01 <= m.resolution <= 0.10
        or abs(yaw(m.origin.orientation)) > 1e-4
    ):
        raise RuntimeError("Invalid grid resolution or orientation")
    return np.asarray(msg.data).reshape(m.height, m.width)


def sample(msg, x, y, tf=(0.0, 0.0, 0.0), outside=-1):
    dx, dy, a = tf
    c, s = math.cos(a), math.sin(a)
    m, o, g = msg.info, msg.info.origin.position, grid(msg)
    j = np.floor((c * x - s * y + dx - o.x) / m.resolution)
    i = np.floor((s * x + c * y + dy - o.y) / m.resolution)
    return nd.map_coordinates(g, [i, j], order=0, cval=outside)


def new_area(raw, old):
    i, j = np.where(grid(raw) >= 0)
    s, o = raw.info.resolution, raw.info.origin.position
    before = sample(old, o.x + (j + 0.5) * s, o.y + (i + 0.5) * s)
    return np.count_nonzero(before < 0) * s * s


def routes(safe, cost, start):
    """One search from the robot. Diagonals cannot cut corners."""
    i, j = np.where(safe)
    w = safe.shape[1]
    edges = []
    for di, dj in ((0, 1), (1, 0), (1, 1), (1, -1)):
        ok = safe[i + di, j + dj] & safe[i + di, j] & safe[i, j + dj]
        r, c = i[ok], j[ok]
        weight = math.hypot(di, dj) * (cost[r, c] + cost[r + di, c + dj]) / 2
        edges.append((r * w + c, (r + di) * w + c + dj, weight))
    u, v, weights = map(np.concatenate, zip(*edges))
    graph = csr_matrix((weights, (u, v)), shape=(safe.size, safe.size))
    return dijkstra(graph, directed=False, indices=start, return_predecessors=True)


def near(a, b):
    return math.dist(a[:2], b[:2]) < 0.45 and abs(wrap(a[2] - b[2])) < 0.65


def viewpoints(g, s, reachable, clearance):
    """Sample the safest reachable cell per tile, including views through doors."""
    edge = (g == 0) & nd.binary_dilation(g < 0)
    labels, _ = nd.label(edge, np.ones((3, 3)))
    edge &= np.bincount(labels.ravel())[labels] * s >= 0.20
    if not edge.any():
        return
    cells = np.argwhere(reachable & (g == 0) & (nd.distance_transform_edt(~edge) * s < 3))
    cells = cells[np.argsort(-clearance[tuple(cells.T)])]
    _, keep = np.unique(cells // round(0.40 / s), axis=0, return_index=True)

    # Cast one panorama per position. A sliding window scores 12 camera headings.
    angles = np.arange(120)[:, None] * math.tau / 120
    steps = np.arange(1, int(3.1 / s) + 1)
    di = np.rint(np.sin(angles) * steps).astype(int)
    dj = np.rint(np.cos(angles) * steps).astype(int)
    area = s**2 * (steps * math.tau / len(angles))
    walls = nd.binary_closing(g > 0, np.ones((3, 3)))
    for r, c in cells[keep]:
        i, j = r + di, c + dj
        unknown = g[i, j] < 0
        visible = unknown & ~np.logical_or.accumulate(walls[i, j], axis=1)
        visible &= (steps * s >= 0.55) & (np.cumsum(unknown, axis=1) * s <= 1.2)
        rays = (visible * area).sum(axis=1)
        # The left camera loses part of the left edge to the stereo baseline.
        gains = np.convolve(np.r_[rays[-10:], rays, rays[:8]], np.ones(19), "valid")
        for k in np.flatnonzero(gains[::10] >= GAIN):
            yield r, c, k * math.tau / 12, gains[10 * k]


def choose_view(g, s, x, y, clearance, dist, pose, history, target):
    best, score, peak = None, 0.0, 0.0
    reachable = np.isfinite(dist.reshape(g.shape))
    for r, c, angle, gain in viewpoints(g, s, reachable, clearance):
        peak = max(peak, gain)
        goal = x[r, c], y[r, c], angle
        if any(near(goal, h) for h in history):
            continue
        if math.dist(goal[:2], pose[:2]) < 0.16:
            turn = abs(wrap(angle - pose[2]))
            if turn < 0.2:
                continue
        else:
            bearing = math.atan2(goal[1] - pose[1], goal[0] - pose[0])
            turn = abs(wrap(bearing - pose[2])) + abs(wrap(angle - bearing))
        k = r * g.shape[1] + c
        # Diminishing returns keep small nearby room entrances competitive.
        value = math.sqrt(gain) / (6 + dist[k] * s / V + turn / W)
        if target and near(goal, target):
            value *= 1.5
        if value > score:
            best, score = (goal, k, gain), value
    return best, peak


def plan(maps, pose, tf, trail, history, target):
    """Balance expected visible area against travel and turning time."""
    raw = maps["raw"]
    g = grid(raw)
    s, o = raw.info.resolution, raw.info.origin.position
    pad = math.ceil(3.2 / s)
    g = np.pad(g, pad, constant_values=-1)
    i, j = np.indices(g.shape)
    x, y = o.x + (j - pad + 0.5) * s, o.y + (i - pad + 0.5) * s
    start = np.argmin((x - pose[0]) ** 2 + (y - pose[1]) ** 2)
    gc = sample(maps["global"], x, y)
    lc = sample(maps["local"], x, y, tf, outside=0)

    # Only fill blind spots under recent poses. Never clear an obstacle.
    under = np.zeros_like(g, bool)
    for a, b in trail:
        under |= (x - a) ** 2 + (y - b) ** 2 <= R**2
    free = (g == 0) | ((g < 0) & under)
    clearance = nd.distance_transform_edt(free) * s
    space = clearance >= R + 0.71 * s
    safe = space & ((gc >= 0) | under) & (gc < 99) & (lc >= 0) & (lc < 99)
    if not safe.flat[start]:
        raise Blocked(
            f"clearance={clearance.flat[start]:.2f} "
            f"global={gc.flat[start]} local={lc.flat[start]}"
        )
    dist, prev = routes(safe, 1 + 3 * (np.maximum(gc, lc) / 100) ** 2, start)

    best, peak = choose_view(g, s, x, y, clearance, dist, pose, history, target)
    if best is None:
        return None, peak
    # Reconstruct only the winning path and move at most STEP metres.
    goal, k, gain = best
    points = []
    while k != start:
        points.append((x.flat[k], y.flat[k]))
        k = prev[k]
    path = np.array([pose[:2], *reversed(points)])
    arc = np.r_[0.0, np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))]
    end = np.searchsorted(arc, STEP, side="right")
    if arc[-1] < 0.16:
        return (goal, path[:1], wrap(goal[2] - pose[2]), gain, True), peak
    angle = goal[2]
    if end < len(path):
        dx, dy = path[end] - path[end - 1]
        angle = math.atan2(dy, dx)
    return (goal, path[:end], angle, gain, end >= len(path)), peak


class Explorer(BasicNavigator):
    def __init__(self):
        super().__init__(node_name="frontier_explorer")
        self.get_logger().set_level(LoggingSeverity.WARN)
        self.log = get_logger("explore")
        self.buf = Buffer(node=self)
        self.listener = TransformListener(self.buf, self)
        self.maps, self.trail = {}, deque(maxlen=4)
        self.state, self.beat = "NO_GUARD", -math.inf
        qos = QoSProfile(depth=1, durability=DurabilityPolicy.TRANSIENT_LOCAL)
        for key, topic, kind, profile in (
            ("raw", "/rtabmap/map", OccupancyGrid, qos),
            ("global", "/global_costmap/costmap", OccupancyGrid, qos),
            ("local", "/local_costmap/costmap", OccupancyGrid, qos),
            ("slam", "/rtabmap/info", Info, 1),
            ("cloud", "/stereo/points", PointCloud2, qos_profile_sensor_data),
        ):
            self.create_subscription(
                kind, topic, lambda m, k=key: self.maps.update({k: m}), profile
            )
        self.create_subscription(String, "/guard/state", self.guard, 1)

    def guard(self, msg):
        self.state, self.beat = msg.data, time.monotonic()

    def now(self):
        return self.get_clock().now().nanoseconds * 1e-9

    def tf(self, frame, source):
        msg = self.buf.lookup_transform(frame, source, Time())
        if abs(self.now() - stamp(msg)) > 1.5:
            raise RuntimeError(f"stale TF {frame} <- {source}")
        t = msg.transform
        return t.translation.x, t.translation.y, yaw(t.rotation)

    def check(self):
        gap = time.monotonic() - self.beat
        if self.state != "OK" or gap > 0.6:
            raise RuntimeError(f"guard={self.state} age={gap:.1f}s")
        # Track processing separately from the latched occupancy grid.
        for key, age, frame in (
            ("slam", 7, ""),
            ("cloud", 2, ""),
            ("raw", math.inf, "map"),
            ("global", 2, "map"),
            ("local", 2, "odom"),
        ):
            m = self.maps.get(key)
            if m is None or (frame and m.header.frame_id != frame):
                raise RuntimeError(f"missing or invalid {key}")
            gap = self.now() - stamp(m)
            if abs(gap) > age:
                raise RuntimeError(f"{key} age={gap:.1f}s")
        return self.tf("map", "base_footprint"), self.tf("odom", "map")

    def ready(self, delay, after=None):
        start, deadline, reason = self.now(), time.monotonic() + 30, "/clock"
        while rclpy.ok() and time.monotonic() < deadline:
            rclpy.spin_once(self, timeout_sec=0.05)
            if self.state in ("TILT", "BAD_SPAWN", "BAD_POSE", "SCENE_CHANGED"):
                raise Blocked(self.state)
            if not start or self.now() < start:
                start = self.now()
            if self.now() - start < delay:
                continue
            try:
                pose, tf = self.check()
                if after is not None and stamp(self.maps["raw"]) <= stamp(after):
                    raise RuntimeError("waiting for a new map")
                return pose, tf
            except (RuntimeError, TransformException) as exc:
                reason = str(exc)
                self.log.warning(f"WAIT {reason}", throttle_duration_sec=3.0)
        raise RuntimeError(f"timeout waiting for {reason}")

    def inspect_path(self, path, pose, tf):
        # A close wall can hide the floor during a guarded in-place scan.
        # Translation always needs a fresh, nonempty cloud.
        if len(path) > 1 and not self.maps["cloud"].data:
            raise RuntimeError("empty cloud")
        first = np.argmin(np.linalg.norm(path - pose[:2], axis=1))
        xy = np.vstack((pose[:2], path[first:]))
        x, y = np.vstack((xy, (xy[1:] + xy[:-1]) / 2)).T
        raw = sample(self.maps["raw"], x, y)
        gc = sample(self.maps["global"], x, y)
        lc = sample(self.maps["local"], x, y, tf)
        bad = (lc < 0) | (lc >= 99) | (gc >= 99) | (raw > 0)
        if len(path) > 1:
            unknown = (gc < 0) | (raw < 0)
            for a, b in self.trail:
                unknown &= np.hypot(x - a, y - b) > R
            bad |= unknown
        if bad.any():
            i = bad.argmax()
            raise RuntimeError(
                f"({x[i]:.2f},{y[i]:.2f}) raw={raw[i]} global={gc[i]} local={lc[i]}"
            )

    def send_path(self, path, angle):
        if len(path) == 1:
            return self.spin(float(angle), 50)
        msg = Route()
        msg.header.frame_id = "map"
        msg.header.stamp = self.get_clock().now().to_msg()
        dx, dy = np.diff(path, axis=0).T
        for (x, y), a in zip(path, np.r_[np.arctan2(dy, dx), angle]):
            p = PoseStamped()
            p.header = msg.header
            p.pose.position.x, p.pose.position.y = float(x), float(y)
            p.pose.orientation.z, p.pose.orientation.w = (
                math.sin(a / 2),
                math.cos(a / 2),
            )
            msg.poses.append(p)
        return self.followPath(msg, controller_id="FollowPath")

    def execute(self, path, angle):
        pose, tf = self.ready(0.15)
        active = False
        try:
            if math.dist(pose[:2], path[0]) > 0.10:
                raise RuntimeError("start shifted")
            self.inspect_path(path, pose, tf)
            active = self.send_path(path, angle)
            if not active:
                raise RuntimeError("Nav2 rejected action")
            deadline = self.now() + 65
            while not self.isTaskComplete():
                self.inspect_path(path, *self.check())
                if self.now() > deadline:
                    raise RuntimeError("motion timeout")
        except BaseException as exc:
            if active:
                self.cancelTask()
                rclpy.spin_until_future_complete(
                    self, self.result_future, timeout_sec=4.0
                )
                if not self.result_future.done():
                    raise RuntimeError("cancel timeout")
            if not isinstance(exc, (RuntimeError, TransformException)):
                raise
            self.log.warning(f"REPLAN {exc}")
            return False
        if self.getResult() == TaskResult.SUCCEEDED:
            return True
        res = self.result_future.result().result
        self.log.warning(f"NAV code={res.error_code} {getattr(res, 'error_msg', '')}")
        return False

    def start_scan(self):
        if not self.get_parameter("use_sim_time").value:
            raise RuntimeError("use_sim_time must be true")
        self.log.info("Waiting for Nav2 activation. Check lifecycle_manager_navigation if this stalls.")
        self.waitUntilNav2Active(localizer="robot_localization")
        pose, _ = self.ready(3)
        if self.count_publishers("/guard/drive") != 1 or any(
            "bridge" in s.node_name
            for s in self.get_subscriptions_info_by_topic("/cmd_vel")
        ):
            raise RuntimeError("check guarded_sim.launch.py")
        self.log.info("READY initial scan")
        after = self.maps["raw"]
        if not self.execute(np.array([pose[:2]]), math.tau):
            raise Blocked("initial scan")
        return after

    def survey(self):
        after = self.start_scan()
        visits = []
        target = verify = None
        high, flat, failures = 0.0, 0, 0
        while rclpy.ok():
            pose, tf = self.ready(1.5, after)
            after = None
            if not self.trail or math.dist(pose[:2], self.trail[-1]) > 0.1:
                self.trail.append(pose[:2])
            raw = self.maps["raw"]
            area = np.count_nonzero(grid(raw) >= 0) * raw.info.resolution**2
            if area > high + GAIN:
                high, flat, failures = area, 0, 0
            if flat >= 30 or failures >= 6:
                raise Blocked(f"no progress={flat} failures={failures}")
            now = self.now()
            visits = [(t, g) for t, g in visits if t > now]
            history = [g for _, g in visits]
            try:
                best, peak = plan(self.maps, pose, tf, self.trail, history, target)
            except Blocked as exc:
                failures += 1
                self.log.warning(f"WAIT {exc}", throttle_duration_sec=3.0)
                continue
            if best is None or (failures == 3 and verify is None):
                if verify is not None and new_area(raw, verify) < GAIN:
                    if peak >= GAIN or failures:
                        raise Blocked(f"remaining views exhausted, peak={peak:.2f}")
                    self.log.info(f"No reachable frontiers. Known area={area:.2f} m2")
                    return 0
                # Recheck after a full sweep before giving up on a doorway.
                after = verify = raw
                target = None
                visits = [(t, g) for t, g in visits if math.isinf(t)]
                self.log.info("VERIFY rescan")
                if not self.execute(np.array([pose[:2]]), math.tau):
                    raise Blocked("rescan")
                flat += 1
                continue

            verify = None
            goal, path, angle, gain, final = best
            # Face the controller's lookahead point before translating. During
            # this turn the camera may briefly face a wall inside its blind zone.
            if len(path) > 1:
                dx, dy = path[min(len(path) - 1, 5)] - path[0]
                turn = wrap(math.atan2(dy, dx) - pose[2])
                if abs(turn) > 0.5 and not self.execute(path[:1], turn):
                    failures += 1
                    continue
            self.log.info(
                f"VIEW ({goal[0]:.2f},{goal[1]:.2f}) gain={gain:.2f} known={area:.2f}"
            )
            # Count target changes, not every step across a mapped corridor.
            flat += int(final or target is None or not near(goal, target))
            if self.execute(path, angle):
                target = None if final else goal
                failures = 0
                if final:
                    visits.append((math.inf, goal))
            else:
                target = None
                failures += 1
                visits.append((self.now() + 35, goal))


# Only the independent simulation guard reads Gazebo ground truth.
def boxes(path):
    world = ET.parse(path).find("world")
    result = []
    if world.get("name") != "indoor_world":
        raise ValueError("Unexpected world")
    for m in world.findall("model"):
        if (
            m.findtext("static") != "true"
            or m.find("pose") is not None
            or m.find("link/pose") is not None
        ):
            raise ValueError("Unsupported model transform")
        for c in m.findall("link/collision"):
            x, y, z, roll, pitch, a = map(float, c.findtext("pose").split())
            u, v, h = map(float, c.findtext("geometry/box/size").split())
            if roll or a or (pitch and c.get("name") != "incline_collision"):
                raise ValueError("Unsupported rotation")
            if z + h / 2 > 0.005 and z - h / 2 < 0.22:
                result.append((x, y, u / 2 + abs(pitch) * h, v / 2))
    if not result:
        raise ValueError("No collision geometry")
    return np.array(result).T


def limit(obs, pose, v, w):
    x, y, a = pose
    if not np.isfinite([x, y, a, v, w]).all():
        return 0.0, 0.0, "STOP"
    k = max(1.0, abs(v) / V, abs(w) / W)
    v, w = v / k, w / k
    # Predict the swept disc, including delay and braking.
    t = np.linspace(0, 0.65 + abs(v) / 1.2, 17)[:, None]
    b = w * t / 2
    length = v * t * np.sinc(b / np.pi)
    cx, cy, hx, hy = obs
    dx = np.maximum(0, abs(x + length * np.cos(a + b) - cx) - hx)
    dy = np.maximum(0, abs(y + length * np.sin(a + b) - cy) - hy)
    d = np.hypot(dx, dy).min(axis=1)
    if d[0] < R:
        return 0.0, 0.0, "STOP"
    if v and d.min() < R + 0.01:
        return 0.0, 0.0, "BRAKE"
    return float(v), float(w), "OK"


class Guard(Node):
    def __init__(self):
        super().__init__("sim_guard")
        root = Path(get_package_share_directory("simulation"))
        self.obs = boxes(root / "worlds/indoor_world.sdf")
        self.out = self.create_publisher(Twist, "/guard/drive", 1)
        self.status = self.create_publisher(String, "/guard/state", 1)
        self.create_subscription(Twist, "/cmd_vel", self.command, 1)
        self.create_subscription(
            PoseArray,
            "/world/indoor_world/dynamic_pose/info",
            self.observe,
            qos_profile_sensor_data,
        )
        self.tc = self.tp = self.ts = -math.inf
        self.count = None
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
        # This world has one dynamic model, followed by its links.
        p = msg.poses[0]
        x, y, q = p.position.x, p.position.y, p.orientation
        if self.count is None:
            self.count = len(msg.poses)
            if math.hypot(x, y) > 0.15:
                self.fault = "BAD_SPAWN"
        if len(msg.poses) != self.count:
            self.fault = "SCENE_CHANGED"
        norm = q.x * q.x + q.y * q.y + q.z * q.z + q.w * q.w
        if not np.isfinite([x, y, norm]).all() or abs(norm - 1) > 0.02:
            self.fault = "BAD_POSE"
        if 1 - 2 * (q.x * q.x + q.y * q.y) < math.cos(math.radians(12)):
            self.fault = "TILT"
        self.pose = x, y, yaw(q)
        self.tp, self.ts = time.monotonic(), stamp(msg)

    def send(self):
        t, out, state = time.monotonic(), Twist(), self.fault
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
                    self.obs, self.pose, c.linear.x, c.angular.z
                )
        self.out.publish(out)
        self.status.publish(String(data=state))
        if state != self.last:
            self.get_logger().info(f"Guard {state}")
            self.last = state


def main():
    guard = "--guard" in sys.argv
    rclpy.init(
        args=[a for a in sys.argv if a != "--guard"],
        signal_handler_options=SignalHandlerOptions.NO,
    )
    node = Guard() if guard else Explorer()
    try:
        return rclpy.spin(node) if guard else node.survey()
    except KeyboardInterrupt:
        pass
    except Blocked as exc:
        node.get_logger().warning(f"BLOCKED {exc}")
        return 2
    except (RuntimeError, TransformException) as exc:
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
