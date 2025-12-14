from flask import Flask, request, jsonify
from flask_cors import CORS
import pickle
import numpy as np
from datetime import datetime
import os

app = Flask(__name__)
CORS(app)  # Enable CORS untuk akses dari React

# ==================== LOAD MODEL ====================
print("🚀 Loading ML model...")

try:
    with open('ammonia_model.pkl', 'rb') as f:
        model = pickle.load(f)
    print("✅ Model loaded successfully")
except FileNotFoundError:
    print("❌ Error: ammonia_model.pkl not found!")
    print("   Please run the training script first!")
    exit(1)

try:
    with open('scaler.pkl', 'rb') as f:
        scaler = pickle.load(f)
    print("✅ Scaler loaded successfully")
except FileNotFoundError:
    print("❌ Error: scaler.pkl not found!")
    exit(1)

try:
    with open('model_info.pkl', 'rb') as f:
        model_info = pickle.load(f)
    print("✅ Model info loaded successfully")
    print(f"   Model type: {model_info['model_type']}")
    print(f"   Accuracy: {model_info['accuracy']*100:.2f}%")
except FileNotFoundError:
    print("⚠️ Warning: model_info.pkl not found, using defaults")
    model_info = {
        'model_type': 'Unknown',
        'accuracy': 0.0,
        'features': ['Ammonia_MQ135', 'Temperature_NTC'],
        'labels': ['AMAN', 'WASPADA', 'BAHAYA']
    }

# ==================== HELPER FUNCTIONS ====================
def get_recommendation(status, amonia, suhu):
    """Generate rekomendasi berdasarkan status"""
    
    if status == 'AMAN':
        return {
            'title': 'Kondisi Kolam Stabil',
            'text': 'Kondisi kolam sangat baik! Lanjutkan pemantauan rutin dan pertahankan jadwal pemberian pakan.',
            'actions': [
                'Lanjutkan pemantauan rutin',
                'Pertahankan jadwal pemberian pakan',
                'Cek aerasi secara berkala'
            ]
        }
    
    elif status == 'WASPADA':
        actions = []
        if amonia > 50:
            actions.append('Tambahkan aerasi atau kincir air')
            actions.append('Ganti 10-20% air kolam')
        if suhu > 30 or suhu < 26:
            actions.append('Atur suhu dengan menambah/mengurangi shade')
        
        if not actions:
            actions = ['Pantau lebih sering setiap 2 jam', 'Kurangi pemberian pakan']
        
        return {
            'title': 'Perlu Perhatian',
            'text': 'Kondisi kolam mulai tidak optimal. ' + ' '.join(actions[:2]),
            'actions': actions
        }
    
    else:  # BAHAYA
        actions = []
        if amonia > 100:
            actions.append('🚨 GANTI AIR 50-70% SEGERA!')
            actions.append('Maksimalkan aerasi atau kincir air')
        if suhu > 32:
            actions.append('🚨 Turunkan suhu dengan menambah air dingin')
        elif suhu < 24:
            actions.append('🚨 Naikkan suhu secara bertahap')
        
        actions.extend([
            'Hentikan pemberian pakan sementara',
            'Monitor ikan setiap 1 jam',
            'Siapkan kolam cadangan jika diperlukan'
        ])
        
        return {
            'title': 'Tindakan Segera Diperlukan!',
            'text': 'KONDISI BERBAHAYA! ' + actions[0],
            'actions': actions
        }

# ==================== API ENDPOINTS ====================

@app.route('/api/health', methods=['GET'])
def health_check():
    """Health check endpoint"""
    return jsonify({
        'status': 'ok',
        'message': 'ML API is running',
        'model_info': {
            'type': model_info['model_type'],
            'accuracy': f"{model_info['accuracy']*100:.2f}%",
            'features': model_info['features']
        },
        'timestamp': datetime.now().isoformat()
    }), 200

