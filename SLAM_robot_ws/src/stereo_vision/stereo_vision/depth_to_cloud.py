import rclpy
import numpy as np

from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from cv_bridge import CvBridge

from sensor_msgs.msg import Image, CameraInfo, PointCloud2
from sensor_msgs_py import point_cloud2

from stereo_vision.projection import depth_to_xyz


class DepthToCloud(Node):
    def __init__(self):
        super().__init__("depth_to_cloud")

        self.bridge = CvBridge()
        self.intrinsics = None

        # Point cloud downsampling
        self.declare_parameter("stride", 2)
        self.stride = int(self.get_parameter("stride").value)

        if self.stride < 1:
            raise ValueError("stride must be >= 1")

        # CameraInfo subscriber
        self.info_sub = self.create_subscription(
            CameraInfo,
            "/stereo/left/camera_info",
            self.camera_info_callback,
            qos_profile_sensor_data,
        )

        # Depth image subscriber
        self.depth_sub = self.create_subscription(
            Image,
            "/stereo/depth/image_raw",
            self.depth_callback,
            qos_profile_sensor_data,
        )

        # Point cloud publisher
        self.cloud_pub = self.create_publisher(
            PointCloud2,
            "/stereo/points",
            qos_profile_sensor_data,
        )

        self.get_logger().info("Depth to cloud node started.")

    def camera_info_callback(self, msg):

        fx = float(msg.k[0])
        fy = float(msg.k[4])
        cx = float(msg.k[2])
        cy = float(msg.k[5])

        if not np.isfinite([fx, fy, cx, cy]).all():
            return

        if fx <= 0 or fy <= 0:
            return

        if self.intrinsics is None:
            self.get_logger().info(
                f"fx={fx:.2f}, fy={fy:.2f}, cx={cx:.2f}, cy={cy:.2f}"
            )

        self.intrinsics = (fx, fy, cx, cy)

    def depth_callback(self, msg):

        # Wait for camera calibration
        if self.intrinsics is None:
            return

        if msg.encoding != "32FC1":
            return

        fx, fy, cx, cy = self.intrinsics

        # Convert ROS image to NumPy array
        depth = self.bridge.imgmsg_to_cv2(
            msg,
            desired_encoding="passthrough",
        )

        # Generate XYZ points
        points = depth_to_xyz(
            depth,
            fx,
            fy,
            cx,
            cy,
            self.stride,
        )

        if len(points) == 0:
            return

        # Create and publish PointCloud2
        cloud_msg = point_cloud2.create_cloud_xyz32(
            msg.header,
            points,
        )

        self.cloud_pub.publish(cloud_msg)


def main(args=None):
    rclpy.init(args=args)
    node = DepthToCloud()

    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()

        if rclpy.ok():
            rclpy.shutdown()


if __name__ == "__main__":
    main()
