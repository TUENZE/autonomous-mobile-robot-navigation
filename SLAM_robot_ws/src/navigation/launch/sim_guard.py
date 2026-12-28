import math
import os
import time
import xml.etree.ElementTree as ET

import rclpy

from ament_index_python.packages import get_package_share_directory

from geometry_msgs.msg import PoseArray, Twist
from std_msgs.msg import String

from rclpy.clock import Clock, ClockType
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from rclpy.signals import SignalHandlerOptions


def boxes(path):

    world = ET.parse(path).find("world")

    if world.get("name") != "indoor_world":
        raise ValueError("Wrong world")

    result = []

    for m in world.findall("model"):
        if m.findtext("static") != "true" or m.find("pose") is not None:
            raise ValueError("Expected static, untransformed models")

        for link in m.findall("link"):
            if link.find("pose") is not None:
                raise ValueError("Unsupported link transform")

            for c in link.findall("collision"):
                x, y, z, roll, pitch, yaw = map(float, c.findtext("pose").split())

                a, b, h = map(float, c.findtext("geometry/box/size").split())

                if roll or yaw or (pitch and c.get("name") != "incline_collision"):
                    raise ValueError("Unsupported collision rotation")

                if z + h / 2 > 0.005 and z - h / 2 < 0.22:
                    result.append(
                        (
                            x,
                            y,
                            a / 2 + abs(pitch) * h,
                            b / 2,
                        )
                    )

    if not result:
        raise ValueError("Missing obstacles")

    return result


def limit(d, v, w):

    # Stop when the rotation clearance is insufficient.
    if not all(map(math.isfinite, (d, v, w))) or d < 0.265:
        return 0.0, 0.0, "STOP"

    # Preserve the commanded curvature.
    scale = max(
        1.0,
        abs(v) / 0.09,
        abs(w) / 0.28,
    )

    v, w = v / scale, w / scale

    # Include response time and braking distance.
    if v and d < 0.275 + abs(v) * 0.35 + v * v / 1.2:
        return 0.0, 0.0, "BRAKE"

    return v, w, "OK"


class Guard(Node):
    def __init__(self):

        super().__init__("sim_guard")

        share = get_package_share_directory("simulation")

        self.obstacles = boxes(
            os.path.join(
                share,
                "worlds",
                "indoor_world.sdf",
            )
        )

        self.out = self.create_publisher(
            Twist,
            "/guard/drive",
            1,
        )

        self.status = self.create_publisher(
            String,
            "/guard/state",
            1,
        )

        self.create_subscription(
            Twist,
            "/cmd_vel",
            self.command,
            1,
        )

        self.create_subscription(
            PoseArray,
            "/world/indoor_world/dynamic_pose/info",
            self.observe,
            qos_profile_sensor_data,
        )

        self.cmd = Twist()

        self.tc = -1e9
        self.tp = -1e9

        self.d = 0.0
        self.fault = ""
        self.last = ""

        self.count = None

        self.create_timer(
            0.025,
            self.send,
            clock=Clock(clock_type=ClockType.STEADY_TIME),
        )

    def command(self, msg):

        self.cmd = msg

        self.tc = time.monotonic()

    def observe(self, msg):

        if not msg.poses:
            self.tp = -1e9

            return

        # One dynamic model in the current Gazebo world.
        # The model pose precedes its link poses.
        p = msg.poses[0]

        x = p.position.x
        y = p.position.y

        q = p.orientation

        if self.count is None:
            if math.hypot(x, y) > 0.15:
                self.fault = "BAD_SPAWN"

            self.count = len(msg.poses)

        if len(msg.poses) != self.count:
            self.fault = "SCENE_CHANGED"

        if not all(map(math.isfinite, (x, y, q.x, q.y, q.z, q.w))):
            self.fault = "BAD_POSE"

        if abs(q.x * q.x + q.y * q.y + q.z * q.z + q.w * q.w - 1) > 0.02:
            self.fault = "BAD_POSE"

        # Detect excessive roll or pitch.
        if 1 - 2 * (q.x * q.x + q.y * q.y) < math.cos(math.radians(12)):
            self.fault = "TILT"

        # Distance from the rotation centre
        # to the nearest obstacle.
        self.d = min(
            math.hypot(
                max(abs(x - a) - u, 0),
                max(abs(y - b) - v, 0),
            )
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
                    self.d,
                    c.linear.x,
                    c.angular.z,
                )

        self.out.publish(out)

        self.status.publish(String(data=state))

        if state != self.last:
            self.get_logger().info(f"Guard {state} clearance={self.d:.3f} m")

            self.last = state


if __name__ == "__main__":
    rclpy.init(signal_handler_options=SignalHandlerOptions.NO)

    node = Guard()

    try:
        rclpy.spin(node)

    except KeyboardInterrupt:
        pass

    finally:
        for _ in range(5):
            node.out.publish(Twist())

            time.sleep(0.025)

        node.destroy_node()

        rclpy.shutdown()
