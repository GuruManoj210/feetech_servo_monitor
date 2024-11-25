#!/usr/bin/env python

import sys
import os
import csv
import time
from metrics_client import PrometheusClient
from servo_model import ServoModel, ServoStatus
from scservo_sdk import *  # SCServo SDK library

# Default settings
BAUDRATE = 1000000
DEVICENAME = '/dev/ttyUSB0'
TEMPERATURE_REGISTER = 63
TEMPERATURE_DATA_LENGTH = 1
SERVO_IDS = [80]
SCS_MOVING_SPEED = 2400
SCS_MOVING_ACC = 50
CSV_FILENAME = "recorded_data.csv"

# Initialize PortHandler, PacketHandler, and GroupSyncRead
portHandler = PortHandler(DEVICENAME)
packetHandler = sms_sts(portHandler)
groupSyncRead = GroupSyncRead(packetHandler, TEMPERATURE_REGISTER, TEMPERATURE_DATA_LENGTH)

# Open port
if not portHandler.openPort():
    print("Failed to open the port")
    sys.exit()

if not portHandler.setBaudRate(BAUDRATE):
    print("Failed to change the baudrate")
    sys.exit()

for scs_id in SERVO_IDS:
    if not groupSyncRead.addParam(scs_id):
        print(f"[ID:{scs_id:03d}] groupSyncRead addParam failed")
        sys.exit()

# Prometheus client initialization
prometheus_client = PrometheusClient(port=8000)

# Function to write positions to servos
def write_positions_to_servos(positions):
    for i, scs_id in enumerate(SERVO_IDS):
        if i < len(positions):
            scs_goal_position = int(positions[i])
            scs_comm_result, scs_error = packetHandler.WritePosEx(scs_id, scs_goal_position, SCS_MOVING_SPEED, SCS_MOVING_ACC)
            if scs_comm_result != COMM_SUCCESS:
                print(f"[ID:{scs_id:03d}] Error: {packetHandler.getTxRxResult(scs_comm_result)}")
            elif scs_error != 0:
                print(f"[ID:{scs_id:03d}] Error: {packetHandler.getRxPacketError(scs_error)}")

# Function to read temperatures and update Prometheus
def read_and_publish_temperatures():
    temperatures = {}
    scs_comm_result = groupSyncRead.txRxPacket()
    if scs_comm_result != COMM_SUCCESS:
        print(f"Temperature read error: {packetHandler.getTxRxResult(scs_comm_result)}")
    for scs_id in SERVO_IDS:
        if groupSyncRead.isAvailable(scs_id, TEMPERATURE_REGISTER, TEMPERATURE_DATA_LENGTH):
            temperature = groupSyncRead.getData(scs_id, TEMPERATURE_REGISTER, TEMPERATURE_DATA_LENGTH)
            temperatures[scs_id] = temperature
        else:
            print(f"[ID:{scs_id:03d}] Temperature data not available")
            temperatures[scs_id] = None

    for scs_id, temp in temperatures.items():
        if temp is not None:
            servo = create_servo(scs_id, f"servo_{scs_id}")
            servo.temperature = temp
            prometheus_client.publish_servo_data(servo)


# Updated function to read servo data and publish to Prometheus
def read_and_publish_servo_data():
    data_registers = {
        "position": (SMS_STS_PRESENT_POSITION_L, 2),
        "velocity": (SMS_STS_PRESENT_SPEED_L, 2),
        "torque": (SMS_STS_PRESENT_CURRENT_L, 2),
        "voltage": (SMS_STS_PRESENT_VOLTAGE, 1),
        "temperature": (SMS_STS_PRESENT_TEMPERATURE, 1),
    }

    data_values = {scs_id: {} for scs_id in SERVO_IDS}

    for param, (register, length) in data_registers.items():
        groupSyncRead = GroupSyncRead(packetHandler, register, length)
        for scs_id in SERVO_IDS:
            if not groupSyncRead.addParam(scs_id):
                print(f"[ID:{scs_id:03d}] groupSyncRead addParam failed for {param}")
                continue

        # Fetch data
        scs_comm_result = groupSyncRead.txRxPacket()
        if scs_comm_result != COMM_SUCCESS:
            print(f"Error reading {param}: {packetHandler.getTxRxResult(scs_comm_result)}")
        for scs_id in SERVO_IDS:
            if groupSyncRead.isAvailable(scs_id, register, length):
                raw_data = groupSyncRead.getData(scs_id, register, length)
                if length == 2:
                    # Combine L and H bytes for 16-bit data
                    data_values[scs_id][param] = raw_data
                else:
                    data_values[scs_id][param] = raw_data
            else:
                print(f"[ID:{scs_id:03d}] {param} data not available")
                data_values[scs_id][param] = None

        groupSyncRead.clearParam()

    # Publish collected data to Prometheus
    for scs_id, values in data_values.items():
        servo = create_servo(scs_id, f"servo_{scs_id}")
        if values["position"] is not None:
            servo.position = values["position"]
        if values["velocity"] is not None:
            servo.velocity = values["velocity"]
        if values["torque"] is not None:
            servo.torque = values["torque"]
        if values["voltage"] is not None:
            servo.voltage = values["voltage"] / 10.0  # Voltage often needs scaling
        if values["temperature"] is not None:
            servo.temperature = values["temperature"]

        prometheus_client.publish_servo_data(servo)




# Function to create a ServoModel
def create_servo(id: int, name: str) -> ServoModel:
    return ServoModel(
        id=id,
        name=name,
        voltage=5.0,  # Placeholder, updated in the loop
        temperature=0.0,
        position=0.0,
        velocity=0.0,
        torque=0.0,
        status=ServoStatus.OK,
        min_position=0.0,
        max_position=300.0,
        user_min_position=0.0,
        user_max_position=300.0,
    )

# Main function to replay positions and publish metrics
def replay_positions_with_metrics():
    try:
        while True:  # Infinite loop to keep replaying positions
            with open(CSV_FILENAME, mode='r') as csvfile:
                csvreader = csv.reader(csvfile)
                header = next(csvreader)  # Skip header row
                print("Replaying recorded positions and publishing metrics... Press Ctrl-C to stop.")
                last_temp_read_time = time.time()

                for row in csvreader:
                    # Write positions to servos
                    timestamp = row[0]
                    positions = list(map(int, row[1:]))  # Convert positions to integers
                    print(f"Timestamp: {timestamp}, Positions: {positions}")
                    write_positions_to_servos(positions)
                    time.sleep(0.004)  # Delay for each frame

                    # Check if 2 seconds have passed to read and publish temperatures
                    current_time = time.time()
                    if current_time - last_temp_read_time >= 2:
                        read_and_publish_servo_data()
                        last_temp_read_time = current_time

    except FileNotFoundError:
        print(f"Error: File {CSV_FILENAME} not found.")
    except KeyboardInterrupt:
        print("\nStopped by user via Ctrl-C.")
    except Exception as e:
        print(f"An error occurred: {e}")

# Execute the main function
def main():
    try:
        replay_positions_with_metrics()
    finally:
        portHandler.closePort()
        print("Port closed.")

if __name__ == "__main__":
    main()
