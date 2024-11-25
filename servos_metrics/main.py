# main.py

import time
import threading
import random
from metrics_client import PrometheusClient
from servo_model import ServoModel, ServoStatus

# Function to generate random servo status
def random_servo_status():
    return random.choice(list(ServoStatus))

# Function to create a ServoModel with random data
def create_random_servo(id: int, name: str) -> ServoModel:
    return ServoModel(
        id=id,
        name=name,
        voltage=round(random.uniform(4.5, 6.0), 2),  # Voltage between 4.5V and 6.0V
        temperature=round(random.uniform(30.0, 80.0), 2),  # Temperature between 30°C and 80°C
        position=round(random.uniform(0.0, 300.0), 2),  # Position between 0 and 300 units
        velocity=round(random.uniform(0.0, 20.0), 2),  # Velocity between 0 and 20 units/sec
        torque=round(random.uniform(0.0, 1.5), 2),  # Torque between 0 and 1.5 Nm
        status=random_servo_status(),
        min_position=0.0,
        max_position=300.0,
        user_min_position=round(random.uniform(0.0, 50.0), 2),
        user_max_position=round(random.uniform(250.0, 300.0), 2)
    )

# Function to simulate publishing servo data periodically
def simulate_servo_updates(prometheus_client: PrometheusClient, servo: ServoModel):
    while True:
        # Randomly update servo metrics
        servo.voltage = round(random.uniform(4.5, 6.0), 2)
        servo.temperature = round(random.uniform(30.0, 80.0), 2)
        servo.position = round(random.uniform(0.0, 300.0), 2)
        servo.velocity = round(random.uniform(0.0, 20.0), 2)
        servo.torque = round(random.uniform(0.0, 1.5), 2)
        servo.status = random_servo_status()
        servo.user_min_position = round(random.uniform(0.0, 50.0), 2)
        servo.user_max_position = round(random.uniform(250.0, 300.0), 2)

        # Publish the updated servo data
        prometheus_client.publish_servo_data(servo)
        time.sleep(5)  # Publish every 5 seconds

def main():
    # Initialize Prometheus client on port 8000
    prometheus_client = PrometheusClient(port=8000)

    # Create a list of servos (servo_1 to servo_10)
    servos = [create_random_servo(id=i, name=f"servo_{i}") for i in range(80, 85)]

    # Start a separate thread for each servo to simulate data updates
    threads = []
    for servo in servos:
        thread = threading.Thread(target=simulate_servo_updates, args=(prometheus_client, servo), daemon=True)
        thread.start()
        threads.append(thread)

    print("Started simulation for 10 servos. Press Ctrl+C to exit.")

    # Keep the main thread alive to allow daemon threads to run
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print("\nShutting down Prometheus client.")
        # Since there's no stop method, we'll exit the program
        # The daemon threads will be killed automatically
        # If you implement a stop method, you can call it here
        pass

if __name__ == "__main__":
    main()
