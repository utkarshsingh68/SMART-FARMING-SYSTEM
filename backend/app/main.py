"""
Smart Precision Farming System - Main FastAPI Application
Production-ready backend with MQTT integration, ML predictions, and REST API
"""

from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
import logging

from app.core.config import settings
from app.core.database import Database
from app.core.mqtt_client import MQTTClientManager
from app.api import auth, sensors, predictions, irrigation, chatbot, analytics, devices

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager for startup and shutdown events"""
    # Startup
    logger.info("Starting Smart Precision Farming System...")
    
    # Initialize database connection (optional in demo mode)
    try:
        await Database.connect()
        app.state.db_connected = True
        logger.info("Database connected successfully")
    except Exception as e:
        logger.warning(f"Database connection failed: {e}. Running in DEMO MODE.")
        app.state.db_connected = False
    
    # Initialize MQTT client (optional in demo mode)
    try:
        mqtt_manager = MQTTClientManager()
        await mqtt_manager.connect()
        app.state.mqtt_manager = mqtt_manager
        app.state.mqtt_connected = True
        logger.info("MQTT client connected successfully")
    except Exception as e:
        logger.warning(f"MQTT connection failed: {e}. Running without MQTT.")
        app.state.mqtt_manager = None
        app.state.mqtt_connected = False
    
    yield
    
    # Shutdown
    logger.info("Shutting down Smart Precision Farming System...")
    if app.state.mqtt_connected and app.state.mqtt_manager:
        await app.state.mqtt_manager.disconnect()
    if app.state.db_connected:
        await Database.disconnect()
    logger.info("Cleanup completed")


app = FastAPI(
    title=settings.PROJECT_NAME,
    description="Smart Precision Farming System with IoT sensors, ML predictions, and AI chatbot",
    version="1.0.0",
    docs_url="/api/docs",
    redoc_url="/api/redoc",
    openapi_url="/api/openapi.json",
    lifespan=lifespan
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# GZip compression
app.add_middleware(GZipMiddleware, minimum_size=1000)

# Include routers
app.include_router(auth.router, prefix="/api/auth", tags=["Authentication"])
app.include_router(sensors.router, prefix="/api/sensors", tags=["Sensors"])
app.include_router(predictions.router, prefix="/api/predictions", tags=["ML Predictions"])
app.include_router(irrigation.router, prefix="/api/irrigation", tags=["Irrigation Control"])
app.include_router(chatbot.router, prefix="/api/chatbot", tags=["AI Chatbot"])
app.include_router(analytics.router, prefix="/api/analytics", tags=["Analytics"])
app.include_router(devices.router, prefix="/api/devices", tags=["Device Management"])


@app.get("/", tags=["Health"])
async def root():
    """Root endpoint - health check"""
    return {
        "status": "healthy",
        "service": settings.PROJECT_NAME,
        "version": "1.0.0"
    }


@app.get("/health", tags=["Health"])
async def health_check():
    """Detailed health check endpoint"""
    db_status = await Database.health_check()
    return {
        "status": "healthy",
        "database": db_status,
        "mqtt": app.state.mqtt_manager.is_connected if hasattr(app.state, 'mqtt_manager') else False
    }
