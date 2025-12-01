from flask import Flask, request, jsonify, render_template
import pickle
import numpy as np
from flask_cors import CORS
import sys

app = Flask(__name__)
CORS(app)

# Load the model
model = None
pipeline = None
model_info = {}

try:
    with open('modelo_final.pkl', 'rb') as f:
        pipeline = pickle.load(f)
    
    print("✅ Pipeline loaded successfully!")
    print(f"Pipeline type: {type(pipeline)}")
    
    # Inspect the pipeline
    print("\n🔍 Pipeline structure:")
    
    # Get pipeline steps
    if hasattr(pipeline, 'steps'):
        print(f"Number of steps: {len(pipeline.steps)}")
        for i, (name, step) in enumerate(pipeline.steps):
            print(f"  Step {i+1}: {name} - {type(step)}")
            
            # Check if this is the classifier step
            if hasattr(step, 'predict'):
                model = step
                print(f"  ✅ Found model in step '{name}': {type(step)}")
                
                # Get model parameters if available
                if hasattr(step, 'get_params'):
                    params = step.get_params()
                    print(f"  Model parameters: {list(params.keys())[:5]}...")
    
    # If no model found, check if pipeline itself has predict
    if model is None and hasattr(pipeline, 'predict'):
        model = pipeline
        print("✅ Pipeline itself has predict method")
    
    if model:
        model_info = {
            'type': str(type(model)),
            'has_predict': hasattr(model, 'predict'),
            'has_predict_proba': hasattr(model, 'predict_proba'),
            'loaded': True
        }
    else:
        print("⚠️ No model with predict method found in pipeline")
        model_info = {'loaded': False}
        
except Exception as e:
    print(f"❌ Error loading model: {e}")
    model_info = {'loaded': False, 'error': str(e)}

@app.route('/')
def home():
    return render_template('index.html')

@app.route('/predict', methods=['POST'])
def predict():
    try:
        data = request.json
        
        # Get all input values
        features = [
            float(data.get('ph', 0)),
            float(data.get('hardness', 0)),
            float(data.get('solids', 0)),
            float(data.get('chloramines', 0)),
            float(data.get('sulfate', 0)),
            float(data.get('conductivity', 0)),
            float(data.get('organic_carbon', 0)),
            float(data.get('trihalomethanes', 0)),
            float(data.get('turbidity', 0))
        ]
        
        print(f"📊 Received features: {features}")
        
        # Convert to numpy array
        features_array = np.array(features).reshape(1, -1)
        
        if model and hasattr(model, 'predict'):
            # Use the pipeline directly since it should handle preprocessing
            if hasattr(pipeline, 'predict'):
                prediction = pipeline.predict(features_array)[0]
                print(f"🎯 Prediction using pipeline: {prediction}")
                
                # Get probability if available
                probability = 0.5
                if hasattr(pipeline, 'predict_proba'):
                    proba = pipeline.predict_proba(features_array)[0]
                    probability = float(proba[1]) if len(proba) > 1 else float(proba[0])
                    print(f"📈 Probability: {probability}")
            else:
                # Use the model directly
                prediction = model.predict(features_array)[0]
                print(f"🎯 Prediction using model: {prediction}")
                
                # Get probability if available
                probability = 0.5
                if hasattr(model, 'predict_proba'):
                    proba = model.predict_proba(features_array)[0]
                    probability = float(proba[1]) if len(proba) > 1 else float(proba[0])
                    print(f"📈 Probability: {probability}")
            
            return jsonify({
                'prediction': int(prediction),
                'probability': probability,
                'status': 'success',
                'model_used': 'pipeline' if hasattr(pipeline, 'predict') else 'model',
                'model_loaded': True
            })
        else:
            # Fallback prediction
            return fallback_prediction(features)
            
    except Exception as e:
        print(f"❌ Prediction error: {e}")
        import traceback
        traceback.print_exc()
        
        return jsonify({
            'error': str(e),
            'status': 'error',
            'model_loaded': model is not None
        })

