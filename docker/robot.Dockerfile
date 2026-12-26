# Kontener 1: robot (symulacja Gazebo, RViz2) i pulpit w przeglądarce.
FROM tiryoh/ros2-desktop-vnc:jazzy-20261115T0417

RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        ros-jazzy-xacro \
        ros-jazzy-joint-state-publisher \
        ros-jazzy-joint-state-publisher-gui \
        x11-xserver-utils \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /ws
COPY src/fossbot_educational_description src/fossbot_educational_description
COPY src/fossbot_educational_sim_hw src/fossbot_educational_sim_hw
RUN source /opt/ros/jazzy/setup.bash && colcon build

COPY docker/sim.conf /etc/supervisor/conf.d/sim.conf
COPY --chmod=755 docker/start_sim.sh /start_sim.sh

RUN mkdir -p /tmp/.X11-unix && chmod 1777 /tmp/.X11-unix
