/**
 * Sensor Manager Header
 * Handles all sensor readings and calibration
 */

#ifndef SENSORS_H
#define SENSORS_H

#include <Arduino.h>

// Sensor data structure
struct SensorData {
    float soilMoisture;
    float temperature;
    float humidity;
    float nitrogen;
    float phosphorus;
    float potassium;
    float ph;
    float lightIntensity;
    float rainfall;
    bool isValid;
    unsigned long timestamp;
};

// Function declarations
void initSensors();
SensorData readAllSensors();
float readSoilMoisture();
float readTemperature();
float readHumidity();
float readPH();
float readLightIntensity();
float readRainfall();
bool readNPK(float &nitrogen, float &phosphorus, float &potassium);
void calibrateSensors();

#endif // SENSORS_H
