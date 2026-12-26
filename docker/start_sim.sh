#!/bin/bash
source /opt/ros/jazzy/setup.bash
source /ws/install/setup.bash

until xhost +local:; do
    sleep 1
done

exec ros2 launch fossbot_educational_description single.launch.py "world:=${WORLD:-simple_shapes.sdf}"
