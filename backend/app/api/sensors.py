"""
Sensor Data API Endpoints
CRUD operations for sensor readings and data retrieval
"""

from fastapi import APIRouter, Depends, HTTPException, status, Query
from datetime import datetime, timedelta
from typing import List, Optional
import logging

from app.core.database import get_database
from app.core.security import get_current_user
from app.models.user import UserInDB
from app.models.sensor import (
    SensorReading, SensorDataResponse, SensorDataBatch,
    AggregatedSensorData, SensorAlert, SensorThreshold
)

logger = logging.getLogger(__name__)
router = APIRouter()


@router.get("/current")
async def get_current_readings(
    device_id: str = Query(default="default"),
    current_user: UserInDB = Depends(get_current_user),
    db=Depends(get_database)
):
    """Get current/latest sensor readings for a device"""
    reading = await db.sensor_readings.find_one(
        {"device_id": device_id},
        sort=[("timestamp", -1)]
    )
    
    if not reading:
        # Return empty structure if no data yet
        return {
            "device_id": device_id,
            "soil_moisture": 0,
            "temperature": 0,
            "humidity": 0,
            "light_intensity": 0,
            "timestamp": datetime.utcnow().isoformat()
        }
    
    reading["_id"] = str(reading["_id"])
    return reading


@router.get("/history")
async def get_sensor_history(
    device_id: str = Query(default="default"),
    hours: int = Query(default=24, le=168),
    limit: int = Query(default=100, le=1000),
    current_user: UserInDB = Depends(get_current_user),
    db=Depends(get_database)
):
    """Get historical sensor data for a device"""
    start_time = datetime.utcnow() - timedelta(hours=hours)
    
    cursor = db.sensor_readings.find(
        {"device_id": device_id, "timestamp": {"$gte": start_time}},
        sort=[("timestamp", -1)],
        limit=limit
    )
    
    readings = await cursor.to_list(length=limit)
    
    # Convert ObjectId to string
    for r in readings:
        r["_id"] = str(r["_id"])
    
    return readings


@router.post("/readings", status_code=status.HTTP_201_CREATED)
async def create_sensor_reading(
    reading: SensorReading,
    db=Depends(get_database)
):
    """Store a single sensor reading (ESP32 endpoint)"""
    reading_dict = reading.model_dump()
    reading_dict["timestamp"] = datetime.utcnow()
    
    result = await db.sensor_readings.insert_one(reading_dict)
    
    logger.debug(f"Stored sensor reading from device {reading.device_id}")
    
    return {"id": str(result.inserted_id), "status": "stored"}


@router.post("/readings/batch", status_code=status.HTTP_201_CREATED)
async def create_sensor_readings_batch(
    batch: SensorDataBatch,
    db=Depends(get_database)
):
    """Store multiple sensor readings at once"""
    readings = [r.model_dump() for r in batch.readings]
    
    result = await db.sensor_readings.insert_many(readings)
    
    return {"inserted_count": len(result.inserted_ids), "status": "stored"}


@router.get("/readings/latest/{device_id}", response_model=SensorReading)
async def get_latest_reading(
    device_id: str,
    current_user: UserInDB = Depends(get_current_user),
    db=Depends(get_database)
):
    """Get the most recent sensor reading from a device"""
    reading = await db.sensor_readings.find_one(
        {"device_id": device_id},
        sort=[("timestamp", -1)]
    )
    
    if not reading:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No readings found for device {device_id}"
        )
    
    return SensorReading(**reading)


@router.get("/readings/{field_id}", response_model=List[SensorReading])
async def get_field_readings(
    field_id: str,
    start_time: Optional[datetime] = None,
    end_time: Optional[datetime] = None,
    limit: int = Query(default=100, le=1000),
    current_user: UserInDB = Depends(get_current_user),
    db=Depends(get_database)
):
    """Get sensor readings for a field within a time range"""
    query = {"field_id": field_id}
    
    if start_time or end_time:
        query["timestamp"] = {}
        if start_time:
            query["timestamp"]["$gte"] = start_time
        if end_time:
            query["timestamp"]["$lte"] = end_time
    
    cursor = db.sensor_readings.find(query).sort("timestamp", -1).limit(limit)
    readings = await cursor.to_list(length=limit)
    
    return [SensorReading(**r) for r in readings]


@router.get("/summary/{field_id}", response_model=SensorDataResponse)
async def get_field_summary(
    field_id: str,
    hours: int = Query(default=24, le=168),
    current_user: UserInDB = Depends(get_current_user),
    db=Depends(get_database)
):
    """Get sensor data summary with statistics for a field"""
    # Get latest reading
    latest = await db.sensor_readings.find_one(
        {"field_id": field_id},
        sort=[("timestamp", -1)]
    )
    
    if not latest:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No readings found for field {field_id}"
        )
    
    # Calculate time range
    end_time = datetime.utcnow()
    start_time = end_time - timedelta(hours=hours)
    
    # Aggregation pipeline for statistics
    pipeline = [
        {
            "$match": {
                "field_id": field_id,
                "timestamp": {"$gte": start_time, "$lte": end_time}
            }
        },
        {
            "$group": {
                "_id": None,
                "avg_soil_moisture": {"$avg": "$soil_moisture"},
                "avg_temperature": {"$avg": "$temperature"},
                "avg_humidity": {"$avg": "$humidity"},
                "avg_ph": {"$avg": "$ph"},
                "min_soil_moisture": {"$min": "$soil_moisture"},
                "min_temperature": {"$min": "$temperature"},
                "max_soil_moisture": {"$max": "$soil_moisture"},
                "max_temperature": {"$max": "$temperature"}
            }
        }
    ]
    
    stats_cursor = db.sensor_readings.aggregate(pipeline)
    stats = await stats_cursor.to_list(length=1)
    stats = stats[0] if stats else {}
    
    return SensorDataResponse(
        device_id=latest["device_id"],
        field_id=field_id,
        latest_reading=SensorReading(**latest),
        average_24h={
            "soil_moisture": stats.get("avg_soil_moisture"),
            "temperature": stats.get("avg_temperature"),
            "humidity": stats.get("avg_humidity"),
            "ph": stats.get("avg_ph")
        },
        min_24h={
            "soil_moisture": stats.get("min_soil_moisture"),
            "temperature": stats.get("min_temperature")
        },
        max_24h={
            "soil_moisture": stats.get("max_soil_moisture"),
            "temperature": stats.get("max_temperature")
        }
    )


