/**
 * Irrigation Controller Implementation
 * Manages irrigation zones and relay control
 */

#include <Arduino.h>
#include <ArduinoJson.h>
#include "config.h"
#include "irrigation.h"

// Irrigation zone states
static IrrigationZone zones[NUM_IRRIGATION_ZONES];

// Irrigation history for local decision making
static float lastMoistureReading = 100;
static unsigned long lastIrrigationTime = 0;
static const unsigned long MIN_IRRIGATION_INTERVAL = 1800000;  // 30 minutes

// ============================================
// Initialization
// ============================================
void initIrrigation() {
    // Initialize relay pins
    for (int i = 0; i < NUM_IRRIGATION_ZONES; i++) {
        pinMode(RELAY_PINS[i], OUTPUT);
        digitalWrite(RELAY_PINS[i], RELAY_OFF);  // Start with all relays off
        
        // Initialize zone state
        zones[i].zoneNumber = i + 1;
        zones[i].isActive = false;
        zones[i].startTime = 0;
        zones[i].duration = 0;
        zones[i].isManual = false;
    }
    
    DEBUG_PRINTLN("Irrigation system initialized - all zones OFF");
}

// ============================================
// Update Loop
// ============================================
void updateIrrigation() {
    unsigned long currentTime = millis();
    
    // Check each zone for timeout
    for (int i = 0; i < NUM_IRRIGATION_ZONES; i++) {
        if (zones[i].isActive) {
            unsigned long runtime = currentTime - zones[i].startTime;
            
            // Check if duration exceeded
            if (runtime >= zones[i].duration) {
                DEBUG_PRINTF("Zone %d: Duration completed, stopping\n", i + 1);
                stopIrrigation(i + 1);
            }
            
            // Safety check - max runtime
            if (runtime >= MAX_IRRIGATION_DURATION) {
                DEBUG_PRINTF("Zone %d: Max duration exceeded, emergency stop\n", i + 1);
                stopIrrigation(i + 1);
            }
        }
    }
}

// ============================================
// Irrigation Control
// ============================================
void startIrrigation(int zone, unsigned long durationMs, bool isManual) {
    if (zone < 1 || zone > NUM_IRRIGATION_ZONES) {
        DEBUG_PRINTF("Invalid zone number: %d\n", zone);
        return;
    }
    
    int index = zone - 1;
    
    // Check if already active
    if (zones[index].isActive) {
        DEBUG_PRINTF("Zone %d already active\n", zone);
        return;
    }
    
    // Limit duration to max
    if (durationMs > MAX_IRRIGATION_DURATION) {
        durationMs = MAX_IRRIGATION_DURATION;
        DEBUG_PRINTF("Duration limited to max: %lu ms\n", durationMs);
    }
    
    // Activate relay
    digitalWrite(RELAY_PINS[index], RELAY_ON);
    
    // Update state
    zones[index].isActive = true;
    zones[index].startTime = millis();
    zones[index].duration = durationMs;
    zones[index].isManual = isManual;
    
    lastIrrigationTime = millis();
    
    DEBUG_PRINTF("Zone %d: Started irrigation for %lu minutes (%s)\n", 
        zone, durationMs / 60000, isManual ? "manual" : "automatic");
}

void stopIrrigation(int zone) {
    if (zone < 1 || zone > NUM_IRRIGATION_ZONES) {
        DEBUG_PRINTF("Invalid zone number: %d\n", zone);
        return;
    }
    
    int index = zone - 1;
    
    // Deactivate relay
    digitalWrite(RELAY_PINS[index], RELAY_OFF);
    
    // Calculate runtime
    unsigned long runtime = 0;
    if (zones[index].isActive) {
        runtime = millis() - zones[index].startTime;
    }
    
    // Update state
    zones[index].isActive = false;
    zones[index].startTime = 0;
    zones[index].duration = 0;
    
    DEBUG_PRINTF("Zone %d: Stopped irrigation (ran for %lu seconds)\n", 
        zone, runtime / 1000);
}

