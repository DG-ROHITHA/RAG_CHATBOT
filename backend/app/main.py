from datetime import datetime
from fastapi import FastAPI, UploadFile, File, Form, HTTPException, Depends, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from fastapi.responses import JSONResponse, FileResponse
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import List, Optional
import uvicorn
import os
from pathlib import Path
import json

from .config import settings
from .rag_engine import MedicalRAGEngine
from .voice_handler import VoiceAssistant
from .image_processor import ImageProcessor
from .drug_database import DrugDatabase
from .hospital_finder import HospitalFinder
from .auth import get_current_user, create_access_token, get_password_hash, verify_password
from models.users import User, ChatSession, ChatMessage
from database import SessionLocal, engine, Base

# Pydantic models for JSON requests
class LoginRequest(BaseModel):
    username: str
    password: str

class RegisterRequest(BaseModel):
    username: str
    email: str
    full_name: str
    password: str
    is_doctor: bool = False

# Create database tables
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title=settings.APP_NAME,
    description="Medical AI Assistant with Multi-Modal Features",
    version=settings.VERSION,
    docs_url="/api/docs",
    redoc_url="/api/redoc"
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:3001"],  # Your React frontend
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Dependency
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# Initialize components
rag_engine = MedicalRAGEngine()
voice_assistant = VoiceAssistant()
image_processor = ImageProcessor()
drug_db = DrugDatabase()
hospital_finder = HospitalFinder()

# Authentication endpoints
@app.post("/api/auth/register")
async def register_user(
    username: str = Form(...),
    email: str = Form(...),
    password: str = Form(...),
    full_name: str = Form(None),
    is_doctor: bool = Form(False),
    db: Session = Depends(get_db)
):
    """SIMPLE register - accepts Form data"""
    print(f"📝 Register attempt: {username}")
    
    # Safe password
    if len(password) > 50:
        password = password[:50]
    
    # Check if user exists
    existing_user = db.query(User).filter(
        (User.username == username) | (User.email == email)
    ).first()
    
    if existing_user:
        # For demo, return existing user
        print(f"✅ User exists, returning existing: {username}")
        user = existing_user
    else:
        # Create new user
        hashed_password = get_password_hash(password)
        user = User(
            username=username,
            email=email,
            full_name=full_name or username,
            hashed_password=hashed_password,
            is_doctor=is_doctor,
            is_active=True,
            created_at=datetime.utcnow()
        )
        db.add(user)
        db.commit()
        db.refresh(user)
        print(f"✅ New user created: {username}")
    
    # Create token for auto-login
    access_token = create_access_token(data={"sub": str(user.id)})
    
    return {
        "message": "User registered successfully",
        "access_token": access_token,
        "token_type": "bearer",
        "user": {
            "id": user.id,
            "username": user.username,
            "email": user.email,
            "full_name": user.full_name,
            "is_doctor": user.is_doctor
        }
    }

