#include <WiFi.h>
#include <WiFiClientSecure.h>
#include <HTTPClient.h>

// ================ CONFIGURATION ================
const char* ssid        = "Wokwi-GUEST";
const char* password    = "";
const char* serverURL   = "https://6e0df136-3ee0-4d52-8c8d-4374c6b34b73-00-2xvabivq6tfns.janeway.replit.dev:5000/api/alert/encrypted";

// XOR encryption key
const char* xorKey = "HomeIntrusionKey16";

// ================ SENSOR PINS ================
const int pirFrontDoor = 27;
const int ledFrontDoor = 26;

const int pirBackDoor = 14;
const int ledBackDoor = 25;

const int pirGarage = 12;
const int ledGarage = 33;

const int buzzerPin = 23;

// ================ STATE TRACKING ================
bool motionFront = false;
bool motionBack  = false;
bool motionGarage = false;

unsigned long lastAlertFront  = 0;
unsigned long lastAlertBack   = 0;
unsigned long lastAlertGarage = 0;
const unsigned long cooldown  = 10000;

int totalAlerts = 0;

// ================ BASE64 ENCODE ================
const char b64chars[] = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/";

String base64Encode(byte* data, int len) {
  String result = "";
  int i = 0;
  while (i < len) {
    uint32_t octet_a = i < len ? data[i++] : 0;
    uint32_t octet_b = i < len ? data[i++] : 0;
    uint32_t octet_c = i < len ? data[i++] : 0;
    uint32_t triple = (octet_a << 16) | (octet_b << 8) | octet_c;

    int padding = (i - len);
    if (padding < 0) padding = 0;

    result += b64chars[(triple >> 18) & 0x3F];
    result += b64chars[(triple >> 12) & 0x3F];
    result += (padding > 1) ? '=' : b64chars[(triple >> 6) & 0x3F];
    result += (padding > 0) ? '=' : b64chars[triple & 0x3F];
  }
  return result;
}

// ================ XOR ENCRYPT ================
String xorEncrypt(String plainText) {
  int keyLen = strlen(xorKey);
  int textLen = plainText.length();
  byte encrypted[textLen];

  for (int i = 0; i < textLen; i++) {
    encrypted[i] = plainText[i] ^ xorKey[i % keyLen];
  }

  return base64Encode(encrypted, textLen);
}

// ================ SETUP ================
void setup() {
  Serial.begin(115200);
  Serial.println();
  Serial.println("╔══════════════════════════════════════╗");
  Serial.println("║  HOME INTRUSION DETECTION SYSTEM     ║");
  Serial.println("║  Version 2.0 - XOR Encrypted         ║");
  Serial.println("╚══════════════════════════════════════╝");

  pinMode(pirFrontDoor, INPUT);
  pinMode(pirBackDoor, INPUT);
  pinMode(pirGarage, INPUT);
  pinMode(ledFrontDoor, OUTPUT);
  pinMode(ledBackDoor, OUTPUT);
  pinMode(ledGarage, OUTPUT);
  pinMode(buzzerPin, OUTPUT);

  digitalWrite(ledFrontDoor, LOW);
  digitalWrite(ledBackDoor, LOW);
  digitalWrite(ledGarage, LOW);

  connectWiFi();

  Serial.println("[INIT] Calibrating PIR sensors (5s)...");
  delay(5000);
  Serial.println("[READY] All sensors active:");
  Serial.println("  - PIR_01: Front Door  (GPIO 27)");
  Serial.println("  - PIR_02: Back Door   (GPIO 14)");
  Serial.println("  - PIR_03: Garage      (GPIO 12)");
  Serial.println("[ENCRYPTION] XOR + Base64 enabled");
  Serial.println("────────────────────────────────────────");
  Serial.println("[MONITORING] Waiting for intrusions...");
  Serial.println();
}

