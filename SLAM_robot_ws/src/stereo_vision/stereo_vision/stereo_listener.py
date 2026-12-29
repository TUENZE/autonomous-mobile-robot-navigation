"""Estimate visible vertical surfaces and floor from rectified, level stereo."""

import cv2
from cv_bridge import CvBridge
from message_filters import Subscriber, TimeSynchronizer
import numpy as np
import rclpy
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import CameraInfo, Image


def floor_edge(image, cy):
    """Find the lowest sustained contrast step, ignoring thin tile seams."""
    # Close narrow dark joints before comparing the surfaces on either side.
    lower = cv2.morphologyEx(image[int(cy):], cv2.MORPH_CLOSE, np.ones((7, 1), np.uint8))
    lower = cv2.blur(lower, (5, 15))
    change = cv2.absdiff(lower[16:], lower[:-16]).max(axis=2)
    peaks = change == cv2.dilate(change, np.ones((9, 1), np.uint8))
    rows = np.arange(len(change), dtype=np.float32)[:, None] + 8
    peaks[-8:] = False
    return np.max(np.where(peaks & (change >= 22), rows, 0), axis=0)


def stereo_depth(left, right, fx, fy, cy, baseline, height):
    """Check ground contact in both views before projecting a vertical strip."""
    edge = floor_edge(left, cy)
    other = floor_edge(right, cy)
    z = fy * height / np.maximum(edge, 1)
    # A point on the floor must appear at the same row in the right image.
    u = np.rint(np.arange(left.shape[1]) - fx * baseline / z).astype(int)
    valid = (edge > 6) & (u >= 0) & (abs(edge - other[u.clip(0)]) <= 2)
    support = cv2.blur(valid[None, :].astype(np.float32), (9, 1))[0]
    z[~valid | (support < 0.55)] = np.nan

    # Stop at the next horizontal edge above the base, or the image boundary.
    rows = np.arange(len(left), dtype=np.float32)[:, None]
    step = cv2.absdiff(left[4:], left[:-4]).max(axis=2)
    boundary = (step > 15) & (rows[2:-2] < cy + edge - 5)
    top = np.max(np.where(boundary, rows[2:-2], 0), axis=0)
    floor = fy * height / np.maximum(rows - cy, 1)
    depth = np.minimum(z, floor)
    depth[(rows < top) | (depth > 3.2)] = np.nan
    return depth


class StereoListener(Node):
    def __init__(self):
        super().__init__('stereo_listener')
        self.bridge = CvBridge()
        self.baseline = self.declare_parameter('baseline_m', 0.12).value
        self.height = self.declare_parameter('camera_height_m', 0.171).value
        geometry = [self.height, self.baseline]
        if not np.isfinite(geometry).all() or min(geometry) <= 0:
            raise ValueError('Camera height and baseline must be positive')
        self.info = None
        qos = qos_profile_sensor_data
        self.depth_pub = self.create_publisher(Image, '/stereo/depth/image_raw', qos)
        self.create_subscription(CameraInfo, '/stereo/left/camera_info', self.calibrate, qos)
        self.images = [
            Subscriber(self, Image, f'/stereo/{side}/image_raw', qos_profile=qos)
            for side in ('left', 'right')
        ]
        self.sync = TimeSynchronizer(self.images, queue_size=5)
        self.sync.registerCallback(self.image_callback)

    def calibrate(self, msg):
        if np.isfinite(msg.k).all():
            self.info = msg

    def image_callback(self, left, right):
        info = self.info
        if info is None or (left.width, left.height) != (info.width, info.height):
            return
        if (right.width, right.height) != (left.width, left.height):
            return
        fx, fy, cy = info.k[0], info.k[4], info.k[5]
        if not (fx > 0 and fy > 0 and 0 < cy < left.height - 24):
            return
        depth = stereo_depth(
            self.bridge.imgmsg_to_cv2(left, 'bgr8'),
            self.bridge.imgmsg_to_cv2(right, 'bgr8'),
            fx, fy, cy, self.baseline, self.height,
        )
        msg = self.bridge.cv2_to_imgmsg(depth, encoding='32FC1')
        msg.header = left.header
        self.depth_pub.publish(msg)


def main(args=None):
    rclpy.init(args=args)
    node = StereoListener()
    try:
        rclpy.spin(node)
    except (KeyboardInterrupt, ExternalShutdownException):
        pass
    finally:
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == '__main__':
    main()
