"""Publish camera points and measure connected surfaces in the SLAM map."""

import cv2
from cv_bridge import CvBridge
import numpy as np
import rclpy
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import CameraInfo, Image, PointCloud2
from sensor_msgs_py import point_cloud2
from stereo_vision.projection import depth_to_xyz
from visualization_msgs.msg import Marker, MarkerArray


def obstacle_bounds(points):
    """Return observed centre and XYZ spans in metres, without class labels."""
    points = points[np.isfinite(points).all(axis=1) & (points[:, 2] > 0.04)]
    if not len(points):
        return
    # Group adjacent 5 cm columns supported by multiple obstacle voxels.
    cells = np.floor(points[:, :2] / 0.05 + 1e-5).astype(int)
    x, y = (cells - cells.min(axis=0)).T
    counts = np.zeros((y.max() + 1, x.max() + 1), np.int32)
    np.add.at(counts, (y, x), 1)
    _, labels = cv2.connectedComponents((counts >= 3).astype(np.uint8))
    tops = np.zeros(counts.shape)
    np.maximum.at(tops, (y, x), points[:, 2])
    groups = labels[y, x]
    for k in np.flatnonzero(np.bincount(groups) >= 40):
        if k == 0:
            continue
        low, high = np.percentile(points[groups == k], [2, 98], axis=0)
        low[2] = 0  # Height above floor for ground-supported surfaces.
        high[2] = np.percentile(tops[labels == k], 80)
        yield (low + high) / 2, high - low


class DepthToCloud(Node):
    def __init__(self):
        super().__init__('depth_to_cloud')
        self.bridge = CvBridge()
        self.intrinsics = None
        self.stride = self.declare_parameter('stride', 2).value
        if self.stride < 1:
            raise ValueError('stride must be >= 1')
        qos = qos_profile_sensor_data
        self.create_subscription(CameraInfo, '/stereo/left/camera_info', self.calibrate, qos)
        self.create_subscription(Image, '/stereo/depth/image_raw', self.depth_callback, qos)
        self.cloud_pub = self.create_publisher(PointCloud2, '/stereo/points', qos)
        self.bounds = self.create_publisher(MarkerArray, '/stereo/obstacles', 1)
        self.create_subscription(PointCloud2, '/rtabmap/cloud_obstacles', self.measure, qos)

    def calibrate(self, msg):
        k = msg.k
        if k[0] > 0 and k[4] > 0 and np.isfinite(k).all():
            self.intrinsics = k[0], k[4], k[2], k[5]

    def depth_callback(self, msg):
        if self.intrinsics is None or msg.encoding != '32FC1':
            return
        depth = self.bridge.imgmsg_to_cv2(msg)
        points = depth_to_xyz(depth, *self.intrinsics, self.stride)
        self.cloud_pub.publish(point_cloud2.create_cloud_xyz32(msg.header, points))

    def measure(self, msg):
        points = point_cloud2.read_points_numpy(msg, field_names=['x', 'y', 'z'])
        markers = [Marker(header=msg.header, action=Marker.DELETEALL)]
        for i, (centre, size) in enumerate(obstacle_bounds(points)):
            # Leave extended wall networks on the occupancy map. Their
            # enclosing boxes can span entire rooms of free space.
            if max(size[:2]) > 3.2 or max(size[:2]) < 0.10:
                continue
            box = Marker(header=msg.header, ns='bounds', id=i, type=Marker.CUBE)
            box.pose.position.x, box.pose.position.y, box.pose.position.z = centre
            box.scale.x, box.scale.y, box.scale.z = np.maximum(size, 0.01)
            box.color.r, box.color.g, box.color.a = 1.0, 0.5, 0.22
            label = Marker(header=msg.header, ns='sizes', id=i, type=Marker.TEXT_VIEW_FACING)
            label.pose.position.x, label.pose.position.y = centre[:2]
            label.pose.position.z = size[2] + 0.12
            label.scale.z = 0.10
            label.color.r, label.color.g, label.color.b, label.color.a = 1.0, 0.8, 0.2, 1.0
            label.text = ' x '.join(f'{length:.2f}' for length in size) + ' m'
            markers.extend([box, label])
        self.bounds.publish(MarkerArray(markers=markers))


def main(args=None):
    rclpy.init(args=args)
    node = DepthToCloud()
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
