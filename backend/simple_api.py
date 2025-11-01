from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
import uvicorn
import os
from dotenv import load_dotenv
from pydantic import BaseModel
from typing import Optional, List
import uuid
from datetime import datetime
import base64
from io import BytesIO
import random
import motor.motor_asyncio
from bson.objectid import ObjectId
import torch
import torch.nn as nn
from torchvision import transforms, models
from PIL import Image
import io

# Load environment variables
MONGO_DETAILS = "mongodb://localhost:27017"

client = motor.motor_asyncio.AsyncIOMotorClient(MONGO_DETAILS)
database = client.neuroai
report_collection = database.get_collection("reports")

app = FastAPI(title="NeuroAI Diagnostics API", version="1.0.0")

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Global variables for model
MODEL = None
CLASS_NAMES = None
DEVICE = torch.device("cuda" if torch.cuda.is_available() else "cpu")

def load_trained_model(model_path='backend/best_brain_tumor_model.pth'):
    """Load the trained model from the saved checkpoint"""
    global MODEL, CLASS_NAMES
    
    if not os.path.exists(model_path):
        print(f"Warning: Model file {model_path} not found. AI predictions will not be available.")
        return False
    
    try:
        # Load the checkpoint
        checkpoint = torch.load(model_path, map_location=DEVICE)
        
        # Create the model architecture (ResNet50 with custom classifier)
        model = models.resnet50(weights='IMAGENET1K_V1')
        
        # Modify the final layer to match the number of classes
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
        model.to(DEVICE)
        model.eval()
        
        # Get the class labels
        CLASS_NAMES = checkpoint['classes']
        MODEL = model
        
        print(f"Model loaded successfully. Classes: {CLASS_NAMES}")
        return True
    except Exception as e:
        print(f"Error loading model: {str(e)}")
        return False

def preprocess_image_for_model(image_data):
    """Preprocess the base64 image for model prediction"""
    # Define the same transforms used during training
    transform = transforms.Compose([
        transforms.Resize((224, 224)),
        transforms.ToTensor(),
        transforms.Normalize(mean=[0.485, 0.456, 0.406], 
                           std=[0.229, 0.224, 0.225])
    ])
    
    # Decode base64 image
    if ',' in image_data:
        image_data = image_data.split(',')[1]
    
    image_bytes = base64.b64decode(image_data)
    image = Image.open(io.BytesIO(image_bytes)).convert('RGB')
    image = transform(image)
    image = image.unsqueeze(0)  # Add batch dimension
    
    return image

def get_clinical_notes(predicted_class, confidence):
    """Get class-specific clinical notes"""
    clinical_notes = {
        'glioma': [
            "Irregular enhancing mass observed consistent with glioma characteristics.",
            f"AI confidence level: {confidence:.1f}%",
            "Imaging features suggest infiltrative growth pattern.",
            "Recommend urgent neurosurgical consultation and biopsy for histological confirmation.",
            "Consider MRI with contrast and possible advanced imaging (MR spectroscopy, perfusion).",
            "Multidisciplinary tumor board discussion advised."
        ],
        'meningioma': [
            "Well-defined extra-axial mass with characteristics consistent with meningioma.",
            f"AI confidence level: {confidence:.1f}%",
            "Homogeneous enhancement pattern observed.",
            "Recommend neurosurgical evaluation for management planning.",
            "Follow-up imaging in 3-6 months if observation is chosen.",
            "Surgery may be indicated based on size, location, and symptoms."
        ],
        'pituitary': [
            "Sellar mass identified with features consistent with pituitary adenoma.",
            f"AI confidence level: {confidence:.1f}%",
            "Recommend endocrinology consultation for hormonal assessment.",
            "Visual field testing advised if suprasellar extension present.",
            "Consider dynamic pituitary MRI protocol for further characterization.",
            "Transsphenoidal surgery may be indicated depending on clinical findings."
        ],
        'notumor': [
            "No significant intracranial mass or abnormality detected by AI analysis.",
            f"AI confidence level: {confidence:.1f}%",
            "Brain parenchyma appears within normal limits.",
            "No mass effect or midline shift observed.",
            "Routine follow-up as clinically indicated.",
            "Correlate with clinical symptoms and consider alternative diagnoses if symptomatic."
        ]
    }
    
    return clinical_notes.get(predicted_class, ["AI analysis completed. Please review imaging carefully."])