@app.route('/api/predict', methods=['POST'])
def predict():
    """
    Endpoint untuk prediksi status kolam
    
    Request body (JSON):
    {
        "amonia": float,    # Raw value dari sensor MQ-135
        "suhu": float       # Suhu dalam Celsius
    }
    
    Response sesuai format untuk UI React
    """
    try:
        # Get data from request
        data = request.get_json()
        
        if not data:
            return jsonify({
                'success': False,
                'error': 'No data provided'
            }), 400
        
        # Validate input
        if 'amonia' not in data or 'suhu' not in data:
            return jsonify({
                'success': False,
                'error': 'Missing required fields: amonia, suhu'
            }), 400
        
        amonia = float(data['amonia'])
        suhu = float(data['suhu'])
        
        # Validate ranges
        if amonia < 0 or suhu < 0 or suhu > 50:
            return jsonify({
                'success': False,
                'error': 'Invalid sensor values'
            }), 400
        
        # Prepare features
        features = np.array([[amonia, suhu]])
        
        # Scale features
        features_scaled = scaler.transform(features)
        
        # Predict
        prediction = model.predict(features_scaled)[0]
        probabilities = model.predict_proba(features_scaled)[0]
        
        # Map prediction to status
        status_map = {0: 'AMAN', 1: 'WASPADA', 2: 'BAHAYA'}
        status = status_map[prediction]
        confidence = float(probabilities[prediction] * 100)
        
        # Get recommendation
        recommendation = get_recommendation(status, amonia, suhu)
        
        # Prepare response sesuai format UI
        response = {
            'success': True,
            'status': status,  # AMAN / WASPADA / BAHAYA
            'confidence': round(confidence, 1),
            'recommendation': recommendation['text'],  # Text rekomendasi utama
            'recommendation_title': recommendation['title'],
            'actions': recommendation['actions'],  # List actions
            'probabilities': {
                'aman': round(float(probabilities[0] * 100), 1),
                'waspada': round(float(probabilities[1] * 100), 1),
                'bahaya': round(float(probabilities[2] * 100), 1)
            },
            'input': {
                'amonia': amonia,
                'suhu': suhu
            },
            'model': {
                'type': model_info['model_type'],
                'accuracy': f"{model_info['accuracy']*100:.1f}%"
            },
            'timestamp': datetime.now().isoformat()
        }
        
        print(f"📊 Prediction: {status} (Confidence: {confidence:.1f}%)")
        return jsonify(response), 200
        
    except ValueError as e:
        return jsonify({
            'success': False,
            'error': f'Invalid input format: {str(e)}'
        }), 400
    except Exception as e:
        return jsonify({
            'success': False,
            'error': f'Internal server error: {str(e)}'
        }), 500

@app.route('/api/batch-predict', methods=['POST'])
def batch_predict():
    """
    Endpoint untuk prediksi batch (multiple data points)
    """
    try:
        request_data = request.get_json()
        
        if not request_data or 'data' not in request_data:
            return jsonify({
                'success': False,
                'error': 'No data provided'
            }), 400
        
        batch_data = request_data['data']
        
        if not isinstance(batch_data, list) or len(batch_data) == 0:
            return jsonify({
                'success': False,
                'error': 'Data must be a non-empty array'
            }), 400
        
        results = []
        
        for item in batch_data:
            if 'amonia' not in item or 'suhu' not in item:
                continue
            
            amonia = float(item['amonia'])
            suhu = float(item['suhu'])
            
            features = np.array([[amonia, suhu]])
            features_scaled = scaler.transform(features)
            
            prediction = model.predict(features_scaled)[0]
            probabilities = model.predict_proba(features_scaled)[0]
            
            status_map = {0: 'AMAN', 1: 'WASPADA', 2: 'BAHAYA'}
            status = status_map[prediction]
            confidence = float(probabilities[prediction] * 100)
            
            results.append({
                'input': {'amonia': amonia, 'suhu': suhu},
                'status': status,
                'confidence': round(confidence, 1)
            })
        
        return jsonify({
            'success': True,
            'total': len(results),
            'results': results
        }), 200
        
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.route('/api/model-info', methods=['GET'])
def get_model_info():
    """Get detailed model information"""
    return jsonify({
        'success': True,
        'model_type': model_info['model_type'],
        'accuracy': f"{model_info['accuracy']*100:.2f}%",
        'features': model_info['features'],
        'labels': model_info['labels'],
        'feature_importance': model_info.get('feature_importance', {})
    }), 200

# ==================== ERROR HANDLERS ====================

@app.errorhandler(404)
def not_found(error):
    return jsonify({
        'success': False,
        'error': 'Endpoint not found'
    }), 404

@app.errorhandler(500)
def internal_error(error):
    return jsonify({
        'success': False,
        'error': 'Internal server error'
    }), 500

# ==================== MAIN ====================

if __name__ == '__main__':
    print("\n" + "="*60)
    print("🐟 FISH POND MONITORING - ML API SERVER")
    print("="*60)
    print(f"\n📊 Model Info:")
    print(f"   Type: {model_info['model_type']}")
    print(f"   Accuracy: {model_info['accuracy']*100:.2f}%")
    print(f"   Features: {', '.join(model_info['features'])}")
    print(f"\n🌐 Starting server...")
    print(f"   URL: http://localhost:5000")
    print(f"\n📡 Available endpoints:")
    print(f"   GET  /api/health       - Health check")
    print(f"   POST /api/predict      - Single prediction")
    print(f"   POST /api/batch-predict - Batch prediction")
    print(f"   GET  /api/model-info   - Model information")
    print("\n" + "="*60 + "\n")
    
    app.run(debug=True, host='0.0.0.0', port=5000)