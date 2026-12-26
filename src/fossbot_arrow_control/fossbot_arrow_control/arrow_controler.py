import signal
import sys

from geometry_msgs.msg import Twist
from std_msgs.msg import Bool
from PyQt5.QtCore import Qt, QTimer
from PyQt5.QtWidgets import QApplication, QLabel, QVBoxLayout, QWidget
import rclpy
from rclpy.node import Node
from rclpy.signals import SignalHandlerOptions


class ArrowControl(Node):
    def __init__(self):
        super().__init__('arrow_control')
        self.declare_parameter('linear_speed', 0.2)   # m/s
        self.declare_parameter('angular_speed', 1.0)  # rad/s
        self.pub = self.create_publisher(Twist, '/cmd_vel', 10)
        self.focused = False
        self.focus_sub = self.create_subscription(Bool, '/face_focus/focused', self.on_focus , 1)

    def drive(self, forward, turn):
        """Jedź; forward i turn to -1, 0 albo 1 (turn=1 to skręt w lewo)."""
        msg = Twist()
        msg.linear.x = forward * self.get_parameter('linear_speed').value
        msg.angular.z = turn * self.get_parameter('angular_speed').value
        self.pub.publish(msg)

    def on_focus(self, msg):
        self.focused = msg.data


class ArrowWindow(QWidget):
    ARROWS = {
        Qt.Key_Up: 'up',
        Qt.Key_Down: 'down',
        Qt.Key_Left: 'left',
        Qt.Key_Right: 'right',
    }

    def __init__(self, node):
        super().__init__()
        self.node = node
        self.pressed = set()
        self.moving = False

        self.setWindowTitle('FossBot - sterowanie strzałkami')
        self.resize(400, 200)
        self.setFocusPolicy(Qt.StrongFocus)
        self.label = QLabel('stop')
        self.label.setAlignment(Qt.AlignCenter)
        layout = QVBoxLayout(self)
        layout.addWidget(self.label)

        self.timer = QTimer(self)
        self.timer.timeout.connect(self.update_robot)
        self.timer.start(50)  # 20 razy na sekundę

    def keyPressEvent(self, event):
        if event.key() in self.ARROWS:
            self.pressed.add(event.key())
        else:
            super().keyPressEvent(event)

    def keyReleaseEvent(self, event):
        # Przytrzymany klawisz wysyła też sztuczne "puszczenia" - pomijamy je.
        if event.key() in self.ARROWS and not event.isAutoRepeat():
            self.pressed.discard(event.key())
        else:
            super().keyReleaseEvent(event)

    def focusOutEvent(self, event):  # noqa: N802
        # Nieaktywne okno nie dowie się o puszczeniu klawisza, więc stop.
        self.pressed.clear()
        super().focusOutEvent(event)

    def update_robot(self):
        rclpy.spin_once(self.node, timeout_sec=0)

        forward = (Qt.Key_Up in self.pressed) - (Qt.Key_Down in self.pressed)
        turn = (Qt.Key_Left in self.pressed) - (Qt.Key_Right in self.pressed)

        if not self.node.focused:
            forward = turn = 0

        if self.pressed or self.moving:
            self.node.drive(forward, turn)
        self.moving = bool(self.pressed)

        names = [name for key, name in self.ARROWS.items()
                 if key in self.pressed]

        if self.node.focused:
            self.label.setText(' + '.join(names) or 'stop')
        else:
            self.label.setText('operator not focused')


def main(args=None):
    # Ctrl+C obsługujemy sami, żeby zdążyć wysłać stop przed zamknięciem ROS-a.
    rclpy.init(args=args, signal_handler_options=SignalHandlerOptions.NO)
    node = ArrowControl()
    app = QApplication(sys.argv[:1])
    signal.signal(signal.SIGINT, lambda *_: app.quit())

    window = ArrowWindow(node)
    window.show()
    try:
        app.exec_()
    finally:
        window.timer.stop()
        node.drive(0, 0)
        node.destroy_node()
        rclpy.try_shutdown()


if __name__ == '__main__':
    main()
