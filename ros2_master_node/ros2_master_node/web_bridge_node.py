import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import rclpy
from rclpy.node import Node
from std_msgs.msg import String


class WebBridgeNode(Node):
    def __init__(self) -> None:
        super().__init__("web_bridge_node")

        self.latest_fleet_status = {
            "fleet": {
                "robot1": {
                    "robot_id": "robot1",
                    "online": False,
                    "last_heartbeat_ns": 0,
                    "last_status": "unknown",
                },
                "robot2": {
                    "robot_id": "robot2",
                    "online": False,
                    "last_heartbeat_ns": 0,
                    "last_status": "unknown",
                },
                "robot3": {
                    "robot_id": "robot3",
                    "online": False,
                    "last_heartbeat_ns": 0,
                    "last_status": "unknown",
                },
            }
        }

        self.command_pub = self.create_publisher(String, "/fleet/command", 10)
        self.create_subscription(
            String,
            "/fleet/status",
            self.fleet_status_callback,
            10,
        )

        self.http_server = ThreadingHTTPServer(("127.0.0.1", 8081), self.make_handler())
        self.http_thread = threading.Thread(target=self.http_server.serve_forever, daemon=True)
        self.http_thread.start()

        self.get_logger().info("web_bridge_node started on http://127.0.0.1:8081")

    def fleet_status_callback(self, msg: String) -> None:
        try:
            self.latest_fleet_status = json.loads(msg.data)
        except json.JSONDecodeError:
            self.get_logger().warn("Invalid JSON received on /fleet/status")

    def publish_command(self, robot_id: str, command: str) -> None:
        out = String()
        out.data = f"{robot_id}:{command}"
        self.command_pub.publish(out)
        self.get_logger().info(f"Published fleet command: {out.data}")

    def make_handler(self):
        outer = self

        class Handler(BaseHTTPRequestHandler):
            def _send_json(self, status_code: int, payload: dict) -> None:
                body = json.dumps(payload).encode("utf-8")
                self.send_response(status_code)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def do_GET(self) -> None:
                if self.path == "/fleet-status":
                    self._send_json(200, outer.latest_fleet_status)
                    return

                self._send_json(404, {"error": "not_found"})

            def do_POST(self) -> None:
                if self.path != "/command":
                    self._send_json(404, {"error": "not_found"})
                    return

                try:
                    content_length = int(self.headers.get("Content-Length", "0"))
                    raw = self.rfile.read(content_length).decode("utf-8")
                    payload = json.loads(raw)
                except Exception:
                    self._send_json(400, {"error": "invalid_json"})
                    return

                robot_id = str(payload.get("robot_id", "")).strip()
                command = str(payload.get("command", "")).strip()

                if robot_id not in ("robot1", "robot2", "robot3"):
                    self._send_json(400, {"error": "invalid_robot_id"})
                    return

                if not command:
                    self._send_json(400, {"error": "empty_command"})
                    return

                outer.publish_command(robot_id, command)
                self._send_json(200, {"ok": True, "robot_id": robot_id, "command": command})

            def log_message(self, format: str, *args) -> None:
                return

        return Handler

    def destroy_node(self):
        try:
            self.http_server.shutdown()
            self.http_server.server_close()
        except Exception:
            pass
        super().destroy_node()


def main(args=None) -> None:
    rclpy.init(args=args)
    node = WebBridgeNode()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == "__main__":
    main()