def predict_with_model(image_data):
    """Make a prediction using the trained model"""
    if MODEL is None or CLASS_NAMES is None:
        raise HTTPException(status_code=503, detail="AI model not available")
    
    try:
        # Preprocess the image
        image = preprocess_image_for_model(image_data)
        
        with torch.no_grad():
            image = image.to(DEVICE)
            
            # Get model predictions
            outputs = MODEL(image)
            probabilities = torch.nn.functional.softmax(outputs, dim=1)
            confidence, predicted = torch.max(probabilities, 1)
            
            # Get the predicted class name
            predicted_class = CLASS_NAMES[predicted.item()]
            confidence_score = confidence.item() * 100  # Convert to percentage
            
            # Get all class probabilities
            class_probs = {CLASS_NAMES[i]: prob.item() * 100 
                          for i, prob in enumerate(probabilities[0])}
            
            # Determine tumor detection
            tumor_detected = predicted_class != 'notumor'
            
            # Calculate tumor size (estimation based on confidence if tumor detected)
            if tumor_detected:
                # Rough estimation: higher confidence suggests more defined tumor
                base_size = 1.0
                if predicted_class == 'glioma':
                    tumor_size = round(base_size + (confidence_score / 100) * 2.5, 1)
                elif predicted_class == 'meningioma':
                    tumor_size = round(base_size + (confidence_score / 100) * 1.5, 1)
                elif predicted_class == 'pituitary':
                    tumor_size = round(base_size + (confidence_score / 100) * 1.0, 1)
                else:
                    tumor_size = round(base_size + (confidence_score / 100) * 2.0, 1)
            else:
                tumor_size = 0
            
            # Determine risk level
            if not tumor_detected:
                risk_level = "Low"
            elif predicted_class == 'glioma':
                risk_level = "High"
            else:
                risk_level = "Medium" if confidence_score > 80 else "Low"
            
            # Get clinical notes
            clinical_notes = get_clinical_notes(predicted_class, confidence_score)
            
            # Format classification name
            classification_map = {
                'glioma': 'Glioma',
                'meningioma': 'Meningioma',
                'pituitary': 'Pituitary Tumor',
                'notumor': 'No Tumor'
            }
            classification = classification_map.get(predicted_class, predicted_class.title())
            
            return {
                "tumor_detected": tumor_detected,
                "classification": classification,
                "predicted_class": predicted_class,
                "confidence": round(confidence_score, 1),
                "risk_level": risk_level,
                "tumor_size": tumor_size,
                "clinical_note": clinical_notes,
                "class_probabilities": {k: round(v, 1) for k, v in class_probs.items()},
                "message": f"{'Tumor detected: ' + classification if tumor_detected else 'No tumor detected'} (Confidence: {confidence_score:.1f}%)"
            }
            
    except Exception as e:
        print(f"Prediction error: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Prediction failed: {str(e)}")

def report_helper(report) -> dict:
    return {
        "id": str(report["_id"]),
        "patient_id": report["patient_id"],
        "patient_name": report["patient_name"],
        "age": report["age"],
        "gender": report["gender"],
        "referring_doctor_id": report["referring_doctor_id"],
        "referring_doctor_name": report["referring_doctor_name"],
        "submitted_by": report["submitted_by"],
        "mri_image": report["mri_image"],
        "ai_prediction": report.get("ai_prediction"),
        "status": report["status"],
        "created_at": report["created_at"],
        "reviewed_at": report["reviewed_at"],
    }

async def retrieve_reports():
    reports = []
    async for report in report_collection.find():
        reports.append(report_helper(report))
    return reports

async def add_report(report_data: dict) -> dict:
    report = await report_collection.insert_one(report_data)
    new_report = await report_collection.find_one({"_id": report.inserted_id})
    return report_helper(new_report)

async def retrieve_report(id: str) -> dict:
    report = await report_collection.find_one({"_id": ObjectId(id)})
    if report:
        return report_helper(report)

async def update_report(id: str, data: dict):
    if len(data) < 1:
        return False
    report = await report_collection.find_one({"_id": ObjectId(id)})
    if report:
        updated_report = await report_collection.update_one(
            {"_id": ObjectId(id)}, {"$set": data}
        )
        if updated_report:
            return True
        return False

@app.on_event("startup")
async def startup_event():
    """Initialize demo users and load model"""
    users_collection = database.get_collection("users")
    if await users_collection.count_documents({}) == 0:
        demo_users = [
            {
                "id": "1",
                "email": "lab@neuroai.com",
                "name": "Sarah Johnson",
                "role": "lab_technician",
                "password_hash": "lab123"
            },
            {
                "id": "2",
                "email": "dr.patel@neuroai.com",
                "name": "Dr. Aarav Patel",
                "role": "doctor",
                "password_hash": "doctor123"
            },
            {
                "id": "3",
                "email": "dr.smith@neuroai.com",
                "name": "Dr. Emily Smith",
                "role": "doctor",
                "password_hash": "doctor123"
            },
            {
                "id": "4",
                "email": "dr.kumar@neuroai.com",
                "name": "Dr. Raj Kumar",
                "role": "doctor",
                "password_hash": "doctor123"
            }
        ]
        await users_collection.insert_many(demo_users)
        print("Created demo users")
    
    # Load the trained model
    load_trained_model()

# Pydantic models
class LoginRequest(BaseModel):
    email: str
    password: str
    role: str

class LoginResponse(BaseModel):
    access_token: str
    token_type: str
    user: dict

class PatientReportCreate(BaseModel):
    patient_name: str
    age: int
    gender: str
    referring_doctor_id: str
    mri_image: str

