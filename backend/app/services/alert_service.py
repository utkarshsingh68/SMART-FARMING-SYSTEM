"""
Alert Service
Sensor threshold monitoring and notification generation
"""

import logging
from datetime import datetime
from typing import Dict, List, Optional
import uuid

from app.core.database import Database
from app.models.sensor import SensorAlert, SensorType

logger = logging.getLogger(__name__)


class AlertService:
    """Service for managing sensor alerts and notifications"""
    
    # Default thresholds
    DEFAULT_THRESHOLDS = {
        SensorType.SOIL_MOISTURE: {
            "min": 25,
            "max": 85,
            "critical_min": 15,
            "critical_max": 95
        },
        SensorType.TEMPERATURE: {
            "min": 5,
            "max": 40,
            "critical_min": 0,
            "critical_max": 45
        },
        SensorType.HUMIDITY: {
            "min": 30,
            "max": 90,
            "critical_min": 20,
            "critical_max": 95
        },
        SensorType.PH: {
            "min": 5.5,
            "max": 8.0,
            "critical_min": 4.5,
            "critical_max": 9.0
        }
    }
    
    async def check_sensor_reading(
        self,
        device_id: str,
        field_id: str,
        sensor_data: Dict
    ) -> List[SensorAlert]:
        """Check sensor reading against thresholds and generate alerts"""
        alerts = []
        
        # Get custom thresholds from database or use defaults
        thresholds = await self._get_thresholds(field_id)
        
        # Check each sensor type
        checks = [
            (SensorType.SOIL_MOISTURE, sensor_data.get('soil_moisture')),
            (SensorType.TEMPERATURE, sensor_data.get('temperature')),
            (SensorType.HUMIDITY, sensor_data.get('humidity')),
            (SensorType.PH, sensor_data.get('ph'))
        ]
        
        for sensor_type, value in checks:
            if value is None:
                continue
            
            threshold = thresholds.get(sensor_type, self.DEFAULT_THRESHOLDS.get(sensor_type, {}))
            alert = self._check_threshold(device_id, field_id, sensor_type, value, threshold)
            
            if alert:
                alerts.append(alert)
                await self._save_alert(alert)
        
        return alerts
    
    def _check_threshold(
        self,
        device_id: str,
        field_id: str,
        sensor_type: SensorType,
        value: float,
        threshold: Dict
    ) -> Optional[SensorAlert]:
        """Check a value against thresholds"""
        alert_type = None
        message = ""
        threshold_value = None
        
        # Check critical levels first
        if threshold.get('critical_min') and value < threshold['critical_min']:
            alert_type = "critical"
            threshold_value = threshold['critical_min']
            message = f"CRITICAL: {sensor_type.value} is critically low at {value}"
        elif threshold.get('critical_max') and value > threshold['critical_max']:
            alert_type = "critical"
            threshold_value = threshold['critical_max']
            message = f"CRITICAL: {sensor_type.value} is critically high at {value}"
        # Check warning levels
        elif threshold.get('min') and value < threshold['min']:
            alert_type = "low"
            threshold_value = threshold['min']
            message = f"Warning: {sensor_type.value} is low at {value}"
        elif threshold.get('max') and value > threshold['max']:
            alert_type = "high"
            threshold_value = threshold['max']
            message = f"Warning: {sensor_type.value} is high at {value}"
        
        if alert_type:
            return SensorAlert(
                alert_id=str(uuid.uuid4()),
                device_id=device_id,
                field_id=field_id,
                sensor_type=sensor_type,
                alert_type=alert_type,
                current_value=value,
                threshold_value=threshold_value,
                message=message,
                timestamp=datetime.utcnow(),
                acknowledged=False
            )
        
        return None
    
    async def _get_thresholds(self, field_id: str) -> Dict:
        """Get custom thresholds for a field"""
        if not Database.db:
            return self.DEFAULT_THRESHOLDS
        
        thresholds = {}
        cursor = Database.db.sensor_thresholds.find({"field_id": field_id})
        
        async for doc in cursor:
            sensor_type = SensorType(doc['sensor_type'])
            thresholds[sensor_type] = {
                "min": doc.get('min_value'),
                "max": doc.get('max_value'),
                "critical_min": doc.get('critical_min'),
                "critical_max": doc.get('critical_max')
            }
        
        # Merge with defaults
        for sensor_type, default_threshold in self.DEFAULT_THRESHOLDS.items():
            if sensor_type not in thresholds:
                thresholds[sensor_type] = default_threshold
        
        return thresholds
    
    async def _save_alert(self, alert: SensorAlert) -> None:
        """Save alert to database"""
        if Database.db:
            # Check for duplicate recent alerts
            recent = await Database.db.sensor_alerts.find_one({
                "device_id": alert.device_id,
                "sensor_type": alert.sensor_type,
                "alert_type": alert.alert_type,
                "acknowledged": False
            })
            
            if not recent:
                await Database.db.sensor_alerts.insert_one(alert.model_dump())
                logger.info(f"Alert created: {alert.message}")
    
    async def get_active_alerts(self, field_id: Optional[str] = None) -> List[SensorAlert]:
        """Get all unacknowledged alerts"""
        if not Database.db:
            return []
        
        query = {"acknowledged": False}
        if field_id:
            query["field_id"] = field_id
        
        cursor = Database.db.sensor_alerts.find(query).sort("timestamp", -1)
        alerts = await cursor.to_list(length=100)
        
        return [SensorAlert(**a) for a in alerts]
    
    async def acknowledge_alert(self, alert_id: str, user_id: str) -> bool:
        """Acknowledge an alert"""
        if not Database.db:
            return False
        
        result = await Database.db.sensor_alerts.update_one(
            {"alert_id": alert_id},
            {
                "$set": {
                    "acknowledged": True,
                    "acknowledged_by": user_id,
                    "acknowledged_at": datetime.utcnow()
                }
            }
        )
        
        return result.modified_count > 0
