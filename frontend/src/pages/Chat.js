import React, { useState, useRef, useEffect } from 'react';
import { useNavigate, useSearchParams } from 'react-router-dom';
import axios from 'axios';
import ReactMarkdown from 'react-markdown';

function Chat({ user, onLogout }) {
  const [searchParams] = useSearchParams();
  const navigate = useNavigate();
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState('');
  const [loading, setLoading] = useState(false);
  const [sessionId, setSessionId] = useState(null);
  const [mode, setMode] = useState('chat'); // 'chat', 'symptom', 'drug', 'hospital'
  const [voiceRecording, setVoiceRecording] = useState(false);
  const [uploadingImage, setUploadingImage] = useState(false);
  
  const messagesEndRef = useRef(null);
  const fileInputRef = useRef(null);

  useEffect(() => {
    const sessionParam = searchParams.get('session');
    const modeParam = searchParams.get('mode');
    
    if (sessionParam) {
      loadChatSession(sessionParam);
    } else {
      createNewSession();
    }
    
    if (modeParam) {
      setMode(modeParam);
    }
  }, []);

  useEffect(() => {
    scrollToBottom();
  }, [messages]);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  const createNewSession = async () => {
    try {
      const response = await axios.post('/api/chat/new', {
        name: 'New Chat'
      });
      setSessionId(response.data.session_id);
    } catch (error) {
      console.error('Error creating session:', error);
    }
  };

  const loadChatSession = async (sessionId) => {
    try {
      setLoading(true);
      const response = await axios.get(`/api/chat/history/${sessionId}`);
      setSessionId(sessionId);
      setMessages(response.data.messages);
    } catch (error) {
      console.error('Error loading session:', error);
      createNewSession();
    } finally {
      setLoading(false);
    }
  };

  const handleSendMessage = async (e) => {
    e.preventDefault();
    if (!input.trim() || loading) return;

    const userMessage = input.trim();
    setInput('');
    
    // Add user message to UI immediately
    const newUserMessage = {
      role: 'user',
      content: userMessage,
      timestamp: new Date().toISOString()
    };
    setMessages(prev => [...prev, newUserMessage]);

    setLoading(true);

    try {
      let endpoint = '/api/chat';
      let data = {
        message: userMessage,
        session_id: sessionId
      };

      // Special handling for different modes
      if (mode === 'symptom' && userMessage.toLowerCase().includes('symptom')) {
        endpoint = '/api/chat'; // Will trigger symptom analysis in backend
      } else if (mode === 'drug' && (userMessage.toLowerCase().includes('drug') || 
                userMessage.toLowerCase().includes('medicine') || 
                userMessage.toLowerCase().includes('pill'))) {
        endpoint = '/api/chat'; // Will trigger drug lookup in backend
      }

      const response = await axios.post(endpoint, data);
      
      // Extract message from standardized response format
      const responseData = response.data;
      const messageData = responseData.message || {};
      
      // Add AI response to UI
      const newAiMessage = {
        role: messageData.role || 'assistant',
        content: messageData.content || 'No response received',
        timestamp: responseData.timestamp || new Date().toISOString(),
        type: messageData.type || 'general_chat',
        sources: messageData.sources || []
      };
      setMessages(prev => [...prev, newAiMessage]);

    } catch (error) {
      console.error('Error sending message:', error);
      const errorMessage = {
        role: 'assistant',
        content: 'Sorry, there was an error processing your request. Please try again.',
        timestamp: new Date().toISOString(),
        type: 'error'
      };
      setMessages(prev => [...prev, errorMessage]);
    } finally {
      setLoading(false);
    }
  };

  const handleVoiceRecord = async () => {
    if (voiceRecording) {
      setVoiceRecording(false);
      return;
    }

    setVoiceRecording(true);
    try {
      const response = await axios.post('/api/voice/speech-to-text');
      if (response.data.success) {
        setInput(response.data.text);
      }
    } catch (error) {
      console.error('Error with voice recording:', error);
    } finally {
      setVoiceRecording(false);
    }
  };

  const handleImageUpload = async (e) => {
    const file = e.target.files[0];
    if (!file) return;

    setUploadingImage(true);
    const formData = new FormData();
    formData.append('image_file', file);
    formData.append('image_type', 'general');

    try {
      const response = await axios.post('/api/image/analyze', formData, {
        headers: {
          'Content-Type': 'multipart/form-data'
        }
      });

      if (response.data.success) {
        // Add image analysis to chat
        const imageMessage = {
          role: 'assistant',
          content: `Image Analysis:\n${response.data.analysis || 'No analysis available'}`,
          timestamp: new Date().toISOString(),
          type: 'image_analysis'
        };
        setMessages(prev => [...prev, imageMessage]);
        
        // If text was extracted, offer to use it
        if (response.data.extracted_text) {
          setInput(`From the image: ${response.data.extracted_text.substring(0, 100)}...`);
        }
      }
    } catch (error) {
      console.error('Error uploading image:', error);
    } finally {
      setUploadingImage(false);
      e.target.value = ''; // Reset file input
    }
  };

  const handleDrugLookup = async (drugName) => {
    if (!drugName) return;
    
    setLoading(true);
    try {
      const response = await axios.get(`/api/drug/lookup/${encodeURIComponent(drugName)}`);
      const drugInfo = response.data.information;
      
      const drugMessage = {
        role: 'assistant',
        content: `Drug Information for ${drugName}:\n\n${JSON.stringify(drugInfo, null, 2)}`,
        timestamp: new Date().toISOString(),
        type: 'drug_info'
      };
      setMessages(prev => [...prev, drugMessage]);
    } catch (error) {
      console.error('Error looking up drug:', error);
    } finally {
      setLoading(false);
    }
  };

  const handleHospitalSearch = async (location) => {
    if (!location) return;
    
    setLoading(true);
    try {
      const response = await axios.get(`/api/hospitals/find?location=${encodeURIComponent(location)}`);
      const hospitals = response.data.hospitals || [];
      
      let hospitalInfo = `Found ${hospitals.length} hospitals near ${location}:\n\n`;
      hospitals.slice(0, 5).forEach((hospital, index) => {
        hospitalInfo += `${index + 1}. ${hospital.name}\n`;
        hospitalInfo += `   Distance: ${hospital.distance_km}km\n`;
        hospitalInfo += `   Type: ${hospital.type}\n`;
        if (hospital.phone !== 'Not available') {
          hospitalInfo += `   Phone: ${hospital.phone}\n`;
        }
        hospitalInfo += '\n';
      });
      
      const hospitalMessage = {
        role: 'assistant',
        content: hospitalInfo,
        timestamp: new Date().toISOString(),
        type: 'hospital_info'
      };
      setMessages(prev => [...prev, hospitalMessage]);
    } catch (error) {
      console.error('Error searching hospitals:', error);
    } finally {
      setLoading(false);
    }
  };

  const clearChat = () => {
    if (window.confirm('Are you sure you want to clear this chat?')) {
      setMessages([]);
      createNewSession();
    }
  };

  const handleKeyPress = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSendMessage(e);
    }
  };

  if (loading && messages.length === 0) {
    return (
      <div className="min-h-screen flex items-center justify-center">
        <div className="spinner"></div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-gray-50 flex flex-col">
      {/* Header */}
      <header className="bg-white shadow">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="flex justify-between items-center py-4">
            <div className="flex items-center space-x-4">
              <button
                onClick={() => navigate('/dashboard')}
                className="text-gray-600 hover:text-gray-900"
              >
                <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M10 19l-7-7m0 0l7-7m-7 7h18" />
                </svg>
              </button>
              <div>
                <h1 className="text-xl font-bold text-gray-900">MediAI Chat</h1>
                <p className="text-sm text-gray-600">
                  Mode: <span className="font-medium capitalize">{mode}</span>
                </p>
              </div>
            </div>
            
            <div className="flex items-center space-x-3">
              <button
                onClick={clearChat}
                className="text-gray-600 hover:text-gray-900 px-3 py-1 rounded-lg hover:bg-gray-100 text-sm"
              >
                Clear Chat
              </button>
              <button
                onClick={() => navigate('/history')}
                className="text-gray-600 hover:text-gray-900 px-3 py-1 rounded-lg hover:bg-gray-100 text-sm"
              >
                History
              </button>
              <button
                onClick={onLogout}
                className="text-gray-600 hover:text-gray-900 px-3 py-1 rounded-lg hover:bg-gray-100 text-sm"
              >
                Logout
              </button>
            </div>
          </div>
        </div>
      </header>

      {/* Mode Selector */}
      <div className="bg-white border-b">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="flex space-x-2 py-2 overflow-x-auto">
            <button
              onClick={() => setMode('chat')}
              className={`px-4 py-2 rounded-lg text-sm font-medium transition-colors ${
                mode === 'chat' 
                  ? 'bg-medical-blue text-white' 
                  : 'bg-gray-100 text-gray-700 hover:bg-gray-200'
              }`}
            >
              General Chat
            </button>
            <button
              onClick={() => setMode('symptom')}
              className={`px-4 py-2 rounded-lg text-sm font-medium transition-colors ${
                mode === 'symptom' 
                  ? 'bg-red-100 text-red-700 border border-red-200' 
                  : 'bg-gray-100 text-gray-700 hover:bg-gray-200'
              }`}
            >
              Symptom Checker
            </button>
            <button
              onClick={() => setMode('drug')}
              className={`px-4 py-2 rounded-lg text-sm font-medium transition-colors ${
                mode === 'drug' 
                  ? 'bg-green-100 text-green-700 border border-green-200' 
                  : 'bg-gray-100 text-gray-700 hover:bg-gray-200'
              }`}
            >
              Drug Lookup
            </button>
            <button
              onClick={() => setMode('hospital')}
              className={`px-4 py-2 rounded-lg text-sm font-medium transition-colors ${
                mode === 'hospital' 
                  ? 'bg-purple-100 text-purple-700 border border-purple-200' 
                  : 'bg-gray-100 text-gray-700 hover:bg-gray-200'
              }`}
            >
              Hospital Finder
            </button>
          </div>
        </div>
      </div>

      {/* Chat Messages */}
      <div className="flex-1 overflow-y-auto p-4">
        <div className="max-w-4xl mx-auto space-y-6">
          {messages.length === 0 ? (
            <div className="text-center py-12">
              <div className="inline-flex items-center justify-center w-16 h-16 bg-blue-100 text-blue-600 rounded-full mb-4">
                <svg className="w-8 h-8" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M8 12h.01M12 12h.01M16 12h.01M21 12c0 4.418-4.03 8-9 8a9.863 9.863 0 01-4.255-.949L3 20l1.395-3.72C3.512 15.042 3 13.574 3 12c0-4.418 4.03-8 9-8s9 3.582 9 8z" />
                </svg>
              </div>
              <h3 className="text-xl font-bold text-gray-800 mb-2">Start a Conversation</h3>
              <p className="text-gray-600 mb-6">
                {mode === 'symptom' ? 'Describe your symptoms for analysis' :
                 mode === 'drug' ? 'Enter a drug name to look up information' :
                 mode === 'hospital' ? 'Enter a location to find hospitals' :
                 'Ask me anything about medical topics'}
              </p>
              
              <div className="grid grid-cols-1 md:grid-cols-2 gap-3 max-w-md mx-auto">
                {mode === 'chat' && (
                  <>
                    <button
                      onClick={() => setInput('What are common symptoms of diabetes?')}
                      className="bg-white border rounded-lg p-3 text-left hover:bg-gray-50"
                    >
                      <span className="font-medium">Diabetes symptoms</span>
                    </button>
                    <button
                      onClick={() => setInput('Explain blood pressure readings')}
                      className="bg-white border rounded-lg p-3 text-left hover:bg-gray-50"
                    >
                      <span className="font-medium">Blood pressure</span>
                    </button>
                  </>
                )}
                {mode === 'symptom' && (
                  <>
                    <button
                      onClick={() => setInput('Headache and fever for 2 days')}
                      className="bg-white border rounded-lg p-3 text-left hover:bg-gray-50"
                    >
                      <span className="font-medium">Headache & fever</span>
                    </button>
                    <button
                      onClick={() => setInput('Chest pain and shortness of breath')}
                      className="bg-white border rounded-lg p-3 text-left hover:bg-gray-50"
                    >
                      <span className="font-medium">Chest pain</span>
                    </button>
                  </>
                )}
                {mode === 'drug' && (
                  <>
                    <button
                      onClick={() => handleDrugLookup('Aspirin')}
                      className="bg-white border rounded-lg p-3 text-left hover:bg-gray-50"
                    >
                      <span className="font-medium">Aspirin</span>
                    </button>
                    <button
                      onClick={() => handleDrugLookup('Ibuprofen')}
                      className="bg-white border rounded-lg p-3 text-left hover:bg-gray-50"
                    >
                      <span className="font-medium">Ibuprofen</span>
                    </button>
                  </>
                )}
                {mode === 'hospital' && (
                  <>
                    <button
                      onClick={() => handleHospitalSearch('New York')}
                      className="bg-white border rounded-lg p-3 text-left hover:bg-gray-50"
                    >
                      <span className="font-medium">New York</span>
                    </button>
                    <button
                      onClick={() => handleHospitalSearch('London')}
                      className="bg-white border rounded-lg p-3 text-left hover:bg-gray-50"
                    >
                      <span className="font-medium">London</span>
                    </button>
                  </>
                )}
              </div>
            </div>
          ) : (
            messages.map((message, index) => (
              <div
                key={index}
                className={`flex ${message.role === 'user' ? 'justify-end' : 'justify-start'}`}
              >
                <div
                  className={`max-w-[80%] rounded-2xl p-4 ${
                    message.role === 'user'
                      ? 'bg-medical-blue text-white rounded-br-none'
                      : 'bg-white border rounded-bl-none shadow-sm'
                  }`}
                >
                  <div className="flex items-center mb-2">
                    <div className={`w-6 h-6 rounded-full flex items-center justify-center mr-2 ${
                      message.role === 'user' ? 'bg-blue-300' : 'bg-gray-200'
                    }`}>
                      {message.role === 'user' ? 'U' : 'AI'}
                    </div>
                    <span className="text-sm opacity-75">
                      {message.role === 'user' ? 'You' : 'MediAI'}
                      {message.type && message.type !== 'general_chat' && (
                        <span className="ml-2 text-xs px-2 py-0.5 rounded-full bg-gray-100 text-gray-600">
                          {message.type.replace('_', ' ')}
                        </span>
                      )}
                    </span>
                    <span className="ml-auto text-xs opacity-50">
                      {new Date(message.timestamp).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}
                    </span>
                  </div>
                  
                  <div className={`prose max-w-none ${
                    message.role === 'user' ? 'text-white' : 'text-gray-800'
                  }`}>
                    <ReactMarkdown>
                      {message.content}
                    </ReactMarkdown>
                  </div>
                  
                  {message.sources && message.sources.length > 0 && (
                    <div className="mt-3 pt-3 border-t border-gray-200">
                      <p className="text-xs font-medium mb-1">Sources:</p>
                      <div className="space-y-1">
                        {message.sources.slice(0, 3).map((source, idx) => (
                          <div key={idx} className="text-xs bg-gray-50 p-2 rounded">
                            {source.metadata?.filename || 'Source'} ({Math.round(source.similarity * 100)}% relevant)
                          </div>
                        ))}
                      </div>
                    </div>
                  )}
                </div>
              </div>
            ))
          )}
          <div ref={messagesEndRef} />
        </div>
      </div>

      {/* Chat Input */}
      <div className="bg-white border-t p-4">
        <div className="max-w-4xl mx-auto">
          <form onSubmit={handleSendMessage} className="flex space-x-3">
            <div className="flex-1 relative">
              <textarea
                value={input}
                onChange={(e) => setInput(e.target.value)}
                onKeyDown={handleKeyPress}
                placeholder={
                  mode === 'symptom' ? 'Describe your symptoms...' :
                  mode === 'drug' ? 'Enter drug name...' :
                  mode === 'hospital' ? 'Enter location...' :
                  'Type your message...'
                }
                rows="3"
                className="w-full px-4 py-3 border border-gray-300 rounded-lg focus:ring-2 focus:ring-medical-blue focus:border-transparent resize-none"
                disabled={loading || uploadingImage}
              />
              
              <div className="absolute right-2 bottom-2 flex space-x-2">
                <button
                  type="button"
                  onClick={handleVoiceRecord}
                  className={`p-2 rounded-full ${
                    voiceRecording 
                      ? 'bg-red-100 text-red-600' 
                      : 'bg-gray-100 text-gray-600 hover:bg-gray-200'
                  }`}
                  disabled={loading || uploadingImage}
                >
                  <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M19 11a7 7 0 01-7 7m0 0a7 7 0 01-7-7m7 7v4m0 0H8m4 0h4m-4-8a3 3 0 01-3-3V5a3 3 0 116 0v6a3 3 0 01-3 3z" />
                  </svg>
                </button>
                
                <button
                  type="button"
                  onClick={() => fileInputRef.current.click()}
                  className="p-2 rounded-full bg-gray-100 text-gray-600 hover:bg-gray-200"
                  disabled={loading || uploadingImage}
                >
                  <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M4 16l4.586-4.586a2 2 0 012.828 0L16 16m-2-2l1.586-1.586a2 2 0 012.828 0L20 14m-6-6h.01M6 20h12a2 2 0 002-2V6a2 2 0 00-2-2H6a2 2 0 00-2 2v12a2 2 0 002 2z" />
                  </svg>
                </button>
                
                <input
                  type="file"
                  ref={fileInputRef}
                  onChange={handleImageUpload}
                  accept="image/*"
                  className="hidden"
                />
              </div>
            </div>
            
            <button
              type="submit"
              disabled={!input.trim() || loading || uploadingImage}
              className={`self-end px-6 py-3 rounded-lg font-medium transition-colors ${
                !input.trim() || loading || uploadingImage
                  ? 'bg-gray-300 text-gray-500 cursor-not-allowed'
                  : 'bg-medical-blue text-white hover:bg-blue-700'
              }`}
            >
              {loading ? (
                <div className="flex items-center">
                  <div className="spinner mr-2"></div>
                  Sending...
                </div>
              ) : uploadingImage ? (
                'Uploading...'
              ) : (
                'Send'
              )}
            </button>
          </form>
          
          <div className="mt-3 text-xs text-gray-500 text-center">
            <p>
              <span className="font-medium">Disclaimer:</span> MediAI is an AI assistant, not a medical professional. 
              Always consult healthcare providers for medical advice.
            </p>
          </div>
        </div>
      </div>
    </div>
  );
}

export default Chat;