"""
Irrigation Control API Endpoints
Manual and automated irrigation control
"""

from fastapi import APIRouter, Depends, HTTPException, status, Request, Query
from datetime import datetime, timedelta
from typing import List, Optional
import logging

from app.core.database import get_database
from app.core.security import get_current_user
from app.models.user import UserInDB
from app.models.irrigation import (
    IrrigationCommand, IrrigationLog, IrrigationSchedule,
    IrrigationScheduleCreate, IrrigationZoneStatus, IrrigationStats,
    IrrigationAction, IrrigationSource
)

logger = logging.getLogger(__name__)
router = APIRouter()


@router.get("/status")
async def get_all_irrigation_status(
    current_user: UserInDB = Depends(get_current_user),
    db=Depends(get_database)
):
    """Get irrigation status for all zones"""
    # Get all irrigation zones/devices
    zones = await db.irrigation_zones.find().to_list(length=100)
    
    if not zones:
        # Return default zones if none configured
        return {
            "zones": [
                {"zone": 1, "name": "Zone A", "is_active": False, "mode": "automatic", "soil_moisture": 45},
                {"zone": 2, "name": "Zone B", "is_active": False, "mode": "automatic", "soil_moisture": 52},
                {"zone": 3, "name": "Zone C", "is_active": False, "mode": "automatic", "soil_moisture": 38},
            ],
            "auto_mode": True
        }
    
    return {"zones": zones, "auto_mode": True}


@router.post("/control", status_code=status.HTTP_200_OK)
async def send_irrigation_command(
    command: IrrigationCommand,
    request: Request,
    current_user: UserInDB = Depends(get_current_user),
    db=Depends(get_database)
):
    """Send manual irrigation control command"""
    # Get MQTT manager from app state
    mqtt_manager = request.app.state.mqtt_manager
    
    if not mqtt_manager or not mqtt_manager.is_connected:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="MQTT service unavailable"
        )
    
    # Send command via MQTT
    if command.action == IrrigationAction.START:
        success = await mqtt_manager.send_irrigation_command(
            device_id=command.device_id,
            turn_on=True,
            duration_minutes=command.duration_minutes,
            zone=command.zone
        )
    elif command.action == IrrigationAction.STOP:
        success = await mqtt_manager.send_irrigation_command(
            device_id=command.device_id,
            turn_on=False,
            zone=command.zone
        )
    else:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid action: {command.action}"
        )
    
    if not success:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to send irrigation command"
        )
    
    # Log the action
    log_entry = {
        "device_id": command.device_id,
        "field_id": "default",  # Should be fetched from device
        "zone": command.zone,
        "action": command.action,
        "source": IrrigationSource.MANUAL,
        "start_time": datetime.utcnow(),
        "duration_minutes": command.duration_minutes if command.action == IrrigationAction.START else None,
        "triggered_by": current_user.id,
        "notes": command.notes,
        "created_at": datetime.utcnow()
    }
    
    await db.irrigation_logs.insert_one(log_entry)
    
    logger.info(f"Irrigation command sent: {command.action} for device {command.device_id}")
    
    return {"status": "command_sent", "action": command.action}


@router.get("/status/{device_id}", response_model=IrrigationZoneStatus)
async def get_irrigation_status(
    device_id: str,
    zone: int = 1,
    current_user: UserInDB = Depends(get_current_user),
    db=Depends(get_database)
):
    """Get current irrigation status for a device zone"""
    # Get device status
    device = await db.devices.find_one({"device_id": device_id})
    
    if not device:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Device {device_id} not found"
        )
    
    # Get last irrigation log
    last_irrigation = await db.irrigation_logs.find_one(
        {"device_id": device_id, "zone": zone, "action": IrrigationAction.START},
        sort=[("start_time", -1)]
    )
    
    # Get next scheduled irrigation
    next_scheduled = await db.irrigation_schedules.find_one(
        {"device_id": device_id, "zone": zone, "is_active": True},
        sort=[("time_of_day", 1)]
    )
    
    # Check if currently running
    current_session = await db.irrigation_logs.find_one({
        "device_id": device_id,
        "zone": zone,
        "action": IrrigationAction.START,
        "end_time": None
    })
    
    # Calculate daily totals
    today_start = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)
    
    daily_pipeline = [
        {
            "$match": {
                "device_id": device_id,
                "zone": zone,
                "start_time": {"$gte": today_start}
            }
        },
        {
            "$group": {
                "_id": None,
                "total_water": {"$sum": "$water_volume_liters"},
                "total_runtime": {"$sum": "$duration_minutes"}
            }
        }
    ]
    
    daily_stats = await db.irrigation_logs.aggregate(daily_pipeline).to_list(length=1)
    daily_stats = daily_stats[0] if daily_stats else {"total_water": 0, "total_runtime": 0}
    
    return IrrigationZoneStatus(
        device_id=device_id,
        zone=zone,
        status="running" if current_session else "idle",
        is_valve_open=current_session is not None,
        current_session_start=current_session["start_time"] if current_session else None,
        current_session_duration=current_session.get("duration_minutes") if current_session else None,
        last_irrigation=last_irrigation["start_time"] if last_irrigation else None,
        next_scheduled=None,  # Calculate from schedule
        total_water_today_liters=daily_stats.get("total_water", 0) or 0,
        total_runtime_today_minutes=daily_stats.get("total_runtime", 0) or 0
    )


