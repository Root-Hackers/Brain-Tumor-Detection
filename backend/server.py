from fastapi import FastAPI, APIRouter, HTTPException, Depends, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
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

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

# JWT Configuration
SECRET_KEY = os.environ.get('JWT_SECRET', 'neuroai-secret-key-change-in-production')
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 1440  # 24 hours

security = HTTPBearer()

# Create the main app without a prefix
app = FastAPI()

# Create a router with the /api prefix
api_router = APIRouter(prefix="/api")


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
    user = await db.users.find_one({"email": payload.get("sub")}, {"_id": 0})
    if not user:
        raise HTTPException(status_code=401, detail="User not found")
    return user

def generate_patient_id() -> str:
    """Generate patient ID like PT-2024-087"""
    year = datetime.now().year
    random_num = random.randint(1, 999)
    return f"PT-{year}-{random_num:03d}"

def generate_mock_ai_prediction() -> dict:
    """Generate mock AI prediction for brain tumor"""
    predictions = [
        {
            "classification": "Glioma",
            "confidence": round(random.uniform(90, 98), 1),
            "risk_level": "High",
            "tumor_size": round(random.uniform(1.5, 3.5), 1),
            "clinical_note": "Irregular enhancing mass observed in the left frontal lobe. Imaging features consistent with high-grade glioma. Recommend urgent neurosurgical consultation."
        },
        {
            "classification": "Meningioma",
            "confidence": round(random.uniform(88, 96), 1),
            "risk_level": "Medium",
            "tumor_size": round(random.uniform(1.0, 2.5), 1),
            "clinical_note": "Well-defined extra-axial mass with homogeneous enhancement. Consistent with meningioma. Recommend follow-up imaging and neurosurgical evaluation."
        },
        {
            "classification": "Pituitary Tumor",
            "confidence": round(random.uniform(85, 94), 1),
            "risk_level": "Medium",
            "tumor_size": round(random.uniform(0.8, 2.0), 1),
            "clinical_note": "Sellar mass with suprasellar extension. Features consistent with pituitary macroadenoma. Recommend endocrinology consultation and possible surgery."
        },
        {
            "classification": "No Tumor Detected",
            "confidence": round(random.uniform(92, 99), 1),
            "risk_level": "Low",
            "tumor_size": 0,
            "clinical_note": "No significant intracranial abnormality detected. Brain parenchyma appears normal. No mass effect or midline shift observed."
        }
    ]
    return random.choice(predictions)


# Initialize demo users
@app.on_event("startup")
async def startup_event():
    # Create demo users if they don't exist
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
        existing = await db.users.find_one({"email": user_data["email"]})
        if not existing:
            user = User(
                email=user_data["email"],
                name=user_data["name"],
                role=user_data["role"],
                password_hash=hash_password(user_data["password"])
            )
            doc = user.model_dump()
            doc['created_at'] = doc['created_at'].isoformat()
            await db.users.insert_one(doc)
            logger.info(f"Created demo user: {user_data['email']}")


# Routes
@api_router.post("/auth/login", response_model=TokenResponse)
async def login(user_login: UserLogin):
    user = await db.users.find_one({"email": user_login.email, "role": user_login.role}, {"_id": 0})
    
    if not user or not verify_password(user_login.password, user["password_hash"]):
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
    doctors = await db.users.find({"role": "doctor"}, {"_id": 0, "id": 1, "name": 1, "email": 1}).to_list(100)
    return doctors

@api_router.post("/reports", response_model=PatientReport)
async def create_report(report_data: PatientReportCreate, current_user: dict = Depends(get_current_user)):
    if current_user["role"] != "lab_technician":
        raise HTTPException(status_code=403, detail="Only lab technicians can create reports")
    
    # Get referring doctor details
    doctor = await db.users.find_one({"id": report_data.referring_doctor_id, "role": "doctor"}, {"_id": 0})
    if not doctor:
        raise HTTPException(status_code=404, detail="Doctor not found")
    
    # Generate AI prediction
    ai_prediction = generate_mock_ai_prediction()
    
    # Create report
    report = PatientReport(
        patient_id=generate_patient_id(),
        patient_name=report_data.patient_name,
        age=report_data.age,
        gender=report_data.gender,
        referring_doctor_id=report_data.referring_doctor_id,
        referring_doctor_name=doctor["name"],
        submitted_by=current_user["name"],
        mri_image=report_data.mri_image,
        ai_prediction=ai_prediction,
        status="pending"
    )
    
    doc = report.model_dump()
    doc['created_at'] = doc['created_at'].isoformat()
    await db.reports.insert_one(doc)
    
    return report

@api_router.get("/reports", response_model=List[PatientReport])
async def get_reports(current_user: dict = Depends(get_current_user)):
    if current_user["role"] != "doctor":
        raise HTTPException(status_code=401, detail="Only doctors can view reports")
    
    reports = await db.reports.find(
        {"referring_doctor_id": current_user["id"]},
        {"_id": 0}
    ).sort("created_at", -1).to_list(1000)
    
    # Convert ISO string timestamps back to datetime objects
    for report in reports:
        if isinstance(report['created_at'], str):
            report['created_at'] = datetime.fromisoformat(report['created_at'])
        if report.get('reviewed_at') and isinstance(report['reviewed_at'], str):
            report['reviewed_at'] = datetime.fromisoformat(report['reviewed_at'])
    
    return reports

@api_router.get("/reports/{report_id}", response_model=PatientReport)
async def get_report(report_id: str, current_user: dict = Depends(get_current_user)):
    if current_user["role"] != "doctor":
        raise HTTPException(status_code=403, detail="Only doctors can view reports")
    
    report = await db.reports.find_one(
        {"id": report_id, "referring_doctor_id": current_user["id"]},
        {"_id": 0}
    )
    
    if not report:
        raise HTTPException(status_code=404, detail="Report not found")
    
    # Convert ISO string timestamps back to datetime objects
    if isinstance(report['created_at'], str):
        report['created_at'] = datetime.fromisoformat(report['created_at'])
    if report.get('reviewed_at') and isinstance(report['reviewed_at'], str):
        report['reviewed_at'] = datetime.fromisoformat(report['reviewed_at'])
    
    return report

@api_router.put("/reports/{report_id}/review")
async def mark_as_reviewed(report_id: str, current_user: dict = Depends(get_current_user)):
    if current_user["role"] != "doctor":
        raise HTTPException(status_code=403, detail="Only doctors can review reports")
    
    result = await db.reports.update_one(
        {"id": report_id, "referring_doctor_id": current_user["id"]},
        {"$set": {"status": "reviewed", "reviewed_at": datetime.now(timezone.utc).isoformat()}}
    )
    
    if result.modified_count == 0:
        raise HTTPException(status_code=404, detail="Report not found")
    
    return {"message": "Report marked as reviewed"}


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

@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()
