#!/usr/bin/env python3

import sys
import os
import time
import csv

if os.name == 'nt':
    import msvcrt
    def getch():
        return msvcrt.getch().decode()
else:
    import tty, termios
    fd = sys.stdin.fileno()
    old_settings = termios.tcgetattr(fd)
    def getch():
        try:
            tty.setraw(sys.stdin.fileno())
            ch = sys.stdin.read(1)
        finally:
            termios.tcsetattr(fd, termios.TCSADRAIN, old_settings)
        return ch

sys.path.append("..")
from scservo_sdk import *  # Uses SCServo SDK library

# Default setting
BAUDRATE = 1000000  # SCServo default baudrate: 1000000
DEVICENAME = '/dev/ttyUSB0'  # Check which port is being used on your controller

# Initialize PortHandler instance
portHandler = PortHandler(DEVICENAME)

# Initialize PacketHandler instance
packetHandler = sms_sts(portHandler)

# Open port
if not portHandler.openPort():
    print("Failed to open the port")
    print("Press any key to terminate...")
    getch()
    quit()

# Set port baudrate
if not portHandler.setBaudRate(BAUDRATE):
    print("Failed to change the baudrate")
    print("Press any key to terminate...")
    getch()
    quit()

# Initialize GroupSyncRead
groupSyncRead = GroupSyncRead(packetHandler, SMS_STS_PRESENT_POSITION_L, 4)

# Servo IDs to monitor
servo_ids = [80, 81, 82, 83, 84]

# Open CSV file for writing
csv_filename = "recorded_data.csv"
with open(csv_filename, mode='w', newline='') as csvfile:
    csvwriter = csv.writer(csvfile)
    # Write header
    csvwriter.writerow(["Timestamp"] + [f"Servo_{sid}" for sid in servo_ids])

    print("Recording data... Press ESC to stop.")

    try:
        while True:
            # Add parameter storage for each SCServo
            for scs_id in servo_ids:
                if not groupSyncRead.addParam(scs_id):
                    print(f"[ID:{scs_id:03d}] groupSyncRead addparam failed")

            # Send read request
            scs_comm_result = groupSyncRead.txRxPacket()
            if scs_comm_result != COMM_SUCCESS:
                print(f"Error: {packetHandler.getTxRxResult(scs_comm_result)}")

            # Record positions for all servos in one row
            positions = []
            all_data_valid = True
            for scs_id in servo_ids:
                # Check if data is available
                scs_data_result, scs_error = groupSyncRead.isAvailable(scs_id, SMS_STS_PRESENT_POSITION_L, 4)
                if scs_data_result:
                    # Get position
                    scs_present_position = groupSyncRead.getData(scs_id, SMS_STS_PRESENT_POSITION_L, 2)
                    positions.append(scs_present_position)
                else:
                    print(f"[ID:{scs_id:03d}] groupSyncRead getdata failed")
                    all_data_valid = False
                    positions.append(None)

                if scs_error != 0:
                    print(f"Error: {packetHandler.getRxPacketError(scs_error)}")

            # Clear parameters for the next read
            groupSyncRead.clearParam()

            # Save to CSV if all data is valid
            if all_data_valid:
                timestamp = time.time()
                csvwriter.writerow([timestamp] + positions)
                print(f"Timestamp: {timestamp:.2f}, Positions: {positions}")

            # Delay for 0.05 seconds
            time.sleep(0.05)

            # Check for ESC key to exit
            if os.name == 'nt':
                if msvcrt.kbhit() and msvcrt.getch() == b'\x1b':
                    break
            else:
                import select
                if select.select([sys.stdin], [], [], 0)[0]:
                    if getch() == '\x1b':
                        break

    except KeyboardInterrupt:
        print("Recording stopped.")

# Close port
portHandler.closePort()
print(f"Data saved to {csv_filename}")
