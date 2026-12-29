import os

from ament_index_python.packages import get_package_share_directory

from launch import LaunchDescription
from launch.actions import TimerAction
from launch_ros.actions import Node


def generate_launch_description():

    package_dir = get_package_share_directory("navigation")

    config = os.path.join(
        package_dir, "config", "nav2.yaml"
    )

    bt_xml = os.path.join(
        package_dir, "config", "navigate.xml"
    )

    servers = [
        ("nav2_controller", "controller_server"),
        ("nav2_planner", "planner_server"),
        ("nav2_behaviors", "behavior_server"),
        ("nav2_bt_navigator", "bt_navigator"),
    ]

    nodes = []

    for package, name in servers:

        parameters = [config]

        if name == "bt_navigator":
            parameters.append({
                "default_nav_to_pose_bt_xml": bt_xml
            })

        nodes.append(
            Node(
                package=package,
                executable=name,
                name=name,
                output="screen",
                parameters=parameters,
            )
        )

    manager = Node(
        package="nav2_lifecycle_manager",
        executable="lifecycle_manager",
        name="lifecycle_manager_navigation",
        output="screen",
        parameters=[{
            "use_sim_time": True,
            "autostart": True,
            "node_names": [name for _, name in servers],
        }],
    )

    # Give the servers time for DDS discovery before the first state change.
    return LaunchDescription([*nodes, TimerAction(period=2.0, actions=[manager])])
