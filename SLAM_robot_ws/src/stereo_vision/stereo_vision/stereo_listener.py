import cv2
import rclpy
import numpy as np

from cv_bridge import CvBridge, CvBridgeError
from message_filters import Subscriber, ApproximateTimeSynchronizer
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import Image, CameraInfo


class StereoListener(Node):
    def __init__(self):
        super().__init__("stereo_listener")

        self.bridge = CvBridge()
        self.pair_count = 0

        # Stereo camera parameters
        self.baseline_m = 0.12
        self.fx_px = None

        # Subscribe to camera calibration information
        self.info_sub = self.create_subscription(
            CameraInfo,
            "/stereo/left/camera_info",
            self.camera_info_callback,
            qos_profile_sensor_data,
        )

        # Create the StereoSGBM matcher
        block_size = 5

        self.matcher = cv2.StereoSGBM_create(
            minDisparity=0,
            numDisparities=128,
            blockSize=block_size,
            P1=8 * block_size**2,
            P2=32 * block_size**2,
            disp12MaxDiff=1,
            uniquenessRatio=10,
            speckleWindowSize=50,
            speckleRange=2,
            mode=cv2.STEREO_SGBM_MODE_SGBM_3WAY,
        )

        # Subscribe to left and right images
        self.left_sub = Subscriber(
            self,
            Image,
            "/stereo/left/image_raw",
            qos_profile=qos_profile_sensor_data,
        )

        self.right_sub = Subscriber(
            self,
            Image,
            "/stereo/right/image_raw",
            qos_profile=qos_profile_sensor_data,
        )

        # Synchronize image pairs by timestamp
        self.sync = ApproximateTimeSynchronizer(
            [self.left_sub, self.right_sub],
            queue_size=10,
            slop=0.05,
        )

        self.sync.registerCallback(self.image_callback)

        self.get_logger().info("Stereo listener started.")

    def camera_info_callback(self, msg):

        # Extract horizontal focal length
        fx = float(msg.k[0])

        if not np.isfinite(fx) or fx <= 0:
            return

        if self.fx_px is None:
            self.get_logger().info(f"Camera focal length: {fx:.2f} pixels")

        self.fx_px = fx

    def image_callback(self, left_msg, right_msg):

        # Convert ROS images into OpenCV arrays
        try:
            left_image = self.bridge.imgmsg_to_cv2(left_msg, desired_encoding="bgr8")

            right_image = self.bridge.imgmsg_to_cv2(right_msg, desired_encoding="bgr8")

        except CvBridgeError as error:
            self.get_logger().error(str(error))
            return

        # Convert to grayscale
        left_gray = cv2.cvtColor(left_image, cv2.COLOR_BGR2GRAY)

        right_gray = cv2.cvtColor(right_image, cv2.COLOR_BGR2GRAY)

        # Calculate timestamp difference
        left_time = (
            left_msg.header.stamp.sec * 1_000_000_000 + left_msg.header.stamp.nanosec
        )

        right_time = (
            right_msg.header.stamp.sec * 1_000_000_000 + right_msg.header.stamp.nanosec
        )

        delta_ms = abs(left_time - right_time) / 1e6

        self.pair_count += 1

        # Print information every 10 pairs
        if self.pair_count % 10 == 1:
            self.get_logger().info(
                f"Pair {self.pair_count} | "
                f"Left: {left_gray.shape} | "
                f"Right: {right_gray.shape} | "
                f"Time difference: {delta_ms:.2f} ms"
            )

        # 1. Compute disparity
        disparity_raw = self.matcher.compute(left_gray, right_gray)

        disparity = disparity_raw.astype(np.float32) / 16.0

        # Create valid disparity mask
        valid = np.isfinite(disparity) & (disparity > 0)

        # 2. Convert disparity to depth
        depth = np.full(
            disparity.shape,
            np.nan,
            dtype=np.float32,
        )

        if self.fx_px is not None:
            depth[valid] = self.fx_px * self.baseline_m / disparity[valid]

        # 3. Analyse the central region
        roi = depth[160:320, 240:400]

        roi_valid = np.isfinite(roi) & (roi >= 0.4) & (roi <= 10.0)

        valid_ratio = np.mean(roi_valid) * 100

        if np.any(roi_valid):
            median_depth = np.median(roi[roi_valid])
            depth_text = f"{median_depth:.2f} m"
        else:
            depth_text = "N/A"

        # 4. Print depth information
        if self.pair_count % 10 == 1:
            self.get_logger().info(
                f"Central ROI depth: {depth_text} | Valid ratio: {valid_ratio:.1f}%"
            )

        # 5. Visualize disparity
        disp8 = np.clip(
            disparity / 128.0 * 255,
            0,
            255,
        ).astype(np.uint8)

        disp_color = cv2.applyColorMap(
            disp8,
            cv2.COLORMAP_TURBO,
        )

        # Set invalid disparity pixels to black
        disp_color[~valid] = (0, 0, 0)

        # 6. Display left image and disparity
        combined = np.hstack((left_image, disp_color))

        cv2.imshow(
            "Stereo: Left | Disparity",
            combined,
        )

        cv2.waitKey(1)


def main(args=None):
    rclpy.init(args=args)

    node = StereoListener()

    try:
        rclpy.spin(node)

    except KeyboardInterrupt:
        pass

    finally:
        cv2.destroyAllWindows()
        node.destroy_node()

        if rclpy.ok():
            rclpy.shutdown()


if __name__ == "__main__":
    main()
