"""
Model Training Module
Train and evaluate ML models for smart farming predictions
"""

import pickle
import logging
from pathlib import Path
from typing import Dict, Any, Tuple, Optional

import numpy as np
from sklearn.ensemble import RandomForestClassifier, RandomForestRegressor
from sklearn.tree import DecisionTreeClassifier, DecisionTreeRegressor
from sklearn.metrics import (
    accuracy_score, precision_score, recall_score, f1_score,
    mean_squared_error, mean_absolute_error, r2_score,
    classification_report, confusion_matrix
)
import joblib

from config import (
    MODELS_DIR, RANDOM_FOREST_PARAMS, DECISION_TREE_PARAMS, LSTM_PARAMS
)
from data_preprocessing import DataPreprocessor

logger = logging.getLogger(__name__)


class ModelTrainer:
    """Train and evaluate ML models"""
    
    def __init__(self):
        self.preprocessor = DataPreprocessor()
        self.models: Dict[str, Any] = {}
        self.metrics: Dict[str, Dict] = {}
    
    def train_irrigation_models(self, df=None) -> Dict[str, float]:
        """Train Random Forest and Decision Tree for irrigation prediction"""
        logger.info("Training irrigation prediction models...")
        
        # Load or generate data
        if df is None:
            df = self.preprocessor.load_sensor_data()
        
        # Prepare data
        X_train, X_test, y_train, y_test = self.preprocessor.prepare_irrigation_data(df)
        
        # Train Random Forest
        rf_model = RandomForestClassifier(**RANDOM_FOREST_PARAMS)
        rf_model.fit(X_train, y_train)
        rf_pred = rf_model.predict(X_test)
        rf_proba = rf_model.predict_proba(X_test)
        
        rf_metrics = {
            'accuracy': accuracy_score(y_test, rf_pred),
            'precision': precision_score(y_test, rf_pred),
            'recall': recall_score(y_test, rf_pred),
            'f1': f1_score(y_test, rf_pred)
        }
        
        logger.info(f"Random Forest - Accuracy: {rf_metrics['accuracy']:.4f}, F1: {rf_metrics['f1']:.4f}")
        
        # Train Decision Tree
        dt_model = DecisionTreeClassifier(**DECISION_TREE_PARAMS)
        dt_model.fit(X_train, y_train)
        dt_pred = dt_model.predict(X_test)
        
        dt_metrics = {
            'accuracy': accuracy_score(y_test, dt_pred),
            'precision': precision_score(y_test, dt_pred),
            'recall': recall_score(y_test, dt_pred),
            'f1': f1_score(y_test, dt_pred)
        }
        
        logger.info(f"Decision Tree - Accuracy: {dt_metrics['accuracy']:.4f}, F1: {dt_metrics['f1']:.4f}")
        
        # Store models
        self.models['irrigation_rf'] = rf_model
        self.models['irrigation_dt'] = dt_model
        self.metrics['irrigation_rf'] = rf_metrics
        self.metrics['irrigation_dt'] = dt_metrics
        
        # Save models
        self._save_model(rf_model, 'irrigation_rf.pkl')
        self._save_model(dt_model, 'irrigation_dt.pkl')
        
        # Save scaler
        self._save_model(self.preprocessor.get_scaler(), 'irrigation_scaler.pkl')
        
        return {'random_forest': rf_metrics, 'decision_tree': dt_metrics}
    
    def train_crop_recommendation_model(self, df=None) -> Dict[str, float]:
        """Train Random Forest for crop recommendation"""
        logger.info("Training crop recommendation model...")
        
        if df is None:
            df = self.preprocessor.load_sensor_data()
        
        X_train, X_test, y_train, y_test = self.preprocessor.prepare_crop_recommendation_data(df)
        
        # Train Random Forest
        rf_model = RandomForestClassifier(**RANDOM_FOREST_PARAMS)
        rf_model.fit(X_train, y_train)
        rf_pred = rf_model.predict(X_test)
        
        metrics = {
            'accuracy': accuracy_score(y_test, rf_pred),
            'precision_macro': precision_score(y_test, rf_pred, average='macro'),
            'recall_macro': recall_score(y_test, rf_pred, average='macro'),
            'f1_macro': f1_score(y_test, rf_pred, average='macro')
        }
        
        logger.info(f"Crop Recommendation - Accuracy: {metrics['accuracy']:.4f}")
        
        # Feature importance
        feature_importance = dict(zip(
            self.preprocessor.feature_columns,
            rf_model.feature_importances_
        ))
        logger.info(f"Feature importance: {feature_importance}")
        
        self.models['crop_recommendation_rf'] = rf_model
        self.metrics['crop_recommendation'] = metrics
        
        self._save_model(rf_model, 'crop_recommendation_rf.pkl')
        self._save_model(self.preprocessor.get_label_encoder(), 'crop_label_encoder.pkl')
        self._save_model(self.preprocessor.get_scaler(), 'crop_recommendation_scaler.pkl')
        
        return metrics
    
    def train_fertilizer_model(self, df=None) -> Dict[str, float]:
        """Train Decision Tree for fertilizer recommendation"""
        logger.info("Training fertilizer recommendation model...")
        
        if df is None:
            df = self.preprocessor.load_sensor_data()
        
        # For fertilizer, we predict NPK deficiency levels
        features = ['nitrogen', 'phosphorus', 'potassium', 'ph']
        available_features = [f for f in features if f in df.columns]
        
        X = df[available_features].values
        
        # Create target: fertilizer needed (binary for each nutrient)
        y = np.zeros((len(df), 3))  # N, P, K deficiency
        y[:, 0] = (df['nitrogen'] < 50).astype(int)  # N deficiency
        y[:, 1] = (df['phosphorus'] < 35).astype(int)  # P deficiency
        y[:, 2] = (df['potassium'] < 40).astype(int)  # K deficiency
        
        # Train separate models for each nutrient
        metrics = {}
        for i, nutrient in enumerate(['nitrogen', 'phosphorus', 'potassium']):
            dt_model = DecisionTreeClassifier(**DECISION_TREE_PARAMS)
            dt_model.fit(X, y[:, i])
            
            y_pred = dt_model.predict(X)
            metrics[nutrient] = {
                'accuracy': accuracy_score(y[:, i], y_pred),
                'f1': f1_score(y[:, i], y_pred)
            }
            
            self.models[f'fertilizer_{nutrient}_dt'] = dt_model
            self._save_model(dt_model, f'fertilizer_{nutrient}_dt.pkl')
        
        logger.info(f"Fertilizer model metrics: {metrics}")
        self.metrics['fertilizer'] = metrics
        
        return metrics
    
    def train_soil_health_model(self, df=None) -> Dict[str, float]:
        """Train Random Forest for soil health prediction"""
        logger.info("Training soil health prediction model...")
        
        if df is None:
            df = self.preprocessor.load_sensor_data()
        
        features = ['nitrogen', 'phosphorus', 'potassium', 'ph', 'soil_moisture']
        available_features = [f for f in features if f in df.columns]
        
        X = df[available_features].values
        y = df['soil_health_score'].values
        
        # Train Random Forest Regressor
        rf_model = RandomForestRegressor(
            n_estimators=100,
            max_depth=15,
            random_state=42
        )
        rf_model.fit(X, y)
        
        y_pred = rf_model.predict(X)
        
        metrics = {
            'mse': mean_squared_error(y, y_pred),
            'mae': mean_absolute_error(y, y_pred),
            'r2': r2_score(y, y_pred)
        }
        
        logger.info(f"Soil Health - R2: {metrics['r2']:.4f}, MAE: {metrics['mae']:.4f}")
        
        self.models['soil_health_rf'] = rf_model
        self.metrics['soil_health'] = metrics
        
        self._save_model(rf_model, 'soil_health_rf.pkl')
        
        return metrics
    
    def train_yield_lstm(self, df=None) -> Dict[str, float]:
        """Train LSTM model for yield prediction"""
        logger.info("Training LSTM yield prediction model...")
        
        try:
            import tensorflow as tf
            from tensorflow.keras.models import Sequential
            from tensorflow.keras.layers import LSTM, Dense, Dropout
            from tensorflow.keras.callbacks import EarlyStopping
        except ImportError:
            logger.warning("TensorFlow not installed. Skipping LSTM training.")
            return {}
        
        if df is None:
            df = self.preprocessor.load_sensor_data()
        
        # Prepare time series data
        sequence_length = LSTM_PARAMS['sequence_length']
        X, y = self.preprocessor.prepare_time_series_data(df, sequence_length)
        
        # Split data
        split_idx = int(len(X) * 0.8)
        X_train, X_test = X[:split_idx], X[split_idx:]
        y_train, y_test = y[:split_idx], y[split_idx:]
        
        # Build LSTM model
        model = Sequential([
            LSTM(LSTM_PARAMS['units'], input_shape=(sequence_length, X.shape[2]), return_sequences=True),
            Dropout(LSTM_PARAMS['dropout']),
            LSTM(LSTM_PARAMS['units'] // 2),
            Dropout(LSTM_PARAMS['dropout']),
            Dense(32, activation='relu'),
            Dense(1)
        ])
        
        model.compile(optimizer='adam', loss='mse', metrics=['mae'])
        
        # Train
        early_stop = EarlyStopping(patience=10, restore_best_weights=True)
        
        history = model.fit(
            X_train, y_train,
            epochs=LSTM_PARAMS['epochs'],
            batch_size=LSTM_PARAMS['batch_size'],
            validation_split=0.2,
            callbacks=[early_stop],
            verbose=1
        )
        
        # Evaluate
        y_pred = model.predict(X_test)
        
        metrics = {
            'mse': mean_squared_error(y_test, y_pred),
            'mae': mean_absolute_error(y_test, y_pred),
            'r2': r2_score(y_test, y_pred)
        }
        
        logger.info(f"LSTM Yield - R2: {metrics['r2']:.4f}, MAE: {metrics['mae']:.4f}")
        
        # Save model
        model_path = MODELS_DIR / 'yield_lstm.h5'
        model.save(model_path)
        
        self.models['yield_lstm'] = model
        self.metrics['yield_lstm'] = metrics
        
        return metrics
    
    def train_all_models(self) -> Dict[str, Dict]:
        """Train all models"""
        logger.info("Starting training of all models...")
        
        df = self.preprocessor.load_sensor_data()
        
        results = {}
        results['irrigation'] = self.train_irrigation_models(df)
        results['crop_recommendation'] = self.train_crop_recommendation_model(df)
        results['fertilizer'] = self.train_fertilizer_model(df)
        results['soil_health'] = self.train_soil_health_model(df)
        
        try:
            results['yield'] = self.train_yield_lstm(df)
        except Exception as e:
            logger.warning(f"LSTM training failed: {e}")
            results['yield'] = {}
        
        logger.info("All models trained successfully!")
        return results
    
    def _save_model(self, model: Any, filename: str) -> None:
        """Save model to disk"""
        filepath = MODELS_DIR / filename
        
        if filename.endswith('.h5'):
            model.save(filepath)
        else:
            with open(filepath, 'wb') as f:
                pickle.dump(model, f)
        
        logger.info(f"Model saved: {filepath}")
    
    def load_model(self, filename: str) -> Any:
        """Load model from disk"""
        filepath = MODELS_DIR / filename
        
        if not filepath.exists():
            raise FileNotFoundError(f"Model not found: {filepath}")
        
        if filename.endswith('.h5'):
            import tensorflow as tf
            return tf.keras.models.load_model(filepath)
        else:
            with open(filepath, 'rb') as f:
                return pickle.load(f)


def main():
    """Main training script"""
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    trainer = ModelTrainer()
    results = trainer.train_all_models()
    
    print("\n" + "="*50)
    print("Training Results Summary")
    print("="*50)
    
    for model_name, metrics in results.items():
        print(f"\n{model_name.upper()}:")
        if isinstance(metrics, dict):
            for metric_name, value in metrics.items():
                if isinstance(value, dict):
                    for k, v in value.items():
                        print(f"  {metric_name}.{k}: {v:.4f}" if isinstance(v, float) else f"  {metric_name}.{k}: {v}")
                else:
                    print(f"  {metric_name}: {value:.4f}" if isinstance(value, float) else f"  {metric_name}: {value}")


if __name__ == "__main__":
    main()
