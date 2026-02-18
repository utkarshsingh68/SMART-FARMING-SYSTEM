"""
ML Predictions API Endpoints
Irrigation, crop, fertilizer, and soil health predictions
"""

from fastapi import APIRouter, Depends, HTTPException, status, BackgroundTasks
from datetime import datetime
from typing import List, Optional
import logging

from app.core.database import get_database
from app.core.security import get_current_user
from app.models.user import UserInDB
from app.models.prediction import (
    Prediction, PredictionRequest, PredictionType,
    IrrigationPrediction, CropRecommendation, FertilizerRecommendation,
    SoilHealthScore, YieldPrediction
)
from app.services.prediction_service import PredictionService

logger = logging.getLogger(__name__)
router = APIRouter()


@router.post("/irrigation/{field_id}", response_model=IrrigationPrediction)
async def get_irrigation_prediction(
    field_id: str,
    force_refresh: bool = False,
    current_user: UserInDB = Depends(get_current_user),
    db=Depends(get_database)
):
    """Get irrigation prediction for a field"""
    # Check for recent prediction unless force refresh
    if not force_refresh:
        recent = await db.predictions.find_one(
            {
                "field_id": field_id,
                "prediction_type": PredictionType.IRRIGATION,
                "timestamp": {"$gte": datetime.utcnow().replace(minute=0, second=0, microsecond=0)}
            },
            sort=[("timestamp", -1)]
        )
        if recent:
            return IrrigationPrediction(**recent["result"])
    
    # Get latest sensor data
    sensor_data = await db.sensor_readings.find_one(
        {"field_id": field_id},
        sort=[("timestamp", -1)]
    )
    
    if not sensor_data:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No sensor data found for field {field_id}"
        )
    
    # Generate prediction
    prediction_service = PredictionService()
    prediction = await prediction_service.predict_irrigation(field_id, sensor_data)
    
    # Store prediction
    await db.predictions.insert_one({
        "prediction_type": PredictionType.IRRIGATION,
        "field_id": field_id,
        "result": prediction.model_dump(),
        "confidence": prediction.confidence,
        "model_version": "1.0.0",
        "input_data": sensor_data,
        "timestamp": datetime.utcnow()
    })
    
    return prediction


@router.post("/crop-recommendation/{field_id}", response_model=CropRecommendation)
async def get_crop_recommendation(
    field_id: str,
    current_user: UserInDB = Depends(get_current_user),
    db=Depends(get_database)
):
    """Get crop recommendations based on soil and weather data"""
    # Get latest sensor data
    sensor_data = await db.sensor_readings.find_one(
        {"field_id": field_id},
        sort=[("timestamp", -1)]
    )
    
    if not sensor_data:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No sensor data found for field {field_id}"
        )
    
    # Generate recommendation
    prediction_service = PredictionService()
    recommendation = await prediction_service.recommend_crops(field_id, sensor_data)
    
    # Store prediction
    await db.predictions.insert_one({
        "prediction_type": PredictionType.CROP_RECOMMENDATION,
        "field_id": field_id,
        "result": recommendation.model_dump(),
        "confidence": recommendation.confidence,
        "model_version": "1.0.0",
        "input_data": sensor_data,
        "timestamp": datetime.utcnow()
    })
    
    return recommendation


@router.post("/fertilizer/{field_id}", response_model=FertilizerRecommendation)
async def get_fertilizer_recommendation(
    field_id: str,
    crop_type: Optional[str] = None,
    current_user: UserInDB = Depends(get_current_user),
    db=Depends(get_database)
):
    """Get fertilizer recommendations based on NPK levels"""
    # Get latest sensor data
    sensor_data = await db.sensor_readings.find_one(
        {"field_id": field_id},
        sort=[("timestamp", -1)]
    )
    
    if not sensor_data:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No sensor data found for field {field_id}"
        )
    
    # Get field info for crop type
    if not crop_type:
        field = await db.fields.find_one({"_id": field_id})
        crop_type = field.get("crop_type") if field else None
    
    # Generate recommendation
    prediction_service = PredictionService()
    recommendation = await prediction_service.recommend_fertilizer(field_id, sensor_data, crop_type)
    
    # Store prediction
    await db.predictions.insert_one({
        "prediction_type": PredictionType.FERTILIZER,
        "field_id": field_id,
        "result": recommendation.model_dump(),
        "confidence": 0.85,
        "model_version": "1.0.0",
        "input_data": sensor_data,
        "timestamp": datetime.utcnow()
    })
    
    return recommendation


