# Sensor and frame transformation table (auto-generated, ROS REP-103)

X forward, Y left, Z up; units **metres** and **radians**. Values are **nominal CAD transforms** from `src/params.py`; the cameras, IMU and UWB antenna must be replaced by **calibrated** values after assembly (the Status column says which). Optical frames follow the REP-103 camera convention (z forward, x right, y down).

| Frame | Parent | x | y | z | roll | pitch | yaw | Status |
|---|---|---|---|---|---|---|---|---|
| `base_footprint` | - | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | definition: floor below the drive-axle midpoint |
| `base_link` | `base_footprint` | 0.0000 | 0.0000 | 0.0325 | 0.0000 | 0.0000 | 0.0000 | CAD nominal (wheel radius 32.5, unloaded) |
| `left_wheel_link` | `base_link` | 0.0000 | 0.1210 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | CAD nominal; wheel hub depth UNVERIFIED |
| `right_wheel_link` | `base_link` | 0.0000 | -0.1210 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | CAD nominal; wheel hub depth UNVERIFIED |
| `rocker_pivot_link` | `base_link` | 0.1250 | 0.0000 | 0.0478 | 0.0000 | 0.0000 | 0.0000 | CAD nominal (revolute about X, +-3.7 deg) |
| `camera_left_link` | `base_link` | 0.1764 | 0.0600 | 0.1365 | 0.0000 | 0.0000 | 0.0000 | CAD nominal - replace with stereo calibration |
| `camera_left_optical_frame` | `camera_left_link` | 0.0000 | 0.0000 | 0.0000 | -1.5708 | 0.0000 | -1.5708 | REP-103 optical convention |
| `camera_right_link` | `base_link` | 0.1764 | -0.0600 | 0.1365 | 0.0000 | 0.0000 | 0.0000 | CAD nominal - replace with stereo calibration |
| `camera_right_optical_frame` | `camera_right_link` | 0.0000 | 0.0000 | 0.0000 | -1.5708 | 0.0000 | -1.5708 | REP-103 optical convention |
| `imu_link` | `base_link` | -0.0200 | -0.0040 | 0.1221 | 0.0000 | 0.0000 | 0.0000 | CAD nominal: module centre on plate_imu, +X = engraved arrow; chip offset on the module UNVERIFIED - calibrate |
| `uwb_tag_link` | `base_link` | 0.0600 | 0.0400 | 0.2015 | 0.0000 | 0.0000 | 0.0000 | CAD nominal: module on uwb_adapter_plate; antenna phase centre UNVERIFIED - survey |
| `payload_plate_link` | `base_link` | 0.0900 | 0.0000 | 0.1875 | 0.0000 | 0.0000 | 0.0000 | CAD nominal: top surface of the payload plate, grid node (80, 0) = origin + (-10, 0) |
| `deck_link` | `base_link` | 0.0000 | 0.0000 | 0.1115 | 0.0000 | 0.0000 | 0.0000 | CAD nominal: deck top surface (grid origin above base_link) |
| `chassis_link` | `base_link` | 0.0000 | 0.0000 | 0.0655 | 0.0000 | 0.0000 | 0.0000 | CAD nominal: chassis plate top surface |

The same transforms are written to `output/ros/amr_chassis.urdf` (fixed joints except the two continuous wheel joints and the revolute rocker). Static transforms for ROS 2: `ros2 run tf2_ros static_transform_publisher --x X --y Y --z Z --roll R --pitch P --yaw Y --frame-id PARENT --child-frame-id CHILD`.