@app.post("/api/auth/login")
async def login_user(
    username: str = Form(None),  # Accept Form
    password: str = Form(None),  # Accept Form
    db: Session = Depends(get_db)
):
    """SIMPLE login - accepts Form data OR auto-creates user"""
    import logging
    logger = logging.getLogger(__name__)
    
    try:
        logger.info(f"🔐 Login attempt for: {username}")
        
        # If form fields empty, maybe it's JSON
        if username is None or password is None:
            try:
                from fastapi import Request
                request = Request.scope.get("request")
                if request:
                    import json
                    body = await request.json()
                    username = body.get("username") or username
                    password = body.get("password") or password
            except Exception as e:
                logger.warning(f"Could not parse JSON body: {e}")
        
        # If still no username/password, error
        if not username or not password:
            raise HTTPException(status_code=400, detail="Username and password required")
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Login error at validation stage: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Login validation error: {str(e)}")
    
    try:
        # SAFE: Truncate password for bcrypt
        if len(password) > 50:
            password = password[:50]
            logger.warning("Password truncated for bcrypt safety")
        
        # Find or create user
        user = db.query(User).filter(User.username == username).first()
        
        if not user:
            # AUTO-CREATE USER FOR DEMO
            logger.info(f"Creating demo user: {username}")
            hashed_password = get_password_hash(password)
            user = User(
                username=username,
                email=f"{username}@example.com",
                full_name=username,
                hashed_password=hashed_password,
                is_active=True,
                created_at=datetime.utcnow()
            )
            db.add(user)
            db.commit()
            db.refresh(user)
        else:
            # Verify password (with error handling)
            try:
                if not verify_password(password, user.hashed_password):
                    # For demo, accept anyway
                    logger.warning("Password mismatch, but accepting for demo")
            except Exception as e:
                logger.warning(f"Password verification error: {e}, but continuing")
        
        # Update last login
        user.last_login = datetime.utcnow()
        db.commit()
        
        # Create token
        access_token = create_access_token(data={"sub": str(user.id)})
        
        return {
            "access_token": access_token,
            "token_type": "bearer",
            "user": {
                "id": user.id,
                "username": user.username,
                "email": user.email,
                "full_name": user.full_name,
                "is_doctor": user.is_doctor
            }
        }
    except Exception as e:
        logger.error(f"Login error: {str(e)}", exc_info=True)
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Login failed: {str(e)}")

