from collections import deque
from pathlib import Path
import signal
import sys
import time

from ament_index_python.packages import get_package_share_directory
import cv2
from fossbot_face_focus.focus_logic import (
    AWAY, classify, FOCUSED, gaze_angles, NO_FACE, StateFilter)
import mediapipe as mp
from mediapipe.tasks.python import BaseOptions, vision
from PyQt5.QtCore import Qt, QTimer
from PyQt5.QtGui import QImage, QPixmap
from PyQt5.QtWidgets import QApplication, QLabel, QVBoxLayout, QWidget
import rclpy
from rclpy.node import Node
from rclpy.parameter import Parameter
from rclpy.signals import SignalHandlerOptions
from std_msgs.msg import Bool, String

PERIOD = 1 / 30  # s
IRISES = (468, 473)  # numery punktów twarzy: środki tęczówek


class FaceFocus(Node):
    def __init__(self):
        super().__init__('face_focus')
        self.declare_parameter('camera', 0)          # numer kamery w systemie
        self.declare_parameter('preview', True)      # okno z podglądem
        self.declare_parameter('max_yaw', 20.0)      # stopnie od środka ekranu
        self.declare_parameter('max_pitch', 15.0)    # stopnie od środka ekranu
        # Kamera jest nad ekranem, więc patrząc na środek patrzymy w dół.
        self.declare_parameter('center_yaw', 0.0)     # stopnie
        self.declare_parameter('center_pitch', -10.0)  # stopnie
        self.declare_parameter('eye_range', 30.0)    # stopnie, pełny ruch oczu
        self.declare_parameter('hold_time', 0.5)     # s do zmiany stanu

        self.focused_pub = self.create_publisher(Bool, '/face_focus/focused', 10)
        self.state_pub = self.create_publisher(String, '/face_focus/state', 10)

        self.filter = StateFilter()
        self.recent_gaze = deque(maxlen=15)
        self.gaze = None
        self.irises = []
        self.last_ms = 0

        model = (Path(get_package_share_directory('fossbot_face_focus'))
                 / 'models' / 'face_landmarker.task')
        self.landmarker = vision.FaceLandmarker.create_from_options(
            vision.FaceLandmarkerOptions(
                base_options=BaseOptions(model_asset_path=str(model)),
                running_mode=vision.RunningMode.VIDEO,
                output_face_blendshapes=True,
                output_facial_transformation_matrixes=True))
        self.camera = cv2.VideoCapture(self.get_parameter('camera').value)  # pyright: ignore

    def step(self):
        """Przetwórz jedną klatkę i opublikuj stan; zwróć klatkę lub None."""
        ok, frame = self.camera.read()
        if ok:
            self.gaze = self.detect(frame)
        else:
            self.gaze = None
            self.get_logger().warning(
                'Brak obrazu z kamery', throttle_duration_sec=5.0)

        if self.gaze is None:
            self.irises = []
            self.recent_gaze.clear()
        else:
            self.recent_gaze.append(self.gaze)

        observed = classify(
            self.gaze,
            (self.get_parameter('center_yaw').value, self.get_parameter('center_pitch').value),
            (self.get_parameter('max_yaw').value, self.get_parameter('max_pitch').value))
        state = self.filter.update(
            observed, time.monotonic(), self.get_parameter('hold_time').value)
        self.state_pub.publish(String(data=state))
        self.focused_pub.publish(Bool(data=state == FOCUSED))
        return frame if ok else None

    def detect(self, frame):
        """Zwróć (yaw, pitch) wzroku albo None, gdy nie ma twarzy."""
        # Model wymaga, żeby czas każdej klatki był większy od poprzedniego.
        self.last_ms = max(self.last_ms + 1, int(time.monotonic() * 1000))
        image = mp.Image(image_format=mp.ImageFormat.SRGB,
                         data=cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
        result = self.landmarker.detect_for_video(image, self.last_ms)
        if not result.face_landmarks:
            return None
        height, width = frame.shape[:2]
        points = result.face_landmarks[0]
        self.irises = [(int(points[i].x * width), int(points[i].y * height))
                       for i in IRISES]
        eyes = {shape.category_name: shape.score
                for shape in result.face_blendshapes[0]}
        return gaze_angles(result.facial_transformation_matrixes[0], eyes,
                           self.get_parameter('eye_range').value)

    def calibrate(self):
        """Uznaj obecny kierunek patrzenia za środek ekranu."""
        if not self.recent_gaze:
            self.get_logger().warning('Kalibracja: nie widzę twarzy')
            return
        yaw, pitch = (sum(angles) / len(angles)
                      for angles in zip(*self.recent_gaze))
        self.set_parameters([Parameter('center_yaw', value=yaw),
                             Parameter('center_pitch', value=pitch)])
        self.get_logger().info(
            f'Kalibracja: center_yaw={yaw:.1f}, center_pitch={pitch:.1f}')

    def close(self):
        self.camera.release()
        self.landmarker.close()
        self.destroy_node()


class FocusWindow(QWidget):
    LABELS = {
        FOCUSED: ('patrzysz na ekran', '#1b7f3b'),
        AWAY: ('patrzysz gdzie indziej', '#b3261e'),
        NO_FACE: ('nie widzę twarzy', '#555555'),
    }

    def __init__(self, node):
        super().__init__()
        self.node = node
        self.setWindowTitle('FossBot - skupienie na ekranie')
        self.resize(640, 460)
        self.setFocusPolicy(Qt.StrongFocus)

        self.video = QLabel()
        self.video.setAlignment(Qt.AlignCenter)
        self.video.setMinimumSize(320, 180)
        self.status = QLabel()
        self.status.setAlignment(Qt.AlignCenter)
        self.angles = QLabel()
        self.angles.setAlignment(Qt.AlignCenter)
        layout = QVBoxLayout(self)
        layout.addWidget(self.video, stretch=1)
        layout.addWidget(self.status)
        layout.addWidget(self.angles)

        self.timer = QTimer(self)
        self.timer.timeout.connect(self.update_view)
        self.timer.start(int(PERIOD * 1000))

    def keyPressEvent(self, event):
        if event.key() == Qt.Key_C and not event.isAutoRepeat():
            self.node.calibrate()
        else:
            super().keyPressEvent(event)

    def update_view(self):
        rclpy.spin_once(self.node, timeout_sec=0)
        frame = self.node.step()

        text, color = self.LABELS[self.node.filter.state]
        self.status.setText(text)
        self.status.setStyleSheet(
            f'background: {color}; color: white; font-size: 20px; padding: 8px')
        gaze = self.node.gaze
        angles = f'yaw {gaze[0]:+.0f}°, pitch {gaze[1]:+.0f}°   ' if gaze else ''
        self.angles.setText(
            angles + 'Patrz na środek ekranu i naciśnij C, żeby skalibrować')

        if frame is None:
            self.video.clear()
            return
        for point in self.node.irises:
            cv2.circle(frame, point, 4, (0, 255, 0), -1)
        # Podgląd jak w lustrze; model dostał obraz nieodwrócony.
        frame = cv2.cvtColor(cv2.flip(frame, 1), cv2.COLOR_BGR2RGB)
        height, width = frame.shape[:2]
        image = QImage(frame.data, width, height, frame.strides[0],
                       QImage.Format_RGB888)
        self.video.setPixmap(QPixmap.fromImage(image).scaled(
            self.video.size(), Qt.KeepAspectRatio, Qt.SmoothTransformation))


def run_window(node):
    app = QApplication(sys.argv[:1])
    signal.signal(signal.SIGINT, lambda *_: app.quit())
    window = FocusWindow(node)
    window.show()
    app.exec_()
    window.timer.stop()


def main(args=None):
    # Ctrl+C obsługujemy sami, żeby zwolnić kamerę przed zamknięciem ROS-a.
    rclpy.init(args=args, signal_handler_options=SignalHandlerOptions.NO)
    node = FaceFocus()
    try:
        if not node.camera.isOpened():
            node.get_logger().error(
                f'Nie mogę otworzyć kamery {node.get_parameter("camera")}. Sprawdź '
                'parametr camera i dostęp terminala do kamery w systemie.')
            return 1
        if node.get_parameter('preview'):
            run_window(node)
    finally:
        node.close()
        rclpy.try_shutdown()


if __name__ == '__main__':
    sys.exit(main())
