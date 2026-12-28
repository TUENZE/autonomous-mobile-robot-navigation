import os
import sys

from ament_index_python.packages import get_package_share_directory

from launch import LaunchDescription
from launch.actions import (
    ExecuteProcess,
    GroupAction,
    IncludeLaunchDescription,
    Shutdown,
)
from launch.launch_description_sources import PythonLaunchDescriptionSource

from launch_ros.actions import Node, SetRemap


def generate_launch_description():

    sim = get_package_share_directory("simulation")

    original = os.path.join(sim, "launch", "simulation.launch.py")

    guard = os.path.join(os.path.dirname(__file__), "sim_guard.py")

    topic = "/world/indoor_world/dynamic_pose/info"

    return LaunchDescription(
        [
            GroupAction(
                actions=[
                    SetRemap(src="/cmd_vel", dst="/guard/drive"),
                    IncludeLaunchDescription(PythonLaunchDescriptionSource(original)),
                ]
            ),
            Node(
                package="ros_gz_bridge",
                executable="parameter_bridge",
                name="guard_pose_bridge",
                output="screen",
                arguments=[topic + "@geometry_msgs/msg/PoseArray[gz.msgs.Pose_V"],
            ),
            ExecuteProcess(
                cmd=[
                    sys.executable,
                    guard,
                    "--ros-args",
                    "-p",
                    "use_sim_time:=true",
                ],
                output="screen",
                on_exit=[Shutdown(reason="Guard exited")],
            ),
        ]
    )
