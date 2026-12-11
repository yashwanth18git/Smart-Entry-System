#include <SPI.h>
#include <MFRC522.h>
#include <Wire.h>
#include <Adafruit_GFX.h>
#include <Adafruit_SH110X.h>
#include <ESP32Servo.h>
#include <WiFi.h>
#include <HTTPClient.h>
#include <ArduinoJson.h>

// --- CONFIGURATION ---
const char* ssid = "Arun's A34";
const char* password = "66775511";
const char* serverIp = "10.123.202.160";
const char* serverPort = "8001";

#define SS_PIN 5
#define RST_PIN 27
#define GREEN_LED 12
#define RED_LED 14
#define BUZZER 4
#define SERVO_PIN 13

MFRC522 rfid(SS_PIN, RST_PIN);
Servo gate;
Adafruit_SH1106G display(128, 64, &Wire, -1);

unsigned long lastGateCheck = 0;
unsigned long lastFaceCheck = 0;
bool gateOpen = false;

void showScreen(String line1, String line2) {
  display.clearDisplay();
  display.setTextSize(2);
  display.setTextColor(SH110X_WHITE);
  display.setCursor(0, 10);
  display.println(line1);
  display.setCursor(0, 35);
  display.println(line2);
  display.display();
}

void openGate(String name, int delayTime = 3000) {
  digitalWrite(GREEN_LED, HIGH);
  tone(BUZZER, 2000, 150);
  showScreen("WELCOME", name);
  gate.write(90);
  delay(delayTime);
  gate.write(0);
  digitalWrite(GREEN_LED, LOW);
  showScreen("SCAN","CARD");
}

void accessDenied(String reason) {
  digitalWrite(RED_LED, HIGH);
  for(int i=0;i<3;i++) {
    tone(BUZZER, 1000, 200);
    delay(300);
  }
  showScreen("DENIED", reason);
  delay(2000);
  digitalWrite(RED_LED, LOW);
  showScreen("SCAN","CARD");
}

void setup() {
  Serial.begin(115200);
  pinMode(GREEN_LED, OUTPUT);
  pinMode(RED_LED, OUTPUT);
  pinMode(BUZZER, OUTPUT);

  SPI.begin();
  rfid.PCD_Init();
  Wire.begin(21,22);

  if(!display.begin(0x3C,true)) {
    Serial.println("Display failed");
    while(1);
  }

  gate.attach(SERVO_PIN);
  gate.write(0);

  showScreen("WIFI", "CONNECTING");
  WiFi.begin(ssid, password);
  while (WiFi.status() != WL_CONNECTED) {
    delay(500);
    Serial.print(".");
  }
  Serial.println("\nWiFi Connected");
  showScreen("SYSTEM", "READY");
  delay(1000);
  showScreen("SCAN","CARD");
}

void checkManualOverride() {
  if (millis() - lastGateCheck < 2000) return;
  lastGateCheck = millis();

  HTTPClient http;
  String url = "http://" + String(serverIp) + ":" + String(serverPort) + "/api/gate/status";
  http.begin(url);
  int httpCode = http.GET();
  if (httpCode == 200) {
    String payload = http.getString();
    StaticJsonDocument<100> doc;
    deserializeJson(doc, payload);
    if (doc["open"] == true) {
      Serial.println("Manual Open Request Received");
      openGate("ADMIN OVERRIDE");
    }
  }
  http.end();
}

void loop() {
  if (WiFi.status() != WL_CONNECTED) {
    showScreen("WIFI", "LOST");
    return;
  }

  checkManualOverride();

  // Non-blocking card detection
  if (rfid.PICC_IsNewCardPresent() && rfid.PICC_ReadCardSerial()) {
    String uid = "";
    for(byte i=0;i<rfid.uid.size;i++) {
      if(rfid.uid.uidByte[i] < 0x10) uid += "0";
      uid += String(rfid.uid.uidByte[i], HEX);
      if(i < rfid.uid.size-1) uid += " ";
    }
    uid.toUpperCase();
    Serial.print("RFID UID: ");
    Serial.println(uid);
    showScreen("VERIFYING", "...");

    HTTPClient http;
    String url = "http://" + String(serverIp) + ":" + String(serverPort) + "/api/verify/" + uid;
    url.replace(" ", "%20");
    http.begin(url);
    int httpCode = http.GET();
    if (httpCode == 200) {
      String payload = http.getString();
      StaticJsonDocument<300> doc;
      deserializeJson(doc, payload);
      if (String(doc["status"]) == "ALLOW") {
        openGate(String(doc["name"]));
      } else {
        accessDenied(String(doc["reason"]));
      }
    } else {
      showScreen("SERVER", "ERROR");
      delay(2000);
      showScreen("SCAN","CARD");
    }
    http.end();
    rfid.PICC_HaltA();
    rfid.PCD_StopCrypto1();
  }
}
