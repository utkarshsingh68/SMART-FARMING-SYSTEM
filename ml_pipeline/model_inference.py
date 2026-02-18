"""
Model Inference Module
Load trained models and make predictions
"""

import pickle
import logging
from pathlib import Path
from typing import Dict, Any, List, Optional, Union
import numpy as np

from config import MODELS_DIR

logger = logging.getLogger(__name__)


class ModelInference:
    """Model inference for making predictions"""
    
    def __init__(self):
        self.models: Dict[str, Any] = {}
        self.scalers: Dict[str, Any] = {}
        self.encoders: Dict[str, Any] = {}
        self._load_models()
    
    def _load_models(self) -> None:
        """Load all trained models"""
        model_files = {
            'irrigation_rf': 'irrigation_rf.pkl',
            'irrigation_dt': 'irrigation_dt.pkl',
            'crop_recommendation': 'crop_recommendation_rf.pkl',
            'soil_health': 'soil_health_rf.pkl',
            'fertilizer_nitrogen': 'fertilizer_nitrogen_dt.pkl',
            'fertilizer_phosphorus': 'fertilizer_phosphorus_dt.pkl',
            'fertilizer_potassium': 'fertilizer_potassium_dt.pkl'
        }
        
        scaler_files = {
            'irrigation': 'irrigation_scaler.pkl',
            'crop_recommendation': 'crop_recommendation_scaler.pkl'
        }
        
        encoder_files = {
            'crop': 'crop_label_encoder.pkl'
        }
        
        # Load models
        for name, filename in model_files.items():
            try:
                filepath = MODELS_DIR / filename
                if filepath.exists():
                    with open(filepath, 'rb') as f:
                        self.models[name] = pickle.load(f)
                    logger.info(f"Loaded model: {name}")
            except Exception as e:
                logger.warning(f"Could not load model {name}: {e}")
        
        # Load scalers
        for name, filename in scaler_files.items():
            try:
                filepath = MODELS_DIR / filename
                if filepath.exists():
                    with open(filepath, 'rb') as f:
                        self.scalers[name] = pickle.load(f)
                    logger.info(f"Loaded scaler: {name}")
            except Exception as e:
                logger.warning(f"Could not load scaler {name}: {e}")
        
        # Load encoders
        for name, filename in encoder_files.items():
            try:
                filepath = MODELS_DIR / filename
                if filepath.exists():
                    with open(filepath, 'rb') as f:
                        self.encoders[name] = pickle.load(f)
                    logger.info(f"Loaded encoder: {name}")
            except Exception as e:
                logger.warning(f"Could not load encoder {name}: {e}")
        
        # Load LSTM if available
        try:
            import tensorflow as tf
            lstm_path = MODELS_DIR / 'yield_lstm.h5'
            if lstm_path.exists():
                self.models['yield_lstm'] = tf.keras.models.load_model(lstm_path)
                logger.info("Loaded LSTM model")
        except Exception as e:
            logger.warning(f"Could not load LSTM model: {e}")
    
    def predict_irrigation(
        self,
        soil_moisture: float,
        temperature: float,
        humidity: float,
        model_type: str = 'rf'
    ) -> Dict[str, Any]:
        """Predict if irrigation is needed"""
        model_key = f'irrigation_{model_type}'
        
        if model_key not in self.models:
            # Fallback to rule-based
            return self._rule_based_irrigation(soil_moisture, temperature, humidity)
        
        # Prepare features
        features = np.array([[soil_moisture, temperature, humidity]])
        
        # Scale if scaler available
        if 'irrigation' in self.scalers:
            features = self.scalers['irrigation'].transform(features)
        
        # Predict
        model = self.models[model_key]
        prediction = model.predict(features)[0]
        probability = model.predict_proba(features)[0]
        
        return {
            'irrigation_needed': bool(prediction),
            'confidence': float(max(probability)),
            'probability_no_irrigation': float(probability[0]),
            'probability_irrigation': float(probability[1])
        }
    
    def _rule_based_irrigation(
        self,
        soil_moisture: float,
        temperature: float,
        humidity: float
    ) -> Dict[str, Any]:
        """Rule-based irrigation prediction fallback"""
        irrigation_needed = False
        confidence = 0.7
        
        if soil_moisture < 30:
            irrigation_needed = True
            confidence = 0.95
        elif soil_moisture < 45:
            if temperature > 30 and humidity < 50:
                irrigation_needed = True
                confidence = 0.85
            else:
                irrigation_needed = True
                confidence = 0.70
        elif soil_moisture > 70:
            irrigation_needed = False
            confidence = 0.90
        
        return {
            'irrigation_needed': irrigation_needed,
            'confidence': confidence,
            'method': 'rule_based'
        }
    
    def predict_crop_recommendation(
        self,
        nitrogen: float,
        phosphorus: float,
        potassium: float,
        ph: float,
        temperature: float,
        humidity: float
    ) -> Dict[str, Any]:
        """Recommend suitable crops"""
        if 'crop_recommendation' not in self.models:
            return self._rule_based_crop_recommendation(
                nitrogen, phosphorus, potassium, ph, temperature, humidity
            )
        
        features = np.array([[nitrogen, phosphorus, potassium, ph, temperature, humidity]])
        
        if 'crop_recommendation' in self.scalers:
            features = self.scalers['crop_recommendation'].transform(features)
        
        model = self.models['crop_recommendation']
        prediction = model.predict(features)[0]
        probabilities = model.predict_proba(features)[0]
        
        # Get top crops
        top_indices = np.argsort(probabilities)[::-1][:5]
        
        if 'crop' in self.encoders:
            crops = self.encoders['crop'].inverse_transform(top_indices)
        else:
            crops = [f"Crop_{i}" for i in top_indices]
        
        recommendations = [
            {'crop': crop, 'suitability': float(probabilities[idx])}
            for crop, idx in zip(crops, top_indices)
        ]
        
        return {
            'top_recommendation': crops[0],
            'confidence': float(probabilities[top_indices[0]]),
            'recommendations': recommendations
        }
    
    def _rule_based_crop_recommendation(
        self,
        nitrogen: float,
        phosphorus: float,
        potassium: float,
        ph: float,
        temperature: float,
        humidity: float
    ) -> Dict[str, Any]:
        """Rule-based crop recommendation fallback"""
        recommendations = []
        
        # Rice
        if ph < 7 and humidity > 60 and temperature > 20:
            recommendations.append({'crop': 'Rice', 'suitability': 0.85})
        
        # Wheat
        if 6 <= ph <= 7.5 and 15 <= temperature <= 25:
            recommendations.append({'crop': 'Wheat', 'suitability': 0.80})
        
        # Corn
        if nitrogen > 40 and temperature > 18:
            recommendations.append({'crop': 'Corn', 'suitability': 0.78})
        
        # Cotton
        if temperature > 25 and ph < 8:
            recommendations.append({'crop': 'Cotton', 'suitability': 0.75})
        
        # Default
        if not recommendations:
            recommendations.append({'crop': 'Vegetables', 'suitability': 0.70})
        
        recommendations.sort(key=lambda x: x['suitability'], reverse=True)
        
        return {
            'top_recommendation': recommendations[0]['crop'],
            'confidence': recommendations[0]['suitability'],
            'recommendations': recommendations[:5],
            'method': 'rule_based'
        }
    
    def predict_fertilizer_needs(
        self,
        nitrogen: float,
        phosphorus: float,
        potassium: float,
        ph: float
    ) -> Dict[str, Any]:
        """Predict fertilizer needs"""
        features = np.array([[nitrogen, phosphorus, potassium, ph]])
        
        needs = {}
        
        # Check each nutrient
        for nutrient in ['nitrogen', 'phosphorus', 'potassium']:
            model_key = f'fertilizer_{nutrient}'
            if model_key in self.models:
                prediction = self.models[model_key].predict(features)[0]
                needs[nutrient] = bool(prediction)
            else:
                # Rule-based fallback
                thresholds = {'nitrogen': 50, 'phosphorus': 35, 'potassium': 40}
                actual = {'nitrogen': nitrogen, 'phosphorus': phosphorus, 'potassium': potassium}
                needs[nutrient] = actual[nutrient] < thresholds[nutrient]
        
        # Generate recommendations
        recommendations = []
        if needs.get('nitrogen'):
            recommendations.append({
                'fertilizer': 'Urea (46-0-0)',
                'nutrient': 'Nitrogen',
                'priority': 'high' if nitrogen < 30 else 'medium'
            })
        if needs.get('phosphorus'):
            recommendations.append({
                'fertilizer': 'DAP (18-46-0)',
                'nutrient': 'Phosphorus',
                'priority': 'high' if phosphorus < 20 else 'medium'
            })
        if needs.get('potassium'):
            recommendations.append({
                'fertilizer': 'MOP (0-0-60)',
                'nutrient': 'Potassium',
                'priority': 'high' if potassium < 25 else 'medium'
            })
        
        return {
            'deficiencies': needs,
            'recommendations': recommendations,
            'any_deficiency': any(needs.values())
        }
    
    def predict_soil_health(
        self,
        nitrogen: float,
        phosphorus: float,
        potassium: float,
        ph: float,
        soil_moisture: float
    ) -> Dict[str, Any]:
        """Predict soil health score"""
        if 'soil_health' in self.models:
            features = np.array([[nitrogen, phosphorus, potassium, ph, soil_moisture]])
            score = self.models['soil_health'].predict(features)[0]
        else:
            # Rule-based calculation
            def normalize(val, min_v, max_v):
                return max(0, min(1, (val - min_v) / (max_v - min_v)))
            
            def ph_score(ph):
                return 1 - abs(ph - 6.5) / 3.5
            
            score = (
                normalize(nitrogen, 0, 150) * 25 +
                normalize(phosphorus, 0, 100) * 25 +
                normalize(potassium, 0, 120) * 25 +
                ph_score(ph) * 25
            )
        
        # Determine status
        if score >= 85:
            status = 'excellent'
        elif score >= 70:
            status = 'good'
        elif score >= 55:
            status = 'fair'
        elif score >= 40:
            status = 'poor'
        else:
            status = 'critical'
        
        return {
            'score': float(score),
            'status': status,
            'components': {
                'nitrogen': nitrogen,
                'phosphorus': phosphorus,
                'potassium': potassium,
                'ph': ph,
                'moisture': soil_moisture
            }
        }
    
    def predict_yield(
        self,
        time_series_data: np.ndarray,
        crop_type: str = 'corn'
    ) -> Dict[str, Any]:
        """Predict yield using LSTM"""
        base_yields = {
            'rice': 4.5, 'wheat': 3.5, 'corn': 5.0,
            'cotton': 2.5, 'soybean': 2.8
        }
        
        if 'yield_lstm' in self.models and len(time_series_data) >= 24:
            # Use LSTM
            X = time_series_data[-24:].reshape(1, 24, -1)
            prediction = self.models['yield_lstm'].predict(X, verbose=0)[0][0]
        else:
            # Rule-based estimation
            base = base_yields.get(crop_type.lower(), 4.0)
            avg_conditions = np.mean(time_series_data, axis=0) if len(time_series_data) > 0 else [50, 25, 60]
            
            modifier = 1.0
            if len(avg_conditions) >= 3:
                # Soil moisture impact
                if 40 <= avg_conditions[0] <= 70:
                    modifier *= 1.1
                elif avg_conditions[0] < 30 or avg_conditions[0] > 80:
                    modifier *= 0.85
            
            prediction = base * modifier
        
        return {
            'predicted_yield': float(prediction),
            'yield_range': {
                'min': float(prediction * 0.85),
                'max': float(prediction * 1.15)
            },
            'unit': 'tons/hectare',
            'crop_type': crop_type
        }


# Singleton instance
_inference = None

def get_inference() -> ModelInference:
    """Get singleton inference instance"""
    global _inference
    if _inference is None:
        _inference = ModelInference()
    return _inference


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    
    inference = ModelInference()
    
    # Test predictions
    print("\n=== Irrigation Prediction ===")
    result = inference.predict_irrigation(35, 28, 55)
    print(f"Result: {result}")
    
    print("\n=== Crop Recommendation ===")
    result = inference.predict_crop_recommendation(60, 45, 50, 6.5, 25, 65)
    print(f"Result: {result}")
    
    print("\n=== Fertilizer Needs ===")
    result = inference.predict_fertilizer_needs(35, 25, 30, 6.5)
    print(f"Result: {result}")
    
    print("\n=== Soil Health ===")
    result = inference.predict_soil_health(60, 45, 50, 6.5, 55)
    print(f"Result: {result}")
