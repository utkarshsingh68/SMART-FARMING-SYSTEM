/**
 * Irrigation Controller Header
 * Manages irrigation zones and relay control
 */

#ifndef IRRIGATION_H
#define IRRIGATION_H

#include <Arduino.h>

// Irrigation zone status
struct IrrigationZone {
    int zoneNumber;
    bool isActive;
    unsigned long startTime;
    unsigned long duration;
    bool isManual;
};

// Irrigation command structure
struct IrrigationCommand {
    int zone;
    bool turnOn;
    unsigned long durationMs;
    bool isManual;
};

// Function declarations
void initIrrigation();
void updateIrrigation();
void startIrrigation(int zone, unsigned long durationMs, bool isManual = false);
void stopIrrigation(int zone);
void stopAllIrrigation();
bool isZoneActive(int zone);
unsigned long getZoneRuntime(int zone);
void processIrrigationCommand(const char* payload);
void checkLocalIrrigationTrigger(float soilMoisture);

#endif // IRRIGATION_H
