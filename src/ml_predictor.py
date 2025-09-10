# ml_predictor.py - Machine Learning Traffic Prediction
# Save as: src/ml_predictor.py

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import mean_absolute_error, r2_score
import pickle
import joblib
from datetime import datetime, timedelta
import warnings
warnings.filterwarnings('ignore')

class TrafficPredictor:
    """Machine Learning model to predict traffic patterns"""
    
    def __init__(self, model_path="models/traffic_predictor.pkl"):
        self.model_path = model_path
        self.model = None
        self.scaler = StandardScaler()
        self.feature_names = [
            'hour', 'day_of_week', 'month', 'is_weekend',
            'is_rush_hour', 'weather_clear', 'temperature',
            'prev_hour_traffic', 'avg_last_3_days'
        ]
        
    def create_features(self, timestamp, prev_traffic_data=None):
        """Create feature vector from timestamp and historical data"""
        features = {}
        
        # Time-based features
        features['hour'] = timestamp.hour
        features['day_of_week'] = timestamp.weekday()  # 0=Monday
        features['month'] = timestamp.month
        features['is_weekend'] = 1 if timestamp.weekday() >= 5 else 0
        
        # Rush hour identification
        is_morning_rush = 7 <= timestamp.hour <= 9
        is_evening_rush = 17 <= timestamp.hour <= 19
        features['is_rush_hour'] = 1 if (is_morning_rush or is_evening_rush) else 0
        
        # Weather features (simplified - in production, get from weather API)
        features['weather_clear'] = 1  # Assume clear weather for now
        features['temperature'] = 25   # Assume 25°C
        
        # Historical traffic features
        if prev_traffic_data is not None and len(prev_traffic_data) > 0:
            # Previous hour traffic
            features['prev_hour_traffic'] = prev_traffic_data[-1] if prev_traffic_data else 0
            
            # Average traffic last 3 days same time
            if len(prev_traffic_data) >= 72:  # 72 hours = 3 days
                same_time_last_3_days = prev_traffic_data[-72::24]  # Every 24th hour back
                features['avg_last_3_days'] = np.mean(same_time_last_3_days)
            else:
                features['avg_last_3_days'] = np.mean(prev_traffic_data) if prev_traffic_data else 0
        else:
            features['prev_hour_traffic'] = 0
            features['avg_last_3_days'] = 0
        
        return [features[name] for name in self.feature_names]
    
    def generate_training_data(self, days=60):
        """Generate synthetic training data for demonstration"""
        print("📊 Generating training data...")
        
        data = []
        start_date = datetime.now() - timedelta(days=days)
        
        for day in range(days):
            for hour in range(24):
                timestamp = start_date + timedelta(days=day, hours=hour)
                
                # Base traffic pattern (realistic hourly pattern)
                base_pattern = {
                    0: 5, 1: 3, 2: 2, 3: 2, 4: 3, 5: 8,
                    6: 15, 7: 25, 8: 30, 9: 20, 10: 15, 11: 18,
                    12: 20, 13: 22, 14: 20, 15: 25, 16: 30, 17: 35,
                    18: 32, 19: 25, 20: 18, 21: 12, 22: 8, 23: 6
                }
                
                base_traffic = base_pattern[hour]
                
                # Add variations
                # Weekend effect
                if timestamp.weekday() >= 5:  # Weekend
                    if 7 <= hour <= 10:  # Late morning rush
                        base_traffic *= 0.7
                    elif 10 <= hour <= 14:  # Weekend shopping
                        base_traffic *= 1.3
                
                # Weather effect (random)
                weather_factor = np.random.uniform(0.8, 1.2)
                
                # Seasonal effect
                month_factor = {
                    1: 0.9, 2: 0.9, 3: 1.0, 4: 1.1, 5: 1.1, 6: 1.2,
                    7: 1.2, 8: 1.1, 9: 1.0, 10: 1.0, 11: 0.9, 12: 0.8
                }.get(timestamp.month, 1.0)
                
                # Calculate final traffic
                final_traffic = base_traffic * weather_factor * month_factor
                final_traffic = max(0, final_traffic + np.random.normal(0, 3))
                
                # Get previous traffic data (simplified)
                prev_data = [max(0, base_pattern[(hour-i) % 24] + np.random.normal(0, 2)) 
                           for i in range(1, 25)]  # Last 24 hours
                
                # Create features
                features = self.create_features(timestamp, prev_data)
                
                data.append(features + [final_traffic])
        
        # Convert to DataFrame
        columns = self.feature_names + ['traffic_count']
        df = pd.DataFrame(data, columns=columns)
        
        print(f"✅ Generated {len(df)} training samples")
        return df
    
    def train_model(self, retrain=False):
        """Train the machine learning model"""
        print("🤖 Training ML model...")
        
        # Generate or load training data
        df = self.generate_training_data(days=90)  # 3 months of data
        
        # Prepare features and target
        X = df[self.feature_names]
        y = df['traffic_count']
        
        # Split data
        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=0.2, random_state=42
        )
        
        # Scale features
        X_train_scaled = self.scaler.fit_transform(X_train)
        X_test_scaled = self.scaler.transform(X_test)
        
        # Train Random Forest model
        self.model = RandomForestRegressor(
            n_estimators=100,
            max_depth=10,
            min_samples_split=5,
            min_samples_leaf=2,
            random_state=42
        )
        
        self.model.fit(X_train_scaled, y_train)
        
        # Evaluate model
        y_pred = self.model.predict(X_test_scaled)
        mae = mean_absolute_error(y_test, y_pred)
        r2 = r2_score(y_test, y_pred)
        
        print(f"📈 Model Performance:")
        print(f"   Mean Absolute Error: {mae:.2f} vehicles")
        print(f"   R² Score: {r2:.3f}")
        print(f"   Accuracy: {(1 - mae/np.mean(y_test))*100:.1f}%")
        
        # Save model
        self.save_model()
        
        return {'mae': mae, 'r2': r2, 'accuracy': (1 - mae/np.mean(y_test))*100}
    
    def save_model(self):
        """Save trained model and scaler"""
        import os
        os.makedirs(os.path.dirname(self.model_path), exist_ok=True)
        
        model_data = {
            'model': self.model,
            'scaler': self.scaler,
            'feature_names': self.feature_names,
            'trained_at': datetime.now()
        }
        
        with open(self.model_path, 'wb') as f:
            pickle.dump(model_data, f)
        
        print(f"💾 Model saved to: {self.model_path}")
    
    def load_model(self):
        """Load trained model"""
        try:
            with open(self.model_path, 'rb') as f:
                model_data = pickle.load(f)
            
            self.model = model_data['model']
            self.scaler = model_data['scaler']
            self.feature_names = model_data['feature_names']
            
            print(f"✅ Model loaded from: {self.model_path}")
            print(f"   Trained at: {model_data.get('trained_at', 'Unknown')}")
            return True
        
        except FileNotFoundError:
            print(f"❌ Model file not found: {self.model_path}")
            print("   Please train the model first using train_model()")
            return False
    
    def predict_traffic(self, timestamp, prev_traffic_data=None):
        """Predict traffic for a specific time"""
        if self.model is None:
            if not self.load_model():
                print("❌ No trained model available")
                return None
        
        # Create features
        features = self.create_features(timestamp, prev_traffic_data)
        features_scaled = self.scaler.transform([features])
        
        # Make prediction
        prediction = self.model.predict(features_scaled)[0]
        
        # Ensure non-negative
        prediction = max(0, prediction)
        
        return prediction
    
    def predict_next_hours(self, current_time, hours=24, prev_traffic_data=None):
        """Predict traffic for next N hours"""
        predictions = []
        
        for hour_offset in range(1, hours + 1):
            future_time = current_time + timedelta(hours=hour_offset)
            pred = self.predict_traffic(future_time, prev_traffic_data)
            
            predictions.append({
                'timestamp': future_time,
                'hour': future_time.hour,
                'predicted_traffic': round(pred, 1) if pred else 0,
                'confidence': 'high' if pred and pred > 10 else 'medium' if pred and pred > 5 else 'low'
            })
        
        return predictions
    
    def get_feature_importance(self):
        """Get feature importance from trained model"""
        if self.model is None:
            if not self.load_model():
                return None
        
        importance = self.model.feature_importances_
        feature_importance = list(zip(self.feature_names, importance))
        feature_importance.sort(key=lambda x: x[1], reverse=True)
        
        return feature_importance

