"""
Irrigation Models - Irrigation Control and Logging
"""

from pydantic import BaseModel, Field
from typing import Optional, List, Dict
from datetime import datetime
from enum import Enum


class IrrigationAction(str, Enum):
    START = "start"
    STOP = "stop"
    SCHEDULE = "schedule"
    CANCEL = "cancel"


class IrrigationSource(str, Enum):
    AUTOMATIC = "automatic"
    MANUAL = "manual"
    SCHEDULED = "scheduled"
    EMERGENCY = "emergency"


class IrrigationStatus(str, Enum):
    IDLE = "idle"
    RUNNING = "running"
    SCHEDULED = "scheduled"
    ERROR = "error"
    MAINTENANCE = "maintenance"


class IrrigationCommand(BaseModel):
    """Command to control irrigation"""
    device_id: str
    zone: int = Field(default=1, ge=1, le=8)
    action: IrrigationAction
    duration_minutes: int = Field(default=30, ge=1, le=480)
    source: IrrigationSource = IrrigationSource.MANUAL
    scheduled_time: Optional[datetime] = None
    notes: Optional[str] = None


class IrrigationLog(BaseModel):
    """Irrigation activity log"""
    id: str = Field(..., alias="_id")
    device_id: str
    field_id: str
    zone: int
    
    action: IrrigationAction
    source: IrrigationSource
    
    start_time: datetime
    end_time: Optional[datetime] = None
    duration_minutes: Optional[int] = None
    
    water_volume_liters: Optional[float] = None
    soil_moisture_before: Optional[float] = None
    soil_moisture_after: Optional[float] = None
    
    triggered_by: Optional[str] = None  # prediction_id, user_id, or schedule_id
    
    success: bool = True
    error_message: Optional[str] = None
    
    created_at: datetime = Field(default_factory=datetime.utcnow)
    
    class Config:
        populate_by_name = True


class IrrigationSchedule(BaseModel):
    """Scheduled irrigation"""
    id: str = Field(..., alias="_id")
    device_id: str
    field_id: str
    zone: int
    
    name: str
    is_active: bool = True
    
    # Schedule configuration
    schedule_type: str  # "daily", "interval", "specific_days"
    time_of_day: str  # "06:00"
    days_of_week: Optional[List[int]] = None  # [0, 2, 4] for Mon, Wed, Fri
    interval_hours: Optional[int] = None
    
    duration_minutes: int = 30
    
    # Conditions
    skip_if_rain_forecast: bool = True
    skip_if_soil_wet: bool = True
    soil_moisture_threshold: float = 60.0
    
    created_by: str
    created_at: datetime
    updated_at: Optional[datetime] = None
    
    class Config:
        populate_by_name = True


class IrrigationScheduleCreate(BaseModel):
    """Create irrigation schedule"""
    device_id: str
    field_id: str
    zone: int = 1
    name: str
    schedule_type: str
    time_of_day: str
    days_of_week: Optional[List[int]] = None
    interval_hours: Optional[int] = None
    duration_minutes: int = 30
    skip_if_rain_forecast: bool = True
    skip_if_soil_wet: bool = True
    soil_moisture_threshold: float = 60.0


class IrrigationZoneStatus(BaseModel):
    """Current status of irrigation zone"""
    device_id: str
    zone: int
    status: IrrigationStatus
    
    is_valve_open: bool = False
    current_session_start: Optional[datetime] = None
    current_session_duration: Optional[int] = None
    
    flow_rate_lpm: Optional[float] = None  # liters per minute
    pressure_kpa: Optional[float] = None
    
    last_irrigation: Optional[datetime] = None
    next_scheduled: Optional[datetime] = None
    
    total_water_today_liters: float = 0
    total_runtime_today_minutes: int = 0


class IrrigationStats(BaseModel):
    """Irrigation statistics"""
    field_id: str
    period: str  # "daily", "weekly", "monthly"
    
    total_water_liters: float
    total_runtime_minutes: int
    irrigation_count: int
    
    average_duration_minutes: float
    average_water_per_session: float
    
    efficiency_score: Optional[float] = None
    water_saved_vs_baseline: Optional[float] = None
    
    by_zone: Dict[int, Dict[str, float]]
    by_source: Dict[str, int]
    
    period_start: datetime
    period_end: datetime
