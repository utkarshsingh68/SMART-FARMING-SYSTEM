"""
Data Preprocessing Module
Handles data loading, cleaning, and feature engineering
"""

import pandas as pd
import numpy as np
from sklearn.preprocessing import StandardScaler, LabelEncoder, MinMaxScaler
from sklearn.model_selection import train_test_split
from typing import Tuple, Dict, Optional, List
import logging
from pathlib import Path

from config import DATA_DIR, IRRIGATION_FEATURES, CROP_RECOMMENDATION_FEATURES

logger = logging.getLogger(__name__)


class DataPreprocessor:
    """Data preprocessing for ML models"""
    
    def __init__(self):
        self.scaler = StandardScaler()
        self.label_encoder = LabelEncoder()
        self.feature_columns: List[str] = []
        
    def load_sensor_data(self, filepath: Optional[Path] = None) -> pd.DataFrame:
        """Load sensor data from CSV or generate synthetic data"""
        if filepath and filepath.exists():
            return pd.read_csv(filepath)
        
        # Generate synthetic training data
        logger.info("Generating synthetic sensor data for training...")
        return self._generate_synthetic_data()
    
    def _generate_synthetic_data(self, n_samples: int = 10000) -> pd.DataFrame:
        """Generate synthetic sensor data for model training"""
        np.random.seed(42)
        
        data = {
            'soil_moisture': np.random.uniform(10, 95, n_samples),
            'temperature': np.random.uniform(5, 45, n_samples),
            'humidity': np.random.uniform(20, 95, n_samples),
            'nitrogen': np.random.uniform(10, 150, n_samples),
            'phosphorus': np.random.uniform(5, 100, n_samples),
            'potassium': np.random.uniform(10, 120, n_samples),
            'ph': np.random.uniform(4.5, 9.0, n_samples),
            'rainfall': np.random.uniform(0, 50, n_samples),
            'light_intensity': np.random.uniform(1000, 100000, n_samples),
        }
        
        df = pd.DataFrame(data)
        
        # Generate target variables based on realistic rules
        
        # Irrigation needed (binary)
        df['irrigation_needed'] = (
            (df['soil_moisture'] < 40) |
            ((df['soil_moisture'] < 55) & (df['temperature'] > 30) & (df['humidity'] < 50))
        ).astype(int)
        
        # Add noise
        noise_idx = np.random.choice(n_samples, int(n_samples * 0.05), replace=False)
        df.loc[noise_idx, 'irrigation_needed'] = 1 - df.loc[noise_idx, 'irrigation_needed']
        
        # Crop type recommendation (for crop recommendation model)
        conditions = []
        for idx in range(n_samples):
            if df.loc[idx, 'ph'] < 5.5:
                crop = 'rice' if df.loc[idx, 'humidity'] > 70 else 'potato'
            elif df.loc[idx, 'ph'] > 7.5:
                crop = 'cotton' if df.loc[idx, 'temperature'] > 25 else 'wheat'
            elif df.loc[idx, 'nitrogen'] > 80:
                crop = 'corn' if df.loc[idx, 'temperature'] > 20 else 'wheat'
            elif df.loc[idx, 'humidity'] > 70 and df.loc[idx, 'temperature'] > 25:
                crop = 'rice'
            elif df.loc[idx, 'temperature'] < 20:
                crop = 'wheat'
            else:
                crop = np.random.choice(['corn', 'soybean', 'vegetables'])
            conditions.append(crop)
        
        df['recommended_crop'] = conditions
        
        # Soil health score (0-100)
        df['soil_health_score'] = (
            self._normalize(df['nitrogen'], 0, 150) * 25 +
            self._normalize(df['phosphorus'], 0, 100) * 25 +
            self._normalize(df['potassium'], 0, 120) * 25 +
            self._ph_score(df['ph']) * 25
        )
        
        # Yield estimate (tons/hectare)
        df['yield_estimate'] = (
            3 +
            (df['soil_health_score'] / 100) * 2 +
            self._normalize(df['soil_moisture'], 30, 70) * 1.5 +
            np.random.uniform(-0.5, 0.5, n_samples)
        )
        
        return df
    
    def _normalize(self, series: pd.Series, min_val: float, max_val: float) -> pd.Series:
        """Normalize series to 0-1 range"""
        return ((series - min_val) / (max_val - min_val)).clip(0, 1)
    
    def _ph_score(self, ph: pd.Series) -> pd.Series:
        """Calculate pH score (optimal around 6.5)"""
        return 1 - np.abs(ph - 6.5) / 3.5
    
    def prepare_irrigation_data(
        self,
        df: pd.DataFrame,
        test_size: float = 0.2
    ) -> Tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
        """Prepare data for irrigation prediction model"""
        
        features = ['soil_moisture', 'temperature', 'humidity']
        available_features = [f for f in features if f in df.columns]
        
        X = df[available_features].values
        y = df['irrigation_needed'].values
        
        # Scale features
        X_scaled = self.scaler.fit_transform(X)
        
        # Split data
        X_train, X_test, y_train, y_test = train_test_split(
            X_scaled, y, test_size=test_size, random_state=42, stratify=y
        )
        
        self.feature_columns = available_features
        
        return X_train, X_test, y_train, y_test
    
    def prepare_crop_recommendation_data(
        self,
        df: pd.DataFrame,
        test_size: float = 0.2
    ) -> Tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
        """Prepare data for crop recommendation model"""
        
        features = ['nitrogen', 'phosphorus', 'potassium', 'ph', 'temperature', 'humidity']
        available_features = [f for f in features if f in df.columns]
        
        X = df[available_features].values
        
        # Encode crop labels
        y = self.label_encoder.fit_transform(df['recommended_crop'])
        
        # Scale features
        X_scaled = self.scaler.fit_transform(X)
        
        # Split data
        X_train, X_test, y_train, y_test = train_test_split(
            X_scaled, y, test_size=test_size, random_state=42, stratify=y
        )
        
        self.feature_columns = available_features
        
        return X_train, X_test, y_train, y_test
    
    def prepare_time_series_data(
        self,
        df: pd.DataFrame,
        sequence_length: int = 24,
        target_col: str = 'yield_estimate'
    ) -> Tuple[np.ndarray, np.ndarray]:
        """Prepare time series data for LSTM model"""
        
        features = ['soil_moisture', 'temperature', 'humidity', 'nitrogen', 'phosphorus', 'potassium']
        available_features = [f for f in features if f in df.columns]
        
        data = df[available_features].values
        target = df[target_col].values
        
        # Scale data
        scaler = MinMaxScaler()
        data_scaled = scaler.fit_transform(data)
        
        # Create sequences
        X, y = [], []
        for i in range(len(data_scaled) - sequence_length):
            X.append(data_scaled[i:i + sequence_length])
            y.append(target[i + sequence_length])
        
        return np.array(X), np.array(y)
    
    def get_label_encoder(self) -> LabelEncoder:
        """Return the label encoder for crop decoding"""
        return self.label_encoder
    
    def get_scaler(self) -> StandardScaler:
        """Return the fitted scaler"""
        return self.scaler


def create_sample_dataset() -> None:
    """Create and save sample dataset for training"""
    preprocessor = DataPreprocessor()
    df = preprocessor._generate_synthetic_data(n_samples=10000)
    
    output_path = DATA_DIR / "sensor_data_training.csv"
    df.to_csv(output_path, index=False)
    logger.info(f"Sample dataset saved to {output_path}")


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    create_sample_dataset()
