/**
 * Sensor Manager Implementation
 * Handles all sensor readings and calibration
 */

#include <Arduino.h>
#include <DHT.h>
#include "config.h"
#include "sensors.h"

// External DHT object from main
extern DHT dht;

// NPK Sensor communication via RS485
HardwareSerial npkSerial(2);

// Calibration values (can be adjusted via EEPROM)
static float phCalibrationOffset = PH_OFFSET;
static float phCalibrationSlope = PH_SLOPE;

// ============================================
// Initialization
// ============================================
void initSensors() {
    // Initialize ADC
    analogReadResolution(12);  // 12-bit resolution
    analogSetAttenuation(ADC_11db);  // Full range 0-3.3V
    
    // Initialize analog sensor pins
    pinMode(SOIL_MOISTURE_PIN, INPUT);
    pinMode(PH_SENSOR_PIN, INPUT);
    pinMode(LIGHT_SENSOR_PIN, INPUT);
    pinMode(RAIN_SENSOR_PIN, INPUT);
    pinMode(RAIN_DIGITAL_PIN, INPUT);
    
    // Initialize RS485 for NPK sensor
    npkSerial.begin(9600, SERIAL_8N1, NPK_RX_PIN, NPK_TX_PIN);
    pinMode(NPK_DE_RE_PIN, OUTPUT);
    digitalWrite(NPK_DE_RE_PIN, LOW);  // Receive mode
    
    DEBUG_PRINTLN("Sensors initialized");
}

// ============================================
// Read All Sensors
// ============================================
SensorData readAllSensors() {
    SensorData data;
    
    // Read soil moisture
    data.soilMoisture = readSoilMoisture();
    
    // Read temperature and humidity from DHT22
    data.temperature = readTemperature();
    data.humidity = readHumidity();
    
    // Read pH
    data.ph = readPH();
    
    // Read NPK values
    data.isValid = readNPK(data.nitrogen, data.phosphorus, data.potassium);
    
    // Read light intensity
    data.lightIntensity = readLightIntensity();
    
    // Read rainfall
    data.rainfall = readRainfall();
    
    // Timestamp
    data.timestamp = millis();
    
    return data;
}

// ============================================
// Individual Sensor Readings
// ============================================
float readSoilMoisture() {
    // Take multiple readings and average
    long sum = 0;
    const int samples = 10;
    
    for (int i = 0; i < samples; i++) {
        sum += analogRead(SOIL_MOISTURE_PIN);
        delay(10);
    }
    
    int rawValue = sum / samples;
    
    // Convert to percentage (inverted - lower value = more moisture)
    float moisture = map(rawValue, SOIL_MOISTURE_AIR_VALUE, SOIL_MOISTURE_WATER_VALUE, 0, 100);
    
    // Constrain to valid range
    moisture = constrain(moisture, 0, 100);
    
    return moisture;
}

float readTemperature() {
    float temp = dht.readTemperature();
    
    // Validate reading
    if (isnan(temp)) {
        DEBUG_PRINTLN("DHT temperature read failed!");
        return -999;  // Error value
    }
    
    return temp;
}

float readHumidity() {
    float humidity = dht.readHumidity();
    
    // Validate reading
    if (isnan(humidity)) {
        DEBUG_PRINTLN("DHT humidity read failed!");
        return -999;  // Error value
    }
    
    return humidity;
}

float readPH() {
    // Take multiple readings and average
    long sum = 0;
    const int samples = 20;
    
    for (int i = 0; i < samples; i++) {
        sum += analogRead(PH_SENSOR_PIN);
        delay(10);
    }
    
    float avgValue = (float)sum / samples;
    
    // Convert ADC value to voltage (3.3V reference, 12-bit ADC)
    float voltage = avgValue * 3.3 / 4095.0;
    
    // Convert voltage to pH
    // pH = 7 + ((neutralVoltage - voltage) / slope)
    float ph = 7.0 + ((PH_NEUTRAL_VOLTAGE - voltage) / 0.18);
    
    // Apply calibration
    ph = (ph * phCalibrationSlope) + phCalibrationOffset;
    
    // Constrain to valid pH range
    ph = constrain(ph, 0, 14);
    
    return ph;
}

