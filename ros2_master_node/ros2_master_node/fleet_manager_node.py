# ros2_master_node/ros2_master_node/fleet_manager_node.py

import json
from dataclasses import dataclass, asdict
from typing import Dict

import rclpy
from rclpy.node import Node
from std_msgs.msg import String


@dataclass
class RobotState:
    robot_id: str
    online: bool = False
    last_heartbeat_ns: int = 0
    last_status: str = "unknown"


class FleetManagerNode(Node):
    def __init__(self) -> None:
        super().__init__("fleet_manager_node")

        self.robots: Dict[str, RobotState] = {
            "robot1": RobotState(robot_id="robot1"),
            "robot2": RobotState(robot_id="robot2"),
            "robot3": RobotState(robot_id="robot3"),
        }

        self.heartbeat_timeout_sec = 5.0

        self.status_pub = self.create_publisher(String, "/fleet/status", 10)

        for robot_id in self.robots.keys():
            self.create_subscription(
                String,
                f"/{robot_id}/heartbeat",
                lambda msg, rid=robot_id: self.heartbeat_callback(msg, rid),
                10,
            )
            self.create_subscription(
                String,
                f"/{robot_id}/status",
                lambda msg, rid=robot_id: self.status_callback(msg, rid),
                10,
            )

        self.timer = self.create_timer(1.0, self.publish_fleet_status)
        self.get_logger().info("fleet_manager_node started")

    def heartbeat_callback(self, msg: String, robot_id: str) -> None:
        robot = self.robots[robot_id]
        robot.last_heartbeat_ns = self.get_clock().now().nanoseconds
        robot.online = True
        self.get_logger().debug(f"Heartbeat from {robot_id}: {msg.data}")

    def status_callback(self, msg: String, robot_id: str) -> None:
        robot = self.robots[robot_id]
        robot.last_status = msg.data.strip()
        self.get_logger().info(f"Status from {robot_id}: {robot.last_status}")

    def publish_fleet_status(self) -> None:
        now_ns = self.get_clock().now().nanoseconds

        for robot in self.robots.values():
            if robot.last_heartbeat_ns == 0:
                robot.online = False
                continue

            age_sec = (now_ns - robot.last_heartbeat_ns) / 1e9
            robot.online = age_sec <= self.heartbeat_timeout_sec

        payload = {
            "fleet": {
                robot_id: asdict(robot)
                for robot_id, robot in self.robots.items()
            }
        }

        msg = String()
        msg.data = json.dumps(payload)
        self.status_pub.publish(msg)
        self.get_logger().info(f"Published fleet status: {msg.data}")


def main(args=None) -> None:
    rclpy.init(args=args)
    node = FleetManagerNode()
    rclpy.spin(node)
    node.destroy_node()
    rclpy.shutdown()


if __name__ == "__main__":
    main()
