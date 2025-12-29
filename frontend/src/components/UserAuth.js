import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import axios from 'axios';

function UserAuth({ onLogin }) {
  const [isLogin, setIsLogin] = useState(true);
  const [formData, setFormData] = useState({
    username: '',
    email: '',
    password: '',
    full_name: '',
    is_doctor: false
  });
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);
  const navigate = useNavigate();

  // Backend URL - use axios default baseURL
  const API_URL = axios.defaults.baseURL || 'http://localhost:8001';

  const handleChange = (e) => {
    const { name, value, type, checked } = e.target;
    setFormData({
      ...formData,
      [name]: type === 'checkbox' ? checked : value
    });
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    setLoading(true);

    try {
      let response;
      
      if (isLogin) {
        // Login - send as x-www-form-urlencoded
        const params = new URLSearchParams();
        params.append('username', formData.username);
        params.append('password', formData.password);
        
        response = await axios.post(`${API_URL}/api/auth/login`, params.toString(), {
          headers: {
            'Content-Type': 'application/x-www-form-urlencoded'
          }
        });
      } else {
        // Register - send as x-www-form-urlencoded
        const params = new URLSearchParams();
        params.append('username', formData.username);
        params.append('email', formData.email);
        params.append('password', formData.password);
        params.append('full_name', formData.full_name || formData.username);
        params.append('is_doctor', formData.is_doctor.toString());
        
        response = await axios.post(`${API_URL}/api/auth/register`, params.toString(), {
          headers: {
            'Content-Type': 'application/x-www-form-urlencoded'
          }
        });
      }

      console.log('Auth response:', response.data);
      
      if (response.data.access_token) {
        onLogin(response.data.access_token, response.data.user || response.data);
        navigate('/dashboard');
      }

    } catch (err) {
      console.error('Auth error:', err.response?.data || err.message);
      
      // Extract error message properly
      let errorMessage = 'An error occurred. Please try again.';
      
      if (err.response?.data?.detail) {
        const detail = err.response.data.detail;
        if (typeof detail === 'string') {
          errorMessage = detail;
        } else if (Array.isArray(detail)) {
          errorMessage = detail.map(d => d.msg || JSON.stringify(d)).join(', ');
        }
      }
      
      setError(errorMessage);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen flex items-center justify-center bg-gradient-to-br from-blue-50 to-teal-50 p-4">
      <div className="bg-white rounded-2xl shadow-2xl p-8 w-full max-w-md fade-in">
        <div className="text-center mb-8">
          <div className="inline-flex items-center justify-center w-16 h-16 bg-medical-blue rounded-full mb-4">
            <svg className="w-8 h-8 text-white" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M19 21V5a2 2 0 00-2-2H7a2 2 0 00-2 2v16m14 0h2m-2 0h-5m-9 0H3m2 0h5M9 7h1m-1 4h1m4-4h1m-1 4h1m-5 10v-5a1 1 0 011-1h2a1 1 0 011 1v5m-4 0h4" />
            </svg>
          </div>
          <h1 className="text-3xl font-bold text-gray-800">MediAI Assistant</h1>
          <p className="text-gray-600 mt-2">Your personal medical AI companion</p>
        </div>

        {/* Tabs */}
        <div className="flex border-b mb-6">
          <button
            type="button"
            className={`flex-1 py-3 font-medium transition-colors ${
              isLogin 
                ? 'text-medical-blue border-b-2 border-medical-blue' 
                : 'text-gray-500 hover:text-gray-700'
            }`}
            onClick={() => setIsLogin(true)}
          >
            Login
          </button>
          <button
            type="button"
            className={`flex-1 py-3 font-medium transition-colors ${
              !isLogin 
                ? 'text-medical-blue border-b-2 border-medical-blue' 
                : 'text-gray-500 hover:text-gray-700'
            }`}
            onClick={() => setIsLogin(false)}
          >
            Register
          </button>
        </div>

        {/* Form */}
        <form onSubmit={handleSubmit}>
          {error && (
            <div className="mb-4 p-3 bg-red-50 border border-red-200 text-red-600 rounded-lg text-sm">
              {error}
            </div>
          )}

          <div className="space-y-4">
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">
                Username
              </label>
              <input
                type="text"
                name="username"
                value={formData.username}
                onChange={handleChange}
                className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-medical-blue focus:border-transparent transition-colors"
                required
                disabled={loading}
                placeholder="Enter username"
              />
            </div>

            {!isLogin && (
              <>
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">
                    Email
                  </label>
                  <input
                    type="email"
                    name="email"
                    value={formData.email}
                    onChange={handleChange}
                    className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-medical-blue focus:border-transparent transition-colors"
                    required
                    disabled={loading}
                    placeholder="Enter email"
                  />
                </div>
                
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">
                    Full Name
                  </label>
                  <input
                    type="text"
                    name="full_name"
                    value={formData.full_name}
                    onChange={handleChange}
                    className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-medical-blue focus:border-transparent transition-colors"
                    placeholder="Optional"
                    disabled={loading}
                  />
                </div>
                
                <div className="flex items-center">
                  <input
                    type="checkbox"
                    name="is_doctor"
                    checked={formData.is_doctor}
                    onChange={handleChange}
                    className="h-4 w-4 text-medical-blue focus:ring-medical-blue border-gray-300 rounded"
                    disabled={loading}
                    id="doctor-checkbox"
                  />
                  <label htmlFor="doctor-checkbox" className="ml-2 block text-sm text-gray-700">
                    I am a healthcare professional
                  </label>
                </div>
              </>
            )}

            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">
                Password
              </label>
              <input
                type="password"
                name="password"
                value={formData.password}
                onChange={handleChange}
                className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-medical-blue focus:border-transparent transition-colors"
                required
                disabled={loading}
                placeholder="Enter password"
              />
            </div>
          </div>

          <button
            type="submit"
            disabled={loading}
            className={`w-full mt-6 bg-medical-blue text-white py-3 rounded-lg font-medium transition-colors hover:bg-blue-700 ${
              loading ? 'opacity-50 cursor-not-allowed' : ''
            }`}
          >
            {loading ? (
              <div className="flex items-center justify-center">
                <div className="spinner mr-2"></div>
                Processing...
              </div>
            ) : isLogin ? (
              'Login'
            ) : (
              'Create Account'
            )}
          </button>
        </form>

        <div className="mt-6 text-center text-sm text-gray-600">
          <p className="mb-2 font-medium">Demo Credentials:</p>
          <div className="bg-gray-100 p-3 rounded-lg">
            <p className="mb-1">
              <span className="font-medium">Username:</span> 
              <code className="ml-2 bg-gray-200 px-2 py-1 rounded text-xs">admin</code>
            </p>
            <p>
              <span className="font-medium">Password:</span> 
              <code className="ml-2 bg-gray-200 px-2 py-1 rounded text-xs">admin123</code>
            </p>
          </div>
        </div>
      </div>
    </div>
  );
}

export default UserAuth;