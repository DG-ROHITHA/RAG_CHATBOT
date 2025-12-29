from PIL import Image
import pytesseract
import cv2
import numpy as np
from typing import Dict, List
import io
import base64

class ImageProcessor:
    def __init__(self):
        # Configure Tesseract path (Windows: r'C:\Program Files\Tesseract-OCR\tesseract.exe')
        # pytesseract.pytesseract.tesseract_cmd = '/usr/bin/tesseract'
        pass
    
    def extract_text_from_image(self, image_bytes: bytes) -> Dict:
        """Extract text from image using OCR"""
        try:
            # Convert bytes to PIL Image
            image = Image.open(io.BytesIO(image_bytes))
            
            # Preprocess image for better OCR
            if image.mode != 'RGB':
                image = image.convert('RGB')
            
            # Convert to grayscale
            gray = cv2.cvtColor(np.array(image), cv2.COLOR_RGB2GRAY)
            
            # Apply thresholding
            _, thresh = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
            
            # Extract text
            text = pytesseract.image_to_string(thresh)
            
            return {
                "success": True,
                "text": text.strip(),
                "confidence": 0.9 if text.strip() else 0.0
            }
            
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "text": ""
            }
    
    def analyze_medical_image(self, image_bytes: bytes, image_type: str = "general") -> Dict:
        """Analyze medical images (simplified - in production use ML models)"""
        try:
            image = Image.open(io.BytesIO(image_bytes))
            
            # Basic analysis (production would use medical AI models)
            analysis = {
                "image_type": image_type,
                "dimensions": image.size,
                "format": image.format,
                "mode": image.mode,
                "has_text": False,
                "analysis": ""
            }
            
            # Extract text if present
            text_result = self.extract_text_from_image(image_bytes)
            if text_result["success"] and text_result["text"]:
                analysis["has_text"] = True
                analysis["extracted_text"] = text_result["text"]
                
                # Generate analysis based on text
                if "prescription" in text_result["text"].lower():
                    analysis["analysis"] = "This appears to be a prescription. Please verify medication details."
                elif "report" in text_result["text"].lower():
                    analysis["analysis"] = "This appears to be a medical report. Consult with a healthcare provider."
            
            # Check for common medical image types
            if image_type == "xray":
                analysis["analysis"] += " X-ray image detected. Analysis requires specialized AI models."
            elif image_type == "mri":
                analysis["analysis"] += " MRI scan detected. Professional interpretation required."
            
            return analysis
            
        except Exception as e:
            return {
                "success": False,
                "error": str(e)
            }
    
    def process_prescription_image(self, image_bytes: bytes) -> Dict:
        """Process prescription images"""
        text_result = self.extract_text_from_image(image_bytes)
        
        if not text_result["success"]:
            return text_result
        
        # Look for drug names in text
        drug_keywords = ["mg", "ml", "tablet", "capsule", "injection", "ointment"]
        lines = text_result["text"].split('\n')
        
        medications = []
        for line in lines:
            if any(keyword in line.lower() for keyword in drug_keywords):
                medications.append(line.strip())
        
        return {
            "success": True,
            "medications_found": medications,
            "full_text": text_result["text"],
            "analysis": f"Found {len(medications)} potential medication references"
        }