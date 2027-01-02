# Kontener 2: nasze nody (arrow_control i face_focus).
FROM ros:jazzy-ros-base

RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        python3-pip \
        python3-pyqt5 \
        libegl1 \
        libgles2 \
        libportaudio2 \
    && rm -rf /var/lib/apt/lists/*

RUN pip install --no-cache-dir --break-system-packages --ignore-installed \
        numpy \
        opencv-contrib-python-headless \
        "absl-py~=2.3" \
        "flatbuffers~=25.9" \
        "sounddevice~=0.5" \
        certifi \
        matplotlib \
    && pip install --no-cache-dir --break-system-packages --no-deps mediapipe==1.3.0

WORKDIR /ws
COPY src/fossbot_arrow_control src/fossbot_arrow_control
COPY src/fossbot_face_focus src/fossbot_face_focus
COPY src/fossbot_telemetry src/fossbot_telemetry
RUN . /opt/ros/jazzy/setup.sh && colcon build --symlink-install

COPY docker/nodes.launch.py /ws/nodes.launch.py

CMD ["bash", "-c", "source /ws/install/setup.bash && exec ros2 launch /ws/nodes.launch.py"]