@router.post("/soil-health/{field_id}", response_model=SoilHealthScore)
async def get_soil_health_score(
    field_id: str,
    current_user: UserInDB = Depends(get_current_user),
    db=Depends(get_database)
):
    """Get comprehensive soil health assessment"""
    # Get latest sensor data
    sensor_data = await db.sensor_readings.find_one(
        {"field_id": field_id},
        sort=[("timestamp", -1)]
    )
    
    if not sensor_data:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No sensor data found for field {field_id}"
        )
    
    # Get historical data for trend analysis
    historical = await db.sensor_readings.find(
        {"field_id": field_id}
    ).sort("timestamp", -1).limit(100).to_list(length=100)
    
    # Generate assessment
    prediction_service = PredictionService()
    health_score = await prediction_service.assess_soil_health(field_id, sensor_data, historical)
    
    # Store assessment
    await db.predictions.insert_one({
        "prediction_type": PredictionType.SOIL_HEALTH,
        "field_id": field_id,
        "result": health_score.model_dump(),
        "confidence": 0.9,
        "model_version": "1.0.0",
        "input_data": sensor_data,
        "timestamp": datetime.utcnow()
    })
    
    return health_score


@router.post("/yield/{field_id}", response_model=YieldPrediction)
async def get_yield_prediction(
    field_id: str,
    crop_type: str,
    current_user: UserInDB = Depends(get_current_user),
    db=Depends(get_database)
):
    """Get yield prediction using LSTM model"""
    # Get historical sensor data
    historical_data = await db.sensor_readings.find(
        {"field_id": field_id}
    ).sort("timestamp", 1).to_list(length=1000)
    
    if len(historical_data) < 30:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Insufficient historical data for yield prediction (minimum 30 readings required)"
        )
    
    # Generate prediction
    prediction_service = PredictionService()
    yield_pred = await prediction_service.predict_yield(field_id, crop_type, historical_data)
    
    # Store prediction
    await db.predictions.insert_one({
        "prediction_type": PredictionType.YIELD,
        "field_id": field_id,
        "result": yield_pred.model_dump(),
        "confidence": yield_pred.confidence,
        "model_version": "1.0.0",
        "input_data": {"crop_type": crop_type, "data_points": len(historical_data)},
        "timestamp": datetime.utcnow()
    })
    
    return yield_pred


@router.get("/history/{field_id}", response_model=List[Prediction])
async def get_prediction_history(
    field_id: str,
    prediction_type: Optional[PredictionType] = None,
    limit: int = 50,
    current_user: UserInDB = Depends(get_current_user),
    db=Depends(get_database)
):
    """Get prediction history for a field"""
    query = {"field_id": field_id}
    if prediction_type:
        query["prediction_type"] = prediction_type
    
    cursor = db.predictions.find(query).sort("timestamp", -1).limit(limit)
    predictions = await cursor.to_list(length=limit)
    
    return [Prediction(**p) for p in predictions]


@router.get("/dashboard-summary/{field_id}")
async def get_predictions_summary(
    field_id: str,
    current_user: UserInDB = Depends(get_current_user),
    db=Depends(get_database)
):
    """Get summary of all predictions for dashboard"""
    # Get latest of each prediction type
    summary = {}
    
    for pred_type in PredictionType:
        latest = await db.predictions.find_one(
            {"field_id": field_id, "prediction_type": pred_type},
            sort=[("timestamp", -1)]
        )
        if latest:
            summary[pred_type.value] = {
                "result": latest["result"],
                "confidence": latest["confidence"],
                "timestamp": latest["timestamp"]
            }
    
    return summary
