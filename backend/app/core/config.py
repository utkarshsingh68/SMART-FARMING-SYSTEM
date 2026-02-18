"""
Application Configuration using Pydantic Settings
Environment-based configuration management
"""

from pydantic_settings import BaseSettings
from pydantic import Field
from typing import List
from functools import lru_cache


class Settings(BaseSettings):
    """Application settings loaded from environment variables"""
    
    # Project
    PROJECT_NAME: str = "Smart Precision Farming System"
    DEBUG: bool = Field(default=False)
    ENVIRONMENT: str = Field(default="production")
    
    # Security
    SECRET_KEY: str = Field(default="your-super-secret-key-change-in-production")
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7
    
    # MongoDB
    MONGODB_URL: str = Field(default="mongodb://localhost:27017")
    MONGODB_DB_NAME: str = Field(default="smart_farming")
    
    # MQTT Broker
    MQTT_BROKER_HOST: str = Field(default="localhost")
    MQTT_BROKER_PORT: int = Field(default=1883)
    MQTT_USERNAME: str = Field(default="")
    MQTT_PASSWORD: str = Field(default="")
    MQTT_CLIENT_ID: str = Field(default="smart-farming-backend")
    
    # MQTT Topics
    MQTT_TOPIC_SENSOR_DATA: str = "farm/sensors/data"
    MQTT_TOPIC_IRRIGATION_CONTROL: str = "farm/irrigation/control"
    MQTT_TOPIC_DEVICE_STATUS: str = "farm/devices/status"
    
    # Groq API (for chatbot)
    GROQ_API_KEY: str = Field(default="")
    GROQ_MODEL: str = Field(default="llama-3.3-70b-versatile")
    
    # OpenAI (legacy)
    OPENAI_API_KEY: str = Field(default="")
    OPENAI_MODEL: str = Field(default="gpt-4")
    
    # Redis (for caching)
    REDIS_URL: str = Field(default="redis://localhost:6379")
    
    # ML Models
    ML_MODELS_PATH: str = Field(default="./ml_models")
    
    # CORS
    CORS_ORIGINS: List[str] = Field(default=["http://localhost:3000", "http://localhost:5173"])
    
    # Rate Limiting
    RATE_LIMIT_REQUESTS: int = 100
    RATE_LIMIT_PERIOD: int = 60  # seconds
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = True


@lru_cache()
def get_settings() -> Settings:
    """Get cached settings instance"""
    return Settings()


settings = get_settings()
