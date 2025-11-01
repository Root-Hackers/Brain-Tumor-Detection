import torch
import torch.nn as nn
from torchvision import transforms, models
from PIL import Image
import json

class BrainTumorDetector:
    def __init__(self, model_path='best_brain_tumor_model.pth'):
        """Initialize the brain tumor detector"""
        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        
        # Load checkpoint
        checkpoint = torch.load(model_path, map_location=self.device)
        self.classes = checkpoint['classes']
        num_classes = len(self.classes)
        
        # Rebuild model architecture
        self.model = models.resnet18(weights=None)
        num_ftrs = self.model.fc.in_features
        self.model.fc = nn.Sequential(
            nn.Dropout(0.3),
            nn.Linear(num_ftrs, 256),
            nn.ReLU(),
            nn.Dropout(0.2),
            nn.Linear(256, num_classes)
        )
        
        # Load trained weights
        self.model.load_state_dict(checkpoint['model_state_dict'])
        self.model = self.model.to(self.device)
        self.model.eval()
        
        # Image preprocessing
        self.transform = transforms.Compose([
            transforms.Resize((224, 224)),
            transforms.ToTensor(),
            transforms.Normalize(mean=[0.485, 0.456, 0.406], 
                               std=[0.229, 0.224, 0.225])
        ])
        
        print(f"Model loaded successfully on {self.device}")
        print(f"Detected classes: {self.classes}")
    
    def predict(self, image_path):
        """
        Predict brain tumor from MRI image
        
        Args:
            image_path: Path to the MRI image
            
        Returns:
            dict: Prediction results with tumor detection status
        """
        # Load and preprocess image
        image = Image.open(image_path).convert('RGB')
        image_tensor = self.transform(image).unsqueeze(0).to(self.device)
        
        # Inference
        with torch.no_grad():
            outputs = self.model(image_tensor)
            probabilities = torch.nn.functional.softmax(outputs, dim=1)
            confidence, predicted = torch.max(probabilities, 1)
        
        # Get prediction results
        predicted_class = self.classes[predicted.item()]
        confidence_score = confidence.item() * 100
        
        # Determine if tumor detected
        tumor_detected = predicted_class.lower() != 'notumor'
        
        # Prepare result
        result = {
            'tumor_detected': tumor_detected,
            'predicted_class': predicted_class,
            'confidence': round(confidence_score, 2),
            'message': self._generate_message(predicted_class, confidence_score)
        }
        
        return result
    
    def _generate_message(self, predicted_class, confidence):
        """Generate human-readable message"""
        if predicted_class.lower() == 'notumor':
            return f"No tumor detected (Confidence: {confidence:.2f}%)"
        else:
            return f"Tumor detected: {predicted_class} (Confidence: {confidence:.2f}%)"
    
    def predict_batch(self, image_paths):
        """Predict multiple images"""
        results = []
        for img_path in image_paths:
            result = self.predict(img_path)
            results.append(result)
        return results


# Flask backend example
def create_flask_app():
    """Create Flask API for frontend integration"""
    from flask import Flask, request, jsonify
    from werkzeug.utils import secure_filename
    import os
    
    app = Flask(__name__)
    app.config['UPLOAD_FOLDER'] = 'uploads'
    app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max
    
    os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
    
    # Initialize detector
    detector = BrainTumorDetector('best_brain_tumor_model.pth')
    
    @app.route('/predict', methods=['POST'])
    def predict():
        """API endpoint for tumor prediction"""
        if 'file' not in request.files:
            return jsonify({'error': 'No file provided'}), 400
        
        file = request.files['file']
        if file.filename == '':
            return jsonify({'error': 'Empty filename'}), 400
        
        if file:
            filename = secure_filename(file.filename)
            filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
            file.save(filepath)
            
            try:
                # Make prediction
                result = detector.predict(filepath)
                
                # Clean up uploaded file
                os.remove(filepath)
                
                return jsonify(result), 200
            
            except Exception as e:
                return jsonify({'error': str(e)}), 500
    
    @app.route('/health', methods=['GET'])
    def health():
        """Health check endpoint"""
        return jsonify({'status': 'healthy', 'model_loaded': True}), 200
    
    return app


# CLI usage example
if __name__ == '__main__':
    import sys
    
    if len(sys.argv) < 2:
        print("Usage: python inference_backend.py <image_path>")
        print("Or run Flask server: python inference_backend.py --server")
        sys.exit(1)
    
    if sys.argv[1] == '--server':
        # Start Flask server
        app = create_flask_app()
        app.run(host='0.0.0.0', port=5000, debug=False)
    else:
        # Single prediction
        detector = BrainTumorDetector()
        result = detector.predict(sys.argv[1])
        
        print("\n=== Brain Tumor Detection Result ===")
        print(json.dumps(result, indent=2))