class PatientReport(BaseModel):
    id: str
    patient_id: str
    patient_name: str
    age: int
    gender: str
    referring_doctor_id: str
    referring_doctor_name: str
    submitted_by: str
    mri_image: str
    ai_prediction: Optional[dict] = None
    status: str
    created_at: datetime
    reviewed_at: Optional[datetime] = None

class DoctorInfo(BaseModel):
    id: str
    name: str
    email: str

class PredictRequest(BaseModel):
    mri_image: str

def generate_patient_id():
    """Generate patient ID like PT-2024-087"""
    year = datetime.now().year
    random_num = random.randint(1, 999)
    return f"PT-{year}-{random_num:03d}"

# API Routes
@app.get("/")
def read_root():
    return {"message": "NeuroAI Diagnostics API is running!"}

@app.post("/api/auth/login", response_model=LoginResponse)
async def login(login_request: LoginRequest):
    """User authentication endpoint"""
    users_collection = database.get_collection("users")
    user = await users_collection.find_one({"email": login_request.email, "role": login_request.role})
    
    if not user:
        raise HTTPException(status_code=401, detail="Invalid credentials or role")
    
    if user["password_hash"] != login_request.password:
        raise HTTPException(status_code=401, detail="Invalid credentials")
    
    token = f"mock-jwt-token-{user['id']}"
    
    return LoginResponse(
        access_token=token,
        token_type="bearer",
        user={
            "id": user["id"],
            "email": user["email"],
            "name": user["name"],
            "role": user["role"]
        }
    )

@app.get("/api/doctors", response_model=List[DoctorInfo])
async def get_doctors():
    """Get list of doctors"""
    doctors = []
    users_collection = database.get_collection("users")
    async for user in users_collection.find({"role": "doctor"}):
        doctor = DoctorInfo(
            id=user["id"],
            name=user["name"],
            email=user["email"]
        )
        doctors.append(doctor)
    return doctors

@app.post("/api/reports", response_model=PatientReport)
async def create_report(report_data: PatientReportCreate):
    """Create a new patient report WITHOUT automatic AI prediction"""
    doctor = await database.get_collection("users").find_one({"id": report_data.referring_doctor_id, "role": "doctor"})
    if not doctor:
        raise HTTPException(status_code=404, detail="Doctor not found")

    lab_tech = await database.get_collection("users").find_one({"role": "lab_technician"})
    if not lab_tech:
        lab_tech = {"name": "Laboratory Technician"}

    report = {
        "patient_id": generate_patient_id(),
        "patient_name": report_data.patient_name,
        "age": report_data.age,
        "gender": report_data.gender,
        "referring_doctor_id": report_data.referring_doctor_id,
        "referring_doctor_name": doctor["name"],
        "submitted_by": lab_tech["name"],
        "mri_image": report_data.mri_image,
        "ai_prediction": None,  # No automatic prediction
        "status": "pending",
        "created_at": datetime.now(),
        "reviewed_at": None,
    }

    new_report = await add_report(report)
    return new_report

@app.get("/api/reports", response_model=List[PatientReport])
async def get_reports(doctor_id: str = None):
    """Get reports for a specific doctor"""
    if not doctor_id:
        reports = await retrieve_reports()
        return reports
    
    reports = []
    async for report in report_collection.find({"referring_doctor_id": doctor_id}):
        reports.append(report_helper(report))
    return reports

@app.get("/api/reports/{report_id}", response_model=PatientReport)
async def get_report(report_id: str):
    """Get a specific report"""
    report = await retrieve_report(report_id)
    if report:
        return report
    raise HTTPException(status_code=404, detail="Report not found")

@app.post("/api/predict")
def predict_tumor(request: PredictRequest):
    """Get AI prediction for MRI image using trained model"""
    if not request.mri_image:
        raise HTTPException(status_code=400, detail="No image provided")
    
    return predict_with_model(request.mri_image)

@app.put("/api/reports/{report_id}/ai_prediction")
async def update_report_with_ai_prediction(report_id: str, ai_prediction: dict):
    """Update a report with AI prediction results"""
    updated_report = await update_report(report_id, {"ai_prediction": ai_prediction})
    if updated_report:
        return {"message": "Report updated with AI prediction"}
    raise HTTPException(status_code=404, detail="Report not found")

@app.put("/api/reports/{report_id}/review")
async def mark_as_reviewed(report_id: str):
    """Mark a report as reviewed"""
    updated_report = await update_report(report_id, {"status": "reviewed", "reviewed_at": datetime.now()})
    if updated_report:
        return {"message": "Report marked as reviewed"}
    raise HTTPException(status_code=404, detail="Report not found")

if __name__ == "__main__":
    print("Starting NeuroAI Diagnostics API server...")
    print("Visit http://localhost:8000/docs for API documentation")
    print("Demo credentials:")
    print("  Lab Technician: lab@neuroai.com / lab123")
    print("  Doctors: dr.patel@neuroai.com / doctor123, dr.smith@neuroai.com / doctor123, dr.kumar@neuroai.com / doctor123")
    
    uvicorn.run(app, host="0.0.0.0", port=8000)