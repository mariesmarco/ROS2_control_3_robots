#!/usr/bin/env bash
set -e

export ROS_DOMAIN_ID=42
export ROS_DISCOVERY_SERVER=10.0.1.179:11811

source /opt/ros/jazzy/setup.bash
source ~/robot1_ws/install/setup.bash

ros2 run robot3_agent robot3_agent_node