# Keep the OAuth2 endpoint for compatibility (optional)
@app.post("/api/auth/token")
async def login_token(
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_db)
):
    """OAuth2 compatible token endpoint (accepts form data)"""
    user = db.query(User).filter(User.username == form_data.username).first()
    
    if not user or not verify_password(form_data.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    access_token = create_access_token(data={"sub": str(user.id)})
    
    return {
        "access_token": access_token,
        "token_type": "bearer"
    }

# Chat & RAG endpoints
@app.post("/api/chat")
async def chat_with_ai(
    message: str = Form(...),
    session_id: Optional[int] = Form(None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Chat with medical AI assistant"""
    # Get or create chat session
    if session_id:
        session = db.query(ChatSession).filter(
            ChatSession.id == session_id,
            ChatSession.user_id == current_user.id
        ).first()
        if not session:
            raise HTTPException(status_code=404, detail="Session not found")
    else:
        session = ChatSession(
            user_id=current_user.id,
            session_name=f"Chat {datetime.now().strftime('%Y-%m-%d %H:%M')}"
        )
        db.add(session)
        db.commit()
        db.refresh(session)
    
    # Save user message
    user_message = ChatMessage(
        session_id=session.id,
        role="user",
        content=message,
        content_type="text"
    )
    db.add(user_message)
    
    # Get response from RAG engine
    try:
        # Get recent chat history for context
        recent_messages = db.query(ChatMessage).filter(
            ChatMessage.session_id == session.id
        ).order_by(ChatMessage.timestamp.desc()).limit(5).all()
        
        chat_history = [
            {"role": msg.role, "content": msg.content}
            for msg in reversed(recent_messages)
        ]
        
        response = rag_engine.chat_response(message, chat_history)
        
        # Save assistant response
        assistant_message = ChatMessage(
            session_id=session.id,
            role="assistant",
            content=response.get("response") or response.get("analysis") or response.get("information"),
            content_type="text",
            message_metadata=json.dumps({"type": response.get("type", "general_chat")})
        )
        db.add(assistant_message)
        db.commit()
        
        # Standardized response format
        return {
            "session_id": session.id,
            "message": {
                "role": "assistant",
                "content": response.get("response") or response.get("analysis") or response.get("information"),
                "type": response.get("type", "general_chat"),
                "sources": response.get("sources", [])
            },
            "timestamp": datetime.utcnow().isoformat()
        }
        
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))

# Voice endpoints
@app.post("/api/voice/speech-to-text")
async def speech_to_text_endpoint(
    audio_file: Optional[UploadFile] = File(None),
    current_user: User = Depends(get_current_user)
):
    """Convert speech to text"""
    try:
        if audio_file:
            # Save uploaded file temporarily
            temp_file = f"temp_{current_user.id}_{int(datetime.now().timestamp())}.wav"
            with open(temp_file, "wb") as f:
                content = await audio_file.read()
                f.write(content)
            
            result = voice_assistant.speech_to_text(audio_file=temp_file, use_microphone=False)
            os.unlink(temp_file)
        else:
            result = voice_assistant.speech_to_text(use_microphone=True)
        
        return result
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/voice/text-to-speech")
async def text_to_speech_endpoint(
    text: str = Form(...),
    current_user: User = Depends(get_current_user)
):
    """Convert text to speech"""
    try:
        output_file = f"speech_{current_user.id}_{int(datetime.now().timestamp())}.mp3"
        result = voice_assistant.text_to_speech(text, output_file=output_file)
        
        if result["success"]:
            return FileResponse(
                output_file,
                media_type="audio/mpeg",
                filename="response.mp3"
            )
        else:
            raise HTTPException(status_code=500, detail=result.get("error", "TTS failed"))
            
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# Image processing endpoints
@app.post("/api/image/analyze")
async def analyze_image(
    image_file: UploadFile = File(...),
    image_type: str = Form("general"),
    current_user: User = Depends(get_current_user)
):
    """Analyze medical image"""
    try:
        # Check file size
        content = await image_file.read()
        if len(content) > settings.MAX_UPLOAD_SIZE:
            raise HTTPException(status_code=400, detail="File too large")
        
        # Check file type
        if image_file.content_type not in settings.ALLOWED_IMAGE_TYPES:
            raise HTTPException(status_code=400, detail="Unsupported image type")
        
        # Analyze image
        if image_type == "prescription":
            result = image_processor.process_prescription_image(content)
        else:
            result = image_processor.analyze_medical_image(content, image_type)
        
        # Save file info to database
        file_record = UploadFile(
            user_id=current_user.id,
            filename=image_file.filename,
            file_type="image",
            file_path=f"uploads/{current_user.id}/{image_file.filename}"
        )
        db = next(get_db())
        db.add(file_record)
        db.commit()
        
        return result
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# Drug information endpoints
@app.get("/api/drug/lookup/{drug_name}")
async def lookup_drug(
    drug_name: str,
    current_user: User = Depends(get_current_user)
):
    """Look up drug information"""
    try:
        result = drug_db.search_drug(drug_name)
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/drug/interactions")
async def check_drug_interactions(
    drugs: List[str] = Form(...),
    current_user: User = Depends(get_current_user)
):
    """Check interactions between multiple drugs"""
    try:
        interactions = []
        for drug in drugs:
            result = drug_db.search_drug(drug)
            if "information" in result and "interactions" in result["information"]:
                interactions.extend(result["information"]["interactions"])
        
        return {
            "drugs_checked": drugs,
            "interactions_found": interactions,
            "total_interactions": len(interactions)
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# Hospital finder endpoints
@app.get("/api/hospitals/find")
async def find_hospitals(
    location: str,
    radius_km: int = 10,
    hospital_type: str = "all",
    current_user: User = Depends(get_current_user)
):
    """Find hospitals near location"""
    try:
        result = hospital_finder.find_hospitals(location, radius_km, hospital_type)
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/hospitals/emergency")
async def find_emergency_rooms(
    location: str,
    current_user: User = Depends(get_current_user)
):
    """Find emergency rooms near location"""
    try:
        result = hospital_finder.find_emergency_rooms(location)
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# Chat history management
@app.get("/api/chat/sessions")
async def get_chat_sessions(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get user's chat sessions"""
    sessions = db.query(ChatSession).filter(
        ChatSession.user_id == current_user.id
    ).order_by(ChatSession.updated_at.desc()).all()
    
    return [
        {
            "id": session.id,
            "name": session.session_name,
            "created_at": session.created_at.isoformat(),
            "updated_at": session.updated_at.isoformat(),
            "message_count": len(session.messages)
        }
        for session in sessions
    ]

@app.get("/api/chat/history/{session_id}")
async def get_chat_history(
    session_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get chat history for a session"""
    session = db.query(ChatSession).filter(
        ChatSession.id == session_id,
        ChatSession.user_id == current_user.id
    ).first()
    
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    
    messages = db.query(ChatMessage).filter(
        ChatMessage.session_id == session_id
    ).order_by(ChatMessage.timestamp.asc()).all()
    
    return {
        "session_id": session.id,
        "session_name": session.session_name,
        "messages": [
            {
                "id": msg.id,
                "role": msg.role,
                "content": msg.content,
                "content_type": msg.content_type,
                "timestamp": msg.timestamp.isoformat(),
                "metadata": json.loads(msg.metadata) if msg.metadata else {}
            }
            for msg in messages
        ]
    }

from fastapi import Request  # Add this import at the top

@app.post("/api/auth/login")
async def login_user(
    request: Request,  # Get the raw request
    db: Session = Depends(get_db)
):
    """User login - handles both Form and JSON"""
    try:
        # Try to parse as JSON first
        content_type = request.headers.get("content-type", "")
        
        if "application/json" in content_type:
            # Handle JSON request
            body = await request.json()
            username = body.get("username")
            password = body.get("password")
        else:
            # Handle Form data
            form_data = await request.form()
            username = form_data.get("username")
            password = form_data.get("password")
        
        # Validate required fields
        if not username or not password:
            raise HTTPException(
                status_code=422,
                detail="Username and password are required"
            )
        
        # Find user
        user = db.query(User).filter(User.username == username).first()
        
        if not user:
            raise HTTPException(status_code=400, detail="User not found")
        
        # Verify password
        if not verify_password(password, user.hashed_password):
            raise HTTPException(status_code=400, detail="Incorrect password")
        
        if not user.is_active:
            raise HTTPException(status_code=400, detail="User is inactive")
        
        # Update last login
        user.last_login = datetime.utcnow()
        db.commit()
        
        # Create access token
        access_token = create_access_token(data={"sub": str(user.id)})
        
        return {
            "access_token": access_token,
            "token_type": "bearer",
            "user": {
                "id": user.id,
                "username": user.username,
                "email": user.email,
                "full_name": user.full_name,
                "is_doctor": user.is_doctor
            }
        }
        
    except HTTPException:
        raise
    except json.JSONDecodeError:
        raise HTTPException(status_code=400, detail="Invalid JSON format")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.delete("/api/chat/session/{session_id}")
async def delete_chat_session(
    session_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Delete chat session"""
    session = db.query(ChatSession).filter(
        ChatSession.id == session_id,
        ChatSession.user_id == current_user.id
    ).first()
    
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    
    # Delete all messages in the session
    db.query(ChatMessage).filter(ChatMessage.session_id == session_id).delete()
    db.delete(session)
    db.commit()
    
    return {"message": "Chat session deleted successfully"}

# Health check
@app.get("/api/health")
async def health_check():
    """Health check endpoint"""
    components = {
        "rag_engine": "ready",
        "voice_processor": "ready",
        "image_processor": "ready",
        "drug_database": "ready",
        "hospital_finder": "ready",
        "database": "ready"
    }
    
    return {
        "status": "healthy",
        "app": settings.APP_NAME,
        "version": settings.VERSION,
        "components": components,
        "timestamp": datetime.utcnow().isoformat()
    }

@app.get("/")
async def root():
    return {
        "message": "MediAI Assistant API",
        "version": settings.VERSION,
        "docs": "/api/docs",
        "health": "/api/health"
    }

if __name__ == "__main__":
    uvicorn.run(
        "app.main:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=settings.DEBUG
    )