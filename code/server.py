from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
from datetime import datetime
import os

# =============================================
# Home Intrusion Detection System - Central Server
# =============================================

app = Flask(__name__)
CORS(app)  # Allow cross-origin requests (needed for dashboard)

# ---- IN-MEMORY DATABASE ----
# Stores all alerts (in production, use SQLite or PostgreSQL)
alerts = []

# ---- USER ACCOUNTS (for authentication) ----
users = {
    "admin": {
        "password": "admin!",
        "role": "administrator"
    },
    "user1": {
        "password": "user!",
        "role": "viewer"
    }
}

# ---- SENSOR REGISTRY ----
registered_sensors = {
    "PIR_01": {"location": "front_door", "status": "active"},
    "PIR_02": {"location": "back_door", "status": "active"},
    "PIR_03": {"location": "garage", "status": "active"}
}

# =============================================
# API ENDPOINT 1: Receive Alert from ESP32
# =============================================
@app.route('/api/alert', methods=['POST'])
def receive_alert():
    """
    ESP32 sends a POST request here when PIR detects motion.
    Expected JSON: {"sensor_id": "PIR_01", "location": "front_door", "status": "intrusion_detected"}
    """
    data = request.get_json()

    if not data:
        return jsonify({"error": "No JSON data received"}), 400

    # Create alert record
    alert = {
        "id": len(alerts) + 1,
        "sensor_id": data.get("sensor_id", "unknown"),
        "location": data.get("location", "unknown"),
        "status": data.get("status", "unknown"),
        "severity": "HIGH",
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "acknowledged": False
    }

    alerts.append(alert)

    # Print to server console (you'll see this in Replit's console)
    print(f"")
    print(f"  ALERT #{alert['id']}")
    print(f"  Sensor: {alert['sensor_id']}")
    print(f"  Location: {alert['location']}")
    print(f"  Time: {alert['timestamp']}")
    print(f"")

    return jsonify({
        "message": "Alert received successfully",
        "alert_id": alert["id"]
    }), 201


# =============================================
# API ENDPOINT 2: Get All Alerts (for Dashboard)
# =============================================
@app.route('/api/alerts', methods=['GET'])
def get_alerts():
    """Returns all alerts, newest first."""
    sorted_alerts = sorted(alerts, key=lambda x: x["id"], reverse=True)
    return jsonify(sorted_alerts), 200


# =============================================
# API ENDPOINT 3: Get Single Alert
# =============================================
@app.route('/api/alerts/<int:alert_id>', methods=['GET'])
def get_alert(alert_id):
    """Returns a specific alert by ID."""
    alert = next((a for a in alerts if a["id"] == alert_id), None)
    if alert:
        return jsonify(alert), 200
    return jsonify({"error": "Alert not found"}), 404


# =============================================
# API ENDPOINT 4: Acknowledge an Alert
# =============================================
@app.route('/api/alerts/<int:alert_id>/acknowledge', methods=['PUT'])
def acknowledge_alert(alert_id):
    """Mark an alert as acknowledged (handled by security staff)."""
    alert = next((a for a in alerts if a["id"] == alert_id), None)
    if alert:
        alert["acknowledged"] = True
        return jsonify({"message": f"Alert #{alert_id} acknowledged"}), 200
    return jsonify({"error": "Alert not found"}), 404


# =============================================
# API ENDPOINT 5: Login (Authentication)
# =============================================
@app.route('/api/login', methods=['POST'])
def login():
    """
    Authenticates a user.
    Expected JSON: {"username": "admin", "password": "SecurePass123!"}
    """
    data = request.get_json()

    if not data:
        return jsonify({"error": "No credentials provided"}), 400

    username = data.get("username", "")
    password = data.get("password", "")

    if username in users and users[username]["password"] == password:
        print(f"[LOGIN] User '{username}' logged in successfully")
        return jsonify({
            "message": "Login successful",
            "username": username,
            "role": users[username]["role"],
            "token": f"session-{username}-{datetime.now().strftime('%H%M%S')}"
        }), 200
    else:
        print(f"[LOGIN FAILED] Attempt with username: '{username}'")
        return jsonify({"error": "Invalid username or password"}), 401


# =============================================
# API ENDPOINT 6: System Status
# =============================================
@app.route('/api/status', methods=['GET'])
def system_status():
    """Returns overall system health and statistics."""
    unacknowledged = len([a for a in alerts if not a["acknowledged"]])

    return jsonify({
        "system": "online",
        "total_alerts": len(alerts),
        "unacknowledged_alerts": unacknowledged,
        "active_sensors": len([s for s in registered_sensors.values() if s["status"] == "active"]),
        "registered_sensors": registered_sensors,
        "last_alert": alerts[-1] if alerts else None,
        "server_time": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    }), 200


# =============================================
# API ENDPOINT 7: List Sensors
# =============================================
@app.route('/api/sensors', methods=['GET'])
def get_sensors():
    """Returns all registered sensors and their status."""
    return jsonify(registered_sensors), 200


# =============================================
# HOME PAGE (simple test page)
# =============================================
@app.route('/')
def home():
    return """
    <html>
    <head><title>Intrusion Detection Server</title></head>
    <body style="font-family: Arial; background: #1a1a2e; color: #eee; padding: 40px; text-align: center;">
        <h1 style="color: #e94560;">Home Intrusion Detection Server</h1>
        <p>Server is running!</p>
        <h3>API Endpoints:</h3>
        <ul style="list-style: none; line-height: 2;">
            <li>POST /api/alert - Receive sensor alerts</li>
            <li>GET /api/alerts - View all alerts</li>
            <li>POST /api/login - User authentication</li>
            <li>GET /api/status - System status</li>
            <li>GET /api/sensors - List sensors</li>
        </ul>
        <p style="color: #888; margin-top: 30px;">Intrusion Detection System v1.0</p>
    </body>
    </html>
    """


# =============================================
# RUN THE SERVER
# =============================================
if __name__ == '__main__':
    print("=============================================")
    print("  Home Intrusion Detection Server")
    print("  Starting on port 5000...")
    print("=============================================")
    app.run(host='0.0.0.0', port=5000, debug=True)