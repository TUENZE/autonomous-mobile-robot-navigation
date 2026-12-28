import math
import time

import numpy as np

from scipy import ndimage as nd
from std_msgs.msg import String

import frontier_explorer as f


# Corridor wall position
WALL = 1.20

# Maximum navigation segment
STEP = 1.20


def wrap(a):

    return math.atan2(
        math.sin(a),
        math.cos(a),
    )


def seen(history, x, y, a):

    return any(
        math.hypot(x - u, y - v) < 0.55 and abs(wrap(a - b)) < 0.85
        for u, v, b in history
    )


class Map:
    def __init__(self, cm, robot):

        self.robot = robot

        m = cm.metadata

        self.res = s = m.resolution

        pad = math.ceil(3 / s)

        self.grid = g = np.pad(
            f.grid_of(cm),
            pad,
            constant_values=255,
        )

        self.ox = m.origin.position.x - pad * s
        self.oy = m.origin.position.y - pad * s

        r, c = np.indices(g.shape)

        self.x = self.ox + (c + 0.5) * s
        self.y = self.oy + (r + 0.5) * s

        self.travel = np.hypot(
            self.x - robot[0],
            self.y - robot[1],
        )

        self.free = (g < 183) & (nd.distance_transform_edt(g != 255) * s >= 0.25)

    def doors(self):

        # Detect openings along the two corridor walls.
        for side in (-1, 1):
            band = (self.y[:, 0] * side >= WALL) & (self.y[:, 0] * side <= WALL + 0.12)

            if not band.any():
                continue

            gaps = np.all(
                self.grid[band] < 253,
                axis=0,
            )

            for (sl,) in nd.find_objects(nd.label(gaps)[0]):
                width = (sl.stop - sl.start) * self.res

                if 0.10 <= width <= 1.40:
                    yield float(self.x[0, sl].mean()), side

    def near(self, door, depth, yaw):

        x, side = door

        d = np.hypot(
            self.x - x,
            self.y - side * depth,
        )

        ok = self.free & (d < 0.52)

        if depth > WALL:
            ok &= self.y * side > WALL + 0.34

        else:
            ok &= abs(self.y) < WALL - 0.30

        cells = f.sample(
            ok,
            d,
            max(1, round(0.18 / self.res)),
        )

        return [
            (
                self.x[r, c],
                self.y[r, c],
                yaw,
            )
            for r, c in sorted(cells, key=lambda p: d[p])[:12]
        ]

    def views(self, door, history):

        g = self.grid
        x = self.x
        y = self.y
        s = self.res

        # Corridor exploration
        region = abs(y) < WALL + 0.25

        if door:
            dx, side = door

            # Extract the connected room interior.
            inside = (side * y > WALL + 0.04) & (g < 253)

            seed = inside & (self.travel < 0.32)

            region = nd.binary_propagation(
                seed,
                mask=inside,
            )

        area = np.count_nonzero(region & (g < 253)) * s * s

        # Frontier extraction
        edge = region & (g < 253) & nd.binary_dilation(g == 255)

        if not edge.any():
            return [], area, 0

        dist, idx = nd.distance_transform_edt(
            ~edge,
            sampling=s,
            return_indices=True,
        )

        mask = region & self.free & (dist < 1.40)

        if not door:
            mask &= abs(y) < WALL - 0.26

        cells = f.sample(
            mask,
            abs(dist - 0.55) + 0.002 * g,
            max(1, round(0.42 / s)),
        )

        view = g.copy()

        # Ignore information outside the active room.
        if door:
            view[side * y <= WALL] = 254

        choices = []

        for r, c in cells:
            i, j = idx[:, r, c]

            a = math.atan2(i - r, j - c)

            u = float(x[r, c])
            v = float(y[r, c])

            for b in (a, a - 0.6, a + 0.6):
                if seen(history, u, v, b):
                    continue

                gain = f.gain(
                    view,
                    r,
                    c,
                    b,
                    s,
                )

                if gain >= 0.14:
                    score = gain / (0.9 + self.travel[r, c])

                    choices.append((-score, u, v, b))

        ranked = []

        for _, u, v, b in sorted(choices):
            if not seen(ranked, u, v, b):
                ranked.append((u, v, b))

            if len(ranked) >= 18:
                break

        return ranked, area, int(edge.sum())

    def route(self, path, mode, door):

        if not path or not path.poses:
            return None

        pts = np.array(
            [
                (
                    p.pose.position.x,
                    p.pose.position.y,
                )
                for p in path.poses
            ]
        )

        x, y = pts.T

        r = np.floor((y - self.oy) / self.res).astype(int)

        c = np.floor((x - self.ox) / self.res).astype(int)

        h, w = self.grid.shape

        if np.any((r < 0) | (r >= h) | (c < 0) | (c >= w)):
            return None

        cost = self.grid[r, c]

        # Allow unknown cells only underneath
        # the starting footprint.
        under = (cost == 255) & (
            np.hypot(
                x - self.robot[0],
                y - self.robot[1],
            )
            < 0.18
        )

        if np.any((cost >= 253) & ~under) or cost[-1] >= 253:
            return None

        # Keep hallway routes in the corridor.
        if mode in ("HALL", "LOOK"):
            if np.any(abs(y) > WALL):
                return None

        # Prevent leaving the room prematurely.
        if mode == "ROOM":
            if np.any(y * door[1] < WALL + 0.04):
                return None

        # Use the selected doorway.
        if mode in ("ENTER", "EXIT"):
            dx, side = door

            if np.any((abs(y * side - WALL) < 0.18) & (abs(x - dx) > 0.70)):
                return None

        # Calculate path length.
        arc = np.r_[
            0,
            np.cumsum(
                np.linalg.norm(
                    np.diff(pts, axis=0),
                    axis=1,
                )
            ),
        ]

        k = np.searchsorted(
            arc,
            STEP,
            side="right",
        )

        # Execute only the next path segment.
        if k < len(pts):
            dx, dy = pts[k] - pts[k - 1]

            path.poses = path.poses[:k]

            q = path.poses[-1].pose.orientation

            a = math.atan2(dy, dx)

            q.z = math.sin(a / 2)
            q.w = math.cos(a / 2)

        return pts[:k], k == len(pts)