@router.get("/aggregated/{field_id}", response_model=List[AggregatedSensorData])
async def get_aggregated_data(
    field_id: str,
    period: str = Query(default="hourly", regex="^(hourly|daily|weekly)$"),
    days: int = Query(default=7, le=90),
    current_user: UserInDB = Depends(get_current_user),
    db=Depends(get_database)
):
    """Get aggregated sensor data for charts and analytics"""
    end_time = datetime.utcnow()
    start_time = end_time - timedelta(days=days)
    
    # Determine grouping format
    if period == "hourly":
        date_format = "%Y-%m-%d %H:00"
        group_id = {
            "year": {"$year": "$timestamp"},
            "month": {"$month": "$timestamp"},
            "day": {"$dayOfMonth": "$timestamp"},
            "hour": {"$hour": "$timestamp"}
        }
    elif period == "daily":
        date_format = "%Y-%m-%d"
        group_id = {
            "year": {"$year": "$timestamp"},
            "month": {"$month": "$timestamp"},
            "day": {"$dayOfMonth": "$timestamp"}
        }
    else:  # weekly
        date_format = "%Y-W%V"
        group_id = {
            "year": {"$year": "$timestamp"},
            "week": {"$week": "$timestamp"}
        }
    
    pipeline = [
        {
            "$match": {
                "field_id": field_id,
                "timestamp": {"$gte": start_time, "$lte": end_time}
            }
        },
        {
            "$group": {
                "_id": group_id,
                "avg_soil_moisture": {"$avg": "$soil_moisture"},
                "avg_temperature": {"$avg": "$temperature"},
                "avg_humidity": {"$avg": "$humidity"},
                "avg_ph": {"$avg": "$ph"},
                "avg_nitrogen": {"$avg": "$nitrogen"},
                "avg_phosphorus": {"$avg": "$phosphorus"},
                "avg_potassium": {"$avg": "$potassium"},
                "total_rainfall": {"$sum": "$rainfall"},
                "reading_count": {"$sum": 1},
                "min_timestamp": {"$min": "$timestamp"},
                "max_timestamp": {"$max": "$timestamp"}
            }
        },
        {"$sort": {"_id": 1}}
    ]
    
    cursor = db.sensor_readings.aggregate(pipeline)
    results = await cursor.to_list(length=1000)
    
    aggregated = []
    for r in results:
        aggregated.append(AggregatedSensorData(
            field_id=field_id,
            period=period,
            start_time=r["min_timestamp"],
            end_time=r["max_timestamp"],
            avg_soil_moisture=r.get("avg_soil_moisture"),
            avg_temperature=r.get("avg_temperature"),
            avg_humidity=r.get("avg_humidity"),
            avg_ph=r.get("avg_ph"),
            avg_nitrogen=r.get("avg_nitrogen"),
            avg_phosphorus=r.get("avg_phosphorus"),
            avg_potassium=r.get("avg_potassium"),
            total_rainfall=r.get("total_rainfall"),
            reading_count=r["reading_count"]
        ))
    
    return aggregated


@router.get("/alerts", response_model=List[SensorAlert])
async def get_sensor_alerts(
    field_id: Optional[str] = None,
    acknowledged: Optional[bool] = None,
    limit: int = Query(default=50, le=200),
    current_user: UserInDB = Depends(get_current_user),
    db=Depends(get_database)
):
    """Get sensor alerts"""
    query = {}
    if field_id:
        query["field_id"] = field_id
    if acknowledged is not None:
        query["acknowledged"] = acknowledged
    
    cursor = db.sensor_alerts.find(query).sort("timestamp", -1).limit(limit)
    alerts = await cursor.to_list(length=limit)
    
    return [SensorAlert(**a) for a in alerts]


@router.put("/alerts/{alert_id}/acknowledge")
async def acknowledge_alert(
    alert_id: str,
    current_user: UserInDB = Depends(get_current_user),
    db=Depends(get_database)
):
    """Acknowledge a sensor alert"""
    result = await db.sensor_alerts.update_one(
        {"alert_id": alert_id},
        {"$set": {"acknowledged": True, "acknowledged_by": current_user.id}}
    )
    
    if result.modified_count == 0:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Alert not found"
        )
    
    return {"status": "acknowledged"}


@router.post("/thresholds", status_code=status.HTTP_201_CREATED)
async def set_sensor_thresholds(
    threshold: SensorThreshold,
    current_user: UserInDB = Depends(get_current_user),
    db=Depends(get_database)
):
    """Set sensor alert thresholds for a field"""
    await db.sensor_thresholds.update_one(
        {"field_id": threshold.field_id, "sensor_type": threshold.sensor_type},
        {"$set": threshold.model_dump()},
        upsert=True
    )
    
    return {"status": "threshold set"}
