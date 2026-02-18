"""
Device Models - ESP32 Device Management
"""

from pydantic import BaseModel, Field
from typing import Optional, List, Dict
from datetime import datetime
from enum import Enum


class DeviceType(str, Enum):
    SENSOR_NODE = "sensor_node"
    IRRIGATION_CONTROLLER = "irrigation_controller"
    WEATHER_STATION = "weather_station"
    GATEWAY = "gateway"


class DeviceStatus(str, Enum):
    ONLINE = "online"
    OFFLINE = "offline"
    MAINTENANCE = "maintenance"
    ERROR = "error"


class DeviceBase(BaseModel):
    """Base device model"""
    device_id: str = Field(..., description="Unique device identifier")
    name: str = Field(..., min_length=1, max_length=100)
    device_type: DeviceType
    field_id: str
    location: Optional[Dict[str, float]] = None  # {"lat": 0.0, "lng": 0.0}
    description: Optional[str] = None


class DeviceCreate(DeviceBase):
    """Device creation model"""
    api_key: Optional[str] = None


class DeviceUpdate(BaseModel):
    """Device update model"""
    name: Optional[str] = None
    field_id: Optional[str] = None
    location: Optional[Dict[str, float]] = None
    description: Optional[str] = None
    is_active: Optional[bool] = None


class Device(DeviceBase):
    """Device response model"""
    id: str = Field(..., alias="_id")
    status: DeviceStatus = DeviceStatus.OFFLINE
    is_active: bool = True
    firmware_version: Optional[str] = None
    battery_level: Optional[float] = None
    signal_strength: Optional[int] = None
    last_seen: Optional[datetime] = None
    created_at: datetime
    updated_at: Optional[datetime] = None
    
    class Config:
        populate_by_name = True


class DeviceConfig(BaseModel):
    """Device configuration"""
    device_id: str
    sampling_interval: int = Field(default=300, description="Sampling interval in seconds")
    transmission_interval: int = Field(default=300, description="Data transmission interval in seconds")
    power_mode: str = Field(default="normal", description="Power mode: normal, low_power, sleep")
    sensors_enabled: List[str] = Field(default_factory=list)
    irrigation_zones: List[int] = Field(default_factory=lambda: [1])
    
    # Thresholds for local decision making
    local_irrigation_threshold: Optional[float] = None
    low_battery_threshold: float = 20.0


class DeviceCommand(BaseModel):
    """Command to send to device"""
    device_id: str
    command: str  # "restart", "update_config", "calibrate", "test"
    parameters: Optional[Dict] = None
    timestamp: datetime = Field(default_factory=datetime.utcnow)


class DeviceTelemetry(BaseModel):
    """Device telemetry data"""
    device_id: str
    uptime_seconds: int
    heap_free: int
    wifi_rssi: int
    cpu_temperature: Optional[float] = None
    error_count: int = 0
    reboot_count: int = 0
    timestamp: datetime


class Field(BaseModel):
    """Farm field model"""
    id: str = Field(..., alias="_id")
    name: str
    user_id: str
    area_hectares: Optional[float] = None
    crop_type: Optional[str] = None
    planting_date: Optional[datetime] = None
    soil_type: Optional[str] = None
    location: Optional[Dict[str, float]] = None
    devices: List[str] = Field(default_factory=list)
    created_at: datetime
    
    class Config:
        populate_by_name = True


class FieldCreate(BaseModel):
    """Field creation model"""
    name: str
    area_hectares: Optional[float] = None
    crop_type: Optional[str] = None
    planting_date: Optional[datetime] = None
    soil_type: Optional[str] = None
    location: Optional[Dict[str, float]] = None
