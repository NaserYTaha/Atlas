from launch import LaunchDescription
from launch_ros.actions import Node
from launch.actions import ExecuteProcess
from ament_index_python.packages import get_package_share_directory
import os


def generate_launch_description():

    pkg_dir = get_package_share_directory("robot_description")

    world = os.path.expanduser(
        "~/robot_ws/src/robot_description/worlds/maze.sdf"
    )

    robot = os.path.expanduser(
        "~/robot_ws/src/robot_description/models/model.sdf"
    )

    ekf_config = os.path.join(pkg_dir, "config", "ekf.yaml")
    slam_config = os.path.join(pkg_dir, "config", "slam.yaml")

    # ── Gazebo ──
    gazebo = ExecuteProcess(
        cmd=["gz", "sim", world],
        output="screen"
    )

    # ── Spawn robot ──
    spawn = Node(
        package="ros_gz_sim",
        executable="create",
        arguments=[
            "-name", "robot",
            "-file", robot,
            "-x", "0",
            "-y", "0",
            "-z", "0.05"
        ],
        output="screen"
    )

    # ── ROS-Gz Bridge ──
    bridge = Node(
        package="ros_gz_bridge",
        executable="parameter_bridge",
        arguments=[
            "/clock@rosgraph_msgs/msg/Clock[gz.msgs.Clock",
            "/scan@sensor_msgs/msg/LaserScan@gz.msgs.LaserScan",
            "/imu@sensor_msgs/msg/Imu@gz.msgs.IMU",
            "/cmd_vel@geometry_msgs/msg/Twist@gz.msgs.Twist",
            "/odom@nav_msgs/msg/Odometry@gz.msgs.Odometry",
            "/joint_states@sensor_msgs/msg/JointState@gz.msgs.Model",
        ],
        output="screen"
    )

    # ── Static TF: base_link → lidar ──
    static_tf_lidar = Node(
        package="tf2_ros",
        executable="static_transform_publisher",
        arguments=[
            "--x", "0.26326", "--y", "0", "--z", "0.6516",
            "--roll", "0", "--pitch", "0", "--yaw", "0",
            "--frame-id", "base_link",
            "--child-frame-id", "robot/lidar_link/lidar"
        ],
        parameters=[{"use_sim_time": True}],
        output="screen"
    )

    # ── Static TF: base_link → imu ──
    static_tf_imu = Node(
        package="tf2_ros",
        executable="static_transform_publisher",
        arguments=[
            "--x", "0", "--y", "0", "--z", "0.1",
            "--roll", "0", "--pitch", "0", "--yaw", "0",
            "--frame-id", "base_link",
            "--child-frame-id", "robot/imu_link/imu_sensor"
        ],
        parameters=[{"use_sim_time": True}],
        output="screen"
    )

    # ── Robot Localization (EKF) ──
    ekf_node = Node(
        package="robot_localization",
        executable="ekf_node",
        name="ekf_filter_node",
        output="screen",
        parameters=[ekf_config, {"use_sim_time": True}],
        remappings=[("odometry/filtered", "odom_filtered")]
    )

    # ── SLAM Toolbox (online async) ──
    slam_node = Node(
        package="slam_toolbox",
        executable="async_slam_toolbox_node",
        name="slam_toolbox",
        output="screen",
        parameters=[slam_config]
    )

    return LaunchDescription([
        gazebo,
        spawn,
        bridge,
        static_tf_lidar,
        static_tf_imu,
        ekf_node,
        slam_node,
    ])