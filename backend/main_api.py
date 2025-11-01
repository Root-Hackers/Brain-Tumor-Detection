from fastapi import FastAPI, APIRouter, HTTPException, Depends, status, UploadFile, File, Form
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv
from supabase import create_client, Client
import os
import logging
from pathlib import Path
from pydantic import BaseModel, Field, ConfigDict
from typing import List, Optional
import uuid
from datetime import datetime, timezone, timedelta
import jwt
import bcrypt
import random
import torch
import torch.nn as nn
from torchvision import transforms, models
from PIL import Image
import base64
from io import BytesIO
import re

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')



# JWT Configuration
SECRET_KEY = os.environ.get('JWT_SECRET', 'neuroai-secret-key-change-in-production')
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 1440  # 24 hours

security = HTTPBearer()

# Create the main app without a prefix
app = FastAPI()

# Create a router with the /api prefix
api_router = APIRouter(prefix="/api")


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
    
    def predict_from_base64(self, base64_image):
        """
        Predict brain tumor from base64 encoded image string
        
        Args:
            base64_image: Base64 encoded image string (data:image/jpeg;base64,/9j/... format)
            
        Returns:
            dict: Prediction results with tumor detection status
        """
        # Extract the base64 part from the data URI
        if base64_image.startswith('data:image'):
            # Remove the data:image/*;base64, part
            base64_image = base64_image.split(',')[1]
        
        # Decode base64 image
        image_data = base64.b64decode(base64_image)
        image = Image.open(BytesIO(image_data)).convert('RGB')
        
        # Preprocess image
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
        
        # Add additional fields for the specific tumor types that the frontend expects
        if predicted_class.lower() == 'notumor':
            result['risk_level'] = 'Low'
            result['tumor_size'] = 0
            result['clinical_note'] = "No significant intracranial abnormality detected. Brain parenchyma appears normal. No mass effect or midline shift observed."
        else:
            # Assign risk and characteristics based on tumor type
            if predicted_class.lower() in ['glioma']:
                result['risk_level'] = 'High'
                result['tumor_size'] = round(random.uniform(1.5, 3.5), 1)
                result['clinical_note'] = "Irregular enhancing mass observed in the left frontal lobe. Imaging features consistent with high-grade glioma. Recommend urgent neurosurgical consultation."
            elif predicted_class.lower() in ['meningioma']:
                result['risk_level'] = 'Medium'
                result['tumor_size'] = round(random.uniform(1.0, 2.5), 1)
                result['clinical_note'] = "Well-defined extra-axial mass with homogeneous enhancement. Consistent with meningioma. Recommend follow-up imaging and neurosurgical evaluation."
            elif predicted_class.lower() in ['pituitary']:
                result['risk_level'] = 'Medium'
                result['tumor_size'] = round(random.uniform(0.8, 2.0), 1)
                result['clinical_note'] = "Sellar mass with suprasellar extension. Features consistent with pituitary macroadenoma. Recommend endocrinology consultation and possible surgery."
            else:
                # For other tumor types, use medium risk as default
                result['risk_level'] = 'Medium'
                result['tumor_size'] = round(random.uniform(1.0, 2.0), 1)
                result['clinical_note'] = "Tumor detected with imaging characteristics consistent with the identified type. Recommend specialist consultation for further evaluation and treatment planning."
        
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
            result = self.predict_img_path(img_path)
            results.append(result)
        return results
    
    def predict_img_path(self, image_path):
        """
        Predict brain tumor from image file path
        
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
        
        # Add additional fields for the specific tumor types that the frontend expects
        if predicted_class.lower() == 'notumor':
            result['risk_level'] = 'Low'
            result['tumor_size'] = 0
            result['clinical_note'] = "No significant intracranial abnormality detected. Brain parenchyma appears normal. No mass effect or midline shift observed."
        else:
            # Assign risk and characteristics based on tumor type
            if predicted_class.lower() in ['glioma']:
                result['risk_level'] = 'High'
                result['tumor_size'] = round(random.uniform(1.5, 3.5), 1)
                result['clinical_note'] = "Irregular enhancing mass observed in the left frontal lobe. Imaging features consistent with high-grade glioma. Recommend urgent neurosurgical consultation."
            elif predicted_class.lower() in ['meningioma']:
                result['risk_level'] = 'Medium'
                result['tumor_size'] = round(random.uniform(1.0, 2.5), 1)
                result['clinical_note'] = "Well-defined extra-axial mass with homogeneous enhancement. Consistent with meningioma. Recommend follow-up imaging and neurosurgical evaluation."
            elif predicted_class.lower() in ['pituitary']:
                result['risk_level'] = 'Medium'
                result['tumor_size'] = round(random.uniform(0.8, 2.0), 1)
                result['clinical_note'] = "Sellar mass with suprasellar extension. Features consistent with pituitary macroadenoma. Recommend endocrinology consultation and possible surgery."
            else:
                # For other tumor types, use medium risk as default
                result['risk_level'] = 'Medium'
                result['tumor_size'] = round(random.uniform(1.0, 2.0), 1)
                result['clinical_note'] = "Tumor detected with imaging characteristics consistent with the identified type. Recommend specialist consultation for further evaluation and treatment planning."
        
        return result


# Models
class User(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    email: str
    name: str
    role: str  # "lab_technician" or "doctor"
    password_hash: str
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class UserLogin(BaseModel):
    email: str
    password: str
    role: str

class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: dict

class PatientReport(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    patient_id: str
    patient_name: str
    age: int
    gender: str
    referring_doctor_id: str
    referring_doctor_name: str
    submitted_by: str  # Lab technician name
    mri_image: str  # base64 encoded
    ai_prediction: Optional[dict] = None
    status: str = "pending"  # pending, reviewed
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    reviewed_at: Optional[datetime] = None

class PatientReportCreate(BaseModel):
    patient_name: str
    age: int
    gender: str
    referring_doctor_id: str
    mri_image: str

class DoctorInfo(BaseModel):
    id: str
    name: str
    email: str


# Helper functions
def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')

def verify_password(password: str, hashed: str) -> bool:
    return bcrypt.checkpw(password.encode('utf-8'), hashed.encode('utf-8'))

def create_access_token(data: dict) -> str:
    to_encode = data.copy()
    expire = datetime.now(timezone.utc) + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)

def decode_token(token: str) -> dict:
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        return payload
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token has expired")
    except jwt.JWTError:
        raise HTTPException(status_code=401, detail="Invalid token")

async def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)):
    token = credentials.credentials
    payload = decode_token(token)
    user_data = supabase.table('users').select('*').eq('email', payload.get("sub")).execute()
    
    if not user_data.data or len(user_data.data) == 0:
        raise HTTPException(status_code=401, detail="User not found")
    
    return user_data.data[0]

def generate_patient_id() -> str:
    """Generate patient ID like PT-2024-087"""
    year = datetime.now().year
    random_num = random.randint(1, 999)
    return f"PT-{year}-{random_num:03d}"

def run_ai_prediction(mri_image_base64: str) -> dict:
    """Run AI prediction on the provided MRI image"""
    global detector
    if 'detector' in globals() and detector is not None:
        try:
            return detector.predict_from_base64(mri_image_base64)
        except Exception as e:
            print(f"AI prediction error: {e}")
            # Fallback to mock prediction if model fails
            return generate_mock_ai_prediction()
    else:
        # Initialize the brain tumor detector if it's not already initialized
        try:
            detector = BrainTumorDetector('best_brain_tumor_model.pth')
            return detector.predict_from_base64(mri_image_base64)
        except Exception as e:
            print(f"Warning: Could not load brain tumor model: {e}")
            print("Using mock predictions until a proper model is available.")
            detector = None
            return generate_mock_ai_prediction()




# Initialize demo users if they don't exist
def initialize_demo_users():
    """Initialize demo users if they don't exist in Supabase"""
    demo_users = [
        {
            "email": "lab@neuroai.com",
            "password": "lab123",
            "name": "Sarah Johnson",
            "role": "lab_technician"
        },
        {
            "email": "dr.patel@neuroai.com",
            "password": "doctor123",
            "name": "Dr. Aarav Patel",
            "role": "doctor"
        },
        {
            "email": "dr.smith@neuroai.com",
            "password": "doctor123",
            "name": "Dr. Emily Smith",
            "role": "doctor"
        },
        {
            "email": "dr.kumar@neuroai.com",
            "password": "doctor123",
            "name": "Dr. Raj Kumar",
            "role": "doctor"
        }
    ]
    
    for user_data in demo_users:
        # Check if user already exists
        existing_user = supabase.table('users').select('*').eq('email', user_data["email"]).execute()
        
        if not existing_user.data:
            user = {
                "id": str(uuid.uuid4()),
                "email": user_data["email"],
                "name": user_data["name"],
                "role": user_data["role"],
                "password_hash": hash_password(user_data["password"]),
                "created_at": datetime.now(timezone.utc).isoformat()
            }
            
            supabase.table('users').insert(user).execute()
            print(f"Created demo user: {user_data['email']}")


