from launch import LaunchDescription
from launch_ros.actions import Node


def generate_launch_description():
    return LaunchDescription([
        Node(
            package="ros2_master_node",
            executable="fleet_manager_node",
            name="fleet_manager_node",
            output="screen",
        ),
        Node(
            package="ros2_master_node",
            executable="command_router_node",
            name="command_router_node",
            output="screen",
        ),
        Node(
            package="ros2_master_node",
            executable="web_bridge_node",
            name="web_bridge_node",
            output="screen",
        ),
    ])
