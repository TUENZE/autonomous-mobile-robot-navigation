from pathlib import Path
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import GroupAction, IncludeLaunchDescription, Shutdown
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch_ros.actions import Node, SetRemap


def generate_launch_description():
    sim = Path(get_package_share_directory("simulation"))
    source = PythonLaunchDescriptionSource(str(sim / "launch/simulation.launch.py"))
    topic = "/world/indoor_world/dynamic_pose/info"

    return LaunchDescription(
        [
            # Only the Gazebo bridge receives the filtered command.
            GroupAction(
                actions=[
                    SetRemap(src="/cmd_vel", dst="/guard/drive"),
                    IncludeLaunchDescription(source),
                ]
            ),
            Node(
                package="ros_gz_bridge",
                executable="parameter_bridge",
                name="guard_pose_bridge",
                output="screen",
                arguments=[topic + "@geometry_msgs/msg/PoseArray[gz.msgs.Pose_V"],
            ),
            Node(
                package="navigation",
                executable="frontier_explorer",
                arguments=["--guard"],
                parameters=[{"use_sim_time": True}],
                output="screen",
                on_exit=[Shutdown(reason="Guard exited")],
            ),
        ]
    )