float readLightIntensity() {
    // Read LDR analog value
    int rawValue = analogRead(LIGHT_SENSOR_PIN);
    
    // Convert to lux (approximate conversion for typical LDR)
    // This should be calibrated for your specific sensor
    float lux = map(rawValue, 0, 4095, 0, 100000);
    
    return lux;
}

float readRainfall() {
    // Read analog rain sensor
    int rawValue = analogRead(RAIN_SENSOR_PIN);
    
    // Convert to mm (this is a relative value)
    // Actual rainfall measurement requires a tipping bucket rain gauge
    float rainfall = map(rawValue, 4095, 0, 0, 100) / 10.0;
    
    // Check digital output for rain detection
    bool isRaining = digitalRead(RAIN_DIGITAL_PIN) == LOW;
    
    if (!isRaining) {
        rainfall = 0;
    }
    
    return rainfall;
}

// ============================================
// NPK Sensor Reading (RS485 Modbus)
// ============================================
bool readNPK(float &nitrogen, float &phosphorus, float &potassium) {
    // Modbus RTU request frame for NPK sensor
    // Address: 0x01, Function: 0x03 (Read Holding Registers)
    // Starting Register: 0x001E (30), Number of Registers: 0x0003
    
    byte request[] = {0x01, 0x03, 0x00, 0x1E, 0x00, 0x03, 0xE4, 0x0C};
    byte response[11];
    
    // Set RS485 to transmit mode
    digitalWrite(NPK_DE_RE_PIN, HIGH);
    delay(1);
    
    // Send request
    npkSerial.write(request, sizeof(request));
    npkSerial.flush();
    
    // Set RS485 to receive mode
    digitalWrite(NPK_DE_RE_PIN, LOW);
    delay(10);
    
    // Read response with timeout
    unsigned long startTime = millis();
    int bytesRead = 0;
    
    while (bytesRead < 11 && millis() - startTime < 1000) {
        if (npkSerial.available()) {
            response[bytesRead++] = npkSerial.read();
        }
    }
    
    // Validate response
    if (bytesRead >= 9 && response[0] == 0x01 && response[1] == 0x03) {
        // Parse NPK values (16-bit values in mg/kg)
        nitrogen = (response[3] << 8) | response[4];
        phosphorus = (response[5] << 8) | response[6];
        potassium = (response[7] << 8) | response[8];
        
        DEBUG_PRINTF("NPK Raw: N=%d, P=%d, K=%d mg/kg\n", 
            (int)nitrogen, (int)phosphorus, (int)potassium);
        
        return true;
    }
    
    // If sensor not available, simulate values for testing
    DEBUG_PRINTLN("NPK sensor not responding, using simulated values");
    nitrogen = random(30, 80);
    phosphorus = random(20, 60);
    potassium = random(30, 70);
    
    return false;
}

// ============================================
// Sensor Calibration
// ============================================
void calibrateSensors() {
    DEBUG_PRINTLN("Starting sensor calibration...");
    
    // pH Calibration
    // This should be done with buffer solutions
    DEBUG_PRINTLN("pH Calibration:");
    DEBUG_PRINTLN("1. Place sensor in pH 7 buffer");
    DEBUG_PRINTLN("2. Wait for stable reading");
    
    // In a real implementation, you would:
    // 1. Take readings in pH 4, 7, and 10 buffer solutions
    // 2. Calculate offset and slope
    // 3. Store in EEPROM
    
    // For now, just read current value
    float currentPH = readPH();
    DEBUG_PRINTF("Current pH reading: %.2f\n", currentPH);
    
    // Soil moisture calibration
    DEBUG_PRINTLN("\nSoil Moisture Calibration:");
    DEBUG_PRINTLN("Current air value (should be high):");
    
    int airValue = 0;
    for (int i = 0; i < 10; i++) {
        airValue += analogRead(SOIL_MOISTURE_PIN);
        delay(100);
    }
    airValue /= 10;
    DEBUG_PRINTF("Air value: %d\n", airValue);
    
    DEBUG_PRINTLN("Calibration complete!");
}
