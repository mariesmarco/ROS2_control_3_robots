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
        self.offline_timeout_sec = 10.0
        self.last_published_status_json = ""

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

        self.timer = self.create_timer(1.0, self.evaluate_and_publish_fleet_status)
        self.get_logger().info("fleet_manager_node started")

    def heartbeat_callback(self, msg: String, robot_id: str) -> None:
        robot = self.robots[robot_id]
        was_online = robot.online
        previous_status = robot.last_status

        robot.last_heartbeat_ns = self.get_clock().now().nanoseconds
        robot.online = True

        if robot.last_status in ("unknown", "idle", "offline"):
            robot.last_status = "online"

        self.get_logger().debug(f"Heartbeat from {robot_id}: {msg.data}")

        if (not was_online) or (previous_status != robot.last_status):
            self.publish_fleet_status_if_changed()

    def status_callback(self, msg: String, robot_id: str) -> None:
        robot = self.robots[robot_id]
        new_status = msg.data.strip()

        if robot.last_status == new_status:
            return

        robot.last_status = new_status
        self.get_logger().info(f"Status from {robot_id}: {robot.last_status}")
        self.publish_fleet_status_if_changed()

    def evaluate_and_publish_fleet_status(self) -> None:
        now_ns = self.get_clock().now().nanoseconds
        state_changed = False

        for robot in self.robots.values():
            previous_online = robot.online

            if robot.last_heartbeat_ns == 0:
                robot.online = False
                if robot.last_status == "online":
                    robot.last_status = "offline"
                    state_changed = True
            else:
                age_sec = (now_ns - robot.last_heartbeat_ns) / 1e9
                robot.online = age_sec < self.offline_timeout_sec

                if age_sec >= self.heartbeat_timeout_sec and robot.online:
                    if robot.last_status != "idle":
                        robot.last_status = "idle"
                        state_changed = True

                if age_sec >= self.offline_timeout_sec:
                    if robot.last_status != "offline":
                        robot.last_status = "offline"
                        state_changed = True

            if previous_online != robot.online:
                state_changed = True

        if state_changed:
            self.publish_fleet_status_if_changed()

    def publish_fleet_status_if_changed(self) -> None:
        payload = {
            "fleet": {
                robot_id: asdict(robot)
                for robot_id, robot in self.robots.items()
            }
        }

        payload_json = json.dumps(payload, sort_keys=True)
        if payload_json == self.last_published_status_json:
            return

        self.last_published_status_json = payload_json

        msg = String()
        msg.data = payload_json
        self.status_pub.publish(msg)
        self.get_logger().info(f"Published fleet status: {msg.data}")


def main(args=None) -> None:
    rclpy.init(args=args)
    node = FleetManagerNode()
    node.publish_fleet_status_if_changed()
    rclpy.spin(node)
    node.destroy_node()
    rclpy.shutdown()


if __name__ == "__main__":
    main()
