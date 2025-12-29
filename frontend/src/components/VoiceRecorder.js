import React, { useState } from 'react';
import axios from 'axios';

function VoiceRecorder({ onTranscript }) {
  const [isRecording, setIsRecording] = useState(false);
  const [error, setError] = useState('');
  const [audioURL, setAudioURL] = useState('');

  const startRecording = async () => {
    try {
      // Check if browser supports voice recording
      if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
        throw new Error('Voice recording not supported in this browser');
      }

      setIsRecording(true);
      setError('');

      // For actual implementation, you would use Web Audio API
      // This is a simplified version that uses the backend API
      const response = await axios.post('/api/voice/speech-to-text');
      
      if (response.data.success) {
        onTranscript(response.data.text);
      } else {
        setError(response.data.text || 'Could not recognize speech');
      }
    } catch (err) {
      setError(err.message || 'Error starting recording');
    } finally {
      setIsRecording(false);
    }
  };

  const stopRecording = () => {
    setIsRecording(false);
    // In a real implementation, you would stop the recording here
  };

  return (
    <div className="voice-recorder">
      <button
        onClick={isRecording ? stopRecording : startRecording}
        className={`flex items-center justify-center w-12 h-12 rounded-full ${
          isRecording
            ? 'bg-red-500 hover:bg-red-600'
            : 'bg-medical-blue hover:bg-blue-700'
        } text-white transition-colors`}
        title={isRecording ? 'Stop Recording' : 'Start Recording'}
      >
        {isRecording ? (
          <svg className="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M9 10a1 1 0 011-1h4a1 1 0 011 1v4a1 1 0 01-1 1h-4a1 1 0 01-1-1v-4z" />
          </svg>
        ) : (
          <svg className="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M19 11a7 7 0 01-7 7m0 0a7 7 0 01-7-7m7 7v4m0 0H8m4 0h4m-4-8a3 3 0 01-3-3V5a3 3 0 116 0v6a3 3 0 01-3 3z" />
          </svg>
        )}
      </button>

      {isRecording && (
        <div className="mt-2 text-center">
          <div className="inline-flex items-center">
            <div className="w-2 h-2 bg-red-500 rounded-full animate-pulse mr-2"></div>
            <span className="text-sm text-gray-600">Listening...</span>
          </div>
        </div>
      )}

      {error && (
        <div className="mt-2 p-2 bg-red-50 border border-red-200 text-red-600 text-sm rounded">
          {error}
        </div>
      )}

      {audioURL && (
        <div className="mt-2">
          <audio src={audioURL} controls className="w-full" />
        </div>
      )}
    </div>
  );
}

export default VoiceRecorder;