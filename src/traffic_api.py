# traffic_api.py - REST API for Traffic Management System
# Save as: src/traffic_api.py
# Run with: python traffic_api.py

from flask import Flask, request, jsonify, render_template_string
from flask_cors import CORS
import sqlite3
import json
from datetime import datetime, timedelta
import threading
import time
from signal_controller import TrafficSignalController
from database import TrafficDatabase
from ml_predictor import TrafficPredictor

app = Flask(__name__)
CORS(app)

# Global system components
intersections = {}
databases = {}
ml_predictors = {}

# Initialize system
def init_system():
    """Initialize traffic management system"""
    print("🚀 Initializing Traffic Management API...")
    
    # Default intersections for Odisha
    default_intersections = [
        {
            'id': 'bbsr_main_janpath',
            'name': 'Main Road & Janpath, Bhubaneswar',
            'location': {'lat': 20.2961, 'lng': 85.8245},
            'status': 'active'
        },
        {
            'id': 'bbsr_master_canteen',
            'name': 'Master Canteen Square, Bhubaneswar', 
            'location': {'lat': 20.2906, 'lng': 85.8469},
            'status': 'active'
        },
        {
            'id': 'ctc_badambadi_bus',
            'name': 'Badambadi Bus Stand, Cuttack',
            'location': {'lat': 20.4625, 'lng': 85.8828},
            'status': 'active'
        }
    ]
    
    # Initialize each intersection
    for intersection in default_intersections:
        intersection_id = intersection['id']
        
        # Create database for intersection
        db_path = f"data/{intersection_id}_traffic.db"
        databases[intersection_id] = TrafficDatabase(db_path)
        
        # Create signal controller
        intersections[intersection_id] = {
            'controller': TrafficSignalController(intersection_id, databases[intersection_id]),
            'info': intersection,
            'last_update': datetime.now()
        }
        
        # Create ML predictor
        model_path = f"models/{intersection_id}_predictor.pkl"
        ml_predictors[intersection_id] = TrafficPredictor(model_path)
        
        print(f"✅ Initialized: {intersection['name']}")
    
    print("✅ Traffic Management API ready!")

# API Endpoints

@app.route('/')
def index():
    """API documentation homepage"""
    html = '''
    <!DOCTYPE html>
    <html>
    <head>
        <title>🚦 Odisha Traffic Management API</title>
        <style>
            body { font-family: Arial, sans-serif; margin: 40px; background: #f5f5f5; }
            .container { max-width: 1200px; background: white; padding: 30px; border-radius: 8px; }
            .header { text-align: center; color: #2c3e50; margin-bottom: 30px; }
            .endpoint { background: #ecf0f1; padding: 15px; margin: 10px 0; border-radius: 5px; }
            .method { color: white; padding: 5px 10px; border-radius: 3px; font-weight: bold; }
            .get { background: #27ae60; }
            .post { background: #3498db; }
            .put { background: #f39c12; }
            .status { padding: 10px; border-radius: 5px; margin: 20px 0; }
            .success { background: #d4edda; color: #155724; }
        </style>
    </head>
    <body>
        <div class="container">
            <div class="header">
                <h1>🚦 Smart Traffic Management API</h1>
                <h3>Government of Odisha | Electronics & IT Department</h3>
                <div class="status success">
                    ✅ API Status: Online | Active Intersections: {{ intersection_count }}
                </div>
            </div>
            
            <h2>📡 Available Endpoints</h2>
            
            <div class="endpoint">
                <span class="method get">GET</span> <strong>/api/intersections</strong>
                <p>Get all intersections and their current status</p>
            </div>
            
            <div class="endpoint">
                <span class="method get">GET</span> <strong>/api/intersections/{id}/status</strong>
                <p>Get real-time status of specific intersection</p>
            </div>
            
            <div class="endpoint">
                <span class="method post">POST</span> <strong>/api/intersections/{id}/traffic</strong>
                <p>Update traffic data for intersection</p>
                <small>Body: {"north": 15, "south": 12, "east": 8, "west": 6}</small>
            </div>
            
            <div class="endpoint">
                <span class="method get">GET</span> <strong>/api/intersections/{id}/predictions</strong>
                <p>Get ML-based traffic predictions for next 24 hours</p>
            </div>
            
            <div class="endpoint">
                <span class="method post">POST</span> <strong>/api/intersections/{id}/emergency</strong>
                <p>Activate emergency mode (all signals red)</p>
                <small>Body: {"duration": 300}</small>
            </div>
            
            <div class="endpoint">
                <span class="method post">POST</span> <strong>/api/intersections/{id}/override</strong>
                <p>Manual signal timing override</p>
                <small>Body: {"north_south": 45, "east_west": 30}</small>
            </div>
            
            <div class="endpoint">
                <span class="method get">GET</span> <strong>/api/analytics/city-wide</strong>
                <p>City-wide traffic analytics and performance metrics</p>
            </div>
            
            <h2>🎯 Example Usage</h2>
            <pre style="background: #2c3e50; color: white; padding: 15px; border-radius: 5px;">
# Get intersection status
curl http://localhost:5000/api/intersections/bbsr_main_janpath/status

# Update traffic data  
curl -X POST http://localhost:5000/api/intersections/bbsr_main_janpath/traffic \\
     -H "Content-Type: application/json" \\
     -d '{"north": 20, "south": 15, "east": 10, "west": 8}'

# Emergency activation
curl -X POST http://localhost:5000/api/intersections/bbsr_main_janpath/emergency \\
     -H "Content-Type: application/json" \\
     -d '{"duration": 120}'
            </pre>
        </div>
    </body>
    </html>
    '''
    
    return render_template_string(html, intersection_count=len(intersections))

