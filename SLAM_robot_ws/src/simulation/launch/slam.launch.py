import os

from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def generate_launch_description():

    database_path = DeclareLaunchArgument(
        "database_path",
        default_value=os.path.expanduser("~/.ros/fyp_slam.db"),
    )

    slam = Node(
        package="rtabmap_slam",
        executable="rtabmap",
        namespace="rtabmap",
        name="rtabmap",
        output="screen",
        parameters=[
            {
                "use_sim_time": True,
                # TF
                "frame_id": "base_footprint",
                "odom_frame_id": "odom",
                "map_frame_id": "map",
                "publish_tf": True,
                # RGB-D input
                "subscribe_rgb": True,
                "subscribe_depth": True,
                "approx_sync": True,
                "qos_image": 2,
                "qos_camera_info": 2,
                # Database
                "database_path": LaunchConfiguration("database_path"),
                # SLAM
                "Mem/IncrementalMemory": "true",
                "Reg/Force3DoF": "true",
                "Rtabmap/DetectionRate": "1.0",
                # Mapping
                "Grid/Sensor": "1",
                "Grid/3D": "true",
                "Grid/CellSize": "0.05",
                "Grid/DepthDecimation": "4",
                "Grid/RangeMax": "5.0",
            }
        ],
        remappings=[
            ("rgb/image", "/stereo/left/image_raw"),
            ("depth/image", "/stereo/depth/image_raw"),
            ("rgb/camera_info", "/stereo/left/camera_info"),
        ],
    )

    return LaunchDescription(
        [
            database_path,
            slam,
        ]
    )
