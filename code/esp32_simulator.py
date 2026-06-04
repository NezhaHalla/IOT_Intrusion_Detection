"""
ESP32 + PIR Sensor Simulator
Simulates what the real ESP32 does:
- Detects motion (you press Enter to simulate PIR trigger)
- Sends alert to the Flask server
- Shows LED status (ON/OFF in terminal)
"""

import requests
import time
from datetime import datetime

# ---- CONFIGURATION ----
SERVER_URL = "http://localhost:5000/api/alert"
SENSOR_ID = "PIR_01"
LOCATION = "front_door"
COOLDOWN = 5  # seconds between alerts

def print_banner():
    print("=" * 50)
    print("  ESP32 + PIR SENSOR SIMULATOR")
    print("  Home Intrusion Detection System")
    print("=" * 50)
    print(f"  Server: {SERVER_URL}")
    print(f"  Sensor: {SENSOR_ID}")
    print(f"  Location: {LOCATION}")
    print("=" * 50)
    print()

def send_alert(sensor_id, location):
    """Send intrusion alert to the Flask server."""
    payload = {
        "sensor_id": sensor_id,
        "location": location,
        "status": "intrusion_detected"
    }

    try:
        print(f"  [LED ON] Sending alert...")
        print(f"  Payload: {payload}")
        response = requests.post(SERVER_URL, json=payload, timeout=5)

        if response.status_code == 201:
            data = response.json()
            print(f"  Server Response: {response.status_code} - {data['message']}")
            print(f"  Alert ID: {data['alert_id']}")
        else:
            print(f"  Server Error: {response.status_code}")

    except requests.exceptions.ConnectionError:
        print("  ERROR: Cannot connect to server! Is server.py running?")
    except Exception as e:
        print(f"  ERROR: {e}")

    print(f"  [LED OFF]")
    print()

def main():
    print_banner()

    # Simulate PIR calibration
    print("[SETUP] Calibrating PIR sensor...")
    time.sleep(2)
    print("[READY] PIR sensor calibrated. Monitoring for intrusions.\n")

    sensors = {
        "1": ("PIR_01", "front_door"),
        "2": ("PIR_02", "back_door"),
        "3": ("PIR_03", "garage"),
    }

    while True:
        print("-" * 50)
        print("SIMULATE MOTION DETECTION:")
        print("  Press 1 = Front Door")
        print("  Press 2 = Back Door")
        print("  Press 3 = Garage")
        print("  Press q = Quit")
        print("-" * 50)

        choice = input(">> ").strip()

        if choice == "q":
            print("\n[SHUTDOWN] ESP32 simulator stopped.")
            break

        if choice in sensors:
            sensor_id, location = sensors[choice]
            timestamp = datetime.now().strftime("%H:%M:%S")

            print()
            print(f"  !!! INTRUSION DETECTED at {timestamp} !!!")
            print(f"  Sensor: {sensor_id}")
            print(f"  Location: {location}")
            print()

            send_alert(sensor_id, location)

            print(f"  [COOLDOWN] Waiting {COOLDOWN}s before next detection...")
            time.sleep(COOLDOWN)
            print(f"  [READY] Monitoring resumed.\n")
        else:
            print("  Invalid choice. Press 1, 2, 3, or q.\n")

if __name__ == "__main__":
    main()