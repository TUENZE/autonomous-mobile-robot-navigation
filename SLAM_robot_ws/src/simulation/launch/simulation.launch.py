import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import IncludeLaunchDescription, TimerAction
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch_ros.actions import Node


def generate_launch_description():
    sim_share = get_package_share_directory("simulation")
    gz_share = get_package_share_directory("ros_gz_sim")

    world_path = os.path.join(sim_share, "worlds", "indoor_world.sdf")
    urdf_path = os.path.join(sim_share, "urdf", "amr_chassis.urdf")
    bridge_path = os.path.join(sim_share, "config", "bridge.yaml")

    # Load robot description for fixed TF and moving joint TF.
    with open(urdf_path, "r", encoding="utf-8") as handle:
        robot_description = handle.read()

    gazebo = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(gz_share, "launch", "gz_sim.launch.py")
        ),
        launch_arguments={"gz_args": f"-r -v 3 {world_path}"}.items(),
    )

    # Gazebo listens for /world/indoor_world/create after the server is ready.
    spawn = Node(
        package="ros_gz_sim",
        executable="create",
        name="spawn_amr_chassis",
        output="screen",
        arguments=[
            "--world",
            "indoor_world",
            "--file",
            urdf_path,
            "--name",
            "amr_chassis",
            "--x",
            "0",
            "--y",
            "0",
            "--z",
            "0.08",
        ],
    )

    bridge = Node(
        package="ros_gz_bridge",
        executable="parameter_bridge",
        name="ros_gz_bridge",
        output="screen",
        parameters=[{"config_file": bridge_path, "use_sim_time": True}],
    )

    # Only the EKF publishes odom -> base_footprint.
    odometry = Node(
        package="robot_localization",
        executable="ekf_node",
        parameters=[{
            "use_sim_time": True,
            "two_d_mode": True,
            "base_link_frame": "base_footprint",
            "odom0": "/wheel/odom",
            "odom0_config": [i in (6, 7) for i in range(15)],  # vx, vy
            "imu0": "/imu/data",
            "imu0_config": [i in (5, 11) for i in range(15)],  # yaw, yaw rate
            "imu0_queue_size": 10,
        }],
        remappings=[("odometry/filtered", "/odom")],
    )

    robot_tf = Node(
        package="robot_state_publisher",
        executable="robot_state_publisher",
        name="robot_state_publisher",
        output="screen",
        parameters=[{"robot_description": robot_description, "use_sim_time": True}],
    )

    return LaunchDescription(
        [
            gazebo,
            bridge,
            odometry,
            robot_tf,
            TimerAction(period=2.0, actions=[spawn]),
        ]
    )
