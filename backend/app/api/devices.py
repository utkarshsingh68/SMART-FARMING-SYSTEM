"""
Device Management API Endpoints
ESP32 device registration and management
"""

from fastapi import APIRouter, Depends, HTTPException, status
from datetime import datetime
from typing import List, Optional
import uuid
import secrets
import logging

from app.core.database import get_database
from app.core.security import get_current_user, get_current_active_admin
from app.models.user import UserInDB
from app.models.device import (
    Device, DeviceCreate, DeviceUpdate, DeviceConfig,
    DeviceCommand, DeviceTelemetry, DeviceType, DeviceStatus,
    Field, FieldCreate
)

logger = logging.getLogger(__name__)
router = APIRouter()


@router.post("/", response_model=Device, status_code=status.HTTP_201_CREATED)
async def register_device(
    device: DeviceCreate,
    current_user: UserInDB = Depends(get_current_user),
    db=Depends(get_database)
):
    """Register a new ESP32 device"""
    # Check if device ID already exists
    existing = await db.devices.find_one({"device_id": device.device_id})
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Device ID already registered"
        )
    
    # Generate API key for the device
    api_key = secrets.token_urlsafe(32)
    
    device_dict = device.model_dump()
    device_dict["_id"] = str(uuid.uuid4())
    device_dict["api_key"] = api_key
    device_dict["status"] = DeviceStatus.OFFLINE
    device_dict["is_active"] = True
    device_dict["created_at"] = datetime.utcnow()
    device_dict["owner_id"] = current_user.id
    
    await db.devices.insert_one(device_dict)
    
    logger.info(f"Device registered: {device.device_id}")
    
    # Return device with API key (only shown once)
    result = Device(**device_dict)
    return {"device": result, "api_key": api_key}


@router.get("/", response_model=List[Device])
async def get_devices(
    field_id: Optional[str] = None,
    status: Optional[DeviceStatus] = None,
    current_user: UserInDB = Depends(get_current_user),
    db=Depends(get_database)
):
    """Get all devices for the current user"""
    query = {"owner_id": current_user.id}
    
    if field_id:
        query["field_id"] = field_id
    if status:
        query["status"] = status
    
    cursor = db.devices.find(query)
    devices = await cursor.to_list(length=100)
    
    return [Device(**d) for d in devices]


@router.get("/{device_id}", response_model=Device)
async def get_device(
    device_id: str,
    current_user: UserInDB = Depends(get_current_user),
    db=Depends(get_database)
):
    """Get a specific device"""
    device = await db.devices.find_one({
        "device_id": device_id,
        "owner_id": current_user.id
    })
    
    if not device:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Device not found"
        )
    
    return Device(**device)


@router.put("/{device_id}", response_model=Device)
async def update_device(
    device_id: str,
    update: DeviceUpdate,
    current_user: UserInDB = Depends(get_current_user),
    db=Depends(get_database)
):
    """Update device information"""
    update_data = update.model_dump(exclude_unset=True)
    update_data["updated_at"] = datetime.utcnow()
    
    result = await db.devices.update_one(
        {"device_id": device_id, "owner_id": current_user.id},
        {"$set": update_data}
    )
    
    if result.modified_count == 0:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Device not found"
        )
    
    device = await db.devices.find_one({"device_id": device_id})
    return Device(**device)


@router.delete("/{device_id}")
async def delete_device(
    device_id: str,
    current_user: UserInDB = Depends(get_current_user),
    db=Depends(get_database)
):
    """Delete a device"""
    result = await db.devices.delete_one({
        "device_id": device_id,
        "owner_id": current_user.id
    })
    
    if result.deleted_count == 0:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Device not found"
        )
    
    return {"status": "deleted"}


@router.get("/{device_id}/config", response_model=DeviceConfig)
async def get_device_config(
    device_id: str,
    current_user: UserInDB = Depends(get_current_user),
    db=Depends(get_database)
):
    """Get device configuration"""
    config = await db.device_configs.find_one({"device_id": device_id})
    
    if not config:
        # Return default config
        return DeviceConfig(device_id=device_id)
    
    return DeviceConfig(**config)


