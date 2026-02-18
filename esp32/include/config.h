/**
 * Smart Precision Farming System - ESP32 Configuration
 * Configuration header file for sensor nodes
 */

#ifndef CONFIG_H
#define CONFIG_H

// ============================================
// WiFi Configuration
// ============================================
#define WIFI_SSID "YOUR_WIFI_SSID"
#define WIFI_PASSWORD "YOUR_WIFI_PASSWORD"
#define WIFI_CONNECT_TIMEOUT 30000  // 30 seconds
#define WIFI_RECONNECT_INTERVAL 5000  // 5 seconds

// ============================================
// MQTT Configuration
// ============================================
#define MQTT_BROKER "your-mqtt-broker.com"
#define MQTT_PORT 1883
#define MQTT_USERNAME "mqtt_user"
#define MQTT_PASSWORD "mqtt_password"
#define MQTT_CLIENT_ID_PREFIX "esp32_farm_"
#define MQTT_RECONNECT_INTERVAL 5000  // 5 seconds

// MQTT Topics
#define MQTT_TOPIC_SENSOR_DATA "farm/sensors/data"
#define MQTT_TOPIC_IRRIGATION_CONTROL "farm/irrigation/control"
#define MQTT_TOPIC_DEVICE_STATUS "farm/devices/status"
#define MQTT_TOPIC_COMMANDS "farm/devices/commands"

// ============================================
// Device Configuration
// ============================================
#define DEVICE_ID "ESP32_NODE_001"
#define FIELD_ID "field_001"
#define FIRMWARE_VERSION "1.0.0"

// ============================================
// Sensor Pin Definitions
// ============================================
// DHT22 Temperature & Humidity Sensor
#define DHT_PIN 4
#define DHT_TYPE DHT22

// Soil Moisture Sensor (Capacitive)
#define SOIL_MOISTURE_PIN 34  // ADC1_CH6

// NPK Sensor (RS485 via UART)
#define NPK_RX_PIN 16
#define NPK_TX_PIN 17
#define NPK_DE_RE_PIN 5  // Direction control

// pH Sensor (Analog)
#define PH_SENSOR_PIN 35  // ADC1_CH7

// Light Sensor (LDR or BH1750)
#define LIGHT_SENSOR_PIN 32  // ADC1_CH4

// Rain Sensor
#define RAIN_SENSOR_PIN 33  // ADC1_CH5
#define RAIN_DIGITAL_PIN 25  // Digital output

// ============================================
// Relay/Irrigation Control Pins
// ============================================
#define RELAY_ZONE_1 26
#define RELAY_ZONE_2 27
#define RELAY_ZONE_3 14
#define RELAY_ZONE_4 12

#define NUM_IRRIGATION_ZONES 4
const int RELAY_PINS[NUM_IRRIGATION_ZONES] = {RELAY_ZONE_1, RELAY_ZONE_2, RELAY_ZONE_3, RELAY_ZONE_4};

// Relay active state (LOW for most relay modules)
#define RELAY_ON LOW
#define RELAY_OFF HIGH

// ============================================
// Status LED
// ============================================
#define LED_STATUS_PIN 2  // Built-in LED
#define LED_WIFI_PIN 13
#define LED_MQTT_PIN 15

// ============================================
// Timing Configuration
// ============================================
// Sensor reading interval (milliseconds)
#define SENSOR_READ_INTERVAL 60000  // 1 minute

// Data transmission interval
#define DATA_SEND_INTERVAL 300000  // 5 minutes

// Status report interval
#define STATUS_REPORT_INTERVAL 60000  // 1 minute

// Watchdog timeout
#define WATCHDOG_TIMEOUT 120000  // 2 minutes

// ============================================
// Sensor Calibration Values
// ============================================
// Soil Moisture
#define SOIL_MOISTURE_AIR_VALUE 3500  // Value in dry air
#define SOIL_MOISTURE_WATER_VALUE 1500  // Value in water

// pH Sensor calibration (adjust based on your sensor)
#define PH_OFFSET 0.0
#define PH_SLOPE 1.0
#define PH_NEUTRAL_VOLTAGE 1.5  // Voltage at pH 7

// ============================================
// Irrigation Thresholds (Local Decision Making)
// ============================================
#define LOCAL_IRRIGATION_ENABLED true
#define SOIL_MOISTURE_LOW_THRESHOLD 30.0  // Start irrigation
#define SOIL_MOISTURE_HIGH_THRESHOLD 70.0  // Stop irrigation
#define MAX_IRRIGATION_DURATION 1800000  // 30 minutes max

// ============================================
// Power Management
// ============================================
#define ENABLE_DEEP_SLEEP false
#define DEEP_SLEEP_DURATION 300  // seconds
#define LOW_BATTERY_THRESHOLD 20  // percent

// ============================================
// Debug Options
// ============================================
#define DEBUG_ENABLED true
#define SERIAL_BAUD_RATE 115200

#if DEBUG_ENABLED
  #define DEBUG_PRINT(x) Serial.print(x)
  #define DEBUG_PRINTLN(x) Serial.println(x)
  #define DEBUG_PRINTF(...) Serial.printf(__VA_ARGS__)
#else
  #define DEBUG_PRINT(x)
  #define DEBUG_PRINTLN(x)
  #define DEBUG_PRINTF(...)
#endif

#endif // CONFIG_H