class Driver:
    def __init__(self, nav):

        self.n = nav

        self.log = nav.get_logger()

        self.buf = f.Buffer(node=nav)

        self.listener = f.TransformListener(
            self.buf,
            nav,
        )

        self.state = "NO_GUARD"
        self.ts = -1e9

        nav.create_subscription(
            String,
            "/guard/state",
            self.guard,
            1,
        )

    def guard(self, msg):

        self.state = msg.data
        self.ts = time.monotonic()

    def check(self):

        if time.monotonic() - self.ts > 0.6 or self.state not in ("OK", "BRAKE"):
            raise RuntimeError("Guard unavailable or stopped: " + self.state)

    def robot(self):

        t = self.buf.lookup_transform(
            "map",
            "base_footprint",
            f.Time(),
        ).transform

        q = t.rotation

        yaw = math.atan2(
            2 * (q.w * q.z + q.x * q.y),
            1 - 2 * (q.y * q.y + q.z * q.z),
        )

        return (
            t.translation.x,
            t.translation.y,
            yaw,
        )

    def snapshot(self):

        f.wait_map(self.n)

        self.check()

        cm = self.n.getGlobalCostmap()

        if cm.header.frame_id != "map":
            raise RuntimeError("Global costmap frame mismatch")

        return Map(
            cm,
            self.robot(),
        )

    def run(self, accepted, seconds):

        if not accepted:
            return False

        n = self.n

        start = last = time.monotonic()

        try:
            anchor = self.robot()

            while not n.isTaskComplete():
                self.check()

                t = time.monotonic()

                p = self.robot()

                # Monitor real navigation progress.
                if (
                    math.dist(anchor[:2], p[:2]) > 0.06
                    or abs(wrap(anchor[2] - p[2])) > 0.18
                ):
                    last = t
                    anchor = p

                if self.state == "BRAKE" or t - last > 10 or t - start > seconds:
                    self.log.warning(f"Cancel at {p}, guard={self.state}")

                    n.cancelTask()

                    stop = time.monotonic() + 3

                    while not n.isTaskComplete():
                        if time.monotonic() > stop:
                            raise RuntimeError("Cancel not acknowledged")

                    return False

        except BaseException:
            n.cancelTask()

            raise

        if n.getResult() == f.TaskResult.SUCCEEDED:
            return True

        code = n.result_future.result().result.error_code

        self.log.warning(f"Action failed code={code} at {self.robot()}")

        return False

    def move(self, m, goals, mode, door=None):

        n = self.n

        start = f.pose(
            n,
            "map",
            *m.robot,
        )

        blocked = f.local_check(
            n,
            self.buf,
            "map",
        )

        for x, y, a in goals:
            f.rclpy.spin_once(
                n,
                timeout_sec=0.01,
            )

            self.check()

            # Rotate to a new observation direction
            # if already near the observation point.
            if (
                math.dist(
                    (x, y),
                    m.robot[:2],
                )
                < 0.16
            ):
                b = wrap(a - m.robot[2])

                ok = abs(b) < 0.22 or self.run(
                    n.spin(b, 30),
                    50,
                )

                return ("DONE" if ok else "FAIL"), (x, y, a)

            goal = f.pose(
                n,
                "map",
                x,
                y,
                a,
            )

            path = n.getPath(
                start,
                goal,
                planner_id="GridBased",
                use_start=False,
            )

            route = m.route(
                path,
                mode,
                door,
            )

            if route is None:
                continue

            pts, final = route

            if blocked(pts):
                continue

            self.log.info(f"{mode} step={pts[-1]} target=({x:.2f},{y:.2f})")

            self.check()

            ok = self.run(
                n.followPath(
                    path,
                    controller_id="FollowPath",
                ),
                90,
            )

            if not ok:
                return "FAIL", (x, y, a)

            return ("DONE" if final else "STEP"), (x, y, a)

        self.log.warning(f"{mode} no valid route among {len(goals)} candidates")

        return "NONE", None


