import json
import random

import rclpy
from rclpy.node import Node
from std_msgs.msg import String


class Robot1AgentNode(Node):
    def __init__(self):
        super().__init__("robot1_agent_node")

        self.robot_id = "robot1"
        self.status = "online"
        self.last_command = "none"

        self.heartbeat_pub = self.create_publisher(String, "/robot1/heartbeat", 10)
        self.status_pub = self.create_publisher(String, "/robot1/status", 10)
        self.telemetry_pub = self.create_publisher(String, "/robot1/telemetry", 10)

        self.command_sub = self.create_subscription(
            String,
            "/robot1/manual_cmd",
            self.command_callback,
            10,
        )

        self.create_timer(1.0, self.publish_heartbeat)
        self.create_timer(1.0, self.publish_status)
        self.create_timer(2.0, self.publish_telemetry)

        self.get_logger().info("robot1_agent_node started")

    def command_callback(self, msg):
        command = msg.data.strip().lower()
        self.last_command = command

        if command in ["forward", "backward", "left", "right", "stop"]:
            self.status = "manual_control"
            self.get_logger().info(f"Received command: {command}")
        else:
            self.get_logger().warn(f"Unknown command: {command}")

    def publish_heartbeat(self):
        msg = String()
        msg.data = "alive"
        self.heartbeat_pub.publish(msg)

    def publish_status(self):
        msg = String()
        msg.data = self.status
        self.status_pub.publish(msg)

    def publish_telemetry(self):
        payload = {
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
            "ts": self.get_clock().now().to_msg().sec,
        }

        msg = String()
        msg.data = json.dumps(payload)
        self.telemetry_pub.publish(msg)


def main(args=None):
    rclpy.init(args=args)
    node = Robot1AgentNode()
    rclpy.spin(node)
    node.destroy_node()
    rclpy.shutdown()


if __name__ == "__main__":
    main()
