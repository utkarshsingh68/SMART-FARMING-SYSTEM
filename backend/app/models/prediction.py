"""
Prediction Models - ML Model Outputs
"""

from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime
from enum import Enum


class PredictionType(str, Enum):
    IRRIGATION = "irrigation"
    CROP_RECOMMENDATION = "crop_recommendation"
    FERTILIZER = "fertilizer"
    SOIL_HEALTH = "soil_health"
    YIELD = "yield"
    DISEASE = "disease"


class ConfidenceLevel(str, Enum):
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class IrrigationPrediction(BaseModel):
    """Irrigation timing prediction"""
    field_id: str
    device_id: Optional[str] = None
    irrigation_needed: bool
    confidence: float = Field(..., ge=0, le=1)
    confidence_level: ConfidenceLevel
    
    recommended_duration_minutes: int = 30
    recommended_zone: int = 1
    optimal_time: Optional[datetime] = None
    
    soil_moisture_current: float
    soil_moisture_threshold: float
    evapotranspiration_rate: Optional[float] = None
    
    factors: Dict[str, float] = Field(default_factory=dict)
    explanation: str
    
    timestamp: datetime = Field(default_factory=datetime.utcnow)


class CropRecommendation(BaseModel):
    """Crop recommendation based on soil and climate"""
    field_id: str
    recommended_crops: List[Dict[str, Any]]  # [{"crop": "wheat", "suitability": 0.95, "yield_estimate": 4.5}]
    
    soil_conditions: Dict[str, float]
    climate_conditions: Dict[str, float]
    
    season: str
    confidence: float
    
    notes: Optional[str] = None
    timestamp: datetime = Field(default_factory=datetime.utcnow)


class FertilizerRecommendation(BaseModel):
    """Fertilizer recommendation based on NPK levels"""
    field_id: str
    crop_type: Optional[str] = None
    
    current_npk: Dict[str, float]  # {"N": 50, "P": 30, "K": 40}
    optimal_npk: Dict[str, float]
    deficiency: Dict[str, float]
    
    recommendations: List[Dict[str, Any]]  # [{"fertilizer": "Urea", "amount_kg_per_hectare": 50}]
    
    application_schedule: Optional[List[Dict]] = None
    total_cost_estimate: Optional[float] = None
    
    timestamp: datetime = Field(default_factory=datetime.utcnow)


class SoilHealthScore(BaseModel):
    """Overall soil health assessment"""
    field_id: str
    overall_score: float = Field(..., ge=0, le=100)
    health_status: str  # "excellent", "good", "fair", "poor", "critical"
    
    component_scores: Dict[str, float]  # {"ph": 85, "npk": 70, "moisture": 90, "organic_matter": 65}
    
    issues_detected: List[str]
    recommendations: List[str]
    
    trend: str  # "improving", "stable", "declining"
    historical_comparison: Optional[Dict] = None
    
    timestamp: datetime = Field(default_factory=datetime.utcnow)


class YieldPrediction(BaseModel):
    """Crop yield prediction using LSTM model"""
    field_id: str
    crop_type: str
    
    predicted_yield: float  # tons per hectare
    yield_range: Dict[str, float]  # {"min": 3.5, "max": 4.8}
    confidence: float
    
    factors_impact: Dict[str, float]  # Impact of each factor on yield
    optimal_conditions: Dict[str, Any]
    
    comparison_regional_average: Optional[float] = None
    comparison_historical: Optional[float] = None
    
    forecast_date: datetime
    timestamp: datetime = Field(default_factory=datetime.utcnow)


class Prediction(BaseModel):
    """Generic prediction record"""
    id: str = Field(..., alias="_id")
    prediction_type: PredictionType
    field_id: str
    device_id: Optional[str] = None
    
    result: Dict[str, Any]
    confidence: float
    model_version: str
    
    input_data: Dict[str, Any]
    
    is_actioned: bool = False
    action_taken: Optional[str] = None
    action_timestamp: Optional[datetime] = None
    
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    
    class Config:
        populate_by_name = True


class PredictionRequest(BaseModel):
    """Request for prediction"""
    field_id: str
    prediction_type: PredictionType
    include_explanation: bool = True
    force_refresh: bool = False