@app.route('/api/intersections', methods=['GET'])
def get_all_intersections():
    """Get all intersections and their basic info"""
    result = []
    
    for intersection_id, data in intersections.items():
        controller = data['controller']
        status = controller.get_current_status()
        
        result.append({
            'id': intersection_id,
            'name': data['info']['name'],
            'location': data['info']['location'],
            'status': data['info']['status'],
            'last_update': data['last_update'].isoformat(),
            'current_efficiency': status['performance']['efficiency_score'],
            'total_vehicles': sum(status['current_traffic'].values()),
            'control_mode': 'auto' if status['control_status']['auto_mode'] else 'manual'
        })
    
    return jsonify({
        'success': True,
        'intersections': result,
        'total_count': len(result),
        'timestamp': datetime.now().isoformat()
    })

@app.route('/api/intersections/<intersection_id>/status', methods=['GET'])
def get_intersection_status(intersection_id):
    """Get detailed status of specific intersection"""
    if intersection_id not in intersections:
        return jsonify({'success': False, 'error': 'Intersection not found'}), 404
    
    controller = intersections[intersection_id]['controller']
    status = controller.get_current_status()
    
    # Add intersection info
    status['intersection_info'] = intersections[intersection_id]['info']
    status['success'] = True
    
    return jsonify(status)

@app.route('/api/intersections/<intersection_id>/traffic', methods=['POST'])
def update_traffic_data(intersection_id):
    """Update traffic data for intersection"""
    if intersection_id not in intersections:
        return jsonify({'success': False, 'error': 'Intersection not found'}), 404
    
    data = request.get_json()
    
    # Validate data
    required_fields = ['north', 'south', 'east', 'west']
    if not all(field in data for field in required_fields):
        return jsonify({
            'success': False, 
            'error': 'Missing required fields: north, south, east, west'
        }), 400
    
    # Update traffic data
    controller = intersections[intersection_id]['controller']
    controller.update_traffic_data(data)
    intersections[intersection_id]['last_update'] = datetime.now()
    
    # Get updated status
    status = controller.get_current_status()
    
    return jsonify({
        'success': True,
        'message': 'Traffic data updated successfully',
        'optimized_timing': status['optimized_timing'],
        'efficiency_score': status['performance']['efficiency_score'],
        'timestamp': datetime.now().isoformat()
    })

@app.route('/api/intersections/<intersection_id>/predictions', methods=['GET'])
def get_predictions(intersection_id):
    """Get ML-based traffic predictions"""
    if intersection_id not in intersections:
        return jsonify({'success': False, 'error': 'Intersection not found'}), 404
    
    predictor = ml_predictors[intersection_id]
    
    try:
        # Get predictions for next 24 hours
        current_time = datetime.now()
        predictions = predictor.predict_next_hours(current_time, 24)
        
        return jsonify({
            'success': True,
            'intersection_id': intersection_id,
            'predictions': predictions,
            'generated_at': current_time.isoformat()
        })
        
    except Exception as e:
        return jsonify({
            'success': False,
            'error': f'Prediction failed: {str(e)}',
            'note': 'ML model may need training'
        }), 500

