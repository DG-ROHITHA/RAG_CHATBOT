from fastapi import FastAPI, Form, HTTPException
from fastapi.middleware.cors import CORSMiddleware
import sqlite3
import datetime
import hashlib
import requests  # Add this for Ollama
from typing import Optional

app = FastAPI(title="MediAI Backend with Real Ollama")

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Ollama settings
OLLAMA_URL = "http://localhost:11434"
OLLAMA_MODEL = "llama3"  # or "mistral", "llama2", etc.

# Simple password hashing (not secure, for testing only!)
def simple_hash(password: str) -> str:
    """Simple SHA256 hash for testing - NOT FOR PRODUCTION!"""
    return hashlib.sha256(password.encode()).hexdigest()

# Database setup
def init_db():
    conn = sqlite3.connect('ultra_simple.db')
    cursor = conn.cursor()
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            full_name TEXT,
            is_doctor BOOLEAN DEFAULT FALSE,
            is_active BOOLEAN DEFAULT TRUE,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # Create demo user with simple hash
    cursor.execute("SELECT * FROM users WHERE username='admin'")
    if not cursor.fetchone():
        hashed_pw = simple_hash("admin123")
        cursor.execute(
            "INSERT INTO users (username, email, password, full_name) VALUES (?, ?, ?, ?)",
            ("admin", "admin@example.com", hashed_pw, "Admin User")
        )
        print("✅ Created default user: admin / admin123")
    
    conn.commit()
    return conn

# Initialize
db_conn = init_db()

# ============ LOGIN (ULTRA SIMPLE) ============
@app.post("/api/auth/login")
async def login(username: str = Form(...), password: str = Form(...)):
    """Ultra simple login - NO BCRYPT!"""
    print(f"🔐 Login attempt: {username}")
    
    cursor = db_conn.cursor()
    cursor.execute("SELECT * FROM users WHERE username=?", (username,))
    user = cursor.fetchone()
    
    if not user:
        raise HTTPException(status_code=400, detail="User not found")
    
    # Simple hash comparison
    input_hash = simple_hash(password)
    stored_hash = user[3]
    
    if input_hash != stored_hash:
        raise HTTPException(status_code=400, detail="Wrong password")
    
    # Simple token
    token = f"token-{username}-{datetime.datetime.now().timestamp()}"
    
    return {
        "access_token": token,
        "token_type": "bearer",
        "user": {
            "id": user[0],
            "username": user[1],
            "email": user[2],
            "full_name": user[4],
            "is_doctor": bool(user[5])
        }
    }

# ============ REGISTER (ULTRA SIMPLE) ============
@app.post("/api/auth/register")
async def register(
    username: str = Form(...),
    email: str = Form(...),
    password: str = Form(...),
    full_name: str = Form(None),
    is_doctor: bool = Form(False)
):
    cursor = db_conn.cursor()
    
    # Check if exists
    cursor.execute("SELECT * FROM users WHERE username=? OR email=?", (username, email))
    if cursor.fetchone():
        raise HTTPException(status_code=400, detail="Username or email already exists")
    
    # Simple hash
    hashed_pw = simple_hash(password)
    
    # Insert
    cursor.execute(
        """INSERT INTO users (username, email, password, full_name, is_doctor) 
           VALUES (?, ?, ?, ?, ?)""",
        (username, email, hashed_pw, full_name or username, is_doctor)
    )
    db_conn.commit()
    
    # Get user
    cursor.execute("SELECT * FROM users WHERE username=?", (username,))
    user = cursor.fetchone()
    
    token = f"token-{username}-{datetime.datetime.now().timestamp()}"
    
    return {
        "message": "User created successfully!",
        "access_token": token,
        "token_type": "bearer",
        "user": {
            "id": user[0],
            "username": user[1],
            "email": user[2],
            "full_name": user[4],
            "is_doctor": bool(user[5])
        }
    }

# ============ REAL OLLAMA CHAT ============
@app.post("/api/chat")
async def chat_real_ai(
    message: str = Form(...),
    session_id: Optional[str] = Form(None)
):
    """REAL AI chat with Ollama - gives actual responses"""
    print(f"💬 User message: {message}")
    
    try:
        # Check if Ollama is running
        try:
            health_check = requests.get(f"{OLLAMA_URL}/api/tags", timeout=5)
            if health_check.status_code != 200:
                raise Exception("Ollama not responding")
            print("✅ Ollama is running")
        except:
            print("❌ Ollama not running. Starting fallback...")
            return await chat_fallback(message, session_id)
        
        # Create medical assistant prompt
        prompt = f"""You are MediAI, a helpful medical assistant. You provide accurate, helpful medical information while reminding users to consult healthcare professionals for serious concerns.

User question: {message}

Please provide a helpful, informative response as a medical AI assistant. Be clear, accurate, and emphasize consulting doctors for diagnosis."""

        # Call Ollama
        payload = {
            "model": OLLAMA_MODEL,
            "prompt": prompt,
            "stream": False,
            "options": {
                "temperature": 0.7,
                "top_p": 0.9,
                "num_predict": 500
            }
        }
        
        print(f"🤖 Calling Ollama with model: {OLLAMA_MODEL}")
        response = requests.post(
            f"{OLLAMA_URL}/api/generate",
            json=payload,
            timeout=60
        )
        
        if response.status_code == 200:
            result = response.json()
            ai_response = result.get("response", "").strip()
            
            if not ai_response:
                ai_response = f"I understand you're asking about '{message}'. As a medical assistant, I recommend consulting a healthcare provider for personalized advice."
            
            print(f"✅ AI Response: {ai_response[:100]}...")
            
            return {
                "session_id": session_id or f"session-{datetime.datetime.now().timestamp()}",
                "response": {
                    "response": ai_response,
                    "type": "ai_medical_chat",
                    "timestamp": datetime.datetime.now().isoformat()
                },
                "timestamp": datetime.datetime.now().isoformat()
            }
        else:
            print(f"❌ Ollama error {response.status_code}: {response.text}")
            return await chat_fallback(message, session_id)
            
    except requests.exceptions.Timeout:
        print("❌ Ollama timeout")
        return await chat_fallback(message, session_id)
    except Exception as e:
        print(f"❌ Chat error: {e}")
        return await chat_fallback(message, session_id)

