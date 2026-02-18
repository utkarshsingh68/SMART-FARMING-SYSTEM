"""
Model Evaluation Module
Comprehensive model evaluation and performance metrics
"""

import logging
from pathlib import Path
from typing import Dict, Any, List
import json

import numpy as np
import pandas as pd
from sklearn.metrics import (
    accuracy_score, precision_score, recall_score, f1_score,
    mean_squared_error, mean_absolute_error, r2_score,
    classification_report, confusion_matrix, roc_auc_score
)
import matplotlib.pyplot as plt
import seaborn as sns

from config import MODELS_DIR, LOGS_DIR
from data_preprocessing import DataPreprocessor
from train_models import ModelTrainer

logger = logging.getLogger(__name__)


class ModelEvaluator:
    """Comprehensive model evaluation"""
    
    def __init__(self):
        self.trainer = ModelTrainer()
        self.preprocessor = DataPreprocessor()
        self.results: Dict[str, Dict] = {}
    
    def evaluate_all_models(self) -> Dict[str, Dict]:
        """Evaluate all models and generate reports"""
        logger.info("Starting comprehensive model evaluation...")
        
        df = self.preprocessor.load_sensor_data()
        
        # Evaluate irrigation models
        self.results['irrigation'] = self._evaluate_irrigation_models(df)
        
        # Evaluate crop recommendation
        self.results['crop_recommendation'] = self._evaluate_crop_recommendation(df)
        
        # Evaluate soil health
        self.results['soil_health'] = self._evaluate_soil_health(df)
        
        # Save results
        self._save_results()
        
        return self.results
    
    def _evaluate_irrigation_models(self, df: pd.DataFrame) -> Dict[str, Any]:
        """Evaluate irrigation prediction models"""
        logger.info("Evaluating irrigation models...")
        
        X_train, X_test, y_train, y_test = self.preprocessor.prepare_irrigation_data(df)
        
        results = {}
        
        for model_type in ['rf', 'dt']:
            model_name = f'irrigation_{model_type}'
            try:
                model = self.trainer.load_model(f'{model_name}.pkl')
                y_pred = model.predict(X_test)
                y_proba = model.predict_proba(X_test)[:, 1]
                
                results[model_type] = {
                    'accuracy': float(accuracy_score(y_test, y_pred)),
                    'precision': float(precision_score(y_test, y_pred)),
                    'recall': float(recall_score(y_test, y_pred)),
                    'f1': float(f1_score(y_test, y_pred)),
                    'roc_auc': float(roc_auc_score(y_test, y_proba)),
                    'confusion_matrix': confusion_matrix(y_test, y_pred).tolist()
                }
                
                logger.info(f"{model_name}: Accuracy={results[model_type]['accuracy']:.4f}, F1={results[model_type]['f1']:.4f}")
                
            except Exception as e:
                logger.error(f"Error evaluating {model_name}: {e}")
                results[model_type] = {'error': str(e)}
        
        return results
    
    def _evaluate_crop_recommendation(self, df: pd.DataFrame) -> Dict[str, Any]:
        """Evaluate crop recommendation model"""
        logger.info("Evaluating crop recommendation model...")
        
        X_train, X_test, y_train, y_test = self.preprocessor.prepare_crop_recommendation_data(df)
        
        try:
            model = self.trainer.load_model('crop_recommendation_rf.pkl')
            y_pred = model.predict(X_test)
            
            return {
                'accuracy': float(accuracy_score(y_test, y_pred)),
                'precision_macro': float(precision_score(y_test, y_pred, average='macro')),
                'recall_macro': float(recall_score(y_test, y_pred, average='macro')),
                'f1_macro': float(f1_score(y_test, y_pred, average='macro')),
                'classification_report': classification_report(y_test, y_pred, output_dict=True)
            }
        except Exception as e:
            logger.error(f"Error evaluating crop recommendation: {e}")
            return {'error': str(e)}
    
    def _evaluate_soil_health(self, df: pd.DataFrame) -> Dict[str, Any]:
        """Evaluate soil health model"""
        logger.info("Evaluating soil health model...")
        
        features = ['nitrogen', 'phosphorus', 'potassium', 'ph', 'soil_moisture']
        available_features = [f for f in features if f in df.columns]
        
        X = df[available_features].values
        y = df['soil_health_score'].values
        
        try:
            model = self.trainer.load_model('soil_health_rf.pkl')
            y_pred = model.predict(X)
            
            return {
                'mse': float(mean_squared_error(y, y_pred)),
                'rmse': float(np.sqrt(mean_squared_error(y, y_pred))),
                'mae': float(mean_absolute_error(y, y_pred)),
                'r2': float(r2_score(y, y_pred)),
                'feature_importance': dict(zip(
                    available_features,
                    model.feature_importances_.tolist()
                ))
            }
        except Exception as e:
            logger.error(f"Error evaluating soil health: {e}")
            return {'error': str(e)}
    
    def _save_results(self) -> None:
        """Save evaluation results to file"""
        output_path = LOGS_DIR / 'evaluation_results.json'
        
        with open(output_path, 'w') as f:
            json.dump(self.results, f, indent=2)
        
        logger.info(f"Results saved to {output_path}")
    
    def generate_performance_report(self) -> str:
        """Generate human-readable performance report"""
        report = []
        report.append("=" * 60)
        report.append("MODEL PERFORMANCE REPORT")
        report.append("=" * 60)
        
        for model_name, metrics in self.results.items():
            report.append(f"\n{model_name.upper().replace('_', ' ')}")
            report.append("-" * 40)
            
            if 'error' in metrics:
                report.append(f"  Error: {metrics['error']}")
                continue
            
            for metric_name, value in metrics.items():
                if metric_name in ['confusion_matrix', 'classification_report', 'feature_importance']:
                    continue
                if isinstance(value, dict):
                    for k, v in value.items():
                        if isinstance(v, float):
                            report.append(f"  {k}: {v:.4f}")
                elif isinstance(value, float):
                    report.append(f"  {metric_name}: {value:.4f}")
        
        report.append("\n" + "=" * 60)
        
        return "\n".join(report)
    
    def plot_confusion_matrices(self, save_path: Path = None) -> None:
        """Plot confusion matrices for classification models"""
        if save_path is None:
            save_path = LOGS_DIR / 'confusion_matrices.png'
        
        fig, axes = plt.subplots(1, 2, figsize=(12, 5))
        
        for idx, model_type in enumerate(['rf', 'dt']):
            if 'irrigation' in self.results and model_type in self.results['irrigation']:
                cm = self.results['irrigation'][model_type].get('confusion_matrix')
                if cm:
                    sns.heatmap(
                        cm,
                        annot=True,
                        fmt='d',
                        cmap='Blues',
                        ax=axes[idx],
                        xticklabels=['No Irrigation', 'Irrigation'],
                        yticklabels=['No Irrigation', 'Irrigation']
                    )
                    axes[idx].set_title(f'Irrigation Model ({model_type.upper()})')
                    axes[idx].set_ylabel('Actual')
                    axes[idx].set_xlabel('Predicted')
        
        plt.tight_layout()
        plt.savefig(save_path)
        logger.info(f"Confusion matrices saved to {save_path}")


def main():
    """Main evaluation script"""
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    evaluator = ModelEvaluator()
    results = evaluator.evaluate_all_models()
    
    print(evaluator.generate_performance_report())


if __name__ == "__main__":
    main()