@router.get("/logs/{device_id}", response_model=List[IrrigationLog])
async def get_irrigation_logs(
    device_id: str,
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None,
    limit: int = 50,
    current_user: UserInDB = Depends(get_current_user),
    db=Depends(get_database)
):
    """Get irrigation history logs"""
    query = {"device_id": device_id}
    
    if start_date or end_date:
        query["start_time"] = {}
        if start_date:
            query["start_time"]["$gte"] = start_date
        if end_date:
            query["start_time"]["$lte"] = end_date
    
    cursor = db.irrigation_logs.find(query).sort("start_time", -1).limit(limit)
    logs = await cursor.to_list(length=limit)
    
    return [IrrigationLog(**log) for log in logs]


@router.post("/schedules", response_model=IrrigationSchedule, status_code=status.HTTP_201_CREATED)
async def create_irrigation_schedule(
    schedule: IrrigationScheduleCreate,
    current_user: UserInDB = Depends(get_current_user),
    db=Depends(get_database)
):
    """Create a new irrigation schedule"""
    import uuid
    
    schedule_dict = schedule.model_dump()
    schedule_dict["_id"] = str(uuid.uuid4())
    schedule_dict["is_active"] = True
    schedule_dict["created_by"] = current_user.id
    schedule_dict["created_at"] = datetime.utcnow()
    
    await db.irrigation_schedules.insert_one(schedule_dict)
    
    return IrrigationSchedule(**schedule_dict)


@router.get("/schedules/{device_id}", response_model=List[IrrigationSchedule])
async def get_irrigation_schedules(
    device_id: str,
    current_user: UserInDB = Depends(get_current_user),
    db=Depends(get_database)
):
    """Get all irrigation schedules for a device"""
    cursor = db.irrigation_schedules.find({"device_id": device_id})
    schedules = await cursor.to_list(length=100)
    
    return [IrrigationSchedule(**s) for s in schedules]


@router.put("/schedules/{schedule_id}/toggle")
async def toggle_schedule(
    schedule_id: str,
    current_user: UserInDB = Depends(get_current_user),
    db=Depends(get_database)
):
    """Enable or disable an irrigation schedule"""
    schedule = await db.irrigation_schedules.find_one({"_id": schedule_id})
    
    if not schedule:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Schedule not found"
        )
    
    new_status = not schedule.get("is_active", True)
    
    await db.irrigation_schedules.update_one(
        {"_id": schedule_id},
        {"$set": {"is_active": new_status, "updated_at": datetime.utcnow()}}
    )
    
    return {"status": "active" if new_status else "inactive"}


@router.delete("/schedules/{schedule_id}")
async def delete_schedule(
    schedule_id: str,
    current_user: UserInDB = Depends(get_current_user),
    db=Depends(get_database)
):
    """Delete an irrigation schedule"""
    result = await db.irrigation_schedules.delete_one({"_id": schedule_id})
    
    if result.deleted_count == 0:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Schedule not found"
        )
    
    return {"status": "deleted"}


@router.get("/stats/{field_id}", response_model=IrrigationStats)
async def get_irrigation_stats(
    field_id: str,
    period: str = "weekly",
    current_user: UserInDB = Depends(get_current_user),
    db=Depends(get_database)
):
    """Get irrigation statistics for a field"""
    # Calculate period
    end_time = datetime.utcnow()
    if period == "daily":
        start_time = end_time - timedelta(days=1)
    elif period == "weekly":
        start_time = end_time - timedelta(weeks=1)
    else:  # monthly
        start_time = end_time - timedelta(days=30)
    
    # Aggregation pipeline
    pipeline = [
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
                "total_runtime": {"$sum": "$duration_minutes"},
                "count": {"$sum": 1},
                "avg_duration": {"$avg": "$duration_minutes"}
            }
        }
    ]
    
    stats = await db.irrigation_logs.aggregate(pipeline).to_list(length=1)
    stats = stats[0] if stats else {
        "total_water": 0,
        "total_runtime": 0,
        "count": 0,
        "avg_duration": 0
    }
    
    return IrrigationStats(
        field_id=field_id,
        period=period,
        total_water_liters=stats.get("total_water") or 0,
        total_runtime_minutes=stats.get("total_runtime") or 0,
        irrigation_count=stats.get("count") or 0,
        average_duration_minutes=stats.get("avg_duration") or 0,
        average_water_per_session=stats.get("total_water", 0) / max(stats.get("count", 1), 1),
        by_zone={},
        by_source={},
        period_start=start_time,
        period_end=end_time
    )
