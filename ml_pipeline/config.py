"""
ML Pipeline Configuration
"""

from pathlib import Path

# Paths
BASE_DIR = Path(__file__).parent
DATA_DIR = BASE_DIR / "data"
MODELS_DIR = BASE_DIR / "models"
LOGS_DIR = BASE_DIR / "logs"

# Create directories if they don't exist
DATA_DIR.mkdir(exist_ok=True)
MODELS_DIR.mkdir(exist_ok=True)
LOGS_DIR.mkdir(exist_ok=True)

# Model parameters
RANDOM_FOREST_PARAMS = {
    "n_estimators": 100,
    "max_depth": 15,
    "min_samples_split": 5,
    "min_samples_leaf": 2,
    "random_state": 42
}

DECISION_TREE_PARAMS = {
    "max_depth": 10,
    "min_samples_split": 10,
    "min_samples_leaf": 5,
    "random_state": 42
}

LSTM_PARAMS = {
    "units": 64,
    "dropout": 0.2,
    "epochs": 100,
    "batch_size": 32,
    "sequence_length": 24
}

# Feature columns
IRRIGATION_FEATURES = [
    "soil_moisture",
    "temperature",
    "humidity",
    "rainfall",
    "evapotranspiration"
]

CROP_RECOMMENDATION_FEATURES = [
    "nitrogen",
    "phosphorus",
    "potassium",
    "ph",
    "temperature",
    "humidity",
    "rainfall"
]

FERTILIZER_FEATURES = [
    "nitrogen",
    "phosphorus",
    "potassium",
    "ph",
    "crop_type_encoded"
]

YIELD_FEATURES = [
    "soil_moisture",
    "temperature",
    "humidity",
    "nitrogen",
    "phosphorus",
    "potassium",
    "ph",
    "days_since_planting"
]
