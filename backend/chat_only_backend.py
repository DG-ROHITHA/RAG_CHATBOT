from datetime import datetime
from fastapi import FastAPI, Form, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
import uvicorn
import os
import json
from typing import Optional, List

# Import your actual components
from app.config import settings
from app.rag_engine import MedicalRAGEngine
from app.voice_handler import VoiceAssistant
from app.image_processor import ImageProcessor
from app.drug_database import DrugDatabase
from app.hospital_finder import HospitalFinder

app = FastAPI(
    title="MediAI Chat Only",
    description="Medical AI Assistant - NO LOGIN REQUIRED",
    version=settings.VERSION
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:3001"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize your REAL components
rag_engine = MedicalRAGEngine()
voice_assistant = VoiceAssistant()
image_processor = ImageProcessor()
drug_db = DrugDatabase()
hospital_finder = HospitalFinder()

# ============ NO AUTH CHAT ============
@app.post("/api/chat")
async def chat_with_ai(
    message: str = Form(...),
    session_id: Optional[str] = Form(None)
):
    """Chat with medical AI - NO LOGIN REQUIRED"""
    print(f"💬 Chat received: {message}")
    
    try:
        # Get response from your REAL RAG engine
        response = rag_engine.chat_response(message, [])
        
        # Standardized response format
        return {
            "session_id": session_id or "demo-session",
            "message": {
                "role": "assistant",
                "content": response.get("response") or response.get("analysis") or response.get("information") or "No response",
                "type": response.get("type", "general_chat"),
                "sources": response.get("sources", [])
            },
            "timestamp": datetime.utcnow().isoformat()
        }
        
    except Exception as e:
        print(f"❌ Chat error: {e}")
        return {
            "session_id": session_id or "demo-session",
            "message": {
                "role": "assistant",
                "content": f"Error: {str(e)}",
                "type": "error",
                "sources": []
            },
            "timestamp": datetime.utcnow().isoformat()
        }

# ============ OTHER FEATURES (NO AUTH) ============
@app.get("/api/drug/lookup/{drug_name}")
async def lookup_drug(drug_name: str):
    """Drug lookup - NO LOGIN"""
    try:
        return drug_db.search_drug(drug_name)
    except Exception as e:
        return {"error": str(e), "information": "Drug lookup failed"}

@app.post("/api/drug/interactions")
async def check_drug_interactions(drugs: List[str] = Form(...)):
    """Drug interactions - NO LOGIN"""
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
        return {"error": str(e), "interactions_found": []}

@app.get("/api/hospitals/find")
async def find_hospitals(location: str, radius_km: int = 10, hospital_type: str = "all"):
    """Hospital finder - NO LOGIN"""
    try:
        return hospital_finder.find_hospitals(location, radius_km, hospital_type)
    except Exception as e:
        return {"error": str(e), "hospitals": []}

# ============ HEALTH ============
@app.get("/api/health")
async def health():
    return {
        "status": "chat_only",
        "message": "Chat-only backend running",
        "features": ["chat", "drug_lookup", "hospital_finder"],
        "timestamp": datetime.utcnow().isoformat()
    }

if __name__ == "__main__":
    print("\n" + "="*60)
    print("🤖 MEDIAI CHAT-ONLY BACKEND")
    print("="*60)
    print("📡 URL: http://localhost:8001")
    print("🔓 NO LOGIN REQUIRED")
    print("💬 Real RAG chatbot responses")
    print("💊 Drug database")
    print("🏥 Hospital finder")
    print("="*60 + "\n")
    
    uvicorn.run(app, host="0.0.0.0", port=8001)