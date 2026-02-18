/**
 * Smart Precision Farming System - ESP32 Main Firmware
 * 
 * Features:
 * - Multi-sensor data collection (soil moisture, NPK, pH, temp, humidity)
 * - MQTT communication with cloud backend
 * - Automatic and manual irrigation control
 * - Local decision making with backend override
 * - OTA updates support
 * - Watchdog timer for reliability
 */

#include <Arduino.h>
#include <WiFi.h>
#include <PubSubClient.h>
#include <ArduinoJson.h>
#include <DHT.h>
#include <esp_task_wdt.h>
#include <EEPROM.h>

#include "config.h"
#include "sensors.h"
#include "irrigation.h"

// ============================================
// Global Variables
// ============================================
WiFiClient wifiClient;
PubSubClient mqttClient(wifiClient);
DHT dht(DHT_PIN, DHT_TYPE);

// Timing variables
unsigned long lastSensorRead = 0;
unsigned long lastDataSend = 0;
unsigned long lastStatusReport = 0;
unsigned long lastWifiCheck = 0;

// Device state
bool wifiConnected = false;
bool mqttConnected = false;
String deviceId;
SensorData currentSensorData;

// Buffer for sensor readings (for averaging)
#define READING_BUFFER_SIZE 5
float moistureBuffer[READING_BUFFER_SIZE];
float tempBuffer[READING_BUFFER_SIZE];
float humidityBuffer[READING_BUFFER_SIZE];
int bufferIndex = 0;

// ============================================
// Function Declarations
// ============================================
void setupWiFi();
void setupMQTT();
void reconnectWiFi();
void reconnectMQTT();
void mqttCallback(char* topic, byte* payload, unsigned int length);
void publishSensorData();
void publishDeviceStatus();
void updateStatusLEDs();
String generateDeviceId();
float calculateAverage(float* buffer, int size);

// ============================================
// Setup
// ============================================
void setup() {
    // Initialize serial
    Serial.begin(SERIAL_BAUD_RATE);
    delay(1000);
    
    DEBUG_PRINTLN("\n========================================");
    DEBUG_PRINTLN("Smart Precision Farming System");
    DEBUG_PRINTLN("ESP32 Sensor Node - Starting...");
    DEBUG_PRINTLN("========================================\n");
    
    // Generate unique device ID
    deviceId = generateDeviceId();
    DEBUG_PRINT("Device ID: ");
    DEBUG_PRINTLN(deviceId);
    
    // Initialize EEPROM
    EEPROM.begin(512);
    
    // Initialize status LEDs
    pinMode(LED_STATUS_PIN, OUTPUT);
    pinMode(LED_WIFI_PIN, OUTPUT);
    pinMode(LED_MQTT_PIN, OUTPUT);
    digitalWrite(LED_STATUS_PIN, HIGH);  // Turn on to indicate boot
    
    // Initialize sensors
    DEBUG_PRINTLN("Initializing sensors...");
    initSensors();
    dht.begin();
    
    // Initialize irrigation system
    DEBUG_PRINTLN("Initializing irrigation controller...");
    initIrrigation();
    
    // Initialize WiFi
    DEBUG_PRINTLN("Connecting to WiFi...");
    setupWiFi();
    
    // Initialize MQTT
    DEBUG_PRINTLN("Setting up MQTT...");
    setupMQTT();
    
    // Enable watchdog timer
    esp_task_wdt_init(WATCHDOG_TIMEOUT / 1000, true);
    esp_task_wdt_add(NULL);
    
    // Initialize reading buffers
    for (int i = 0; i < READING_BUFFER_SIZE; i++) {
        moistureBuffer[i] = 0;
        tempBuffer[i] = 0;
        humidityBuffer[i] = 0;
    }
    
    DEBUG_PRINTLN("\n========================================");
    DEBUG_PRINTLN("Setup complete! Starting main loop...");
    DEBUG_PRINTLN("========================================\n");
    
    digitalWrite(LED_STATUS_PIN, LOW);
}

