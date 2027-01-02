from launch import LaunchDescription
from launch_ros.actions import Node


def generate_launch_description():
    return LaunchDescription([
        Node(package='fossbot_arrow_control', executable='arrow_control',
             output='screen'),
        Node(package='fossbot_face_focus', executable='face_focus',
             output='screen'),
        Node(package='fossbot_telemetry', executable='telemetry',
             output='screen'),
    ])
