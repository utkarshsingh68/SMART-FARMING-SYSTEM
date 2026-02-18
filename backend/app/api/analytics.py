"""
Analytics API Endpoints
Data visualization and reporting
"""

from fastapi import APIRouter, Depends, HTTPException, Query
from datetime import datetime, timedelta
from typing import List, Optional, Dict
import logging

from app.core.database import get_database
from app.core.security import get_current_user
from app.models.user import UserInDB

logger = logging.getLogger(__name__)
router = APIRouter()


@router.get("/dashboard/{field_id}")
async def get_dashboard_data(
    field_id: str,
    current_user: UserInDB = Depends(get_current_user),
    db=Depends(get_database)
):
    """Get comprehensive dashboard data for a field"""
    # Latest sensor readings
    latest_reading = await db.sensor_readings.find_one(
        {"field_id": field_id},
        sort=[("timestamp", -1)]
    )
    
    # Sensor trends (24h)
    end_time = datetime.utcnow()
    start_time = end_time - timedelta(hours=24)
    
    trends_pipeline = [
        {
            "$match": {
                "field_id": field_id,
                "timestamp": {"$gte": start_time}
            }
        },
        {
            "$group": {
                "_id": {
                    "hour": {"$hour": "$timestamp"},
                    "day": {"$dayOfMonth": "$timestamp"}
                },
                "avg_moisture": {"$avg": "$soil_moisture"},
                "avg_temperature": {"$avg": "$temperature"},
                "avg_humidity": {"$avg": "$humidity"},
                "timestamp": {"$first": "$timestamp"}
            }
        },
        {"$sort": {"timestamp": 1}}
    ]
    
    trends = await db.sensor_readings.aggregate(trends_pipeline).to_list(length=48)
    
    # Latest predictions
    latest_predictions = {}
    for pred_type in ["irrigation", "soil_health", "fertilizer", "crop_recommendation"]:
        pred = await db.predictions.find_one(
            {"field_id": field_id, "prediction_type": pred_type},
            sort=[("timestamp", -1)]
        )
        if pred:
            latest_predictions[pred_type] = pred["result"]
    
    # Recent irrigation activity
    irrigation_logs = await db.irrigation_logs.find(
        {"field_id": field_id}
    ).sort("start_time", -1).limit(5).to_list(length=5)
    
    # Active alerts
    alerts = await db.sensor_alerts.find(
        {"field_id": field_id, "acknowledged": False}
    ).sort("timestamp", -1).limit(10).to_list(length=10)
    
    # Devices status
    devices = await db.devices.find({"field_id": field_id}).to_list(length=50)
    
    return {
        "field_id": field_id,
        "latest_reading": latest_reading,
        "trends": {
            "moisture": [{"time": t["timestamp"], "value": t["avg_moisture"]} for t in trends],
            "temperature": [{"time": t["timestamp"], "value": t["avg_temperature"]} for t in trends],
            "humidity": [{"time": t["timestamp"], "value": t["avg_humidity"]} for t in trends]
        },
        "predictions": latest_predictions,
        "recent_irrigation": irrigation_logs,
        "active_alerts": alerts,
        "devices": devices
    }


@router.get("/charts/sensor-history")
async def get_sensor_history_chart(
    field_id: str,
    sensor_type: str = "soil_moisture",
    period: str = Query(default="7d", regex="^(24h|7d|30d|90d)$"),
    current_user: UserInDB = Depends(get_current_user),
    db=Depends(get_database)
):
    """Get sensor history data for charting"""
    # Calculate time range
    end_time = datetime.utcnow()
    if period == "24h":
        start_time = end_time - timedelta(hours=24)
        group_minutes = 30
    elif period == "7d":
        start_time = end_time - timedelta(days=7)
        group_minutes = 60 * 4  # 4 hours
    elif period == "30d":
        start_time = end_time - timedelta(days=30)
        group_minutes = 60 * 12  # 12 hours
    else:  # 90d
        start_time = end_time - timedelta(days=90)
        group_minutes = 60 * 24  # 1 day
    
    # Map sensor type to field name
    field_map = {
        "soil_moisture": "$soil_moisture",
        "temperature": "$temperature",
        "humidity": "$humidity",
        "ph": "$ph",
        "nitrogen": "$nitrogen",
        "phosphorus": "$phosphorus",
        "potassium": "$potassium"
    }
    
    if sensor_type not in field_map:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid sensor type: {sensor_type}"
        )
    
    pipeline = [
        {
            "$match": {
                "field_id": field_id,
                "timestamp": {"$gte": start_time, "$lte": end_time}
            }
        },
        {
            "$group": {
                "_id": {
                    "$toDate": {
                        "$subtract": [
                            {"$toLong": "$timestamp"},
                            {"$mod": [{"$toLong": "$timestamp"}, group_minutes * 60 * 1000]}
                        ]
                    }
                },
                "avg_value": {"$avg": field_map[sensor_type]},
                "min_value": {"$min": field_map[sensor_type]},
                "max_value": {"$max": field_map[sensor_type]},
                "count": {"$sum": 1}
            }
        },
        {"$sort": {"_id": 1}}
    ]
    
    results = await db.sensor_readings.aggregate(pipeline).to_list(length=1000)
    
    return {
        "sensor_type": sensor_type,
        "period": period,
        "data": [
            {
                "timestamp": r["_id"],
                "avg": r["avg_value"],
                "min": r["min_value"],
                "max": r["max_value"]
            }
            for r in results
        ]
    }