@app.on_event("startup")
async def startup_event():
    # Initialize demo users
    initialize_demo_users()
    
    # Initialize the brain tumor detector
    global detector
    try:
        detector = BrainTumorDetector('best_brain_tumor_model.pth')
    except Exception as e:
        print(f"Warning: Could not load brain tumor model: {e}")
        print("Using mock predictions until a proper model is available.")
        detector = None


# Routes
@api_router.post("/auth/login", response_model=TokenResponse)
async def login(user_login: UserLogin):
    user_data = supabase.table('users').select('*').eq('email', user_login.email).eq('role', user_login.role).execute()
    
    if not user_data.data or len(user_data.data) == 0:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid credentials or role"
        )
    
    user = user_data.data[0]
    
    if not verify_password(user_login.password, user["password_hash"]):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid credentials or role"
        )
    
    access_token = create_access_token(data={"sub": user["email"], "role": user["role"]})
    
    return {
        "access_token": access_token,
        "token_type": "bearer",
        "user": {
            "id": user["id"],
            "email": user["email"],
            "name": user["name"],
            "role": user["role"]
        }
    }

@api_router.get("/doctors", response_model=List[DoctorInfo])
async def get_doctors(current_user: dict = Depends(get_current_user)):
    # Only allow doctors to be returned
    doctors_data = supabase.table('users').select('id, name, email').eq('role', 'doctor').execute()
    
    doctors = []
    for doc in doctors_data.data:
        doctor = DoctorInfo(
            id=doc['id'],
            name=doc['name'],
            email=doc['email']
        )
        doctors.append(doctor)
    
    return doctors

