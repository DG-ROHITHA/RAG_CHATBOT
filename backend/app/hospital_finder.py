import requests
import json
import logging
from typing import Dict, List, Optional
from geopy.distance import geodesic
from geopy.geocoders import Nominatim
from .config import settings

logger = logging.getLogger(__name__)

class HospitalFinder:
    def __init__(self):
        self.geolocator = Nominatim(user_agent="mediAI_hospital_finder")
        
    def find_hospitals(self, location: str, radius_km: int = 10, 
                      hospital_type: str = "all") -> Dict:
        """Find hospitals near a location"""
        try:
            # Get coordinates from location string
            location_data = self.geolocator.geocode(location)
            if not location_data:
                return {"error": "Location not found"}
            
            lat, lon = location_data.latitude, location_data.longitude
            
            # Use OpenStreetMap/Nominatim for hospital data
            query = f"""
                [out:json];
                (
                  node["amenity"="hospital"](around:{radius_km*1000},{lat},{lon});
                  node["amenity"="clinic"](around:{radius_km*1000},{lat},{lon});
                  node["healthcare"="hospital"](around:{radius_km*1000},{lat},{lon});
                );
                out body;
            """
            
            url = "https://overpass-api.de/api/interpreter"
            response = requests.post(url, data={"data": query}, timeout=30)
            
            hospitals = []
            if response.status_code == 200:
                data = response.json()
                
                for element in data.get('elements', []):
                    if element['type'] == 'node':
                        hospital = {
                            "name": element.get('tags', {}).get('name', 'Unnamed Hospital'),
                            "latitude": element['lat'],
                            "longitude": element['lon'],
                            "type": element.get('tags', {}).get('amenity', 'hospital'),
                            "speciality": element.get('tags', {}).get('speciality', 'General'),
                            "phone": element.get('tags', {}).get('phone', 'Not available'),
                            "website": element.get('tags', {}).get('website', 'Not available'),
                            "address": self._get_address(element['lat'], element['lon']),
                            "distance_km": round(geodesic(
                                (lat, lon), 
                                (element['lat'], element['lon'])
                            ).km, 2)
                        }
                        hospitals.append(hospital)
            
            # Sort by distance
            hospitals.sort(key=lambda x: x['distance_km'])
            
            # Filter by type if specified
            if hospital_type != "all":
                hospitals = [h for h in hospitals if hospital_type in h['type'].lower()]
            
            return {
                "location": location,
                "coordinates": {"latitude": lat, "longitude": lon},
                "hospitals_found": len(hospitals),
                "hospitals": hospitals[:20],  # Limit to 20 results
                "search_radius_km": radius_km
            }
            
        except Exception as e:
            return {"error": f"Error finding hospitals: {str(e)}"}
    
    def find_emergency_rooms(self, location: str) -> Dict:
        """Find emergency rooms near location"""
        result = self.find_hospitals(location, radius_km=20, hospital_type="hospital")
        
        if "error" in result:
            return result
        
        # Filter for hospitals likely to have emergency rooms
        emergency_hospitals = []
        for hospital in result["hospitals"]:
            if any(keyword in hospital['name'].lower() for keyword in 
                  ['emergency', 'trauma', 'medical center', 'general hospital']):
                emergency_hospitals.append(hospital)
        
        result["hospitals"] = emergency_hospitals[:10]
        result["hospitals_found"] = len(emergency_hospitals)
        
        return result
    
    def get_hospital_details(self, hospital_name: str, location: str) -> Dict:
        """Get detailed information about a specific hospital"""
        try:
            # Search for hospital
            query = f'{hospital_name} {location} hospital'
            location_data = self.geolocator.geocode(query)
            
            if not location_data:
                return {"error": "Hospital not found"}
            
            # Use Google Places API if available (more detailed)
            if settings.GOOGLE_MAPS_API_KEY:
                return self._get_google_places_details(location_data.latitude, location_data.longitude, hospital_name)
            
            # Fallback to basic information
            return {
                "name": hospital_name,
                "address": location_data.address,
                "coordinates": {
                    "latitude": location_data.latitude,
                    "longitude": location_data.longitude
                },
                "source": "OpenStreetMap"
            }
            
        except Exception as e:
            return {"error": f"Error getting hospital details: {str(e)}"}
    
    def _get_google_places_details(self, lat: float, lon: float, name: str) -> Optional[Dict]:
        """Get detailed hospital info from Google Places API"""
        try:
            url = "https://maps.googleapis.com/maps/api/place/nearbysearch/json"
            params = {
                "location": f"{lat},{lon}",
                "radius": 1000,
                "keyword": name,
                "key": settings.GOOGLE_MAPS_API_KEY
            }
            
            response = requests.get(url, params=params, timeout=10)
            data = response.json()
            
            if data.get('results'):
                place = data['results'][0]
                place_id = place['place_id']
                
                # Get detailed information
                details_url = "https://maps.googleapis.com/maps/api/place/details/json"
                details_params = {
                    "place_id": place_id,
                    "fields": "name,formatted_address,formatted_phone_number,website,opening_hours,rating",
                    "key": settings.GOOGLE_MAPS_API_KEY
                }
                
                details_response = requests.get(details_url, params=details_params)
                details = details_response.json().get('result', {})
                
                return {
                    "name": details.get('name', name),
                    "address": details.get('formatted_address', 'Not available'),
                    "phone": details.get('formatted_phone_number', 'Not available'),
                    "website": details.get('website', 'Not available'),
                    "rating": details.get('rating', 'Not available'),
                    "opening_hours": details.get('opening_hours', {}).get('weekday_text', []),
                    "coordinates": {"latitude": lat, "longitude": lon},
                    "source": "Google Places"
                }
        except Exception as e:
            logger.error(f"Google Places error: {e}")
        
        return None
    
    def _get_address(self, lat: float, lon: float) -> str:
        """Get address from coordinates"""
        try:
            location = self.geolocator.reverse(f"{lat}, {lon}")
            return location.address if location else "Address not available"
        except:
            return "Address not available"