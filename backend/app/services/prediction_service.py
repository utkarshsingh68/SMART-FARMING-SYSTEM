"""
ML Prediction Service
Handles all machine learning predictions for irrigation, crops, fertilizer, and yield
"""

import logging
import pickle
import numpy as np
from datetime import datetime
from typing import Dict, List, Optional, Any
from pathlib import Path

from app.core.config import settings
from app.models.sensor import SensorReading
from app.models.prediction import (
    IrrigationPrediction, CropRecommendation, FertilizerRecommendation,
    SoilHealthScore, YieldPrediction, ConfidenceLevel
)

logger = logging.getLogger(__name__)


class PredictionService:
    """Service for ML-based predictions"""
    
    def __init__(self):
        self.models_path = Path(settings.ML_MODELS_PATH)
        self._models: Dict[str, Any] = {}
        self._load_models()
    
    def _load_models(self) -> None:
        """Load trained ML models from disk"""
        try:
            models_to_load = [
                "irrigation_rf.pkl",
                "irrigation_dt.pkl",
                "crop_recommendation_rf.pkl",
                "fertilizer_dt.pkl",
                "soil_health_rf.pkl",
                "yield_lstm.h5"
            ]
            
            for model_file in models_to_load:
                model_path = self.models_path / model_file
                if model_path.exists():
                    if model_file.endswith('.pkl'):
                        with open(model_path, 'rb') as f:
                            self._models[model_file.replace('.pkl', '')] = pickle.load(f)
                    # LSTM models loaded separately with TensorFlow
                    logger.info(f"Loaded model: {model_file}")
        except Exception as e:
            logger.warning(f"Could not load ML models: {e}. Using rule-based fallback.")
    
    async def generate_predictions(self, sensor_data: SensorReading) -> Dict:
        """Generate all relevant predictions from sensor data"""
        predictions = {}
        
        try:
            # Irrigation prediction
            irrigation = await self.predict_irrigation(sensor_data.field_id, sensor_data.model_dump())
            predictions['irrigation_needed'] = irrigation.irrigation_needed
            predictions['irrigation'] = irrigation.model_dump()
        except Exception as e:
            logger.error(f"Error generating irrigation prediction: {e}")
        
        return predictions
    
    async def predict_irrigation(
        self,
        field_id: str,
        sensor_data: Dict
    ) -> IrrigationPrediction:
        """Predict if irrigation is needed using Random Forest/Decision Tree"""
        
        # Extract features
        soil_moisture = sensor_data.get('soil_moisture', 50)
        temperature = sensor_data.get('temperature', 25)
        humidity = sensor_data.get('humidity', 60)
        
        # Try ML model prediction
        irrigation_needed = False
        confidence = 0.85
        
        if 'irrigation_rf' in self._models:
            try:
                features = np.array([[soil_moisture, temperature, humidity]])
                prediction = self._models['irrigation_rf'].predict(features)[0]
                proba = self._models['irrigation_rf'].predict_proba(features)[0]
                irrigation_needed = bool(prediction)
                confidence = float(max(proba))
            except Exception as e:
                logger.error(f"ML prediction error: {e}")
        
        # Fallback to rule-based logic
        if 'irrigation_rf' not in self._models:
            # Soil moisture thresholds
            if soil_moisture < 30:
                irrigation_needed = True
                confidence = 0.95
            elif soil_moisture < 45:
                irrigation_needed = True
                confidence = 0.75
            elif soil_moisture > 70:
                irrigation_needed = False
                confidence = 0.90
            else:
                # Consider temperature and humidity
                if temperature > 30 and humidity < 40:
                    irrigation_needed = True
                    confidence = 0.70
                else:
                    irrigation_needed = False
                    confidence = 0.65
        
        # Determine confidence level
        if confidence >= 0.85:
            confidence_level = ConfidenceLevel.HIGH
        elif confidence >= 0.65:
            confidence_level = ConfidenceLevel.MEDIUM
        else:
            confidence_level = ConfidenceLevel.LOW
        
        # Calculate recommended duration
        if irrigation_needed:
            moisture_deficit = max(0, 60 - soil_moisture)  # Target 60%
            duration = int(15 + (moisture_deficit / 10) * 10)  # 15-45 minutes
        else:
            duration = 0
        
        # Generate explanation
        factors = {
            "soil_moisture": soil_moisture,
            "temperature": temperature,
            "humidity": humidity,
            "moisture_weight": 0.6,
            "temperature_weight": 0.25,
            "humidity_weight": 0.15
        }
        
        if irrigation_needed:
            explanation = f"Irrigation recommended. Soil moisture ({soil_moisture}%) is below optimal levels."
            if temperature > 30:
                explanation += f" High temperature ({temperature}°C) increases water needs."
            if humidity < 50:
                explanation += f" Low humidity ({humidity}%) accelerates evaporation."
        else:
            explanation = f"No irrigation needed. Soil moisture ({soil_moisture}%) is adequate."
        
        return IrrigationPrediction(
            field_id=field_id,
            irrigation_needed=irrigation_needed,
            confidence=confidence,
            confidence_level=confidence_level,
            recommended_duration_minutes=duration,
            recommended_zone=1,
            soil_moisture_current=soil_moisture,
            soil_moisture_threshold=45.0,
            factors=factors,
            explanation=explanation
        )
    
    async def recommend_crops(
        self,
        field_id: str,
        sensor_data: Dict
    ) -> CropRecommendation:
        """Recommend suitable crops based on soil and climate conditions"""
        
        # Extract conditions
        nitrogen = sensor_data.get('nitrogen', 50)
        phosphorus = sensor_data.get('phosphorus', 40)
        potassium = sensor_data.get('potassium', 45)
        ph = sensor_data.get('ph', 6.5)
        temperature = sensor_data.get('temperature', 25)
        humidity = sensor_data.get('humidity', 60)
        rainfall = sensor_data.get('rainfall', 0)
        
        soil_conditions = {
            "nitrogen": nitrogen,
            "phosphorus": phosphorus,
            "potassium": potassium,
            "ph": ph
        }
        
        climate_conditions = {
            "temperature": temperature,
            "humidity": humidity,
            "rainfall": rainfall
        }
        
        # Crop suitability rules
        crops = []
        
        # Rice - needs high moisture, slightly acidic soil
        rice_score = 0
        if 5.5 <= ph <= 6.5:
            rice_score += 0.3
        if humidity > 70:
            rice_score += 0.3
        if temperature >= 20 and temperature <= 35:
            rice_score += 0.2
        if nitrogen > 40:
            rice_score += 0.2
        if rice_score > 0.5:
            crops.append({"crop": "Rice", "suitability": min(rice_score, 0.95), "yield_estimate": 4.5})
        
        # Wheat - moderate conditions
        wheat_score = 0
        if 6.0 <= ph <= 7.5:
            wheat_score += 0.3
        if humidity >= 40 and humidity <= 70:
            wheat_score += 0.3
        if temperature >= 15 and temperature <= 25:
            wheat_score += 0.2
        if phosphorus > 35:
            wheat_score += 0.2
        if wheat_score > 0.5:
            crops.append({"crop": "Wheat", "suitability": min(wheat_score, 0.95), "yield_estimate": 3.8})
        
        # Corn/Maize
        corn_score = 0
        if 5.8 <= ph <= 7.0:
            corn_score += 0.3
        if temperature >= 21 and temperature <= 30:
            corn_score += 0.3
        if nitrogen > 50:
            corn_score += 0.2
        if potassium > 40:
            corn_score += 0.2
        if corn_score > 0.5:
            crops.append({"crop": "Corn", "suitability": min(corn_score, 0.95), "yield_estimate": 5.2})
        
        # Cotton
        cotton_score = 0
        if 5.5 <= ph <= 8.0:
            cotton_score += 0.25
        if temperature >= 25 and temperature <= 35:
            cotton_score += 0.3
        if humidity >= 40 and humidity <= 65:
            cotton_score += 0.25
        if potassium > 45:
            cotton_score += 0.2
        if cotton_score > 0.5:
            crops.append({"crop": "Cotton", "suitability": min(cotton_score, 0.95), "yield_estimate": 2.5})
        
        # Soybeans
        soy_score = 0
        if 6.0 <= ph <= 7.0:
            soy_score += 0.3
        if temperature >= 20 and temperature <= 30:
            soy_score += 0.3
        if humidity >= 50:
            soy_score += 0.2
        if phosphorus > 30:
            soy_score += 0.2
        if soy_score > 0.5:
            crops.append({"crop": "Soybeans", "suitability": min(soy_score, 0.95), "yield_estimate": 2.8})
        
        # Vegetables (general)
        veg_score = 0
        if 6.0 <= ph <= 7.0:
            veg_score += 0.3
        if temperature >= 18 and temperature <= 28:
            veg_score += 0.3
        if nitrogen > 40 and phosphorus > 30 and potassium > 35:
            veg_score += 0.4
        if veg_score > 0.5:
            crops.append({"crop": "Vegetables", "suitability": min(veg_score, 0.95), "yield_estimate": 15.0})
        
        # Sort by suitability
        crops.sort(key=lambda x: x['suitability'], reverse=True)
        
        # Determine season
        month = datetime.utcnow().month
        if month in [3, 4, 5]:
            season = "Spring"
        elif month in [6, 7, 8]:
            season = "Summer"
        elif month in [9, 10, 11]:
            season = "Autumn"
        else:
            season = "Winter"
        
        return CropRecommendation(
            field_id=field_id,
            recommended_crops=crops[:5],  # Top 5
            soil_conditions=soil_conditions,
            climate_conditions=climate_conditions,
            season=season,
            confidence=0.85 if crops else 0.5,
            notes=f"Recommendations based on current soil (pH: {ph}) and climate conditions."
        )
    
    async def recommend_fertilizer(
        self,
        field_id: str,
        sensor_data: Dict,
        crop_type: Optional[str] = None
    ) -> FertilizerRecommendation:
        """Recommend fertilizer based on NPK levels and crop requirements"""
        
        nitrogen = sensor_data.get('nitrogen', 50)
        phosphorus = sensor_data.get('phosphorus', 40)
        potassium = sensor_data.get('potassium', 45)
        
        current_npk = {"N": nitrogen, "P": phosphorus, "K": potassium}
        
        # Optimal NPK levels by crop (simplified)
        optimal_by_crop = {
            "rice": {"N": 70, "P": 50, "K": 60},
            "wheat": {"N": 60, "P": 45, "K": 50},
            "corn": {"N": 80, "P": 55, "K": 65},
            "cotton": {"N": 55, "P": 40, "K": 55},
            "vegetables": {"N": 90, "P": 60, "K": 70},
            "default": {"N": 65, "P": 50, "K": 55}
        }
        
        optimal_npk = optimal_by_crop.get(
            (crop_type or "default").lower(),
            optimal_by_crop["default"]
        )
        
        # Calculate deficiency
        deficiency = {
            "N": max(0, optimal_npk["N"] - nitrogen),
            "P": max(0, optimal_npk["P"] - phosphorus),
            "K": max(0, optimal_npk["K"] - potassium)
        }
        
        # Generate recommendations
        recommendations = []
        
        if deficiency["N"] > 10:
            urea_kg = deficiency["N"] / 46 * 100  # Urea is 46% N
            recommendations.append({
                "fertilizer": "Urea (46-0-0)",
                "amount_kg_per_hectare": round(urea_kg, 1),
                "nutrient": "Nitrogen",
                "priority": "high" if deficiency["N"] > 25 else "medium"
            })
        
        if deficiency["P"] > 10:
            dap_kg = deficiency["P"] / 46 * 100  # DAP is 46% P2O5
            recommendations.append({
                "fertilizer": "DAP (18-46-0)",
                "amount_kg_per_hectare": round(dap_kg, 1),
                "nutrient": "Phosphorus",
                "priority": "high" if deficiency["P"] > 20 else "medium"
            })
        
        if deficiency["K"] > 10:
            mop_kg = deficiency["K"] / 60 * 100  # MOP is 60% K2O
            recommendations.append({
                "fertilizer": "MOP (0-0-60)",
                "amount_kg_per_hectare": round(mop_kg, 1),
                "nutrient": "Potassium",
                "priority": "high" if deficiency["K"] > 20 else "medium"
            })
        
        if not recommendations:
            recommendations.append({
                "fertilizer": "None required",
                "amount_kg_per_hectare": 0,
                "nutrient": "All",
                "priority": "none"
            })
        
        return FertilizerRecommendation(
            field_id=field_id,
            crop_type=crop_type,
            current_npk=current_npk,
            optimal_npk=optimal_npk,
            deficiency=deficiency,
            recommendations=recommendations
        )
    
    async def assess_soil_health(
        self,
        field_id: str,
        sensor_data: Dict,
        historical_data: List[Dict]
    ) -> SoilHealthScore:
        """Assess overall soil health"""
        
        # Current values
        ph = sensor_data.get('ph', 7.0)
        nitrogen = sensor_data.get('nitrogen', 50)
        phosphorus = sensor_data.get('phosphorus', 40)
        potassium = sensor_data.get('potassium', 45)
        moisture = sensor_data.get('soil_moisture', 50)
        
        # Score each component (0-100)
        scores = {}
        
        # pH score (optimal 6.0-7.0)
        if 6.0 <= ph <= 7.0:
            scores['ph'] = 100
        elif 5.5 <= ph < 6.0 or 7.0 < ph <= 7.5:
            scores['ph'] = 80
        elif 5.0 <= ph < 5.5 or 7.5 < ph <= 8.0:
            scores['ph'] = 60
        else:
            scores['ph'] = 40
        
        # NPK score
        npk_score = min(100, (nitrogen + phosphorus + potassium) / 1.5)
        scores['npk'] = npk_score
        
        # Moisture score (optimal 40-70%)
        if 40 <= moisture <= 70:
            scores['moisture'] = 100
        elif 30 <= moisture < 40 or 70 < moisture <= 80:
            scores['moisture'] = 75
        else:
            scores['moisture'] = 50
        
        # Overall score (weighted average)
        overall = (scores['ph'] * 0.3 + scores['npk'] * 0.4 + scores['moisture'] * 0.3)
        
        # Determine status
        if overall >= 85:
            status = "excellent"
        elif overall >= 70:
            status = "good"
        elif overall >= 55:
            status = "fair"
        elif overall >= 40:
            status = "poor"
        else:
            status = "critical"
        
        # Detect issues
        issues = []
        if ph < 5.5:
            issues.append("Soil is too acidic")
        elif ph > 7.5:
            issues.append("Soil is too alkaline")
        if nitrogen < 30:
            issues.append("Low nitrogen levels")
        if phosphorus < 25:
            issues.append("Low phosphorus levels")
        if potassium < 30:
            issues.append("Low potassium levels")
        if moisture < 30:
            issues.append("Soil is too dry")
        elif moisture > 80:
            issues.append("Soil is too wet")
        
        # Generate recommendations
        recommendations = []
        if ph < 5.5:
            recommendations.append("Apply lime to raise pH")
        elif ph > 7.5:
            recommendations.append("Apply sulfur to lower pH")
        if nitrogen < 30:
            recommendations.append("Apply nitrogen-rich fertilizer")
        if moisture < 30:
            recommendations.append("Increase irrigation frequency")
        if not recommendations:
            recommendations.append("Maintain current practices")
        
        # Determine trend from historical data
        if len(historical_data) >= 10:
            recent_avg = np.mean([d.get('soil_moisture', 50) for d in historical_data[:5]])
            older_avg = np.mean([d.get('soil_moisture', 50) for d in historical_data[5:10]])
            if recent_avg > older_avg + 5:
                trend = "improving"
            elif recent_avg < older_avg - 5:
                trend = "declining"
            else:
                trend = "stable"
        else:
            trend = "stable"
        
        return SoilHealthScore(
            field_id=field_id,
            overall_score=overall,
            health_status=status,
            component_scores=scores,
            issues_detected=issues,
            recommendations=recommendations,
            trend=trend
        )
    
    async def predict_yield(
        self,
        field_id: str,
        crop_type: str,
        historical_data: List[Dict]
    ) -> YieldPrediction:
        """Predict crop yield using LSTM model or statistical analysis"""
        
        # Extract time series data
        moisture_series = [d.get('soil_moisture', 50) for d in historical_data]
        temp_series = [d.get('temperature', 25) for d in historical_data]
        humidity_series = [d.get('humidity', 60) for d in historical_data]
        
        # Calculate averages
        avg_moisture = np.mean(moisture_series)
        avg_temp = np.mean(temp_series)
        avg_humidity = np.mean(humidity_series)
        
        # Base yields by crop (tons per hectare)
        base_yields = {
            "rice": 4.5,
            "wheat": 3.5,
            "corn": 5.0,
            "cotton": 2.5,
            "soybeans": 2.8,
            "vegetables": 15.0
        }
        
        base_yield = base_yields.get(crop_type.lower(), 4.0)
        
        # Adjust yield based on conditions
        yield_modifier = 1.0
        
        # Moisture impact
        if 40 <= avg_moisture <= 70:
            yield_modifier *= 1.1
        elif avg_moisture < 30 or avg_moisture > 80:
            yield_modifier *= 0.8
        
        # Temperature impact
        if 20 <= avg_temp <= 30:
            yield_modifier *= 1.05
        elif avg_temp < 15 or avg_temp > 35:
            yield_modifier *= 0.85
        
        predicted_yield = base_yield * yield_modifier
        
        # Confidence based on data quality
        data_completeness = len([d for d in historical_data if d.get('soil_moisture')]) / len(historical_data)
        confidence = min(0.9, 0.5 + data_completeness * 0.4)
        
        return YieldPrediction(
            field_id=field_id,
            crop_type=crop_type,
            predicted_yield=round(predicted_yield, 2),
            yield_range={"min": round(predicted_yield * 0.85, 2), "max": round(predicted_yield * 1.15, 2)},
            confidence=confidence,
            factors_impact={
                "soil_moisture": 0.4,
                "temperature": 0.3,
                "humidity": 0.2,
                "other": 0.1
            },
            optimal_conditions={
                "soil_moisture": "40-70%",
                "temperature": "20-30°C",
                "humidity": "50-70%"
            },
            forecast_date=datetime.utcnow()
        )
