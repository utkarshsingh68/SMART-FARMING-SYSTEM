"""
Database Connection Manager for MongoDB
Async MongoDB operations using Motor
"""

from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase
from pymongo.errors import ConnectionFailure
import logging
from typing import Optional

from app.core.config import settings

logger = logging.getLogger(__name__)


class Database:
    """MongoDB Database Manager"""
    
    client: Optional[AsyncIOMotorClient] = None
    db: Optional[AsyncIOMotorDatabase] = None
    
    @classmethod
    async def connect(cls) -> None:
        """Establish database connection"""
        try:
            cls.client = AsyncIOMotorClient(
                settings.MONGODB_URL,
                maxPoolSize=50,
                minPoolSize=10,
                serverSelectionTimeoutMS=5000
            )
            cls.db = cls.client[settings.MONGODB_DB_NAME]
            
            # Verify connection
            await cls.client.admin.command('ping')
            logger.info(f"Connected to MongoDB: {settings.MONGODB_DB_NAME}")
            
            # Create indexes
            await cls._create_indexes()
            
        except ConnectionFailure as e:
            logger.error(f"Failed to connect to MongoDB: {e}")
            raise
    
    @classmethod
    async def disconnect(cls) -> None:
        """Close database connection"""
        if cls.client:
            cls.client.close()
            logger.info("Disconnected from MongoDB")
    
    @classmethod
    async def health_check(cls) -> bool:
        """Check database connection health"""
        try:
            if cls.client:
                await cls.client.admin.command('ping')
                return True
        except Exception:
            pass
        return False
    
    @classmethod
    async def _create_indexes(cls) -> None:
        """Create necessary database indexes for performance"""
        try:
            # Sensor data indexes
            await cls.db.sensor_readings.create_index([("timestamp", -1)])
            await cls.db.sensor_readings.create_index([("device_id", 1), ("timestamp", -1)])
            await cls.db.sensor_readings.create_index([("field_id", 1), ("timestamp", -1)])
            
            # User indexes
            await cls.db.users.create_index([("email", 1)], unique=True)
            await cls.db.users.create_index([("username", 1)], unique=True)
            
            # Device indexes
            await cls.db.devices.create_index([("device_id", 1)], unique=True)
            await cls.db.devices.create_index([("field_id", 1)])
            
            # Irrigation logs
            await cls.db.irrigation_logs.create_index([("timestamp", -1)])
            await cls.db.irrigation_logs.create_index([("device_id", 1), ("timestamp", -1)])
            
            # Predictions
            await cls.db.predictions.create_index([("timestamp", -1)])
            await cls.db.predictions.create_index([("prediction_type", 1), ("timestamp", -1)])
            
            # Chat history
            await cls.db.chat_history.create_index([("user_id", 1), ("timestamp", -1)])
            
            logger.info("Database indexes created successfully")
            
        except Exception as e:
            logger.error(f"Error creating indexes: {e}")


# Database dependency
async def get_database() -> AsyncIOMotorDatabase:
    """FastAPI dependency for database access"""
    if Database.db is None:
        await Database.connect()
    return Database.db