def fallback_prediction(features):
    """Simple rule-based fallback when model isn't loaded"""
    ph, hardness, solids, chloramines, sulfate, conductivity, organic_carbon, trihalomethanes, turbidity = features
    
    # Basic rules for water potability
    score = 0
    
    # pH should be between 6.5 and 8.5
    if 6.5 <= ph <= 8.5:
        score += 2
    elif 6.0 <= ph <= 9.0:
        score += 1
    
    # Hardness
    if 100 <= hardness <= 200:
        score += 1
    
    # TDS
    if solids <= 500:
        score += 2
    elif solids <= 1000:
        score += 1
    
    # Other parameters
    if chloramines <= 8:
        score += 1
    if sulfate <= 250:
        score += 1
    if conductivity <= 800:
        score += 1
    if organic_carbon <= 10:
        score += 1
    if trihalomethanes <= 80:
        score += 1
    if turbidity <= 5:
        score += 1
    
    # Convert score to probability (0-1 scale)
    max_score = 12
    probability = score / max_score
    
    # Threshold for potability
    prediction = 1 if score >= 8 else 0
    
    return jsonify({
        'prediction': prediction,
        'probability': probability,
        'status': 'fallback',
        'model_loaded': False,
        'message': 'Using rule-based fallback'
    })

@app.route('/health')
def health():
    return jsonify({
        'status': 'running',
        'model_loaded': model is not None,
        'model_info': model_info,
        'pipeline_has_predict': hasattr(pipeline, 'predict') if pipeline else False,
        'pipeline_steps': len(pipeline.steps) if pipeline and hasattr(pipeline, 'steps') else 0
    })

@app.route('/test')
def test():
    """Test endpoint with sample data"""
    test_data = {
        'ph': 7.2,
        'hardness': 180,
        'solids': 220,
        'chloramines': 6.5,
        'sulfate': 320,
        'conductivity': 420,
        'organic_carbon': 3.5,
        'trihalomethanes': 65,
        'turbidity': 4.0
    }
    
    # Create test page
    return f'''
    <html>
        <body style="font-family: Arial; padding: 20px;">
            <h1>Model Test Page</h1>
            <p><strong>Model loaded:</strong> {model is not None}</p>
            <p><strong>Pipeline has predict:</strong> {hasattr(pipeline, 'predict') if pipeline else False}</p>
            <p><strong>Pipeline steps:</strong> {len(pipeline.steps) if pipeline and hasattr(pipeline, 'steps') else 0}</p>
            
            <h2>Test Prediction</h2>
            <form action="/predict" method="post" target="_blank">
                <input type="hidden" name="ph" value="7.2">
                <input type="hidden" name="hardness" value="180">
                <input type="hidden" name="solids" value="220">
                <input type="hidden" name="chloramines" value="6.5">
                <input type="hidden" name="sulfate" value="320">
                <input type="hidden" name="conductivity" value="420">
                <input type="hidden" name="organic_carbon" value="3.5">
                <input type="hidden" name="trihalomethanes" value="65">
                <input type="hidden" name="turbidity" value="4.0">
                <button type="submit">Test with Sample Data</button>
            </form>
            
            <h2>API Endpoints:</h2>
            <ul>
                <li><a href="/health">/health</a> - Check server and model status</li>
                <li><a href="/">/</a> - Main interface</li>
            </ul>
        </body>
    </html>
    '''

if __name__ == '__main__':
    print("\n" + "="*60)
    print("💧 WATER POTABILITY PREDICTOR SERVER")
    print("="*60)
    print(f"Python: {sys.version.split()[0]}")
    print(f"Model loaded: {model is not None}")
    
    if pipeline:
        print(f"Pipeline type: {type(pipeline)}")
        if hasattr(pipeline, 'steps'):
            print(f"Pipeline steps: {len(pipeline.steps)}")
            for name, step in pipeline.steps:
                print(f"  - {name}: {type(step)}")
    
    print(f"\n✅ Server ready!")
    print("🌐 Open: http://localhost:5000")
    print("🔧 API: http://localhost:5000/health (for status check)")
    print("="*60 + "\n")
    
    app.run(debug=True, host='0.0.0.0', port=5000)