def discover(rooms, m):

    for x, side in m.doors():
        # Merge repeated observations
        # of the same doorway.
        if not any(s == side and abs(x - u) < 1.0 for u, s in rooms):
            rooms[x, side] = 0


def mission(d):

    f.wait_map(d.n)

    d.check()

    if any(
        e.node_name != "sim_guard" and "bridge" in e.node_name
        for e in d.n.get_subscriptions_info_by_topic("/cmd_vel")
    ):
        raise RuntimeError("Bridge bypasses guard")

    # Initial guarded scan.
    if not d.run(
        d.n.spin(2 * math.pi, 50),
        85,
    ):
        raise RuntimeError("Initial scan failed")

    rooms = {}
    hall = []
    memory = {}

    previous = None

    steps = 0

    door = None
    target = None

    state = "HALL"

    failures = 0
    idle = 0

    while f.rclpy.ok():
        m = d.snapshot()

        x, y, _ = m.robot

        discover(rooms, m)

        # -----------------------------------
        # HALL
        # -----------------------------------

        if state == "HALL":
            available = [p for p in rooms if rooms[p] == 0]

            goals, _, _ = m.views(
                None,
                hall,
            )

            # Revisit deferred rooms
            # after new exploration.
            if not available and (not goals or idle >= 3):
                available = [p for p in rooms if rooms[p] == 1 and p != previous]

                if not available and idle >= 3:
                    break

            if available:
                door = min(
                    available,
                    key=lambda p: math.hypot(
                        p[0] - x,
                        p[1] * WALL - y,
                    ),
                )

                state = "LOOK"

                failures = 0
                target = None

                history = memory.setdefault(
                    door,
                    [],
                )

                peak = 0.0
                flat = 0
                scans = 0
                quiet = 0
                clear = 0
                steps = 0

                d.log.info(f"LOCK {door}")

                continue

        # -----------------------------------
        # ROOM
        # -----------------------------------

        elif state == "ROOM":
            goals, area, edges = m.views(
                door,
                history,
            )

            # Detect map growth.
            if area > peak + 0.15:
                peak = area
                flat = 0

            quiet = quiet + 1 if not goals else 0

            clear = clear + 1 if edges == 0 and area > 1.0 else 0

            d.log.info(f"ROOM area={area:.2f} edges={edges} views={len(goals)}")

            if quiet == 1 and target is None:
                continue

            # End or defer current room task.
            if quiet >= 2 or flat >= 4 or scans >= 16 or failures >= 3:
                done = clear >= 2

                rooms[door] = 3 if done else rooms[door] + 1

                d.log.info(f"{'CLEAR' if done else 'DEFER'} {door}")

                previous = door

                state = "EXIT"

                target = None
                failures = 0
                steps = 0

                continue

        # -----------------------------------
        # LOOK / ENTER / EXIT
        # -----------------------------------

        else:
            side = door[1]

            depth = {
                "LOOK": 0.56,
                "ENTER": 2.12,
                "EXIT": 0.44,
            }[state]

            yaw = (-1 if state == "EXIT" else 1) * side * math.pi / 2

            goals = m.near(
                door,
                depth,
                yaw,
            )

            # Try alternative poses after failure.
            goals = goals[failures * 2 :] + goals[: failures * 2]

        # -----------------------------------
        # Navigation
        # -----------------------------------

        result, choice = d.move(
            m,
            [target] if target else goals,
            state,
            door,
        )

        if result == "STEP":
            steps += 1

            if steps < 20:
                target = choice

                continue

            result = "FAIL"

        steps = 0
        target = None

        # -----------------------------------
        # Update exploration memory
        # -----------------------------------

        if state == "HALL":
            if result == "DONE":
                hall.append(choice)

                idle = 0

            else:
                idle += 1

                if choice:
                    hall.append(choice)

        elif state == "ROOM":
            if result == "DONE":
                history.append(choice)

                flat += 1
                scans += 1

                failures = 0

            else:
                failures += 1

                if choice:
                    history.append(choice)

        elif result == "DONE":
            state = {
                "LOOK": "ENTER",
                "ENTER": "ROOM",
                "EXIT": "HALL",
            }[state]

            failures = 0
            idle = 0

            if state == "HALL":
                door = None

        else:
            failures += 1

            if failures >= 3:
                if state == "EXIT":
                    raise RuntimeError("No safe exit")

                previous = door

                rooms[door] += 1

                d.log.warning(f"DEFER {door}")

                state = "EXIT" if abs(d.robot()[1]) > 0.90 else "HALL"

                failures = 0
                target = None

    d.log.info(f"Survey stopped, 3=clear, 0/1/2=unresolved: {rooms}")


if __name__ == "__main__":
    f.rclpy.init(signal_handler_options=f.SignalHandlerOptions.NO)

    nav = f.BasicNavigator(node_name="room_explorer")

    driver = Driver(nav)

    try:
        nav.waitUntilNav2Active(localizer="robot_localization")

        mission(driver)

    except KeyboardInterrupt:
        pass

    except (
        RuntimeError,
        TimeoutError,
        f.TransformException,
        f.RetryLater,
    ) as exc:
        nav.get_logger().error(str(exc))

    finally:
        driver.listener.unregister()

        nav.destroy_node()

        f.rclpy.shutdown()