void stopAllIrrigation() {
    DEBUG_PRINTLN("Stopping all irrigation zones");
    
    for (int i = 1; i <= NUM_IRRIGATION_ZONES; i++) {
        stopIrrigation(i);
    }
}

// ============================================
// Status Functions
// ============================================
bool isZoneActive(int zone) {
    if (zone < 1 || zone > NUM_IRRIGATION_ZONES) {
        return false;
    }
    return zones[zone - 1].isActive;
}

unsigned long getZoneRuntime(int zone) {
    if (zone < 1 || zone > NUM_IRRIGATION_ZONES) {
        return 0;
    }
    
    int index = zone - 1;
    
    if (!zones[index].isActive) {
        return 0;
    }
    
    return millis() - zones[index].startTime;
}

// ============================================
// Command Processing
// ============================================
void processIrrigationCommand(const char* payload) {
    StaticJsonDocument<256> doc;
    DeserializationError error = deserializeJson(doc, payload);
    
    if (error) {
        DEBUG_PRINT("JSON parsing failed: ");
        DEBUG_PRINTLN(error.c_str());
        return;
    }
    
    // Extract command parameters
    const char* action = doc["action"];
    int zone = doc["zone"] | 1;
    int durationMinutes = doc["duration_minutes"] | 30;
    
    DEBUG_PRINTF("Irrigation command: action=%s, zone=%d, duration=%d min\n",
        action, zone, durationMinutes);
    
    if (strcmp(action, "irrigate") == 0 || strcmp(action, "start") == 0) {
        // Convert minutes to milliseconds
        unsigned long durationMs = (unsigned long)durationMinutes * 60 * 1000;
        startIrrigation(zone, durationMs, false);  // false = automatic
    } else if (strcmp(action, "stop") == 0) {
        if (zone == 0) {
            stopAllIrrigation();
        } else {
            stopIrrigation(zone);
        }
    } else {
        DEBUG_PRINTF("Unknown action: %s\n", action);
    }
}

// ============================================
// Local Decision Making
// ============================================
void checkLocalIrrigationTrigger(float soilMoisture) {
    unsigned long currentTime = millis();
    
    // Don't trigger if any zone is already active
    for (int i = 0; i < NUM_IRRIGATION_ZONES; i++) {
        if (zones[i].isActive) {
            return;
        }
    }
    
    // Don't trigger if recently irrigated
    if (currentTime - lastIrrigationTime < MIN_IRRIGATION_INTERVAL) {
        return;
    }
    
    // Check moisture threshold
    if (soilMoisture < SOIL_MOISTURE_LOW_THRESHOLD) {
        DEBUG_PRINTF("Local trigger: Soil moisture %.1f%% below threshold %.1f%%\n",
            soilMoisture, SOIL_MOISTURE_LOW_THRESHOLD);
        
        // Calculate duration based on how dry the soil is
        // More dry = longer duration
        float dryness = SOIL_MOISTURE_LOW_THRESHOLD - soilMoisture;
        unsigned long duration = (unsigned long)(15 + (dryness / 10) * 15) * 60 * 1000;  // 15-45 minutes
        
        // Limit duration
        if (duration > MAX_IRRIGATION_DURATION) {
            duration = MAX_IRRIGATION_DURATION;
        }
        
        // Start irrigation on zone 1
        startIrrigation(1, duration, false);
    }
    
    // Stop if soil is wet enough
    for (int i = 0; i < NUM_IRRIGATION_ZONES; i++) {
        if (zones[i].isActive && !zones[i].isManual) {
            if (soilMoisture >= SOIL_MOISTURE_HIGH_THRESHOLD) {
                DEBUG_PRINTF("Local trigger: Soil moisture %.1f%% above threshold, stopping zone %d\n",
                    soilMoisture, i + 1);
                stopIrrigation(i + 1);
            }
        }
    }
    
    lastMoistureReading = soilMoisture;
}