def main():
    """Test and demonstrate the ML predictor"""
    print("🤖 MACHINE LEARNING TRAFFIC PREDICTOR")
    print("=" * 50)
    
    # Create predictor
    predictor = TrafficPredictor()
    
    # Train model
    performance = predictor.train_model()
    
    # Test predictions
    print("\n🔮 Testing predictions...")
    current_time = datetime.now()
    
    # Single prediction
    pred = predictor.predict_traffic(current_time)
    print(f"Current predicted traffic: {pred:.1f} vehicles")
    
    # Feature importance
    print("\n📊 Most important prediction factors:")
    importance = predictor.get_feature_importance()
    for i, (feature, imp) in enumerate(importance[:5]):
        print(f"   {i+1}. {feature}: {imp:.3f}")
    
    # Next 24 hours prediction
    print("\n🔮 Next 24 hours predictions:")
    future_predictions = predictor.predict_next_hours(current_time, 24)
    
    # Show some key predictions
    peak_predictions = [p for p in future_predictions if p['predicted_traffic'] > 20]
    if peak_predictions:
        print("   Peak traffic hours:")
        for p in peak_predictions[:5]:
            print(f"   {p['timestamp'].strftime('%H:%M')}: {p['predicted_traffic']:.1f} vehicles ({p['confidence']} confidence)")
    
    print("\n✅ ML Traffic Predictor ready for integration!")
    
    return predictor

if __name__ == "__main__":
    main()