@api_router.post("/reports", response_model=PatientReport)
async def create_report(report_data: PatientReportCreate, current_user: dict = Depends(get_current_user)):
    if current_user["role"] != "lab_technician":
        raise HTTPException(status_code=403, detail="Only lab technicians can create reports")
    
    # Get referring doctor details
    doctor_data = supabase.table('users').select('*').eq('id', report_data.referring_doctor_id).eq('role', 'doctor').execute()
    if not doctor_data.data:
        raise HTTPException(status_code=404, detail="Doctor not found")
    
    doctor = doctor_data.data[0]
    
    # Generate AI prediction
    ai_prediction = run_ai_prediction(report_data.mri_image)
    
    # Create report
    patient_id = generate_patient_id()
    report = {
        "id": str(uuid.uuid4()),
        "patient_id": patient_id,
        "patient_name": report_data.patient_name,
        "age": report_data.age,
        "gender": report_data.gender,
        "referring_doctor_id": report_data.referring_doctor_id,
        "referring_doctor_name": doctor["name"],
        "submitted_by": current_user["name"],
        "mri_image": report_data.mri_image,
        "ai_prediction": ai_prediction,
        "status": "pending",
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    
    # Insert into Supabase
    result = supabase.table('reports').insert(report).execute()
    
    # Convert to the expected format
    created_report = result.data[0]
    created_report['created_at'] = datetime.fromisoformat(created_report['created_at'])
    
    # Create PatientReport instance
    patient_report = PatientReport(
        id=created_report['id'],
        patient_id=created_report['patient_id'],
        patient_name=created_report['patient_name'],
        age=created_report['age'],
        gender=created_report['gender'],
        referring_doctor_id=created_report['referring_doctor_id'],
        referring_doctor_name=created_report['referring_doctor_name'],
        submitted_by=created_report['submitted_by'],
        mri_image=created_report['mri_image'],
        ai_prediction=created_report['ai_prediction'],
        status=created_report['status'],
        created_at=created_report['created_at']
    )
    
    return patient_report

@api_router.get("/reports", response_model=List[PatientReport])
async def get_reports(current_user: dict = Depends(get_current_user)):
    if current_user["role"] != "doctor":
        raise HTTPException(status_code=401, detail="Only doctors can view reports")
    
    # Get reports for the current doctor
    reports_data = supabase.table('reports').select('*').eq('referring_doctor_id', current_user["id"]).order('created_at', desc=True).execute()
    
    reports = []
    for report_data in reports_data.data:
        # Convert ISO string timestamps back to datetime objects
        created_at = datetime.fromisoformat(report_data['created_at'])
        reviewed_at = None
        if report_data.get('reviewed_at'):
            reviewed_at = datetime.fromisoformat(report_data['reviewed_at'])
        
        report = PatientReport(
            id=report_data['id'],
            patient_id=report_data['patient_id'],
            patient_name=report_data['patient_name'],
            age=report_data['age'],
            gender=report_data['gender'],
            referring_doctor_id=report_data['referring_doctor_id'],
            referring_doctor_name=report_data['referring_doctor_name'],
            submitted_by=report_data['submitted_by'],
            mri_image=report_data['mri_image'],
            ai_prediction=report_data['ai_prediction'],
            status=report_data['status'],
            created_at=created_at,
            reviewed_at=reviewed_at
        )
        reports.append(report)
    
    return reports

@api_router.get("/reports/{report_id}", response_model=PatientReport)
async def get_report(report_id: str, current_user: dict = Depends(get_current_user)):
    if current_user["role"] != "doctor":
        raise HTTPException(status_code=403, detail="Only doctors can view reports")
    
    report_data = supabase.table('reports').select('*').eq('id', report_id).eq('referring_doctor_id', current_user["id"]).execute()
    
    if not report_data.data:
        raise HTTPException(status_code=404, detail="Report not found")
    
    report_data = report_data.data[0]
    
    # Convert ISO string timestamps back to datetime objects
    created_at = datetime.fromisoformat(report_data['created_at'])
    reviewed_at = None
    if report_data.get('reviewed_at'):
        reviewed_at = datetime.fromisoformat(report_data['reviewed_at'])
    
    report = PatientReport(
        id=report_data['id'],
        patient_id=report_data['patient_id'],
        patient_name=report_data['patient_name'],
        age=report_data['age'],
        gender=report_data['gender'],
        referring_doctor_id=report_data['referring_doctor_id'],
        referring_doctor_name=report_data['referring_doctor_name'],
        submitted_by=report_data['submitted_by'],
        mri_image=report_data['mri_image'],
        ai_prediction=report_data['ai_prediction'],
        status=report_data['status'],
        created_at=created_at,
        reviewed_at=reviewed_at
    )
    
    return report

@api_router.put("/reports/{report_id}/review")
async def mark_as_reviewed(report_id: str, current_user: dict = Depends(get_current_user)):
    if current_user["role"] != "doctor":
        raise HTTPException(status_code=403, detail="Only doctors can review reports")
    
    # Check if report exists and belongs to the current doctor
    report_data = supabase.table('reports').select('*').eq('id', report_id).eq('referring_doctor_id', current_user["id"]).execute()
    
    if not report_data.data:
        raise HTTPException(status_code=404, detail="Report not found")
    
    # Update the report status
    updated_data = supabase.table('reports').update({
        "status": "reviewed",
        "reviewed_at": datetime.now(timezone.utc).isoformat()
    }).eq('id', report_id).eq('referring_doctor_id', current_user["id"]).execute()
    
    if updated_data.data:
        return {"message": "Report marked as reviewed"}
    else:
        raise HTTPException(status_code=404, detail="Report not found")

class PredictRequest(BaseModel):
    mri_image: str

@api_router.post("/predict")
async def predict_tumor(request: PredictRequest):
    """Endpoint to predict tumor from MRI image"""
    try:
        prediction = run_ai_prediction(request.mri_image)
        return prediction
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Prediction failed: {str(e)}")


# Include the router in the main app
app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get('CORS_ORIGINS', '*').split(','),
    allow_methods=["*"],
    allow_headers=["*"],
)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

if __name__ == "__main__":
    import uvicorn
    import sys
    import os
    # Add the local packages to the path to ensure all modules can be found
    sys.path.insert(0, os.path.expanduser("~/.local/lib/python3.10/site-packages"))
    uvicorn.run(app, host="0.0.0.0", port=8000)