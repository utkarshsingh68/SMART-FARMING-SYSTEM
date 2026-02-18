"""
Sensor Data Models - ESP32 Sensor Readings
"""

from pydantic import BaseModel, Field, field_validator
from typing import Optional, List
from datetime import datetime
from enum import Enum


class SensorType(str, Enum):
    SOIL_MOISTURE = "soil_moisture"
    NPK = "npk"
    PH = "ph"
    TEMPERATURE = "temperature"
    HUMIDITY = "humidity"
    LIGHT = "light"
    RAINFALL = "rainfall"


class SensorReading(BaseModel):
    """Individual sensor reading from ESP32"""
    device_id: str
    field_id: str = "default"
    
    # Soil sensors
    soil_moisture: Optional[float] = Field(None, ge=0, le=100, description="Soil moisture percentage")
    nitrogen: Optional[float] = Field(None, ge=0, description="Nitrogen (N) level in mg/kg")
    phosphorus: Optional[float] = Field(None, ge=0, description="Phosphorus (P) level in mg/kg")
    potassium: Optional[float] = Field(None, ge=0, description="Potassium (K) level in mg/kg")
    ph: Optional[float] = Field(None, ge=0, le=14, description="Soil pH level")
    
    # Environmental sensors
    temperature: Optional[float] = Field(None, ge=-40, le=85, description="Temperature in Celsius")
    humidity: Optional[float] = Field(None, ge=0, le=100, description="Relative humidity percentage")
    light_intensity: Optional[float] = Field(None, ge=0, description="Light intensity in lux")
    rainfall: Optional[float] = Field(None, ge=0, description="Rainfall in mm")
    
    # Metadata
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    battery_level: Optional[float] = Field(None, ge=0, le=100)
    signal_strength: Optional[int] = Field(None, ge=-100, le=0)
    
    @field_validator('soil_moisture', 'humidity', mode='before')
    @classmethod
    def validate_percentage(cls, v):
        if v is not None and (v < 0 or v > 100):
            raise ValueError('Percentage must be between 0 and 100')
        return v


class SensorDataBatch(BaseModel):
    """Batch of sensor readings"""
    readings: List[SensorReading]


class SensorDataResponse(BaseModel):
    """Sensor data response with statistics"""
    device_id: str
    field_id: str
    latest_reading: SensorReading
    average_24h: Optional[dict] = None
    min_24h: Optional[dict] = None
    max_24h: Optional[dict] = None


class SensorAlert(BaseModel):
    """Sensor alert notification"""
    alert_id: str
    device_id: str
    field_id: str
    sensor_type: SensorType
    alert_type: str  # "low", "high", "critical"
    current_value: float
    threshold_value: float
    message: str
    timestamp: datetime
    acknowledged: bool = False


class SensorThreshold(BaseModel):
    """Sensor threshold configuration"""
    sensor_type: SensorType
    field_id: str
    min_value: Optional[float] = None
    max_value: Optional[float] = None
    critical_min: Optional[float] = None
    critical_max: Optional[float] = None


class AggregatedSensorData(BaseModel):
    """Aggregated sensor data for analytics"""
    field_id: str
    period: str  # "hourly", "daily", "weekly", "monthly"
    start_time: datetime
    end_time: datetime
    
    avg_soil_moisture: Optional[float] = None
    avg_temperature: Optional[float] = None
    avg_humidity: Optional[float] = None
    avg_ph: Optional[float] = None
    avg_nitrogen: Optional[float] = None
    avg_phosphorus: Optional[float] = None
    avg_potassium: Optional[float] = None
    
    total_rainfall: Optional[float] = None
    reading_count: int = 0