@router.get("/charts/npk-levels")
async def get_npk_levels_chart(
    field_id: str,
    period: str = Query(default="30d", regex="^(7d|30d|90d)$"),
    current_user: UserInDB = Depends(get_current_user),
    db=Depends(get_database)
):
    """Get NPK levels history for charting"""
    end_time = datetime.utcnow()
    days = {"7d": 7, "30d": 30, "90d": 90}[period]
    start_time = end_time - timedelta(days=days)
    
    pipeline = [
        {
            "$match": {
                "field_id": field_id,
                "timestamp": {"$gte": start_time, "$lte": end_time}
            }
        },
        {
            "$group": {
                "_id": {
                    "year": {"$year": "$timestamp"},
                    "month": {"$month": "$timestamp"},
                    "day": {"$dayOfMonth": "$timestamp"}
                },
                "avg_nitrogen": {"$avg": "$nitrogen"},
                "avg_phosphorus": {"$avg": "$phosphorus"},
                "avg_potassium": {"$avg": "$potassium"},
                "date": {"$first": "$timestamp"}
            }
        },
        {"$sort": {"date": 1}}
    ]
    
    results = await db.sensor_readings.aggregate(pipeline).to_list(length=100)
    
    return {
        "period": period,
        "data": [
            {
                "date": r["date"],
                "nitrogen": r["avg_nitrogen"],
                "phosphorus": r["avg_phosphorus"],
                "potassium": r["avg_potassium"]
            }
            for r in results
        ]
    }


@router.get("/charts/irrigation-usage")
async def get_irrigation_usage_chart(
    field_id: str,
    period: str = Query(default="30d", regex="^(7d|30d|90d)$"),
    current_user: UserInDB = Depends(get_current_user),
    db=Depends(get_database)
):
    """Get irrigation usage statistics for charting"""
    end_time = datetime.utcnow()
    days = {"7d": 7, "30d": 30, "90d": 90}[period]
    start_time = end_time - timedelta(days=days)
    
    pipeline = [
        {
            "$match": {
                "field_id": field_id,
                "start_time": {"$gte": start_time, "$lte": end_time}
            }
        },
        {
            "$group": {
                "_id": {
                    "year": {"$year": "$start_time"},
                    "month": {"$month": "$start_time"},
                    "day": {"$dayOfMonth": "$start_time"}
                },
                "total_water": {"$sum": "$water_volume_liters"},
                "total_duration": {"$sum": "$duration_minutes"},
                "irrigation_count": {"$sum": 1},
                "date": {"$first": "$start_time"}
            }
        },
        {"$sort": {"date": 1}}
    ]
    
    results = await db.irrigation_logs.aggregate(pipeline).to_list(length=100)
    
    return {
        "period": period,
        "data": [
            {
                "date": r["date"],
                "water_liters": r["total_water"] or 0,
                "duration_minutes": r["total_duration"] or 0,
                "count": r["irrigation_count"]
            }
            for r in results
        ]
    }


@router.get("/reports/weekly")
async def get_weekly_report(
    field_id: str,
    current_user: UserInDB = Depends(get_current_user),
    db=Depends(get_database)
):
    """Generate weekly farm report"""
    end_time = datetime.utcnow()
    start_time = end_time - timedelta(days=7)
    
    # Sensor statistics
    sensor_pipeline = [
        {
            "$match": {
                "field_id": field_id,
                "timestamp": {"$gte": start_time, "$lte": end_time}
            }
        },
        {
            "$group": {
                "_id": None,
                "avg_moisture": {"$avg": "$soil_moisture"},
                "avg_temperature": {"$avg": "$temperature"},
                "avg_humidity": {"$avg": "$humidity"},
                "avg_ph": {"$avg": "$ph"},
                "min_moisture": {"$min": "$soil_moisture"},
                "max_moisture": {"$max": "$soil_moisture"},
                "reading_count": {"$sum": 1}
            }
        }
    ]
    
    sensor_stats = await db.sensor_readings.aggregate(sensor_pipeline).to_list(length=1)
    sensor_stats = sensor_stats[0] if sensor_stats else {}
    
    # Irrigation statistics
    irrigation_pipeline = [
        {
            "$match": {
                "field_id": field_id,
                "start_time": {"$gte": start_time, "$lte": end_time}
            }
        },
        {
            "$group": {
                "_id": None,
                "total_water": {"$sum": "$water_volume_liters"},
                "total_duration": {"$sum": "$duration_minutes"},
                "irrigation_count": {"$sum": 1}
            }
        }
    ]
    
    irrigation_stats = await db.irrigation_logs.aggregate(irrigation_pipeline).to_list(length=1)
    irrigation_stats = irrigation_stats[0] if irrigation_stats else {}
    
    # Alerts count
    alerts_count = await db.sensor_alerts.count_documents({
        "field_id": field_id,
        "timestamp": {"$gte": start_time, "$lte": end_time}
    })
    
    # Latest soil health
    latest_soil_health = await db.predictions.find_one(
        {"field_id": field_id, "prediction_type": "soil_health"},
        sort=[("timestamp", -1)]
    )
    
    return {
        "field_id": field_id,
        "period": {
            "start": start_time,
            "end": end_time
        },
        "sensor_summary": {
            "moisture": {
                "average": sensor_stats.get("avg_moisture"),
                "min": sensor_stats.get("min_moisture"),
                "max": sensor_stats.get("max_moisture")
            },
            "temperature": {"average": sensor_stats.get("avg_temperature")},
            "humidity": {"average": sensor_stats.get("avg_humidity")},
            "ph": {"average": sensor_stats.get("avg_ph")},
            "total_readings": sensor_stats.get("reading_count", 0)
        },
        "irrigation_summary": {
            "total_water_liters": irrigation_stats.get("total_water", 0),
            "total_duration_minutes": irrigation_stats.get("total_duration", 0),
            "irrigation_events": irrigation_stats.get("irrigation_count", 0)
        },
        "alerts_count": alerts_count,
        "soil_health": latest_soil_health["result"] if latest_soil_health else None
    }
