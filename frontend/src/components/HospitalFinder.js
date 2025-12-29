import React, { useState } from 'react';
import axios from 'axios';

function HospitalFinder({ onHospitalSelect }) {
  const [location, setLocation] = useState('');
  const [radius, setRadius] = useState(10);
  const [hospitalType, setHospitalType] = useState('all');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [hospitals, setHospitals] = useState([]);
  const [emergencyMode, setEmergencyMode] = useState(false);
  const [selectedHospital, setSelectedHospital] = useState(null);

  const handleSearch = async (e) => {
    e.preventDefault();
    if (!location.trim()) return;

    setLoading(true);
    setError('');
    setHospitals([]);
    setSelectedHospital(null);

    try {
      let endpoint = '/api/hospitals/find';
      let params = {
        location: location,
        radius_km: radius,
        hospital_type: hospitalType
      };

      if (emergencyMode) {
        endpoint = '/api/hospitals/emergency';
        params = { location: location };
      }

      const response = await axios.get(endpoint, { params });
      
      if (response.data.error) {
        setError(response.data.error);
      } else if (response.data.hospitals && response.data.hospitals.length > 0) {
        setHospitals(response.data.hospitals);
      } else {
        setError('No hospitals found in the specified area');
      }
    } catch (err) {
      setError(err.response?.data?.detail || 'Error searching for hospitals');
    } finally {
      setLoading(false);
    }
  };

  const handleEmergencySearch = () => {
    setEmergencyMode(true);
    if (location.trim()) {
      handleSearch({ preventDefault: () => {} });
    }
  };

  const getHospitalDetails = async (hospital) => {
    try {
      const response = await axios.get(`/api/hospitals/details`, {
        params: {
          name: hospital.name,
          location: location
        }
      });
      
      setSelectedHospital({
        ...hospital,
        details: response.data
      });
      
      if (onHospitalSelect) {
        onHospitalSelect(hospital);
      }
    } catch (err) {
      console.error('Error fetching hospital details:', err);
    }
  };

  const getDirectionsUrl = (hospital) => {
    const coords = `${hospital.latitude},${hospital.longitude}`;
    return `https://www.google.com/maps/dir/?api=1&destination=${coords}`;
  };

  return (
    <div className="hospital-finder">
      <div className="bg-white rounded-xl shadow p-6">
        <h3 className="text-xl font-bold text-gray-800 mb-6">Hospital Finder</h3>
        
        {/* Search Form */}
        <form onSubmit={handleSearch} className="mb-6">
          <div className="space-y-4">
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">
                Location
              </label>
              <input
                type="text"
                value={location}
                onChange={(e) => setLocation(e.target.value)}
                placeholder="Enter city, address, or zip code"
                className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-medical-blue focus:border-transparent"
                disabled={loading}
              />
            </div>

            {!emergencyMode && (
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">
                    Search Radius
                  </label>
                  <div className="flex items-center">
                    <input
                      type="range"
                      min="1"
                      max="50"
                      value={radius}
                      onChange={(e) => setRadius(parseInt(e.target.value))}
                      className="flex-1"
                      disabled={loading}
                    />
                    <span className="ml-3 text-sm text-gray-600 min-w-[60px]">
                      {radius} km
                    </span>
                  </div>
                </div>

                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">
                    Hospital Type
                  </label>
                  <select
                    value={hospitalType}
                    onChange={(e) => setHospitalType(e.target.value)}
                    className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-medical-blue focus:border-transparent"
                    disabled={loading}
                  >
                    <option value="all">All Types</option>
                    <option value="hospital">Hospitals Only</option>
                    <option value="clinic">Clinics Only</option>
                    <option value="emergency">Emergency Rooms</option>
                  </select>
                </div>
              </div>
            )}

            <div className="flex space-x-3">
              <button
                type="submit"
                disabled={!location.trim() || loading}
                className={`flex-1 px-6 py-3 rounded-lg font-medium transition-colors ${
                  !location.trim() || loading
                    ? 'bg-gray-300 text-gray-500 cursor-not-allowed'
                    : emergencyMode
                    ? 'bg-red-600 text-white hover:bg-red-700'
                    : 'bg-medical-blue text-white hover:bg-blue-700'
                }`}
              >
                {loading ? 'Searching...' : emergencyMode ? 'Find Emergency Rooms' : 'Find Hospitals'}
              </button>
              
              {!emergencyMode && (
                <button
                  type="button"
                  onClick={handleEmergencySearch}
                  disabled={!location.trim() || loading}
                  className="px-6 py-3 bg-red-100 text-red-700 rounded-lg hover:bg-red-200 transition-colors font-medium disabled:opacity-50 disabled:cursor-not-allowed"
                >
                  Emergency Rooms
                </button>
              )}
            </div>
          </div>
        </form>

        {error && (
          <div className="mb-6 p-3 bg-red-50 border border-red-200 text-red-600 text-sm rounded">
            {error}
          </div>
        )}

        {/* Emergency Mode Alert */}
        {emergencyMode && (
          <div className="mb-6 p-4 bg-red-50 border border-red-200 rounded-lg">
            <div className="flex items-start">
              <svg className="w-5 h-5 text-red-600 mr-2 mt-0.5 flex-shrink-0" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-2.5L13.732 4c-.77-.833-1.998-.833-2.732 0L4.22 16.5c-.77.833.192 2.5 1.732 2.5z" />
              </svg>
              <div>
                <p className="font-medium text-red-800">Emergency Mode Active</p>
                <p className="text-sm text-red-600 mt-1">
                  Showing emergency rooms only. In case of emergency, call your local emergency number immediately.
                </p>
              </div>
            </div>
          </div>
        )}

        {/* Results */}
        {hospitals.length > 0 && (
          <div>
            <div className="flex justify-between items-center mb-4">
              <h4 className="text-lg font-bold text-gray-800">
                Found {hospitals.length} {emergencyMode ? 'Emergency Rooms' : 'Hospitals'}
              </h4>
              <button
                onClick={() => setEmergencyMode(false)}
                className="text-sm text-medical-blue hover:text-blue-700"
              >
                {emergencyMode ? 'Back to Normal Search' : 'Clear Results'}
              </button>
            </div>

            <div className="space-y-4 max-h-[500px] overflow-y-auto">
              {hospitals.map((hospital, index) => (
                <div
                  key={index}
                  className={`border rounded-lg p-4 hover:shadow-md transition-shadow cursor-pointer ${
                    selectedHospital?.name === hospital.name
                      ? 'border-medical-blue bg-blue-50'
                      : 'border-gray-200'
                  }`}
                  onClick={() => getHospitalDetails(hospital)}
                >
                  <div className="flex justify-between items-start">
                    <div className="flex-1">
                      <div className="flex items-center mb-2">
                        <svg className="w-5 h-5 text-gray-400 mr-2" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M19 21V5a2 2 0 00-2-2H7a2 2 0 00-2 2v16m14 0h2m-2 0h-5m-9 0H3m2 0h5M9 7h1m-1 4h1m4-4h1m-1 4h1m-5 10v-5a1 1 0 011-1h2a1 1 0 011 1v5m-4 0h4" />
                        </svg>
                        <h5 className="font-bold text-gray-800">{hospital.name}</h5>
                      </div>
                      
                      <div className="grid grid-cols-1 md:grid-cols-2 gap-2 text-sm">
                        <div className="space-y-1">
                          <p className="text-gray-600">
                            <span className="font-medium">Distance:</span> {hospital.distance_km} km
                          </p>
                          <p className="text-gray-600">
                            <span className="font-medium">Type:</span> {hospital.type}
                          </p>
                          {hospital.speciality !== 'General' && (
                            <p className="text-gray-600">
                              <span className="font-medium">Speciality:</span> {hospital.speciality}
                            </p>
                          )}
                        </div>
                        <div className="space-y-1">
                          {hospital.phone !== 'Not available' && (
                            <p className="text-gray-600">
                              <span className="font-medium">Phone:</span> {hospital.phone}
                            </p>
                          )}
                          <p className="text-gray-600 truncate">
                            <span className="font-medium">Address:</span> {hospital.address}
                          </p>
                        </div>
                      </div>
                    </div>
                    
                    <div className="flex flex-col space-y-2 ml-4">
                      <a
                        href={getDirectionsUrl(hospital)}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="px-3 py-1.5 bg-medical-blue text-white text-sm rounded hover:bg-blue-700 transition-colors text-center"
                        onClick={(e) => e.stopPropagation()}
                      >
                        Directions
                      </a>
                      <button
                        onClick={(e) => {
                          e.stopPropagation();
                          navigator.clipboard.writeText(hospital.address);
                        }}
                        className="px-3 py-1.5 bg-gray-100 text-gray-700 text-sm rounded hover:bg-gray-200 transition-colors"
                      >
                        Copy Address
                      </button>
                    </div>
                  </div>

                  {/* Selected Hospital Details */}
                  {selectedHospital?.name === hospital.name && selectedHospital.details && (
                    <div className="mt-4 pt-4 border-t border-gray-200">
                      <h6 className="font-bold text-gray-700 mb-2">Additional Details:</h6>
                      <div className="bg-gray-50 rounded p-3 text-sm">
                        {selectedHospital.details.website !== 'Not available' && (
                          <p className="mb-1">
                            <span className="font-medium">Website:</span>{' '}
                            <a href={selectedHospital.details.website} target="_blank" rel="noopener noreferrer" className="text-medical-blue hover:underline">
                              {selectedHospital.details.website}
                            </a>
                          </p>
                        )}
                        {selectedHospital.details.rating !== 'Not available' && (
                          <p className="mb-1">
                            <span className="font-medium">Rating:</span> {selectedHospital.details.rating}/5
                          </p>
                        )}
                        {selectedHospital.details.opening_hours && selectedHospital.details.opening_hours.length > 0 && (
                          <div className="mt-2">
                            <p className="font-medium mb-1">Opening Hours:</p>
                            <ul className="space-y-1">
                              {selectedHospital.details.opening_hours.map((hour, idx) => (
                                <li key={idx} className="text-gray-600">{hour}</li>
                              ))}
                            </ul>
                          </div>
                        )}
                      </div>
                    </div>
                  )}
                </div>
              ))}
            </div>
          </div>
        )}

        {/* Quick Locations */}
        {!hospitals.length && !loading && (
          <div className="mt-6">
            <p className="text-sm text-gray-600 mb-3">Try searching for:</p>
            <div className="flex flex-wrap gap-2">
              {['New York', 'London', 'Tokyo', 'Sydney', 'Berlin', 'Mumbai'].map((city) => (
                <button
                  key={city}
                  onClick={() => {
                    setLocation(city);
                    handleSearch({ preventDefault: () => {} });
                  }}
                  className="px-3 py-1.5 bg-gray-100 text-gray-700 rounded-lg hover:bg-gray-200 transition-colors text-sm"
                >
                  {city}
                </button>
              ))}
            </div>
          </div>
        )}

        {/* Emergency Contact Info */}
        <div className="mt-6 pt-6 border-t border-gray-200">
          <h5 className="font-bold text-gray-800 mb-3">Emergency Contacts</h5>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
            <div className="bg-red-50 border border-red-200 rounded-lg p-3">
              <p className="font-medium text-red-800 mb-1">Medical Emergency</p>
              <p className="text-2xl font-bold text-red-600">911</p>
              <p className="text-sm text-red-600">(or 112 in many countries)</p>
            </div>
            <div className="bg-blue-50 border border-blue-200 rounded-lg p-3">
              <p className="font-medium text-blue-800 mb-1">Poison Control</p>
              <p className="text-2xl font-bold text-blue-600">1-800-222-1222</p>
              <p className="text-sm text-blue-600">(US National Hotline)</p>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}

export default HospitalFinder;