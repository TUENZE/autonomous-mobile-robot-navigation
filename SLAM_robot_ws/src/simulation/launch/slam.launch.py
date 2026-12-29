import os

from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, OpaqueFunction
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def launch_setup(context):

    mode = LaunchConfiguration("mode").perform(context)

    database_path = os.path.expanduser(
        LaunchConfiguration("database_path").perform(context)
    )

    localization = mode == "localization"

    if localization and not os.path.isfile(database_path):
        raise FileNotFoundError(database_path)

    slam = Node(
        package="rtabmap_slam",
        executable="rtabmap",
        namespace="rtabmap",
        name="rtabmap",
        output="screen",
        arguments=[] if localization else ["--delete_db_on_start"],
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
                "approx_sync": False,
                "qos_image": 2,
                "qos_camera_info": 2,
                # Database and operating mode
                "database_path": database_path,
                "Mem/IncrementalMemory": "false" if localization else "true",
                "Mem/InitWMWithAllNodes": "true" if localization else "false",
                # SLAM
                "Reg/Force3DoF": "true",
                "Rtabmap/DetectionRate": "1.0",
                # Mapping
                "Grid/Sensor": "1",
                "Grid/3D": "true",
                "Grid/CellSize": "0.05",
                "Grid/DepthDecimation": "4",
                "Grid/RangeMax": "3.2",
                "Grid/NormalsSegmentation": "false",
                "Grid/MaxGroundHeight": "0.04",
                "Grid/MinGroundHeight": "-0.04",
                "Grid/MaxObstacleHeight": "1.5",
                "GridGlobal/FootprintRadius": "0.26",
                "Grid/RayTracing": "true",
            }
        ],
        remappings=[
            ("rgb/image", "/stereo/left/image_raw"),
            ("depth/image", "/stereo/depth/image_raw"),
            ("rgb/camera_info", "/stereo/left/camera_info"),
            ("initialpose", "/initialpose"),
        ],
    )

    return [slam]


def generate_launch_description():

    return LaunchDescription(
        [
            DeclareLaunchArgument(
                "mode",
                default_value="mapping",
                choices=["mapping", "localization"],
            ),
            DeclareLaunchArgument(
                "database_path",
                default_value=os.path.expanduser("~/.ros/fyp_slam.db"),
            ),
            OpaqueFunction(function=launch_setup),
        ]
    )
