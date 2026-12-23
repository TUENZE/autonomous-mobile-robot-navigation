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

        # Depth image publisher
        self.depth_pub = self.create_publisher(
            Image,
            "/stereo/depth/image_raw",
            qos_profile_sensor_data,
        )
        # ==========================================
        # 1. Stereo camera parameters
        # ==========================================

        self.declare_parameter("baseline_m", 0.12)
        self.declare_parameter("num_disparities", 128)
        self.declare_parameter("min_depth_m", 0.4)
        self.declare_parameter("max_depth_m", 10.0)

        self.baseline_m = float(self.get_parameter("baseline_m").value)

        self.num_disparities = int(self.get_parameter("num_disparities").value)

        self.min_depth_m = float(self.get_parameter("min_depth_m").value)

        self.max_depth_m = float(self.get_parameter("max_depth_m").value)

        self.fx_px = None

        if self.num_disparities <= 0 or self.num_disparities % 16 != 0:
            raise ValueError("num_disparities must be a positive multiple of 16")

        if self.baseline_m <= 0:
            raise ValueError("baseline_m must be positive")

        if not 0 < self.min_depth_m < self.max_depth_m:
            raise ValueError("Invalid depth range")

        # ==========================================
        # 2. Subscribe to camera calibration
        # ==========================================

        self.info_sub = self.create_subscription(
            CameraInfo,
            "/stereo/left/camera_info",
            self.camera_info_callback,
            qos_profile_sensor_data,
        )

        # ==========================================
        # 3. Create StereoSGBM matcher
        # ==========================================

        block_size = 5

        self.matcher = cv2.StereoSGBM_create(
            minDisparity=0,
            numDisparities=self.num_disparities,
            blockSize=block_size,
            P1=8 * block_size**2,
            P2=32 * block_size**2,
            disp12MaxDiff=1,
            uniquenessRatio=10,
            speckleWindowSize=50,
            speckleRange=2,
            mode=cv2.STEREO_SGBM_MODE_SGBM_3WAY,
        )

        # ==========================================
        # 4. Subscribe to stereo images
        # ==========================================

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

        # ==========================================
        # 5. Synchronize image pairs
        # ==========================================

        self.sync = ApproximateTimeSynchronizer(
            [self.left_sub, self.right_sub],
            queue_size=10,
            slop=0.05,
        )

        self.sync.registerCallback(self.image_callback)

        self.get_logger().info("Stereo listener started.")

        self.get_logger().info(
            f"Baseline: {self.baseline_m:.3f} m | "
            f"Disparity range: {self.num_disparities} px"
        )

    def camera_info_callback(self, msg):

        # Extract horizontal focal length
        fx = float(msg.k[0])

        if not np.isfinite(fx) or fx <= 0:
            return

        # Print camera parameters once
        if self.fx_px is None:
            self.get_logger().info(f"Camera focal length: {fx:.2f} pixels")

            self.get_logger().info(f"Camera resolution: {msg.width} x {msg.height}")

        self.fx_px = fx

    def image_callback(self, left_msg, right_msg):

        # ==========================================
        # 1. Convert ROS images to OpenCV arrays
        # ==========================================

        try:
            left_image = self.bridge.imgmsg_to_cv2(
                left_msg,
                desired_encoding="bgr8",
            )

            right_image = self.bridge.imgmsg_to_cv2(
                right_msg,
                desired_encoding="bgr8",
            )

        except CvBridgeError as error:
            self.get_logger().error(str(error))
            return

        if left_image.shape != right_image.shape:
            self.get_logger().error("Left and right image dimensions do not match.")
            return

        if left_image.shape[1] <= self.num_disparities + 5:
            self.get_logger().error("Image width is too small for disparity range.")
            return

        # ==========================================
        # 2. Convert images to grayscale
        # ==========================================

        left_gray = cv2.cvtColor(
            left_image,
            cv2.COLOR_BGR2GRAY,
        )

        right_gray = cv2.cvtColor(
            right_image,
            cv2.COLOR_BGR2GRAY,
        )

        # ==========================================
        # 3. Calculate timestamp difference
        # ==========================================

        left_time = (
            left_msg.header.stamp.sec * 1_000_000_000 + left_msg.header.stamp.nanosec
        )

        right_time = (
            right_msg.header.stamp.sec * 1_000_000_000 + right_msg.header.stamp.nanosec
        )

        delta_ms = abs(left_time - right_time) / 1e6

        self.pair_count += 1

        # ==========================================
        # 4. Compute disparity map
        # ==========================================

        disparity_raw = self.matcher.compute(
            left_gray,
            right_gray,
        )

        disparity = disparity_raw.astype(np.float32) / 16.0

        # Valid disparity mask
        valid = np.isfinite(disparity) & (disparity > 0)

        # ==========================================
        # 5. Convert disparity to depth
        # ==========================================

        depth = np.full(
            disparity.shape,
            np.nan,
            dtype=np.float32,
        )

        if self.fx_px is not None:
            depth[valid] = self.fx_px * self.baseline_m / disparity[valid]

        # Valid depth mask
        depth_valid = (
            np.isfinite(depth)
            & (depth >= self.min_depth_m)
            & (depth <= self.max_depth_m)
        )

        # Publish metric depth image
        if self.fx_px is not None:
            # Remove invalid depth measurements
            depth[~depth_valid] = np.nan

            # Convert NumPy array to ROS Image
            depth_msg = self.bridge.cv2_to_imgmsg(
                depth,
                encoding="32FC1",
            )

            # Preserve original timestamp and optical frame
            depth_msg.header = left_msg.header

        # Publish depth image
        self.depth_pub.publish(depth_msg)
        # ==========================================
        # 6. Define central ROI
        # ==========================================

        height, width = depth.shape

        center_x = width // 2
        center_y = height // 2

        half_roi = 80

        x1 = max(0, center_x - half_roi)
        x2 = min(width, center_x + half_roi)

        y1 = max(0, center_y - half_roi)
        y2 = min(height, center_y + half_roi)

        roi = depth[y1:y2, x1:x2]

        roi_valid = depth_valid[y1:y2, x1:x2]

        valid_ratio = np.mean(roi_valid) * 100.0

        # Calculate median depth
        if np.any(roi_valid):
            median_depth = np.median(roi[roi_valid])

            depth_text = f"{median_depth:.2f} m"

        else:
            depth_text = "N/A"

        # ==========================================
        # 7. Print information every 10 pairs
        # ==========================================

        if self.pair_count % 10 == 1:
            self.get_logger().info(
                f"Pair {self.pair_count} | "
                f"Left: {left_gray.shape} | "
                f"Right: {right_gray.shape} | "
                f"Time difference: {delta_ms:.2f} ms"
            )

            self.get_logger().info(
                f"Central ROI depth: {depth_text} | Valid ratio: {valid_ratio:.1f}%"
            )

        # ==========================================
        # 8. Visualize disparity map
        # ==========================================

        disp8 = np.clip(
            disparity / self.num_disparities * 255,
            0,
            255,
        ).astype(np.uint8)

        disp_color = cv2.applyColorMap(
            disp8,
            cv2.COLORMAP_TURBO,
        )

        # Invalid disparity pixels are black
        disp_color[~valid] = (0, 0, 0)

        # ==========================================
        # 9. Visualize depth map
        # ==========================================

        depth8 = np.zeros(
            depth.shape,
            dtype=np.uint8,
        )

        depth8[depth_valid] = np.clip(
            (self.max_depth_m - depth[depth_valid])
            / (self.max_depth_m - self.min_depth_m)
            * 255,
            0,
            255,
        ).astype(np.uint8)

        depth_color = cv2.applyColorMap(
            depth8,
            cv2.COLORMAP_TURBO,
        )

        # Invalid depth pixels are black
        depth_color[~depth_valid] = (0, 0, 0)

        # ==========================================
        # 10. Draw ROI and depth information
        # ==========================================

        left_display = left_image.copy()

        cv2.rectangle(
            left_display,
            (x1, y1),
            (x2 - 1, y2 - 1),
            (0, 255, 0),
            2,
        )

        cv2.rectangle(
            depth_color,
            (x1, y1),
            (x2 - 1, y2 - 1),
            (255, 255, 255),
            1,
        )

        cv2.putText(
            left_display,
            f"Depth: {depth_text}",
            (15, 30),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.7,
            (0, 255, 0),
            2,
        )

        cv2.putText(
            left_display,
            f"Valid: {valid_ratio:.1f}%",
            (15, 60),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.7,
            (0, 255, 0),
            2,
        )

        # ==========================================
        # 11. Display results
        # ==========================================

        combined = np.hstack((left_display, disp_color, depth_color))

        cv2.imshow(
            "Stereo: Left | Disparity | Depth",
            combined,
        )

        cv2.waitKey(1)


def main(args=None):

    rclpy.init(args=args)

    node = None

    try:
        node = StereoListener()

        rclpy.spin(node)

    except KeyboardInterrupt:
        pass

    finally:
        cv2.destroyAllWindows()

        if node is not None:
            node.destroy_node()

        if rclpy.ok():
            rclpy.shutdown()


if __name__ == "__main__":
    main()