async def chat_fallback(message: str, session_id: Optional[str]):
    """Fallback when Ollama fails"""
    fallback_responses = [
        f"I understand you're asking about '{message}'. As a medical assistant, I recommend consulting a healthcare provider.",
        f"Regarding '{message}', please consult a doctor for accurate medical advice.",
        f"You mentioned '{message}'. For health concerns, it's best to speak with a medical professional.",
        f"About '{message}': I'm here to help with general information, but see a doctor for diagnosis.",
        f"I heard '{message}'. Remember to consult healthcare providers for medical decisions."
    ]
    
    import random
    response_text = random.choice(fallback_responses)
    
    return {
        "session_id": session_id or "fallback-session",
        "response": {
            "response": response_text,
            "type": "fallback_chat",
            "timestamp": datetime.datetime.now().isoformat()
        },
        "timestamp": datetime.datetime.now().isoformat()
    }

# ============ CHAT SESSION MANAGEMENT ============
@app.post("/api/chat/new")
async def create_new_chat(name: str = Form("New Chat")):
    """Create new chat session"""
    session_id = f"session-{datetime.datetime.now().timestamp()}"
    print(f"📝 New chat: {name} ({session_id})")
    
    return {
        "message": "Chat session created",
        "session_id": session_id,
        "session_name": name
    }

@app.get("/api/chat/sessions")
async def get_chat_sessions():
    """Get chat sessions"""
    return [
        {
            "id": "session-medical",
            "name": "Medical Consultation",
            "created_at": datetime.datetime.now().isoformat(),
            "updated_at": datetime.datetime.now().isoformat(),
            "message_count": 3
        }
    ]

@app.get("/api/chat/history/{session_id}")
async def get_chat_history(session_id: str):
    """Get chat history"""
    return {
        "session_id": session_id,
        "session_name": "Medical Chat",
        "messages": [
            {
                "id": 1,
                "role": "user",
                "content": "Hello, I need medical advice",
                "timestamp": datetime.datetime.now().isoformat()
            }
        ]
    }

# ============ OTHER FEATURES ============
@app.get("/api/drug/lookup/{drug_name}")
async def lookup_drug(drug_name: str):
    """Drug information"""
    drug_info = {
        "aspirin": "Pain reliever, anti-inflammatory. Common side effects: stomach upset.",
        "ibuprofen": "NSAID for pain and inflammation. Take with food.",
        "paracetamol": "Fever reducer and pain reliever. Don't exceed recommended dose.",
        "amoxicillin": "Antibiotic for bacterial infections. Complete full course."
    }
    
    info = drug_info.get(drug_name.lower(), "Consult a doctor or pharmacist for information about this medication.")
    
    return {
        "drug_name": drug_name,
        "information": {
            "description": info,
            "common_uses": "Various conditions as prescribed",
            "precautions": "Consult healthcare provider",
            "interactions": "May interact with other medications"
        }
    }

@app.get("/api/hospitals/find")
async def find_hospitals(location: str, radius_km: int = 10):
    """Find hospitals"""
    return {
        "location": location,
        "radius_km": radius_km,
        "hospitals": [
            {"name": "City General Hospital", "address": "123 Main St", "phone": "555-0123", "distance": "2.1 km"},
            {"name": "Medical Center", "address": "456 Oak Ave", "phone": "555-0456", "distance": "3.5 km"},
            {"name": "Community Clinic", "address": "789 Pine Rd", "phone": "555-0789", "distance": "1.8 km"}
        ]
    }

# ============ HEALTH ============
@app.get("/api/health")
async def health():
    """Health check with Ollama status"""
    ollama_status = "unknown"
    try:
        resp = requests.get(f"{OLLAMA_URL}/api/tags", timeout=3)
        if resp.status_code == 200:
            ollama_status = "connected"
        else:
            ollama_status = "error"
    except:
        ollama_status = "disconnected"
    
    return {
        "status": "running",
        "backend": "MediAI with Ollama",
        "ollama": ollama_status,
        "timestamp": datetime.datetime.now().isoformat()
    }

@app.get("/")
async def root():
    return {
        "message": "🚀 MediAI Backend with REAL Ollama AI",
        "endpoints": {
            "login": "POST /api/auth/login",
            "chat": "POST /api/chat (with REAL AI)",
            "drug_lookup": "GET /api/drug/lookup/{name}",
            "hospital_finder": "GET /api/hospitals/find",
            "health": "GET /api/health"
        }
    }

if __name__ == "__main__":
    import uvicorn
    print("\n" + "="*60)
    print("🤖 MEDIAI BACKEND WITH REAL OLLAMA AI")
    print("="*60)
    print("📡 URL: http://localhost:8000")
    print("👤 Login: admin / admin123")
    print("💬 Chat: REAL AI responses from Ollama")
    print("⚠️  Make sure Ollama is running:")
    print("   ollama serve (in another terminal)")
    print("   ollama pull llama3 (if not installed)")
    print("="*60 + "\n")
    
    uvicorn.run(app, host="0.0.0.0", port=8000)