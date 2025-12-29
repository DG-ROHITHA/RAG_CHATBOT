import requests
import json
import logging
from typing import Dict, List, Optional
from .config import settings
import sqlite3
from datetime import datetime, timedelta

logger = logging.getLogger(__name__)

class DrugDatabase:
    def __init__(self):
        self.local_db_path = "drug_database.db"
        self._init_local_db()
    
    def _init_local_db(self):
        """Initialize local drug database"""
        conn = sqlite3.connect(self.local_db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS drugs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT UNIQUE,
                generic_name TEXT,
                brand_names TEXT,
                drug_class TEXT,
                uses TEXT,
                dosage TEXT,
                side_effects TEXT,
                interactions TEXT,
                warnings TEXT,
                last_updated TIMESTAMP
            )
        ''')
        
        conn.commit()
        conn.close()
    
    def search_drug(self, drug_name: str) -> Dict:
        """Search drug information from multiple sources"""
        results = {
            "drug_name": drug_name,
            "sources": [],
            "information": {}
        }
        
        # 1. Check local database
        local_info = self._search_local_db(drug_name)
        if local_info:
            results["sources"].append("local_database")
            results["information"].update(local_info)
        
        # 2. Check FDA API (if available)
        if settings.OPENFDA_API_KEY:
            fda_info = self._search_fda_api(drug_name)
            if fda_info:
                results["sources"].append("fda_api")
                results["information"].update(fda_info)
        
        # 3. Search drug interaction database
        interactions = self._check_interactions(drug_name)
        if interactions:
            results["information"]["interactions"] = interactions
        
        return results
    
    def _search_local_db(self, drug_name: str) -> Optional[Dict]:
        """Search local SQLite database"""
        try:
            conn = sqlite3.connect(self.local_db_path)
            cursor = conn.cursor()
            
            cursor.execute('''
                SELECT name, generic_name, brand_names, drug_class, 
                       uses, dosage, side_effects, interactions, warnings
                FROM drugs 
                WHERE LOWER(name) LIKE ? OR LOWER(generic_name) LIKE ?
                LIMIT 1
            ''', (f'%{drug_name.lower()}%', f'%{drug_name.lower()}%'))
            
            row = cursor.fetchone()
            conn.close()
            
            if row:
                return {
                    "name": row[0],
                    "generic_name": row[1],
                    "brand_names": row[2].split(',') if row[2] else [],
                    "drug_class": row[3],
                    "uses": row[4],
                    "dosage": row[5],
                    "side_effects": row[6].split(',') if row[6] else [],
                    "interactions": row[7].split(',') if row[7] else [],
                    "warnings": row[8]
                }
        except Exception as e:
            logger.error(f"Error searching local DB: {e}")
        
        return None
    
    def _search_fda_api(self, drug_name: str) -> Optional[Dict]:
        """Search FDA API for drug information"""
        try:
            url = f"https://api.fda.gov/drug/label.json"
            params = {
                "search": f'openfda.brand_name:"{drug_name}" OR openfda.generic_name:"{drug_name}"',
                "limit": 1
            }
            
            if settings.OPENFDA_API_KEY:
                params["api_key"] = settings.OPENFDA_API_KEY
            
            response = requests.get(url, params=params, timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                if data.get('results'):
                    drug = data['results'][0]
                    return {
                        "fda_approved": True,
                        "indications": drug.get('indications_and_usage', ['Not specified']),
                        "warnings": drug.get('warnings', ['Not specified']),
                        "adverse_reactions": drug.get('adverse_reactions', ['Not specified']),
                        "dosage_administration": drug.get('dosage_and_administration', ['Not specified'])
                    }
        except Exception as e:
            logger.error(f"Error querying FDA API: {e}")
        
        return None
    
    def _check_interactions(self, drug_name: str) -> List[Dict]:
        """Check for drug interactions (simplified)"""
        # This is a simplified version - use proper drug interaction database in production
        common_interactions = {
            "warfarin": ["aspirin", "ibuprofen", "naproxen"],
            "simvastatin": ["clarithromycin", "itraconazole", "cyclosporine"],
            "levothyroxine": ["calcium", "iron", "antacids"],
            "metformin": ["alcohol", "contrast_dye"],
            "lisinopril": ["potassium_supplements", "diuretics"]
        }
        
        interactions = []
        for drug, interacting_drugs in common_interactions.items():
            if drug_name.lower() in drug.lower() or drug.lower() in drug_name.lower():
                interactions.extend([
                    {"drug": interacting, "severity": "moderate", "effect": "Increased risk of side effects"}
                    for interacting in interacting_drugs
                ])
        
        return interactions
    
    def add_drug_to_local_db(self, drug_info: Dict):
        """Add drug information to local database"""
        try:
            conn = sqlite3.connect(self.local_db_path)
            cursor = conn.cursor()
            
            cursor.execute('''
                INSERT OR REPLACE INTO drugs 
                (name, generic_name, brand_names, drug_class, uses, dosage, 
                 side_effects, interactions, warnings, last_updated)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                drug_info.get('name'),
                drug_info.get('generic_name'),
                ','.join(drug_info.get('brand_names', [])),
                drug_info.get('drug_class'),
                drug_info.get('uses'),
                drug_info.get('dosage'),
                ','.join(drug_info.get('side_effects', [])),
                ','.join([str(i) for i in drug_info.get('interactions', [])]),
                drug_info.get('warnings'),
                datetime.now()
            ))
            
            conn.commit()
            conn.close()
            return True
        except Exception as e:
            logger.error(f"Error adding drug to DB: {e}")
            return False