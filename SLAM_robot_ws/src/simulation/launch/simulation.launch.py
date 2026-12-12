import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import IncludeLaunchDescription
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch_ros.actions import Node


def generate_launch_description():

    # Locate installed ROS 2 packages
    sim_share = get_package_share_directory("simulation")
    gz_share = get_package_share_directory("ros_gz_sim")

    # Locate simulation files
    world_file = os.path.join(sim_share, "worlds", "door_test.sdf")
    bridge_file = os.path.join(sim_share, "config", "bridge.yaml")

    # Launch Gazebo
    gazebo = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(gz_share, "launch", "gz_sim.launch.py")
        ),
        launch_arguments={"gz_args": f"-r -v 4 {world_file}"}.items(),
    )

    # Launch ROS-Gazebo Bridge
    bridge = Node(
        package="ros_gz_bridge",
        executable="parameter_bridge",
        name="ros_gz_bridge",
        output="screen",
        parameters=[{"config_file": bridge_file}],
    )

    return LaunchDescription([gazebo, bridge])
