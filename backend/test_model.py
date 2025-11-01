import torch
import torch.nn as nn
from torchvision import transforms, models
from PIL import Image
import sys
import os

def load_model(model_path='best_brain_tumor_model.pth'):
    """Load the trained model from the saved checkpoint"""
    if not os.path.exists(model_path):
        raise FileNotFoundError(f"Model file {model_path} not found. Please ensure you have trained the model first.")
    
    # Load the checkpoint
    checkpoint = torch.load(model_path, map_location='cpu')
    
    # Create the model architecture (ResNet50 with custom classifier)
    model = models.resnet50(weights='IMAGENET1K_V1')
    
    # Modify the final layer to match the number of classes in the saved model
    num_classes = len(checkpoint['classes'])
    num_ftrs = model.fc.in_features
    model.fc = nn.Sequential(
        nn.Dropout(0.5),
        nn.Linear(num_ftrs, 512),
        nn.ReLU(),
        nn.Dropout(0.4),
        nn.Linear(512, 256),
        nn.ReLU(),
        nn.Dropout(0.3),
        nn.Linear(256, num_classes)
    )
    
    # Load the state dict
    model.load_state_dict(checkpoint['model_state_dict'])
    
    # Set to evaluation mode
    model.eval()
    
    # Get the class labels
    class_names = checkpoint['classes']
    
    return model, class_names

def preprocess_image(image_path):
    """Preprocess the input image to match training preprocessing"""
    # Define the same transforms used during training
    transform = transforms.Compose([
        transforms.Resize((224, 224)),
        transforms.ToTensor(),
        transforms.Normalize(mean=[0.485, 0.456, 0.406], 
                           std=[0.229, 0.224, 0.225])
    ])
    
    # Load and preprocess the image
    image = Image.open(image_path).convert('RGB')
    image = transform(image)
    image = image.unsqueeze(0)  # Add batch dimension
    
    return image

def predict(model, image, class_names):
    """Make a prediction on the input image"""
    with torch.no_grad():
        # Move image to the same device as the model
        device = next(model.parameters()).device
        image = image.to(device)
        
        # Get model predictions
        outputs = model(image)
        probabilities = torch.nn.functional.softmax(outputs, dim=1)
        confidence, predicted = torch.max(probabilities, 1)
        
        # Get the predicted class name
        predicted_class = class_names[predicted.item()]
        confidence_score = confidence.item()
        
        # Get all class probabilities for detailed output
        class_probs = {class_names[i]: prob.item() 
                      for i, prob in enumerate(probabilities[0])}
        
        return predicted_class, confidence_score, class_probs

def main():
    if len(sys.argv) != 2:
        print("Usage: python test_model.py <image_path>")
        print("Example: python test_model.py /path/to/brain_mri.jpg")
        sys.exit(1)
    
    image_path = sys.argv[1]
    
    if not os.path.exists(image_path):
        print(f"Error: Image file '{image_path}' does not exist.")
        sys.exit(1)
    
    try:
        # Load the trained model
        print("Loading trained model...")
        model, class_names = load_model()
        print(f"Model loaded successfully. Classes: {class_names}")
        
        # Preprocess the input image
        print("Preprocessing image...")
        image = preprocess_image(image_path)
        
        # Make prediction
        print("Making prediction...")
        predicted_class, confidence, class_probs = predict(model, image, class_names)
        
        # Display results
        print("\n" + "="*50)
        print("PREDICTION RESULTS")
        print("="*50)
        print(f"Input Image: {os.path.basename(image_path)}")
        print(f"Predicted Class: {predicted_class}")
        print(f"Confidence: {confidence:.4f} ({confidence*100:.2f}%)")
        print("\nClass Probabilities:")
        for class_name, prob in sorted(class_probs.items(), key=lambda x: x[1], reverse=True):
            print(f"  {class_name}: {prob:.4f} ({prob*100:.2f}%)")
        print("="*50)
        
    except Exception as e:
        print(f"An error occurred: {str(e)}")
        sys.exit(1)

if __name__ == "__main__":
    main()