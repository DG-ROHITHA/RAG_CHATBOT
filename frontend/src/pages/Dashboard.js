import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import axios from 'axios';

function Dashboard({ user, onLogout }) {
  const navigate = useNavigate();
  const [stats, setStats] = useState({
    chatCount: 0,
    drugSearches: 0,
    symptomChecks: 0
  });
  const [recentChats, setRecentChats] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetchDashboardData();
  }, []);

  const fetchDashboardData = async () => {
    try {
      // Fetch chat sessions
      const sessionsResponse = await axios.get('/api/chat/sessions');
      setRecentChats(sessionsResponse.data.slice(0, 5));
      setStats(prev => ({ ...prev, chatCount: sessionsResponse.data.length }));
      
      // In a real app, you'd fetch actual stats from an API
      setStats(prev => ({
        ...prev,
        drugSearches: 12,
        symptomChecks: 8
      }));
    } catch (error) {
      console.error('Error fetching dashboard data:', error);
    } finally {
      setLoading(false);
    }
  };

  const handleNewChat = () => {
    navigate('/chat');
  };

  const handleQuickAction = (action) => {
    switch(action) {
      case 'symptom':
        navigate('/chat?mode=symptom');
        break;
      case 'drug':
        navigate('/chat?mode=drug');
        break;
      case 'hospital':
        navigate('/chat?mode=hospital');
        break;
      default:
        navigate('/chat');
    }
  };

  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center">
        <div className="spinner"></div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-gray-50">
      {/* Header */}
      <header className="bg-white shadow">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="flex justify-between items-center py-6">
            <div>
              <h1 className="text-3xl font-bold text-gray-900">Dashboard</h1>
              <p className="text-gray-600">Welcome back, {user?.full_name || user?.username}!</p>
            </div>
            <div className="flex items-center space-x-4">
              <button
                onClick={handleNewChat}
                className="bg-medical-blue text-white px-4 py-2 rounded-lg hover:bg-blue-700 transition-colors"
              >
                New Chat
              </button>
              <button
                onClick={onLogout}
                className="text-gray-600 hover:text-gray-900 px-3 py-2 rounded-lg hover:bg-gray-100 transition-colors"
              >
                Logout
              </button>
            </div>
          </div>
        </div>
      </header>

      <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        {/* Stats */}
        <div className="grid grid-cols-1 md:grid-cols-3 gap-6 mb-8">
          <div className="bg-white rounded-xl shadow p-6">
            <div className="flex items-center">
              <div className="p-3 rounded-full bg-blue-100 text-blue-600 mr-4">
                <svg className="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M8 12h.01M12 12h.01M16 12h.01M21 12c0 4.418-4.03 8-9 8a9.863 9.863 0 01-4.255-.949L3 20l1.395-3.72C3.512 15.042 3 13.574 3 12c0-4.418 4.03-8 9-8s9 3.582 9 8z" />
                </svg>
              </div>
              <div>
                <p className="text-sm text-gray-600">Total Chats</p>
                <p className="text-2xl font-bold">{stats.chatCount}</p>
              </div>
            </div>
          </div>

          <div className="bg-white rounded-xl shadow p-6">
            <div className="flex items-center">
              <div className="p-3 rounded-full bg-green-100 text-green-600 mr-4">
                <svg className="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M19.428 15.428a2 2 0 00-1.022-.547l-2.387-.477a6 6 0 00-3.86.517l-.318.158a6 6 0 01-3.86.517L6.05 15.21a2 2 0 00-1.806.547M8 4h8l-1 1v5.172a2 2 0 00.586 1.414l5 5c1.26 1.26.367 3.414-1.415 3.414H4.828c-1.782 0-2.674-2.154-1.414-3.414l5-5A2 2 0 009 10.172V5L8 4z" />
                </svg>
              </div>
              <div>
                <p className="text-sm text-gray-600">Drug Searches</p>
                <p className="text-2xl font-bold">{stats.drugSearches}</p>
              </div>
            </div>
          </div>

          <div className="bg-white rounded-xl shadow p-6">
            <div className="flex items-center">
              <div className="p-3 rounded-full bg-red-100 text-red-600 mr-4">
                <svg className="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z" />
                </svg>
              </div>
              <div>
                <p className="text-sm text-gray-600">Symptom Checks</p>
                <p className="text-2xl font-bold">{stats.symptomChecks}</p>
              </div>
            </div>
          </div>
        </div>

        {/* Quick Actions */}
        <div className="mb-8">
          <h2 className="text-xl font-bold text-gray-800 mb-4">Quick Actions</h2>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            <button
              onClick={() => handleQuickAction('symptom')}
              className="bg-white rounded-xl shadow p-6 text-left hover:shadow-md transition-shadow"
            >
              <div className="flex items-center mb-4">
                <div className="p-2 rounded-lg bg-blue-100 text-blue-600 mr-3">
                  <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z" />
                  </svg>
                </div>
                <h3 className="font-bold text-gray-800">Symptom Checker</h3>
              </div>
              <p className="text-gray-600 text-sm">Describe symptoms for AI analysis</p>
            </button>

            <button
              onClick={() => handleQuickAction('drug')}
              className="bg-white rounded-xl shadow p-6 text-left hover:shadow-md transition-shadow"
            >
              <div className="flex items-center mb-4">
                <div className="p-2 rounded-lg bg-green-100 text-green-600 mr-3">
                  <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M19.428 15.428a2 2 0 00-1.022-.547l-2.387-.477a6 6 0 00-3.86.517l-.318.158a6 6 0 01-3.86.517L6.05 15.21a2 2 0 00-1.806.547M8 4h8l-1 1v5.172a2 2 0 00.586 1.414l5 5c1.26 1.26.367 3.414-1.415 3.414H4.828c-1.782 0-2.674-2.154-1.414-3.414l5-5A2 2 0 009 10.172V5L8 4z" />
                  </svg>
                </div>
                <h3 className="font-bold text-gray-800">Drug Lookup</h3>
              </div>
              <p className="text-gray-600 text-sm">Search drug information and interactions</p>
            </button>

            <button
              onClick={() => handleQuickAction('hospital')}
              className="bg-white rounded-xl shadow p-6 text-left hover:shadow-md transition-shadow"
            >
              <div className="flex items-center mb-4">
                <div className="p-2 rounded-lg bg-purple-100 text-purple-600 mr-3">
                  <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M19 21V5a2 2 0 00-2-2H7a2 2 0 00-2 2v16m14 0h2m-2 0h-5m-9 0H3m2 0h5M9 7h1m-1 4h1m4-4h1m-1 4h1m-5 10v-5a1 1 0 011-1h2a1 1 0 011 1v5m-4 0h4" />
                  </svg>
                </div>
                <h3 className="font-bold text-gray-800">Hospital Finder</h3>
              </div>
              <p className="text-gray-600 text-sm">Find hospitals and emergency rooms</p>
            </button>
          </div>
        </div>

        {/* Recent Chats */}
        <div>
          <div className="flex justify-between items-center mb-4">
            <h2 className="text-xl font-bold text-gray-800">Recent Chats</h2>
            <button
              onClick={() => navigate('/history')}
              className="text-medical-blue hover:text-blue-700 text-sm font-medium"
            >
              View All →
            </button>
          </div>
          
          {recentChats.length > 0 ? (
            <div className="bg-white rounded-xl shadow overflow-hidden">
              {recentChats.map((chat, index) => (
                <div 
                  key={chat.id} 
                  className={`p-4 hover:bg-gray-50 cursor-pointer transition-colors ${
                    index !== recentChats.length - 1 ? 'border-b' : ''
                  }`}
                  onClick={() => navigate(`/chat?session=${chat.id}`)}
                >
                  <div className="flex justify-between items-center">
                    <div>
                      <h3 className="font-medium text-gray-800">{chat.name || `Chat ${chat.id}`}</h3>
                      <p className="text-sm text-gray-600">
                        {new Date(chat.created_at || chat.created).toLocaleDateString()}
                      </p>
                    </div>
                    <div className="text-sm text-gray-500">
                      {chat.message_count || 0} messages
                    </div>
                  </div>
                </div>
              ))}
            </div>
          ) : (
            <div className="bg-white rounded-xl shadow p-8 text-center">
              <svg className="w-12 h-12 text-gray-400 mx-auto mb-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M8 12h.01M12 12h.01M16 12h.01M21 12c0 4.418-4.03 8-9 8a9.863 9.863 0 01-4.255-.949L3 20l1.395-3.72C3.512 15.042 3 13.574 3 12c0-4.418 4.03-8 9-8s9 3.582 9 8z" />
              </svg>
              <h3 className="text-lg font-medium text-gray-900 mb-2">No chats yet</h3>
              <p className="text-gray-600 mb-4">Start your first conversation with MediAI</p>
              <button
                onClick={handleNewChat}
                className="bg-medical-blue text-white px-4 py-2 rounded-lg hover:bg-blue-700 transition-colors"
              >
                Start New Chat
              </button>
            </div>
          )}
        </div>
      </main>
    </div>
  );
}

export default Dashboard;