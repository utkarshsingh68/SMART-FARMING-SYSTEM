"""
MQTT Client Manager for IoT Device Communication
Handles sensor data ingestion and irrigation control commands
"""

import json
import asyncio
import logging
from typing import Callable, Dict, Any, Optional
from datetime import datetime
import aiomqtt
from pydantic import ValidationError

from app.core.config import settings
from app.core.database import Database
from app.models.sensor import SensorReading
from app.services.prediction_service import PredictionService

logger = logging.getLogger(__name__)


class MQTTClientManager:
    """MQTT Client Manager for ESP32 communication"""
    
    def __init__(self):
        self.client: Optional[aiomqtt.Client] = None
        self.is_connected: bool = False
        self._message_handlers: Dict[str, Callable] = {}
        self._reconnect_interval = 5
        self._running = False
        
    async def connect(self) -> None:
        """Connect to MQTT broker and start message loop"""
        self._running = True
        asyncio.create_task(self._connection_loop())
        
    async def _connection_loop(self) -> None:
        """Maintain MQTT connection with automatic reconnection"""
        while self._running:
            try:
                async with aiomqtt.Client(
                    hostname=settings.MQTT_BROKER_HOST,
                    port=settings.MQTT_BROKER_PORT,
                    username=settings.MQTT_USERNAME if settings.MQTT_USERNAME else None,
                    password=settings.MQTT_PASSWORD if settings.MQTT_PASSWORD else None,
                    identifier=settings.MQTT_CLIENT_ID
                ) as client:
                    self.client = client
                    self.is_connected = True
                    logger.info(f"Connected to MQTT broker at {settings.MQTT_BROKER_HOST}")
                    
                    # Subscribe to topics
                    await client.subscribe(f"{settings.MQTT_TOPIC_SENSOR_DATA}/#")
                    await client.subscribe(f"{settings.MQTT_TOPIC_DEVICE_STATUS}/#")
                    
                    logger.info("Subscribed to MQTT topics")
                    
                    # Message loop
                    async for message in client.messages:
                        await self._handle_message(message)
                        
            except aiomqtt.MqttError as e:
                self.is_connected = False
                logger.error(f"MQTT connection error: {e}")
                if self._running:
                    logger.info(f"Reconnecting in {self._reconnect_interval} seconds...")
                    await asyncio.sleep(self._reconnect_interval)
            except Exception as e:
                logger.error(f"Unexpected error in MQTT loop: {e}")
                await asyncio.sleep(self._reconnect_interval)
    
    async def _handle_message(self, message: aiomqtt.Message) -> None:
        """Process incoming MQTT messages"""
        topic = str(message.topic)
        
        try:
            payload = json.loads(message.payload.decode())
            logger.debug(f"Received message on {topic}: {payload}")
            
            if settings.MQTT_TOPIC_SENSOR_DATA in topic:
                await self._process_sensor_data(topic, payload)
            elif settings.MQTT_TOPIC_DEVICE_STATUS in topic:
                await self._process_device_status(topic, payload)
                
        except json.JSONDecodeError as e:
            logger.error(f"Invalid JSON in MQTT message: {e}")
        except Exception as e:
            logger.error(f"Error processing MQTT message: {e}")
    
    async def _process_sensor_data(self, topic: str, payload: Dict[str, Any]) -> None:
        """Process and store sensor data from ESP32"""
        try:
            # Extract device ID from topic
            parts = topic.split('/')
            device_id = parts[-1] if len(parts) > 3 else payload.get('device_id', 'unknown')
            
            # Create sensor reading
            sensor_data = SensorReading(
                device_id=device_id,
                field_id=payload.get('field_id', 'default'),
                soil_moisture=payload.get('soil_moisture'),
                nitrogen=payload.get('nitrogen'),
                phosphorus=payload.get('phosphorus'),
                potassium=payload.get('potassium'),
                ph=payload.get('ph'),
                temperature=payload.get('temperature'),
                humidity=payload.get('humidity'),
                light_intensity=payload.get('light_intensity'),
                rainfall=payload.get('rainfall'),
                timestamp=datetime.utcnow()
            )
            
            # Store in database
            if Database.db:
                await Database.db.sensor_readings.insert_one(sensor_data.model_dump())
                logger.info(f"Stored sensor data from device {device_id}")
                
                # Trigger prediction pipeline
                prediction_service = PredictionService()
                predictions = await prediction_service.generate_predictions(sensor_data)
                
                # Check if irrigation needed
                if predictions and predictions.get('irrigation_needed'):
                    await self.send_irrigation_command(device_id, True)
                    
        except ValidationError as e:
            logger.error(f"Invalid sensor data format: {e}")
        except Exception as e:
            logger.error(f"Error processing sensor data: {e}")
    
    async def _process_device_status(self, topic: str, payload: Dict[str, Any]) -> None:
        """Process device status updates"""
        try:
            device_id = payload.get('device_id')
            status = payload.get('status')
            
            if Database.db and device_id:
                await Database.db.devices.update_one(
                    {"device_id": device_id},
                    {
                        "$set": {
                            "status": status,
                            "last_seen": datetime.utcnow(),
                            "battery_level": payload.get('battery_level'),
                            "signal_strength": payload.get('signal_strength')
                        }
                    },
                    upsert=True
                )
                logger.info(f"Updated device status: {device_id} - {status}")
                
        except Exception as e:
            logger.error(f"Error processing device status: {e}")
    
    async def send_irrigation_command(
        self,
        device_id: str,
        turn_on: bool,
        duration_minutes: int = 30,
        zone: int = 1
    ) -> bool:
        """Send irrigation control command to ESP32"""
        if not self.client or not self.is_connected:
            logger.error("MQTT client not connected")
            return False
            
        try:
            command = {
                "device_id": device_id,
                "action": "irrigate" if turn_on else "stop",
                "zone": zone,
                "duration_minutes": duration_minutes,
                "timestamp": datetime.utcnow().isoformat()
            }
            
            topic = f"{settings.MQTT_TOPIC_IRRIGATION_CONTROL}/{device_id}"
            await self.client.publish(topic, json.dumps(command))
            
            # Log irrigation command
            if Database.db:
                await Database.db.irrigation_logs.insert_one({
                    "device_id": device_id,
                    "action": command["action"],
                    "zone": zone,
                    "duration_minutes": duration_minutes,
                    "timestamp": datetime.utcnow(),
                    "source": "automatic"
                })
            
            logger.info(f"Sent irrigation command to {device_id}: {command['action']}")
            return True
            
        except Exception as e:
            logger.error(f"Error sending irrigation command: {e}")
            return False
    
    async def disconnect(self) -> None:
        """Disconnect from MQTT broker"""
        self._running = False
        self.is_connected = False
        logger.info("MQTT client disconnected")
