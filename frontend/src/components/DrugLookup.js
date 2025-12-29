import React, { useState } from 'react';
import axios from 'axios';

function DrugLookup({ onDrugInfo }) {
  const [drugName, setDrugName] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [drugInfo, setDrugInfo] = useState(null);
  const [interactions, setInteractions] = useState([]);
  const [showInteractions, setShowInteractions] = useState(false);

  const handleSearch = async (e) => {
    e.preventDefault();
    if (!drugName.trim()) return;

    setLoading(true);
    setError('');
    setDrugInfo(null);
    setInteractions([]);

    try {
      const response = await axios.get(`/api/drug/lookup/${encodeURIComponent(drugName)}`);
      
      if (response.data.information && Object.keys(response.data.information).length > 0) {
        setDrugInfo(response.data);
        
        // Check for interactions
        if (response.data.information.interactions) {
          setInteractions(response.data.information.interactions);
        }
        
        if (onDrugInfo) {
          onDrugInfo(response.data);
        }
      } else {
        setError(`No information found for "${drugName}"`);
      }
    } catch (err) {
      setError(err.response?.data?.detail || 'Error searching for drug information');
    } finally {
      setLoading(false);
    }
  };

  const handleCheckInteractions = async () => {
    if (!drugInfo) return;

    try {
      const response = await axios.post('/api/drug/interactions', {
        drugs: [drugName]
      });
      
      if (response.data.interactions_found && response.data.interactions_found.length > 0) {
        setInteractions(response.data.interactions_found);
        setShowInteractions(true);
      } else {
        setInteractions([{ drug: 'No significant interactions found', severity: 'low', effect: 'Safe to use' }]);
        setShowInteractions(true);
      }
    } catch (err) {
      setError('Error checking drug interactions');
    }
  };

  const formatDrugInfo = (info) => {
    if (!info || typeof info !== 'object') return 'No information available';
    
    let formatted = '';
    for (const [key, value] of Object.entries(info)) {
      if (key === 'interactions') continue; // Handle separately
      
      if (Array.isArray(value)) {
        if (value.length > 0) {
          formatted += `**${key.replace(/_/g, ' ').toUpperCase()}:**\n`;
          value.forEach((item, index) => {
            formatted += `  ${index + 1}. ${item}\n`;
          });
          formatted += '\n';
        }
      } else if (value) {
        formatted += `**${key.replace(/_/g, ' ').toUpperCase()}:** ${value}\n\n`;
      }
    }
    
    return formatted;
  };

  return (
    <div className="drug-lookup">
      <div className="bg-white rounded-xl shadow p-6">
        <h3 className="text-xl font-bold text-gray-800 mb-6">Drug Information Lookup</h3>
        
        {/* Search Form */}
        <form onSubmit={handleSearch} className="mb-6">
          <div className="flex space-x-2">
            <input
              type="text"
              value={drugName}
              onChange={(e) => setDrugName(e.target.value)}
              placeholder="Enter drug name (e.g., Aspirin, Ibuprofen)"
              className="flex-1 px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-medical-blue focus:border-transparent"
              disabled={loading}
            />
            <button
              type="submit"
              disabled={!drugName.trim() || loading}
              className={`px-6 py-2 rounded-lg font-medium transition-colors ${
                !drugName.trim() || loading
                  ? 'bg-gray-300 text-gray-500 cursor-not-allowed'
                  : 'bg-medical-blue text-white hover:bg-blue-700'
              }`}
            >
              {loading ? 'Searching...' : 'Search'}
            </button>
          </div>
          
          {error && (
            <div className="mt-3 p-3 bg-red-50 border border-red-200 text-red-600 text-sm rounded">
              {error}
            </div>
          )}
        </form>

        {/* Drug Information */}
        {drugInfo && (
          <div className="border-t pt-6">
            <div className="flex justify-between items-center mb-4">
              <h4 className="text-lg font-bold text-gray-800">
                Information for <span className="text-medical-blue">{drugName}</span>
              </h4>
              <button
                onClick={handleCheckInteractions}
                className="px-4 py-2 bg-green-100 text-green-700 rounded-lg hover:bg-green-200 transition-colors text-sm font-medium"
              >
                Check Interactions
              </button>
            </div>

            <div className="bg-gray-50 rounded-lg p-4 mb-4">
              <pre className="whitespace-pre-wrap text-sm text-gray-700">
                {formatDrugInfo(drugInfo.information)}
              </pre>
              
              {drugInfo.sources && drugInfo.sources.length > 0 && (
                <div className="mt-4 pt-4 border-t border-gray-200">
                  <p className="text-sm font-medium text-gray-700 mb-2">Sources:</p>
                  <div className="flex flex-wrap gap-2">
                    {drugInfo.sources.map((source, index) => (
                      <span
                        key={index}
                        className="px-2 py-1 bg-blue-100 text-blue-700 text-xs rounded"
                      >
                        {source}
                      </span>
                    ))}
                  </div>
                </div>
              )}
            </div>

            {/* Drug Interactions */}
            {showInteractions && interactions.length > 0 && (
              <div className="mt-6">
                <h5 className="font-bold text-gray-800 mb-3">Drug Interactions</h5>
                <div className="space-y-3">
                  {interactions.map((interaction, index) => (
                    <div
                      key={index}
                      className={`p-3 rounded-lg border ${
                        interaction.severity === 'high'
                          ? 'border-red-200 bg-red-50'
                          : interaction.severity === 'moderate'
                          ? 'border-yellow-200 bg-yellow-50'
                          : 'border-green-200 bg-green-50'
                      }`}
                    >
                      <div className="flex justify-between items-start">
                        <div>
                          <p className="font-medium">
                            {interaction.drug}
                          </p>
                          <p className="text-sm text-gray-600 mt-1">
                            {interaction.effect}
                          </p>
                        </div>
                        <span className={`px-2 py-1 rounded text-xs font-medium ${
                          interaction.severity === 'high'
                            ? 'bg-red-100 text-red-700'
                            : interaction.severity === 'moderate'
                            ? 'bg-yellow-100 text-yellow-700'
                            : 'bg-green-100 text-green-700'
                        }`}>
                          {interaction.severity || 'low'}
                        </span>
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            )}
          </div>
        )}

        {/* Popular Drugs */}
        {!drugInfo && !loading && (
          <div className="mt-6">
            <p className="text-sm text-gray-600 mb-3">Try searching for:</p>
            <div className="flex flex-wrap gap-2">
              {['Aspirin', 'Ibuprofen', 'Paracetamol', 'Metformin', 'Atorvastatin', 'Levothyroxine'].map((drug) => (
                <button
                  key={drug}
                  onClick={() => {
                    setDrugName(drug);
                    handleSearch({ preventDefault: () => {} });
                  }}
                  className="px-3 py-1.5 bg-gray-100 text-gray-700 rounded-lg hover:bg-gray-200 transition-colors text-sm"
                >
                  {drug}
                </button>
              ))}
            </div>
          </div>
        )}

        {/* Disclaimer */}
        <div className="mt-6 pt-6 border-t border-gray-200">
          <p className="text-xs text-gray-500">
            <span className="font-medium">Important:</span> This information is for educational purposes only. 
            Always consult a healthcare professional before taking any medication. 
            Do not use this information to self-medicate.
          </p>
        </div>
      </div>
    </div>
  );
}

export default DrugLookup;