// ============================================
// Main Loop
// ============================================
void loop() {
    unsigned long currentMillis = millis();
    
    // Reset watchdog
    esp_task_wdt_reset();
    
    // Check WiFi connection
    if (currentMillis - lastWifiCheck >= 10000) {
        lastWifiCheck = currentMillis;
        if (WiFi.status() != WL_CONNECTED) {
            wifiConnected = false;
            reconnectWiFi();
        } else {
            wifiConnected = true;
        }
    }
    
    // Maintain MQTT connection
    if (wifiConnected) {
        if (!mqttClient.connected()) {
            mqttConnected = false;
            reconnectMQTT();
        } else {
            mqttConnected = true;
            mqttClient.loop();
        }
    }
    
    // Read sensors at regular intervals
    if (currentMillis - lastSensorRead >= SENSOR_READ_INTERVAL) {
        lastSensorRead = currentMillis;
        
        DEBUG_PRINTLN("Reading sensors...");
        currentSensorData = readAllSensors();
        
        // Add to averaging buffer
        moistureBuffer[bufferIndex] = currentSensorData.soilMoisture;
        tempBuffer[bufferIndex] = currentSensorData.temperature;
        humidityBuffer[bufferIndex] = currentSensorData.humidity;
        bufferIndex = (bufferIndex + 1) % READING_BUFFER_SIZE;
        
        // Check for local irrigation trigger
        if (LOCAL_IRRIGATION_ENABLED) {
            checkLocalIrrigationTrigger(currentSensorData.soilMoisture);
        }
        
        // Print readings to serial
        DEBUG_PRINTLN("--- Sensor Readings ---");
        DEBUG_PRINTF("Soil Moisture: %.1f%%\n", currentSensorData.soilMoisture);
        DEBUG_PRINTF("Temperature: %.1f°C\n", currentSensorData.temperature);
        DEBUG_PRINTF("Humidity: %.1f%%\n", currentSensorData.humidity);
        DEBUG_PRINTF("pH: %.2f\n", currentSensorData.ph);
        DEBUG_PRINTF("N: %.1f, P: %.1f, K: %.1f\n", 
            currentSensorData.nitrogen, 
            currentSensorData.phosphorus, 
            currentSensorData.potassium);
        DEBUG_PRINTLN("----------------------");
    }
    
    // Send data to server at regular intervals
    if (currentMillis - lastDataSend >= DATA_SEND_INTERVAL) {
        lastDataSend = currentMillis;
        
        if (mqttConnected) {
            publishSensorData();
        } else {
            DEBUG_PRINTLN("MQTT not connected, skipping data send");
        }
    }
    
    // Send status report
    if (currentMillis - lastStatusReport >= STATUS_REPORT_INTERVAL) {
        lastStatusReport = currentMillis;
        
        if (mqttConnected) {
            publishDeviceStatus();
        }
    }
    
    // Update irrigation timers
    updateIrrigation();
    
    // Update status LEDs
    updateStatusLEDs();
    
    // Small delay to prevent watchdog issues
    delay(10);
}

// ============================================
// WiFi Functions
// ============================================
void setupWiFi() {
    WiFi.mode(WIFI_STA);
    WiFi.begin(WIFI_SSID, WIFI_PASSWORD);
    
    unsigned long startAttempt = millis();
    
    while (WiFi.status() != WL_CONNECTED && 
           millis() - startAttempt < WIFI_CONNECT_TIMEOUT) {
        delay(500);
        DEBUG_PRINT(".");
        digitalWrite(LED_WIFI_PIN, !digitalRead(LED_WIFI_PIN));
    }
    
    if (WiFi.status() == WL_CONNECTED) {
        wifiConnected = true;
        DEBUG_PRINTLN("\nWiFi connected!");
        DEBUG_PRINT("IP address: ");
        DEBUG_PRINTLN(WiFi.localIP());
        digitalWrite(LED_WIFI_PIN, HIGH);
    } else {
        DEBUG_PRINTLN("\nWiFi connection failed!");
        digitalWrite(LED_WIFI_PIN, LOW);
    }
}

void reconnectWiFi() {
    DEBUG_PRINTLN("Attempting WiFi reconnection...");
    WiFi.disconnect();
    delay(1000);
    WiFi.begin(WIFI_SSID, WIFI_PASSWORD);
    
    int attempts = 0;
    while (WiFi.status() != WL_CONNECTED && attempts < 20) {
        delay(500);
        DEBUG_PRINT(".");
        attempts++;
    }
    
    if (WiFi.status() == WL_CONNECTED) {
        wifiConnected = true;
        DEBUG_PRINTLN("\nWiFi reconnected!");
        digitalWrite(LED_WIFI_PIN, HIGH);
    }
}

// ============================================
// MQTT Functions
// ============================================
void setupMQTT() {
    mqttClient.setServer(MQTT_BROKER, MQTT_PORT);
    mqttClient.setCallback(mqttCallback);
    mqttClient.setBufferSize(1024);  // Increase buffer for larger messages
}

void reconnectMQTT() {
    if (!wifiConnected) return;
    
    DEBUG_PRINTLN("Attempting MQTT connection...");
    
    String clientId = String(MQTT_CLIENT_ID_PREFIX) + deviceId;
    
    if (mqttClient.connect(clientId.c_str(), MQTT_USERNAME, MQTT_PASSWORD)) {
        mqttConnected = true;
        DEBUG_PRINTLN("MQTT connected!");
        digitalWrite(LED_MQTT_PIN, HIGH);
        
        // Subscribe to control topics
        String irrigationTopic = String(MQTT_TOPIC_IRRIGATION_CONTROL) + "/" + deviceId;
        String commandTopic = String(MQTT_TOPIC_COMMANDS) + "/" + deviceId;
        
        mqttClient.subscribe(irrigationTopic.c_str());
        mqttClient.subscribe(commandTopic.c_str());
        
        DEBUG_PRINT("Subscribed to: ");
        DEBUG_PRINTLN(irrigationTopic);
        
        // Publish online status
        publishDeviceStatus();
    } else {
        DEBUG_PRINT("MQTT connection failed, rc=");
        DEBUG_PRINTLN(mqttClient.state());
        digitalWrite(LED_MQTT_PIN, LOW);
    }
}