// ================ MAIN LOOP ================
void loop() {
  if (WiFi.status() != WL_CONNECTED) {
    Serial.println("[WARN] WiFi lost! Reconnecting...");
    connectWiFi();
  }

  unsigned long now = millis();

  if (digitalRead(pirFrontDoor) == HIGH && !motionFront) {
    if (now - lastAlertFront > cooldown) {
      motionFront = true;
      lastAlertFront = now;
      triggerAlarm("PIR_01", "front_door", ledFrontDoor);
    }
  }
  if (digitalRead(pirFrontDoor) == LOW && motionFront) {
    motionFront = false;
    digitalWrite(ledFrontDoor, LOW);
    Serial.println("[CLEAR] Front Door - area secure");
  }

  if (digitalRead(pirBackDoor) == HIGH && !motionBack) {
    if (now - lastAlertBack > cooldown) {
      motionBack = true;
      lastAlertBack = now;
      triggerAlarm("PIR_02", "back_door", ledBackDoor);
    }
  }
  if (digitalRead(pirBackDoor) == LOW && motionBack) {
    motionBack = false;
    digitalWrite(ledBackDoor, LOW);
    Serial.println("[CLEAR] Back Door - area secure");
  }

  if (digitalRead(pirGarage) == HIGH && !motionGarage) {
    if (now - lastAlertGarage > cooldown) {
      motionGarage = true;
      lastAlertGarage = now;
      triggerAlarm("PIR_03", "garage_window", ledGarage);
    }
  }
  if (digitalRead(pirGarage) == LOW && motionGarage) {
    motionGarage = false;
    digitalWrite(ledGarage, LOW);
    Serial.println("[CLEAR] Garage - area secure");
  }

  delay(200);
}

// ================ TRIGGER ALARM ================
void triggerAlarm(String sensorId, String location, int ledPin) {
  totalAlerts++;

  Serial.println();
  Serial.println("╔══════════════════════════════════════╗");
  Serial.println("║      ⚠ INTRUSION DETECTED ⚠         ║");
  Serial.println("╚══════════════════════════════════════╝");
  Serial.println("  Sensor:   " + sensorId);
  Serial.println("  Location: " + location);
  Serial.println("  Alert #:  " + String(totalAlerts));

  digitalWrite(ledPin, HIGH);

  for (int i = 0; i < 3; i++) {
    tone(buzzerPin, 1000);
    delay(200);
    noTone(buzzerPin);
    delay(100);
  }

  sendAlert(sensorId, location);

  Serial.println("────────────────────────────────────────");
  Serial.println();
}

// ================ SEND ALERT ================
void sendAlert(String sensorId, String location) {
  if (WiFi.status() != WL_CONNECTED) return;

  String payload = "{\"sensor_id\":\"" + sensorId + "\","
                   "\"location\":\"" + location + "\","
                   "\"status\":\"intrusion_detected\","
                   "\"message\":\"Motion detected at " + location + "\"}";

  Serial.println("[PLAIN]     " + payload);

  String encrypted = xorEncrypt(payload);
  Serial.println("[ENCRYPTED] " + encrypted);

  WiFiClientSecure client;
  client.setInsecure();
  HTTPClient http;
  http.begin(client, serverURL);
  http.addHeader("Content-Type", "application/json");
  http.setTimeout(15000);

  String body = "{\"encrypted_payload\":\"" + encrypted + "\"}";

  int code = http.POST(body);
  if (code > 0) {
    Serial.println("[OK] " + String(code) + " " + http.getString());
  } else {
    Serial.println("[FAIL] " + http.errorToString(code));
  }
  http.end();
}

// ================ WIFI ================
void connectWiFi() {
  Serial.print("[WIFI] Connecting...");
  WiFi.begin(ssid, password, 6);
  int attempts = 0;
  while (WiFi.status() != WL_CONNECTED && attempts < 30) {
    delay(100);
    Serial.print(".");
    attempts++;
  }
  if (WiFi.status() == WL_CONNECTED) {
    Serial.println(" OK! IP: " + WiFi.localIP().toString());
  } else {
    Serial.println(" FAILED!");
  }
}