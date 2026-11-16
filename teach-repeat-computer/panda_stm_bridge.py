import rclpy
from rclpy.node import Node
from sensor_msgs.msg import JointState
from trajectory_msgs.msg import JointTrajectory, JointTrajectoryPoint
from rclpy.duration import Duration

import math
import serial
import threading
import sys
import tty
import termios
import select


class JointMonitor(Node):

    def __init__(self):
        super().__init__('joint_monitor')

        self.ser = serial.Serial(
            '/dev/ttyACM0',
            115200,
            timeout=1
        )

        self.uart_status = "TEACH MODE"

        # Replay control
        self.replay_requested = threading.Event()
        self.replay_mode = False

        self.sub = self.create_subscription(
            JointState,
            '/joint_states',
            self.callback,
            10
        )

        self.traj_pub = self.create_publisher(
            JointTrajectory,
            '/panda_arm_controller/joint_trajectory',
            10
        )

        # Keyboard listener
        self.keyboard_thread = threading.Thread(
            target=self.keyboard_listener,
            daemon=True
        )

        self.keyboard_thread.start()

    def keyboard_listener(self):

        fd = sys.stdin.fileno()
        old_settings = termios.tcgetattr(fd)

        try:
            tty.setcbreak(fd)

            while rclpy.ok():

                ready, _, _ = select.select(
                    [sys.stdin], [], [], 0.1
                )

                if not ready:
                    continue

                command = sys.stdin.read(1)

                if command.lower() == 's':

                    if not self.replay_mode:
                        self.replay_requested.set()
                        print("\nREPLAY REQUESTED - Waiting for UART handover")

        finally:
            termios.tcsetattr(
                fd,
                termios.TCSADRAIN,
                old_settings
            )

    def callback(self, msg):

        # Prepare joint values
        joints = {}

        for name, position in zip(msg.name, msg.position):

            if name.startswith('panda_joint'):
                joints[name] = position

        if len(joints) != 7:
            return

        tx_values = [
            joints[f'panda_joint{i}']
            for i in range(1, 8)
        ]

        # Handle replay request
        if self.replay_requested.is_set() and not self.replay_mode:

            # Stop teaching and send START command
            self.replay_requested.clear()

            self.ser.write(b's\n')
            self.ser.flush()

            self.replay_mode = True
            self.uart_status = "REPLAY MODE - STM32 EXECUTING"

            print("\n" + "=" * 60)
            print("REPLAY MODE - START COMMAND SENT TO STM32")
            print("Joint-state transmission STOPPED")
            print("=" * 60)

        elif not self.replay_mode:

            # Normal teaching transmission
            packet = "J," + ",".join(
                f"{v:.6f}" for v in tx_values
            ) + "\n"

            self.ser.write(packet.encode('ascii'))
            self.ser.flush()

        # Receive one complete STM32 response
        raw_response = self.ser.readline()

        if not raw_response.endswith(b'\n'):
            return

        response = raw_response.decode(
            'ascii', errors='replace'
        ).rstrip('\r\n')

        # Button notification
        if "BUTTON DETECTED" in response:

            self.uart_status = (
                "BUTTON PRESSED - JOINT STATES CAPTURED"
            )

            print(self.uart_status)
            return

        # Process trajectory packets
        if response.startswith("T,"):

            rx_strings = response[2:].split(',')

            if len(rx_strings) != 7:
                return

            try:
                positions = [
                    float(v) for v in rx_strings
                ]

            except ValueError:
                return

            trajectory = JointTrajectory()

            trajectory.joint_names = [
                f'panda_joint{i}' for i in range(1, 8)
            ]

            trajectory.header.stamp = (
                self.get_clock().now()
                + Duration(seconds=0.1)
            ).to_msg()

            point = JointTrajectoryPoint()

            point.positions = positions
            point.time_from_start.sec = 2

            trajectory.points.append(point)

            self.traj_pub.publish(trajectory)

            print(
                "TRAJECTORY PUBLISHED:",
                positions
            )

            return

        # Ignore non-teaching responses during replay
        if self.replay_mode:
            return

        if not response.startswith("Received: J,"):
            return

        # Extract received joint values
        rx_strings = response.replace(
            "Received: J,", "", 1
        ).split(',')

        if len(rx_strings) != 7:
            return

        try:
            rx_values = [
                float(v) for v in rx_strings
            ]

        except ValueError:
            return

        # Terminal display
        print("\033[2J\033[H", end="")

        print("=" * 88)
        print("                    PANDA ARM - SERIAL DATA MONITOR")
        print("=" * 88)

        print(
            f"{'TRANSMITTED (PYTHON)':<43} | "
            f"{'RECEIVED (STM32)':<43}"
        )

        print("-" * 88)

        print(
            f"{'JOINT':<9}{'RAD':>12}{'DEG':>9} | "
            f"{'JOINT':<9}{'RAD':>12}{'DEG':>9}"
        )

        print("-" * 88)

        for i in range(7):

            tx_rad = tx_values[i]
            tx_deg = math.degrees(tx_rad)

            rx_rad = rx_values[i]
            rx_deg = math.degrees(rx_rad)

            print(
                f"{'Joint ' + str(i+1):<9}"
                f"{tx_rad:>12.5f}"
                f"{tx_deg:>9.2f} | "
                f"{'Joint ' + str(i+1):<9}"
                f"{rx_rad:>12.5f}"
                f"{rx_deg:>9.2f}"
            )

        print("-" * 88)
        print("Left: Python → STM32       |       Right: STM32 → Python")
        print("-" * 88)
        print(f"UART STATUS: {self.uart_status}")
        print("=" * 88)

    def destroy_node(self):

        self.ser.close()
        super().destroy_node()


def main():

    rclpy.init()

    node = JointMonitor()

    try:
        rclpy.spin(node)

    except KeyboardInterrupt:
        pass

    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()
