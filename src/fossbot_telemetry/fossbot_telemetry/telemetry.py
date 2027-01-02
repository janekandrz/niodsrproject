import signal
import sys
import time

from fossbot_telemetry.telemetry_logic import (
    focus_segments, symmetric_limits, TelemetryBuffer)
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg
from matplotlib.figure import Figure
from matplotlib.patches import Patch
from nav_msgs.msg import Odometry
from PyQt5.QtCore import Qt, QTimer
from PyQt5.QtWidgets import (
    QApplication, QHBoxLayout, QLabel, QVBoxLayout, QWidget)
import rclpy
from rclpy.node import Node
from rclpy.signals import SignalHandlerOptions
from std_msgs.msg import Bool

COLOR_FOCUSED_BG = '#1b7f3b'
COLOR_UNFOCUSED_BG = '#b3261e'
BG_ALPHA = 0.22


class TelemetryNode(Node):
    def __init__(self):
        super().__init__('telemetry')
        self.declare_parameter('odom_topic', '/odom')
        self.declare_parameter('focus_topic', '/face_focus/focused')
        self.declare_parameter('window_sec', 30.0)
        self.declare_parameter('update_hz', 15.0)

        self.linear_vel = 0.0
        self.angular_vel = 0.0
        self.focused = False
        self.has_odom = False
        self.has_focus = False

        odom_topic = self.get_parameter('odom_topic').value
        focus_topic = self.get_parameter('focus_topic').value

        self.create_subscription(Odometry, odom_topic, self.on_odom, 1) # pyright: ignore
        self.create_subscription(Bool, focus_topic, self.on_focus, 1) # pyright: ignore

    def on_odom(self, msg: Odometry) -> None:
        self.linear_vel = float(msg.twist.twist.linear.x)
        self.angular_vel = float(msg.twist.twist.angular.z)
        self.has_odom = True

    def on_focus(self, msg: Bool) -> None:
        self.focused = bool(msg.data)
        self.has_focus = True


class TelemetryWindow(QWidget):
    def __init__(self, node: TelemetryNode):
        super().__init__()
        self.node = node
        self.start_time = time.monotonic()
        self.buffer = TelemetryBuffer(node.get_parameter('window_sec').value) # pyright: ignore
        self._spans = []

        self.setWindowTitle('FossBot - telemetria prędkości')
        self.resize(880, 560)

        header = QHBoxLayout()
        self.linear_label = self._make_badge('v = 0.00 m/s', '#1f2937')
        self.angular_label = self._make_badge('ω = 0.00 rad/s', '#1f2937')
        self.focus_label = self._make_badge('skupienie: brak danych', '#555555')
        header.addWidget(self.linear_label)
        header.addWidget(self.angular_label)
        header.addWidget(self.focus_label)

        self.figure = Figure(figsize=(8, 5), dpi=100)
        self.canvas = FigureCanvasQTAgg(self.figure)
        self.ax_lin, self.ax_ang = self.figure.subplots(2, 1, sharex=True)
        self._setup_axes()

        layout = QVBoxLayout(self)
        layout.addLayout(header)
        layout.addWidget(self.canvas, stretch=1)

        update_hz = max(1.0, float(node.get_parameter('update_hz').value)) # pyright: ignore
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.update_plot)
        self.timer.start(int(1000 / update_hz))

    @staticmethod
    def _make_badge(text: str, bg_color: str) -> QLabel:
        label = QLabel(text)
        label.setAlignment(Qt.AlignCenter)
        label.setStyleSheet(
            f'background: {bg_color}; color: white; font-size: 15px; '
            'font-weight: bold; padding: 8px; border-radius: 4px')
        return label

    def _setup_axes(self) -> None:
        self.line_lin, = self.ax_lin.plot(
            [], [], color='#111827', linewidth=2.0, label='v')
        self.ax_lin.axhline(0.0, color='#6b7280', linestyle='--', linewidth=0.8)
        self.ax_lin.set_ylabel('v [m/s]')
        self.ax_lin.grid(True, alpha=0.25)

        legend_handles = [
            self.line_lin,
            Patch(facecolor=COLOR_FOCUSED_BG, alpha=BG_ALPHA + 0.15, label='focused'),
            Patch(facecolor=COLOR_UNFOCUSED_BG, alpha=BG_ALPHA + 0.15, label='not focused'),
        ]
        self.ax_lin.legend(handles=legend_handles, loc='upper left', ncol=3, framealpha=0.85)

        self.line_ang, = self.ax_ang.plot(
            [], [], color='#1d4ed8', linewidth=2.0, label='omega')
        self.ax_ang.axhline(0.0, color='#6b7280', linestyle='--', linewidth=0.8)
        self.ax_ang.set_ylabel('omega [rad/s]')
        self.ax_ang.set_xlabel('czas [s]')
        self.ax_ang.grid(True, alpha=0.25)
        self.ax_ang.legend(loc='upper left', framealpha=0.85)

        self.figure.tight_layout()

    def _update_header(self) -> None:
        odom_suffix = '' if self.node.has_odom else ' (brak /odom)'
        self.linear_label.setText(f'v = {self.node.linear_vel:+.2f} m/s{odom_suffix}')
        self.angular_label.setText(f'omega = {self.node.angular_vel:+.2f} rad/s')

        if not self.node.has_focus:
            text, color = 'NOT FOCUSED (brak /face_focus)', COLOR_UNFOCUSED_BG
        elif self.node.focused:
            text, color = 'FOCUSED', COLOR_FOCUSED_BG
        else:
            text, color = 'NOT FOCUSED', COLOR_UNFOCUSED_BG

        self.focus_label.setText(text)
        self.focus_label.setStyleSheet(
            f'background: {color}; color: white; font-size: 15px; '
            'font-weight: bold; padding: 8px; border-radius: 4px')

    def update_plot(self) -> None:
        for _ in range(4):
            rclpy.spin_once(self.node, timeout_sec=0)

        elapsed = time.monotonic() - self.start_time
        self.buffer.append(
            elapsed, self.node.linear_vel, self.node.angular_vel, self.node.focused)
        self._update_header()

        times, linear, angular, focused_flags = self.buffer.series()
        x_min, x_max = self.buffer.window_bounds()

        self.line_lin.set_data(times, linear)
        self.line_ang.set_data(times, angular)

        for span in self._spans:
            span.remove()
        self._spans.clear()

        for start_t, end_t, is_focused in focus_segments(times, focused_flags):
            color = COLOR_FOCUSED_BG if is_focused else COLOR_UNFOCUSED_BG
            for ax in (self.ax_lin, self.ax_ang):
                self._spans.append(
                    ax.axvspan(start_t, end_t, facecolor=color, alpha=BG_ALPHA, zorder=0))

        self.ax_lin.set_xlim(x_min, x_max)
        self.ax_lin.set_ylim(*symmetric_limits(linear, min_half_span=0.35))
        self.ax_ang.set_ylim(*symmetric_limits(angular, min_half_span=1.3))

        self.canvas.draw_idle()


def main(args=None):
    rclpy.init(args=args, signal_handler_options=SignalHandlerOptions.NO)
    node = TelemetryNode()
    app = QApplication(sys.argv[:1])
    signal.signal(signal.SIGINT, lambda *_: app.quit())

    window = TelemetryWindow(node)
    window.show()
    try:
        app.exec_()
    finally:
        window.timer.stop()
        node.destroy_node()
        rclpy.try_shutdown()


if __name__ == '__main__':
    main()
