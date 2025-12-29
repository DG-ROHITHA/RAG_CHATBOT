import requests
import json
import logging
from typing import List, Dict, Optional
from .config import settings
from .vector_store import VectorStore

logger = logging.getLogger(__name__)

class MedicalRAGEngine:
    def __init__(self):
        self.vector_store = VectorStore()
        self.ollama_url = f"{settings.OLLAMA_BASE_URL}/api/generate"
        
        # Medical symptom patterns
        self.symptom_keywords = [
            "pain", "fever", "headache", "cough", "nausea", 
            "fatigue", "dizziness", "rash", "bleeding", "swelling"
        ]
    
    def generate_response(self, prompt: str, max_tokens: int = 1500) -> str:
        """Generate response using Ollama with medical context"""
        medical_system_prompt = """You are MediAI, a medical assistant AI. You provide:
        1. Medical information based on verified sources
        2. Symptom analysis with probable causes
        3. Drug information and interactions
        4. FIRST AID guidance in emergencies
        5. Always recommend consulting a doctor for serious symptoms
        
        IMPORTANT DISCLAIMER: I am an AI assistant, not a medical professional. 
        Always consult with a healthcare provider for medical advice."""
        
        full_prompt = f"{medical_system_prompt}\n\n{prompt}"
        
        payload = {
            "model": settings.OLLAMA_MODEL,
            "prompt": full_prompt,
            "stream": False,
            "options": {
                "temperature": 0.1,
                "num_predict": max_tokens,
                "top_p": 0.9
            }
        }
        
        try:
            response = requests.post(self.ollama_url, json=payload, timeout=60)
            response.raise_for_status()
            result = response.json().get('response', '').strip()
            if not result:
                logger.warning("Empty response from Ollama")
                return "I apologize, but I couldn't generate a response. Please try again."
            return result
        except requests.exceptions.Timeout:
            logger.error(f"Ollama request timeout for prompt: {prompt[:50]}...")
            return "Request timed out. The AI model is taking too long to respond."
        except requests.exceptions.RequestException as e:
            logger.error(f"Ollama request failed: {str(e)}")
            return f"Unable to connect to AI model: {str(e)}"
        except (KeyError, ValueError) as e:
            logger.error(f"Invalid response format from Ollama: {str(e)}")
            return "Received invalid response from AI model."
        except Exception as e:
            logger.exception(f"Unexpected error in generate_response: {str(e)}")
            return f"An unexpected error occurred: {str(e)}"
    
    def analyze_symptoms(self, symptoms: List[str]) -> Dict:
        """Analyze symptoms and provide probable causes"""
        symptom_text = ", ".join(symptoms)
        
        # Search medical knowledge base
        results = self.vector_store.search(
            query=symptom_text,
            collection=settings.SYMPTOMS_COLLECTION,
            k=5
        )
        
        # Prepare context
        context = "\n".join([r['content'] for r in results])
        
        prompt = f"""Analyze these symptoms: {symptom_text}

MEDICAL GUIDELINES:
{context}

Provide analysis in this format:
1. Probable Conditions (list 3-5 most likely)
2. Urgency Level (Emergency/Urgent/Non-urgent)
3. Immediate Actions to Take
4. When to Seek Medical Help
5. Diagnostic Tests Recommended

IMPORTANT: Always add disclaimer to consult doctor."""
        
        analysis = self.generate_response(prompt)
        
        return {
            "symptoms": symptoms,
            "analysis": analysis,
            "sources": results,
            "urgency_level": self._determine_urgency(symptoms)
        }
    
    def drug_lookup(self, drug_name: str) -> Dict:
        """Look up drug information"""
        # Search drug database
        results = self.vector_store.search(
            query=drug_name,
            collection=settings.DRUG_DATABASE_COLLECTION,
            k=3
        )
        
        # Also search general medical knowledge
        medical_results = self.vector_store.search(
            query=drug_name,
            collection=settings.MEDICAL_KNOWLEDGE_COLLECTION,
            k=2
        )
        
        prompt = f"""Provide comprehensive information about: {drug_name}

DRUG DATABASE INFORMATION:
{chr(10).join([r['content'] for r in results])}

GENERAL MEDICAL KNOWLEDGE:
{chr(10).join([r['content'] for r in medical_results])}

Provide information in this format:
1. Drug Class & Mechanism
2. Common Uses
3. Dosage Guidelines
4. Side Effects
5. Drug Interactions
6. Precautions & Warnings
7. Pregnancy/Lactation Category"""
        
        info = self.generate_response(prompt)
        
        return {
            "drug_name": drug_name,
            "information": info,
            "sources": results + medical_results
        }
    
    def chat_response(self, message: str, chat_history: List = None) -> Dict:
        """General chat response with medical context"""
        # Check if it's a symptom query
        if self._is_symptom_query(message):
            return self.analyze_symptoms([message])
        
        # Check if it's a drug query
        if self._is_drug_query(message):
            drug_name = self._extract_drug_name(message)
            if drug_name:
                return self.drug_lookup(drug_name)
        
        # General medical chat
        history_context = ""
        if chat_history:
            history_context = "\n".join([
                f"{msg['role']}: {msg['content']}" 
                for msg in chat_history[-5:]  # Last 5 messages
            ])
        
        prompt = f"""Chat History:
{history_context}

User: {message}

Assistant:"""
        
        response = self.generate_response(prompt)
        
        return {
            "response": response,
            "type": "general_chat"
        }
    
    def _is_symptom_query(self, text: str) -> bool:
        text_lower = text.lower()
        return any(keyword in text_lower for keyword in self.symptom_keywords)
    
    def _is_drug_query(self, text: str) -> bool:
        drug_indicators = ["drug", "medicine", "medication", "pill", "tablet", "dose"]
        return any(indicator in text.lower() for indicator in drug_indicators)
    
    def _extract_drug_name(self, text: str) -> Optional[str]:
        # Simple extraction - in production, use NER
        words = text.split()
        for word in words:
            if word.istitle() and len(word) > 3:
                return word
        return None
    
    def _determine_urgency(self, symptoms: List[str]) -> str:
        emergency_symptoms = ["chest pain", "difficulty breathing", "severe bleeding", 
                             "unconscious", "stroke", "severe burn"]
        
        urgent_symptoms = ["high fever", "severe pain", "head injury", 
                          "persistent vomiting", "eye injury"]
        
        symptom_text = " ".join(symptoms).lower()
        
        if any(symptom in symptom_text for symptom in emergency_symptoms):
            return "EMERGENCY - Call 911/112 immediately"
        elif any(symptom in symptom_text for symptom in urgent_symptoms):
            return "URGENT - See doctor within 24 hours"
        else:
            return "NON-URGENT - Schedule appointment"