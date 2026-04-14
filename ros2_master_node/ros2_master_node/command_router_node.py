# ros2_master_node/ros2_master_node/command_router_node.py

from typing import Dict

import rclpy
from rclpy.node import Node
from std_msgs.msg import String


class CommandRouterNode(Node):
    def __init__(self) -> None:
        super().__init__("command_router_node")

        self.allowed_robots = ["robot1", "robot2", "robot3"]

        self.robot_publishers: Dict[str, rclpy.publisher.Publisher] = {
            robot_id: self.create_publisher(String, f"/{robot_id}/manual_cmd", 10)
            for robot_id in self.allowed_robots
        }

        self.command_sub = self.create_subscription(
            String,
            "/fleet/command",
            self.command_callback,
            10,
        )

        self.get_logger().info("command_router_node started")
        self.get_logger().info("Expected command format: robot_id:command")

    def command_callback(self, msg: String) -> None:
        raw = msg.data.strip()

        if ":" not in raw:
            self.get_logger().warn(
                f"Invalid command '{raw}'. Expected format robot_id:command"
            )
            return

        robot_id, command = raw.split(":", 1)
        robot_id = robot_id.strip()
        command = command.strip()

        if robot_id not in self.robot_publishers:
            self.get_logger().warn(f"Unknown robot_id '{robot_id}'")
            return

        if not command:
            self.get_logger().warn("Empty command received")
            return

        out = String()
        out.data = command
        self.robot_publishers[robot_id].publish(out)

        self.get_logger().info(f"Routed command '{command}' to /{robot_id}/manual_cmd")


def main(args=None) -> None:
    rclpy.init(args=args)
    node = CommandRouterNode()
    rclpy.spin(node)
    node.destroy_node()
    rclpy.shutdown()


if __name__ == "__main__":
    main()
