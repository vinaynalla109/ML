from fastapi import FastAPI, APIRouter, HTTPException, Depends, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
from pathlib import Path
from pydantic import BaseModel, Field, EmailStr, ConfigDict
from typing import List, Optional
import uuid
from datetime import datetime, timezone, timedelta
import jwt
import bcrypt
from emergentintegrations.llm.chat import LlmChat, UserMessage

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

# JWT Config
JWT_SECRET = os.environ.get('JWT_SECRET', 'healthpredict_secret')
JWT_ALGORITHM = "HS256"
JWT_EXPIRATION_HOURS = 24

# LLM Config
EMERGENT_LLM_KEY = os.environ.get('EMERGENT_LLM_KEY')

# Create the main app
app = FastAPI(title="HealthPredict API")

# Create a router with the /api prefix
api_router = APIRouter(prefix="/api")

security = HTTPBearer()

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# ===================== MODELS =====================

class UserCreate(BaseModel):
    email: EmailStr
    password: str
    name: str

class UserLogin(BaseModel):
    email: EmailStr
    password: str

class UserResponse(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str
    email: str
    name: str
    created_at: datetime

class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserResponse

class PatientData(BaseModel):
    age: int = Field(..., ge=1, le=120)
    gender: str
    weight: float = Field(..., ge=20, le=300)
    height: float = Field(..., ge=100, le=250)
    smoking_status: str
    alcohol_consumption: str
    physical_activity: str
    family_history_diabetes: bool = False
    family_history_heart: bool = False
    family_history_copd: bool = False
    blood_pressure_systolic: int = Field(..., ge=80, le=250)
    blood_pressure_diastolic: int = Field(..., ge=40, le=150)
    fasting_glucose: float = Field(..., ge=50, le=400)
    cholesterol_total: float = Field(..., ge=100, le=400)
    cholesterol_hdl: float = Field(..., ge=20, le=150)
    cholesterol_ldl: float = Field(..., ge=30, le=300)
    hba1c: Optional[float] = Field(None, ge=3, le=15)
    respiratory_symptoms: str = "none"
    chest_pain: bool = False
    shortness_of_breath: bool = False

class PredictionRequest(BaseModel):
    patient_data: PatientData
    disease_type: str  # "diabetes", "heart", "copd", "all"

class PredictionResult(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    user_id: str
    disease_type: str
    risk_level: str  # "low", "moderate", "high"
    risk_percentage: int
    category: str
    recommendations: dict
    medications: List[dict]
    exercises: List[dict]
    diet_plan: List[dict]
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class ChatMessage(BaseModel):
    message: str
    session_id: Optional[str] = None

class ChatResponse(BaseModel):
    response: str
    session_id: str

class ChatHistory(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    user_id: str
    session_id: str
    role: str
    content: str
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

# ===================== AUTH HELPERS =====================

def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')

def verify_password(password: str, hashed: str) -> bool:
    return bcrypt.checkpw(password.encode('utf-8'), hashed.encode('utf-8'))

def create_token(user_id: str) -> str:
    expiration = datetime.now(timezone.utc) + timedelta(hours=JWT_EXPIRATION_HOURS)
    payload = {
        "sub": user_id,
        "exp": expiration
    }
    return jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALGORITHM)

async def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)):
    try:
        payload = jwt.decode(credentials.credentials, JWT_SECRET, algorithms=[JWT_ALGORITHM])
        user_id = payload.get("sub")
        if not user_id:
            raise HTTPException(status_code=401, detail="Invalid token")
        user = await db.users.find_one({"id": user_id})
        if not user:
            raise HTTPException(status_code=401, detail="User not found")
        return user
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token expired")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Invalid token")

# ===================== AUTH ROUTES =====================