void mqttCallback(char* topic, byte* payload, unsigned int length) {
    DEBUG_PRINT("Message received on topic: ");
    DEBUG_PRINTLN(topic);
    
    // Convert payload to string
    char message[length + 1];
    memcpy(message, payload, length);
    message[length] = '\0';
    
    DEBUG_PRINT("Payload: ");
    DEBUG_PRINTLN(message);
    
    // Parse topic
    String topicStr = String(topic);
    
    if (topicStr.indexOf("irrigation/control") >= 0) {
        processIrrigationCommand(message);
    } else if (topicStr.indexOf("commands") >= 0) {
        // Handle other commands (restart, calibrate, etc.)
        StaticJsonDocument<256> doc;
        DeserializationError error = deserializeJson(doc, message);
        
        if (!error) {
            const char* command = doc["command"];
            
            if (strcmp(command, "restart") == 0) {
                DEBUG_PRINTLN("Restart command received");
                delay(1000);
                ESP.restart();
            } else if (strcmp(command, "calibrate") == 0) {
                DEBUG_PRINTLN("Calibration command received");
                calibrateSensors();
            }
        }
    }
}

void publishSensorData() {
    StaticJsonDocument<512> doc;
    
    doc["device_id"] = deviceId;
    doc["field_id"] = FIELD_ID;
    doc["soil_moisture"] = calculateAverage(moistureBuffer, READING_BUFFER_SIZE);
    doc["temperature"] = calculateAverage(tempBuffer, READING_BUFFER_SIZE);
    doc["humidity"] = calculateAverage(humidityBuffer, READING_BUFFER_SIZE);
    doc["nitrogen"] = currentSensorData.nitrogen;
    doc["phosphorus"] = currentSensorData.phosphorus;
    doc["potassium"] = currentSensorData.potassium;
    doc["ph"] = currentSensorData.ph;
    doc["light_intensity"] = currentSensorData.lightIntensity;
    doc["rainfall"] = currentSensorData.rainfall;
    doc["timestamp"] = millis();
    
    char buffer[512];
    serializeJson(doc, buffer);
    
    String topic = String(MQTT_TOPIC_SENSOR_DATA) + "/" + deviceId;
    
    if (mqttClient.publish(topic.c_str(), buffer)) {
        DEBUG_PRINTLN("Sensor data published successfully");
    } else {
        DEBUG_PRINTLN("Failed to publish sensor data");
    }
}

void publishDeviceStatus() {
    StaticJsonDocument<256> doc;
    
    doc["device_id"] = deviceId;
    doc["status"] = "online";
    doc["firmware_version"] = FIRMWARE_VERSION;
    doc["wifi_rssi"] = WiFi.RSSI();
    doc["free_heap"] = ESP.getFreeHeap();
    doc["uptime"] = millis() / 1000;
    
    // Irrigation zone status
    JsonArray zones = doc.createNestedArray("irrigation_zones");
    for (int i = 0; i < NUM_IRRIGATION_ZONES; i++) {
        JsonObject zone = zones.createNestedObject();
        zone["zone"] = i + 1;
        zone["active"] = isZoneActive(i + 1);
        zone["runtime"] = getZoneRuntime(i + 1) / 1000;
    }
    
    char buffer[256];
    serializeJson(doc, buffer);
    
    String topic = String(MQTT_TOPIC_DEVICE_STATUS) + "/" + deviceId;
    mqttClient.publish(topic.c_str(), buffer);
}

// ============================================
// Utility Functions
// ============================================
String generateDeviceId() {
    uint64_t chipId = ESP.getEfuseMac();
    char id[13];
    snprintf(id, 13, "%04X%08X", (uint16_t)(chipId >> 32), (uint32_t)chipId);
    return String(id);
}

float calculateAverage(float* buffer, int size) {
    float sum = 0;
    int count = 0;
    
    for (int i = 0; i < size; i++) {
        if (buffer[i] > 0) {
            sum += buffer[i];
            count++;
        }
    }
    
    return count > 0 ? sum / count : 0;
}

void updateStatusLEDs() {
    // Blink status LED to show system is running
    static unsigned long lastBlink = 0;
    if (millis() - lastBlink >= 1000) {
        lastBlink = millis();
        digitalWrite(LED_STATUS_PIN, !digitalRead(LED_STATUS_PIN));
    }
    
    // WiFi LED
    digitalWrite(LED_WIFI_PIN, wifiConnected ? HIGH : LOW);
    
    // MQTT LED
    digitalWrite(LED_MQTT_PIN, mqttConnected ? HIGH : LOW);
}