@router.put("/{device_id}/config", response_model=DeviceConfig)
async def update_device_config(
    device_id: str,
    config: DeviceConfig,
    current_user: UserInDB = Depends(get_current_user),
    db=Depends(get_database)
):
    """Update device configuration"""
    config_dict = config.model_dump()
    
    await db.device_configs.update_one(
        {"device_id": device_id},
        {"$set": config_dict},
        upsert=True
    )
    
    return config


@router.post("/{device_id}/command")
async def send_device_command(
    device_id: str,
    command: DeviceCommand,
    current_user: UserInDB = Depends(get_current_user),
    db=Depends(get_database)
):
    """Send a command to a device"""
    # Verify device exists and belongs to user
    device = await db.devices.find_one({
        "device_id": device_id,
        "owner_id": current_user.id
    })
    
    if not device:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Device not found"
        )
    
    # Store command for device to poll
    command_dict = command.model_dump()
    command_dict["_id"] = str(uuid.uuid4())
    command_dict["status"] = "pending"
    command_dict["created_by"] = current_user.id
    
    await db.device_commands.insert_one(command_dict)
    
    return {"status": "command_queued", "command_id": command_dict["_id"]}


@router.post("/{device_id}/telemetry")
async def receive_telemetry(
    device_id: str,
    telemetry: DeviceTelemetry,
    db=Depends(get_database)
):
    """Receive telemetry data from a device (ESP32 endpoint)"""
    telemetry_dict = telemetry.model_dump()
    telemetry_dict["_id"] = str(uuid.uuid4())
    
    await db.device_telemetry.insert_one(telemetry_dict)
    
    # Update device last seen
    await db.devices.update_one(
        {"device_id": device_id},
        {
            "$set": {
                "last_seen": datetime.utcnow(),
                "status": DeviceStatus.ONLINE
            }
        }
    )
    
    # Check for pending commands
    pending_command = await db.device_commands.find_one({
        "device_id": device_id,
        "status": "pending"
    })
    
    if pending_command:
        # Mark as sent
        await db.device_commands.update_one(
            {"_id": pending_command["_id"]},
            {"$set": {"status": "sent"}}
        )
        return {"command": pending_command}
    
    return {"status": "ok"}


# Field Management

@router.post("/fields", response_model=Field, status_code=status.HTTP_201_CREATED)
async def create_field(
    field: FieldCreate,
    current_user: UserInDB = Depends(get_current_user),
    db=Depends(get_database)
):
    """Create a new field"""
    field_dict = field.model_dump()
    field_dict["_id"] = str(uuid.uuid4())
    field_dict["user_id"] = current_user.id
    field_dict["devices"] = []
    field_dict["created_at"] = datetime.utcnow()
    
    await db.fields.insert_one(field_dict)
    
    return Field(**field_dict)


@router.get("/fields", response_model=List[Field])
async def get_fields(
    current_user: UserInDB = Depends(get_current_user),
    db=Depends(get_database)
):
    """Get all fields for the current user"""
    cursor = db.fields.find({"user_id": current_user.id})
    fields = await cursor.to_list(length=100)
    
    return [Field(**f) for f in fields]


@router.get("/fields/{field_id}", response_model=Field)
async def get_field(
    field_id: str,
    current_user: UserInDB = Depends(get_current_user),
    db=Depends(get_database)
):
    """Get a specific field"""
    field = await db.fields.find_one({
        "_id": field_id,
        "user_id": current_user.id
    })
    
    if not field:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Field not found"
        )
    
    return Field(**field)


@router.put("/fields/{field_id}/assign-device")
async def assign_device_to_field(
    field_id: str,
    device_id: str,
    current_user: UserInDB = Depends(get_current_user),
    db=Depends(get_database)
):
    """Assign a device to a field"""
    # Update device
    await db.devices.update_one(
        {"device_id": device_id, "owner_id": current_user.id},
        {"$set": {"field_id": field_id}}
    )
    
    # Update field
    await db.fields.update_one(
        {"_id": field_id, "user_id": current_user.id},
        {"$addToSet": {"devices": device_id}}
    )
    
    return {"status": "assigned"}
