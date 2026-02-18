# Models module initialization
from app.models.user import User, UserCreate, UserInDB, Token, TokenData
from app.models.sensor import SensorReading, SensorDataResponse
from app.models.device import Device, DeviceCreate, DeviceStatus
from app.models.prediction import Prediction, IrrigationPrediction, CropRecommendation
from app.models.irrigation import IrrigationLog, IrrigationCommand
from app.models.chat import ChatMessage, ChatHistory
