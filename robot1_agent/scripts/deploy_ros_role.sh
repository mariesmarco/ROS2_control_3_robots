#!/usr/bin/env bash
set -euo pipefail

REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROS_DISTRO="${ROS_DISTRO:-jazzy}"
ROS_WS="${ROS_WS:-$HOME/ros_ws}"
ROS_DOMAIN_ID_VALUE="${ROS_DOMAIN_ID_VALUE:-42}"
DISCOVERY_SERVER_IP="${DISCOVERY_SERVER_IP:-10.0.1.179}"
DISCOVERY_SERVER_PORT="${DISCOVERY_SERVER_PORT:-11811}"
DISCOVERY_SERVER="${DISCOVERY_SERVER_IP}:${DISCOVERY_SERVER_PORT}"

echo "=========================================="
echo " ROS2 Role Deployment"
echo "=========================================="
echo "Repo: $REPO_DIR"
echo "Workspace: $ROS_WS"
echo "ROS distro: $ROS_DISTRO"
echo "ROS domain: $ROS_DOMAIN_ID_VALUE"
echo "Discovery server: $DISCOVERY_SERVER"
echo ""

echo "Choose deployment role:"
echo "  master  -> deploy ros2_master_node"
echo "  r1      -> deploy robot1_agent"
echo "  r2      -> deploy robot2_agent"
echo "  r3      -> deploy robot3_agent"
echo ""

read -rp "Role [master/r1/r2/r3]: " ROLE

case "$ROLE" in
  master)
    PACKAGE_NAME="ros2_master_node"
    ROBOT_ID="master"
    SERVICE_NAME="ros2-master-node"
    RUN_COMMAND="ros2 run ros2_master_node ros2_master_node"
    ;;
  r1)
    PACKAGE_NAME="robot1_agent"
    ROBOT_ID="robot1"
    SERVICE_NAME="robot1-agent"
    RUN_COMMAND="ros2 run robot1_agent robot_agent_node"
    ;;
  r2)
    PACKAGE_NAME="robot2_agent"
    ROBOT_ID="robot2"
    SERVICE_NAME="robot2-agent"
    RUN_COMMAND="ros2 run robot2_agent robot_agent_node"
    ;;
  r3)
    PACKAGE_NAME="robot3_agent"
    ROBOT_ID="robot3"
    SERVICE_NAME="robot3-agent"
    RUN_COMMAND="ros2 run robot3_agent robot_agent_node"
    ;;
  *)
    echo "Invalid role: $ROLE"
    echo "Accepted values: master, r1, r2, r3"
    exit 1
    ;;
esac

if [ ! -d "$REPO_DIR/$PACKAGE_NAME" ]; then
  echo "Package directory not found: $REPO_DIR/$PACKAGE_NAME"
  exit 1
fi

if [ ! -f "/opt/ros/$ROS_DISTRO/setup.bash" ]; then
  echo "ROS setup file not found: /opt/ros/$ROS_DISTRO/setup.bash"
  echo "Install ROS2 $ROS_DISTRO first."
  exit 1
fi

echo ""
echo "Selected role: $ROLE"
echo "Package: $PACKAGE_NAME"
echo "Robot ID: $ROBOT_ID"
echo "Service name: $SERVICE_NAME"
echo ""

read -rp "Continue deployment? [y/N]: " CONFIRM
if [[ "$CONFIRM" != "y" && "$CONFIRM" != "Y" ]]; then
  echo "Deployment cancelled."
  exit 0
fi

echo ""
echo "Preparing ROS workspace..."
mkdir -p "$ROS_WS/src"

echo "Cleaning previous package copy..."
rm -rf "$ROS_WS/src/$PACKAGE_NAME"

echo "Copying package..."
cp -R "$REPO_DIR/$PACKAGE_NAME" "$ROS_WS/src/"

echo "Removing old build/install/log folders..."
cd "$ROS_WS"
rm -rf build install log

echo "Building workspace..."
source "/opt/ros/$ROS_DISTRO/setup.bash"
colcon build

echo "Creating environment file..."
cat > "$HOME/.ros_role_env" <<EOF
export ROS_DISTRO=$ROS_DISTRO
export ROS_DOMAIN_ID=$ROS_DOMAIN_ID_VALUE
export ROS_DISCOVERY_SERVER=$DISCOVERY_SERVER
export ROBOT_ID=$ROBOT_ID
export ROS_WS=$ROS_WS
EOF

echo "Creating run script..."
cat > "$HOME/run_${SERVICE_NAME}.sh" <<EOF
#!/usr/bin/env bash
set -euo pipefail

source /opt/ros/$ROS_DISTRO/setup.bash
source $ROS_WS/install/setup.bash
source $HOME/.ros_role_env

cd $ROS_WS
exec $RUN_COMMAND
EOF

chmod +x "$HOME/run_${SERVICE_NAME}.sh"

echo "Creating systemd service..."
sudo tee "/etc/systemd/system/${SERVICE_NAME}.service" > /dev/null <<EOF
[Unit]
Description=ROS2 $SERVICE_NAME
After=network-online.target
Wants=network-online.target

[Service]
Type=simple
User=$USER
WorkingDirectory=$ROS_WS
Environment=HOME=$HOME
ExecStart=$HOME/run_${SERVICE_NAME}.sh
Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
EOF

echo "Reloading systemd..."
sudo systemctl daemon-reload

echo ""
echo "Deployment completed."
echo ""
echo "Useful commands:"
echo "  source ~/.ros_role_env"
echo "  source /opt/ros/$ROS_DISTRO/setup.bash"
echo "  source $ROS_WS/install/setup.bash"
echo ""
echo "Run manually:"
echo "  $HOME/run_${SERVICE_NAME}.sh"
echo ""
echo "Start as service:"
echo "  sudo systemctl enable ${SERVICE_NAME}.service"
echo "  sudo systemctl start ${SERVICE_NAME}.service"
echo "  sudo systemctl status ${SERVICE_NAME}.service"
echo ""
echo "View logs:"
echo "  journalctl -u ${SERVICE_NAME}.service -f"
echo ""