@api_router.post("/auth/signup", response_model=TokenResponse)
async def signup(user_data: UserCreate):
    existing = await db.users.find_one({"email": user_data.email})
    if existing:
        raise HTTPException(status_code=400, detail="Email already registered")
    
    user_id = str(uuid.uuid4())
    user_doc = {
        "id": user_id,
        "email": user_data.email,
        "password": hash_password(user_data.password),
        "name": user_data.name,
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    await db.users.insert_one(user_doc)
    
    token = create_token(user_id)
    return TokenResponse(
        access_token=token,
        user=UserResponse(
            id=user_id,
            email=user_data.email,
            name=user_data.name,
            created_at=datetime.now(timezone.utc)
        )
    )

@api_router.post("/auth/login", response_model=TokenResponse)
async def login(user_data: UserLogin):
    user = await db.users.find_one({"email": user_data.email})
    if not user or not verify_password(user_data.password, user["password"]):
        raise HTTPException(status_code=401, detail="Invalid credentials")
    
    token = create_token(user["id"])
    created_at = user["created_at"]
    if isinstance(created_at, str):
        created_at = datetime.fromisoformat(created_at)
    
    return TokenResponse(
        access_token=token,
        user=UserResponse(
            id=user["id"],
            email=user["email"],
            name=user["name"],
            created_at=created_at
        )
    )

@api_router.get("/auth/me", response_model=UserResponse)
async def get_me(current_user: dict = Depends(get_current_user)):
    created_at = current_user["created_at"]
    if isinstance(created_at, str):
        created_at = datetime.fromisoformat(created_at)
    return UserResponse(
        id=current_user["id"],
        email=current_user["email"],
        name=current_user["name"],
        created_at=created_at
    )

# ===================== PREDICTION ROUTES =====================

@api_router.post("/predict")
async def predict_disease(request: PredictionRequest, current_user: dict = Depends(get_current_user)):
    patient = request.patient_data
    disease_type = request.disease_type
    
    # Calculate BMI
    bmi = patient.weight / ((patient.height / 100) ** 2)
    
    # Build comprehensive prompt for AI analysis
    prompt = f"""You are a medical AI assistant specializing in chronic disease risk assessment. 
Analyze the following patient data and provide a detailed risk assessment.

Patient Data:
- Age: {patient.age} years
- Gender: {patient.gender}
- BMI: {bmi:.1f} kg/m²
- Weight: {patient.weight} kg, Height: {patient.height} cm
- Smoking Status: {patient.smoking_status}
- Alcohol Consumption: {patient.alcohol_consumption}
- Physical Activity Level: {patient.physical_activity}
- Blood Pressure: {patient.blood_pressure_systolic}/{patient.blood_pressure_diastolic} mmHg
- Fasting Glucose: {patient.fasting_glucose} mg/dL
- HbA1c: {patient.hba1c if patient.hba1c else 'Not available'}%
- Total Cholesterol: {patient.cholesterol_total} mg/dL
- HDL Cholesterol: {patient.cholesterol_hdl} mg/dL
- LDL Cholesterol: {patient.cholesterol_ldl} mg/dL
- Family History - Diabetes: {patient.family_history_diabetes}
- Family History - Heart Disease: {patient.family_history_heart}
- Family History - COPD: {patient.family_history_copd}
- Respiratory Symptoms: {patient.respiratory_symptoms}
- Chest Pain: {patient.chest_pain}
- Shortness of Breath: {patient.shortness_of_breath}

Provide assessment for: {disease_type.upper() if disease_type != 'all' else 'DIABETES, HEART DISEASE, and COPD'}

Respond ONLY with valid JSON in this exact format:
{{
  "assessments": [
    {{
      "disease": "diabetes" or "heart" or "copd",
      "risk_level": "low" or "moderate" or "high",
      "risk_percentage": (number 0-100),
      "category": "Category description based on risk",
      "key_risk_factors": ["factor1", "factor2"],
      "recommendations": {{
        "immediate": ["action1", "action2"],
        "long_term": ["action1", "action2"]
      }},
      "medications": [
        {{
          "name": "Medication name",
          "type": "tablet/insulin/inhaler",
          "purpose": "Purpose description",
          "dosage_guidance": "General guidance (consult doctor)"
        }}
      ],
      "exercises": [
        {{
          "name": "Exercise name",
          "frequency": "How often",
          "duration": "How long",
          "benefits": "Health benefits"
        }}
      ],
      "diet_plan": [
        {{
          "meal": "breakfast/lunch/dinner/snack",
          "foods": ["food1", "food2"],
          "avoid": ["food to avoid"],
          "tips": "Dietary tip"
        }}
      ]
    }}
  ]
}}"""

    try:
        chat = LlmChat(
            api_key=EMERGENT_LLM_KEY,
            session_id=f"prediction_{current_user['id']}_{uuid.uuid4()}",
            system_message="You are a medical AI assistant. Always respond with valid JSON only."
        ).with_model("openai", "gpt-4o")
        
        response = await chat.send_message(UserMessage(text=prompt))
        
        # Parse the JSON response
        import json
        # Clean response if needed
        response_text = response.strip()
        if response_text.startswith("```json"):
            response_text = response_text[7:]
        if response_text.startswith("```"):
            response_text = response_text[3:]
        if response_text.endswith("```"):
            response_text = response_text[:-3]
        
        result = json.loads(response_text.strip())
        
        # Store predictions in database
        predictions = []
        for assessment in result.get("assessments", []):
            prediction = {
                "id": str(uuid.uuid4()),
                "user_id": current_user["id"],
                "disease_type": assessment["disease"],
                "risk_level": assessment["risk_level"],
                "risk_percentage": assessment["risk_percentage"],
                "category": assessment["category"],
                "key_risk_factors": assessment.get("key_risk_factors", []),
                "recommendations": assessment.get("recommendations", {}),
                "medications": assessment.get("medications", []),
                "exercises": assessment.get("exercises", []),
                "diet_plan": assessment.get("diet_plan", []),
                "patient_data": patient.model_dump(),
                "created_at": datetime.now(timezone.utc).isoformat()
            }
            await db.predictions.insert_one(prediction)
            # Remove MongoDB's _id before appending to response
            prediction_response = {k: v for k, v in prediction.items() if k != '_id'}
            predictions.append(prediction_response)
        
        return {"success": True, "predictions": predictions}
        
    except json.JSONDecodeError as e:
        logger.error(f"JSON parse error: {e}")
        raise HTTPException(status_code=500, detail="Failed to parse AI response")
    except Exception as e:
        logger.error(f"Prediction error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@api_router.get("/predictions")
async def get_predictions(current_user: dict = Depends(get_current_user)):
    predictions = await db.predictions.find(
        {"user_id": current_user["id"]},
        {"_id": 0}
    ).sort("created_at", -1).to_list(100)
    return {"predictions": predictions}

@api_router.get("/predictions/{prediction_id}")
async def get_prediction(prediction_id: str, current_user: dict = Depends(get_current_user)):
    prediction = await db.predictions.find_one(
        {"id": prediction_id, "user_id": current_user["id"]},
        {"_id": 0}
    )
    if not prediction:
        raise HTTPException(status_code=404, detail="Prediction not found")
    return prediction

# ===================== CHAT ROUTES =====================

@api_router.post("/chat", response_model=ChatResponse)
async def chat_with_ai(chat_msg: ChatMessage, current_user: dict = Depends(get_current_user)):
    session_id = chat_msg.session_id or str(uuid.uuid4())
    
    # Get chat history from database
    history = await db.chat_history.find(
        {"user_id": current_user["id"], "session_id": session_id},
        {"_id": 0}
    ).sort("created_at", 1).to_list(50)
    
    # Get user's latest predictions for context
    latest_predictions = await db.predictions.find(
        {"user_id": current_user["id"]},
        {"_id": 0}
    ).sort("created_at", -1).to_list(3)
    
    context = ""
    if latest_predictions:
        context = "\n\nUser's recent health assessments:\n"
        for pred in latest_predictions:
            context += f"- {pred['disease_type'].upper()}: {pred['risk_level']} risk ({pred['risk_percentage']}%)\n"
    
    system_message = f"""You are a helpful and empathetic health assistant AI specializing in chronic disease management for COPD, Diabetes, and Heart Disease.

Your role is to:
1. Answer health-related questions about COPD, diabetes, and heart disease
2. Provide general wellness advice and lifestyle recommendations
3. Explain medical terms in simple language
4. Remind users to consult healthcare professionals for specific medical advice
5. Be supportive and encouraging about health improvements

Important: Always remind users that you're an AI assistant and cannot replace professional medical advice.{context}"""
    
    try:
        chat = LlmChat(
            api_key=EMERGENT_LLM_KEY,
            session_id=f"chat_{current_user['id']}_{session_id}",
            system_message=system_message
        ).with_model("openai", "gpt-4o")
        
        # Add history to context
        for msg in history[-10:]:  # Last 10 messages
            if msg["role"] == "user":
                await chat.send_message(UserMessage(text=msg["content"]))
        
        response = await chat.send_message(UserMessage(text=chat_msg.message))
        
        # Store messages in database
        user_msg_doc = {
            "id": str(uuid.uuid4()),
            "user_id": current_user["id"],
            "session_id": session_id,
            "role": "user",
            "content": chat_msg.message,
            "created_at": datetime.now(timezone.utc).isoformat()
        }
        assistant_msg_doc = {
            "id": str(uuid.uuid4()),
            "user_id": current_user["id"],
            "session_id": session_id,
            "role": "assistant",
            "content": response,
            "created_at": datetime.now(timezone.utc).isoformat()
        }
        await db.chat_history.insert_many([user_msg_doc, assistant_msg_doc])
        
        return ChatResponse(response=response, session_id=session_id)
        
    except Exception as e:
        logger.error(f"Chat error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@api_router.get("/chat/history")
async def get_chat_history(session_id: Optional[str] = None, current_user: dict = Depends(get_current_user)):
    query = {"user_id": current_user["id"]}
    if session_id:
        query["session_id"] = session_id
    
    history = await db.chat_history.find(query, {"_id": 0}).sort("created_at", 1).to_list(100)
    return {"history": history}

@api_router.get("/chat/sessions")
async def get_chat_sessions(current_user: dict = Depends(get_current_user)):
    pipeline = [
        {"$match": {"user_id": current_user["id"]}},
        {"$group": {
            "_id": "$session_id",
            "last_message": {"$last": "$content"},
            "created_at": {"$first": "$created_at"},
            "message_count": {"$sum": 1}
        }},
        {"$sort": {"created_at": -1}},
        {"$limit": 20}
    ]
    sessions = await db.chat_history.aggregate(pipeline).to_list(20)
    return {"sessions": [{"session_id": s["_id"], "last_message": s["last_message"][:50] + "..." if len(s.get("last_message", "")) > 50 else s.get("last_message", ""), "message_count": s["message_count"]} for s in sessions]}

# ===================== HEALTH CHECK =====================

@api_router.get("/")
async def root():
    return {"message": "HealthPredict API is running", "status": "healthy"}

@api_router.get("/health")
async def health_check():
    return {"status": "healthy", "timestamp": datetime.now(timezone.utc).isoformat()}

# Include the router in the main app
app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get('CORS_ORIGINS', '*').split(','),
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()
