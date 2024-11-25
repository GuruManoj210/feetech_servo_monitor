# metrics_client.py

from prometheus_client import Gauge, start_http_server
from enum import Enum
from servo_model import ServoModel, ServoStatus
from typing import Optional

# Prometheus metrics definitions
servo_voltage_gauge = Gauge(
    "feetech_servo_voltage",
    "Voltage level of the servo (in volts)",
    ["servo_name"]
)
servo_temperature_gauge = Gauge(
    "feetech_servo_temperature",
    "Temperature of the servo (in degrees Celsius)",
    ["servo_name"]
)
servo_position_gauge = Gauge(
    "feetech_servo_position",
    "Position of the servo (normalized or absolute)",
    ["servo_name"]
)
servo_velocity_gauge = Gauge(
    "feetech_servo_velocity",
    "Velocity of the servo (units per second)",
    ["servo_name"]
)
servo_torque_gauge = Gauge(
    "feetech_servo_torque",
    "Torque applied by the servo (in Nm or other relevant units)",
    ["servo_name"]
)
servo_status_gauge = Gauge(
    "feetech_servo_status",
    "Status of the servo (1: OK, 2: Warning, 3: Error, 4: Offline)",
    ["servo_name"]
)
servo_min_position_gauge = Gauge(
    "feetech_servo_min_position",
    "Minimum allowable position of the servo",
    ["servo_name"]
)
servo_max_position_gauge = Gauge(
    "feetech_servo_max_position",
    "Maximum allowable position of the servo",
    ["servo_name"]
)
servo_user_min_position_gauge = Gauge(
    "feetech_servo_user_min_position",
    "User-defined minimum position of the servo",
    ["servo_name"]
)
servo_user_max_position_gauge = Gauge(
    "feetech_servo_user_max_position",
    "User-defined maximum position of the servo",
    ["servo_name"]
)

class PrometheusClient:
    """
    Prometheus Client for publishing servo metrics.

    Attributes:
        port (int): The port on which to expose the Prometheus metrics.
    """

    def __init__(self, port: int = 8000):
        """
        Initializes the Prometheus client and starts the HTTP server.

        Args:
            port (int): The port number for the Prometheus HTTP server. Defaults to 8000.
        """
        self.port = port
        start_http_server(self.port, addr="0.0.0.0")  # Bind to all interfaces
        print(f"Prometheus metrics available on http://0.0.0.0:{self.port}/metrics")

    def publish_servo_data(self, servo: ServoModel):
        """
        Publishes the servo data to Prometheus metrics.

        Args:
            servo (ServoModel): The servo data to publish.
        """
        servo_voltage_gauge.labels(servo_name=servo.name).set(servo.voltage)
        servo_temperature_gauge.labels(servo_name=servo.name).set(servo.temperature)
        servo_position_gauge.labels(servo_name=servo.name).set(servo.position)
        servo_velocity_gauge.labels(servo_name=servo.name).set(servo.velocity)
        servo_torque_gauge.labels(servo_name=servo.name).set(servo.torque)

        # Map ServoStatus to numerical values
        status_mapping = {
            ServoStatus.OK: 1,
            ServoStatus.WARNING: 2,
            ServoStatus.ERROR: 3,
            ServoStatus.OFFLINE: 4
        }
        status_value = status_mapping.get(servo.status, 0)
        servo_status_gauge.labels(servo_name=servo.name).set(status_value)

        servo_min_position_gauge.labels(servo_name=servo.name).set(servo.min_position)
        servo_max_position_gauge.labels(servo_name=servo.name).set(servo.max_position)

        if servo.user_min_position is not None:
            servo_user_min_position_gauge.labels(servo_name=servo.name).set(servo.user_min_position)
        else:
            # Optionally, you can set it to a default or remove the label
            servo_user_min_position_gauge.labels(servo_name=servo.name).set(0)

        if servo.user_max_position is not None:
            servo_user_max_position_gauge.labels(servo_name=servo.name).set(servo.user_max_position)
        else:
            # Optionally, you can set it to a default or remove the label
            servo_user_max_position_gauge.labels(servo_name=servo.name).set(0)

        print(f"Published metrics for servo: {servo.name}")