@app.route('/api/intersections/<intersection_id>/emergency', methods=['POST'])
def activate_emergency(intersection_id):
    """Activate emergency mode"""
    if intersection_id not in intersections:
        return jsonify({'success': False, 'error': 'Intersection not found'}), 404
    
    data = request.get_json() or {}
    duration = data.get('duration', 300)  # Default 5 minutes
    
    controller = intersections[intersection_id]['controller']
    controller.emergency_mode(duration)
    
    return jsonify({
        'success': True,
        'message': f'Emergency mode activated for {duration} seconds',
        'intersection_id': intersection_id,
        'duration': duration,
        'activated_at': datetime.now().isoformat()
    })

@app.route('/api/intersections/<intersection_id>/override', methods=['POST'])
def manual_override(intersection_id):
    """Manual signal timing override"""
    if intersection_id not in intersections:
        return jsonify({'success': False, 'error': 'Intersection not found'}), 404
    
    data = request.get_json()
    
    if not data or 'north_south' not in data or 'east_west' not in data:
        return jsonify({
            'success': False,
            'error': 'Missing required fields: north_south, east_west'
        }), 400
    
    controller = intersections[intersection_id]['controller']
    timing = controller.manual_override(data['north_south'], data['east_west'])
    
    return jsonify({
        'success': True,
        'message': 'Manual override activated',
        'timing': timing,
        'intersection_id': intersection_id,
        'activated_at': datetime.now().isoformat()
    })

@app.route('/api/intersections/<intersection_id>/auto', methods=['POST'])
def restore_auto_mode(intersection_id):
    """Restore automatic mode"""
    if intersection_id not in intersections:
        return jsonify({'success': False, 'error': 'Intersection not found'}), 404
    
    controller = intersections[intersection_id]['controller']
    controller.restore_auto_mode()
    
    return jsonify({
        'success': True,
        'message': 'Automatic mode restored',
        'intersection_id': intersection_id,
        'restored_at': datetime.now().isoformat()
    })

@app.route('/api/analytics/city-wide', methods=['GET'])
def get_city_analytics():
    """Get city-wide traffic analytics"""
    analytics = {
        'total_intersections': len(intersections),
        'active_intersections': len([i for i in intersections.values() if i['info']['status'] == 'active']),
        'total_vehicles_city': 0,
        'average_efficiency': 0,
        'high_congestion_count': 0,
        'intersections_detail': []
    }
    
    efficiency_scores = []
    
    for intersection_id, data in intersections.items():
        controller = data['controller']
        status = controller.get_current_status()
        
        total_vehicles = sum(status['current_traffic'].values())
        efficiency = status['performance']['efficiency_score']
        
        analytics['total_vehicles_city'] += total_vehicles
        efficiency_scores.append(efficiency)
        
        if total_vehicles > 40:  # High congestion threshold
            analytics['high_congestion_count'] += 1
        
        analytics['intersections_detail'].append({
            'id': intersection_id,
            'name': data['info']['name'],
            'total_vehicles': total_vehicles,
            'efficiency': efficiency,
            'status': 'congested' if total_vehicles > 40 else 'normal'
        })
    
    analytics['average_efficiency'] = sum(efficiency_scores) / len(efficiency_scores) if efficiency_scores else 0
    analytics['timestamp'] = datetime.now().isoformat()
    
    return jsonify({
        'success': True,
        'analytics': analytics
    })

@app.route('/api/health', methods=['GET'])
def health_check():
    """API health check"""
    return jsonify({
        'success': True,
        'status': 'healthy',
        'version': '2.0',
        'active_intersections': len(intersections),
        'timestamp': datetime.now().isoformat()
    })

def simulate_traffic_data():
    """Background thread to simulate traffic data"""
    while True:
        try:
            for intersection_id in intersections:
                # Generate random traffic data
                import random
                traffic_data = {
                    'north': random.randint(5, 30),
                    'south': random.randint(5, 25),
                    'east': random.randint(3, 20),
                    'west': random.randint(3, 18)
                }
                
                # Update intersection
                controller = intersections[intersection_id]['controller']
                controller.update_traffic_data(traffic_data)
                intersections[intersection_id]['last_update'] = datetime.now()
            
            time.sleep(30)  # Update every 30 seconds
        except Exception as e:
            print(f"⚠️ Error in traffic simulation: {e}")
            time.sleep(60)

if __name__ == '__main__':
    # Initialize system
    init_system()
    
    # Start background traffic simulation
    simulation_thread = threading.Thread(target=simulate_traffic_data, daemon=True)
    simulation_thread.start()
    
    print("\n🌐 Starting Traffic Management API Server...")
    print("📍 API Documentation: http://localhost:5000")
    print("🔗 Health Check: http://localhost:5000/api/health")
    print("📊 Intersections: http://localhost:5000/api/intersections")
    
    # Run Flask server
    app.run(host='0.0.0.0', port=5000, debug=False)