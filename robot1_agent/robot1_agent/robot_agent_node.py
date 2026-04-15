import json
import os
import random

import rclpy
from rclpy.node import Node
from std_msgs.msg import String


class RobotAgentNode(Node):
    ALLOWED_COMMANDS = {"forward", "backward", "left", "right", "stop"}

    def __init__(self):
        self.robot_id = os.getenv("ROBOT_ID", "robot1").strip() or "robot1"
        super().__init__(f"{self.robot_id}_agent_node")

        self.status = "online"
        self.last_command = "none"

        self.heartbeat_topic = f"/{self.robot_id}/heartbeat"
        self.status_topic = f"/{self.robot_id}/status"
        self.telemetry_topic = f"/{self.robot_id}/telemetry"
        self.command_topic = f"/{self.robot_id}/manual_cmd"

        self.heartbeat_pub = self.create_publisher(String, self.heartbeat_topic, 10)
        self.status_pub = self.create_publisher(String, self.status_topic, 10)
        self.telemetry_pub = self.create_publisher(String, self.telemetry_topic, 10)

        self.command_sub = self.create_subscription(
            String,
            self.command_topic,
            self.command_callback,
            10,
        )

        self.create_timer(1.0, self.publish_heartbeat)
        self.create_timer(1.0, self.publish_status)
        self.create_timer(2.0, self.publish_telemetry)

        self.get_logger().info(
            f"{self.robot_id}_agent_node started. "
            f"Publishing heartbeat={self.heartbeat_topic}, status={self.status_topic}, "
            f"telemetry={self.telemetry_topic}; listening commands={self.command_topic}"
        )

    def command_callback(self, msg):
        command = msg.data.strip().lower()

        if command not in self.ALLOWED_COMMANDS:
            self.get_logger().warn(f"Unknown command: {command}")
            return

        self.last_command = command
        self.status = "idle" if command == "stop" else "manual_control"
        self.get_logger().info(f"Received command: {command}")

    def publish_heartbeat(self):
        msg = String()
        msg.data = "alive"
        self.heartbeat_pub.publish(msg)

    def publish_status(self):
        msg = String()
        msg.data = self.status
        self.status_pub.publish(msg)

    def build_telemetry_payload(self):
        return {
            "robot_id": self.robot_id,
            "temperature": round(random.uniform(28.0, 38.0), 2),
            "battery": round(random.uniform(60.0, 100.0), 2),
            "lat": round(random.uniform(46.7700, 46.7710), 6),
            "lon": round(random.uniform(23.5910, 23.5920), 6),
            "speed": round(random.uniform(0.0, 1.2), 2),
            "rssi": random.randint(-75, -45),
            "packet_loss": round(random.uniform(0.0, 0.05), 3),
            "status": self.status,
            "last_command": self.last_command,
            "ts": self.get_clock().now().nanoseconds,
        }

    def publish_telemetry(self):
        msg = String()
        msg.data = json.dumps(self.build_telemetry_payload())
        self.telemetry_pub.publish(msg)


def main(args=None):
    rclpy.init(args=args)
    node = RobotAgentNode()
    rclpy.spin(node)
    node.destroy_node()
    rclpy.shutdown()


if __name__ == "__main__":
    main()

