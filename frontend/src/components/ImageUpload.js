import React, { useState } from 'react';
import axios from 'axios';

function ImageUpload({ onAnalysis, onTextExtracted }) {
  const [uploading, setUploading] = useState(false);
  const [error, setError] = useState('');
  const [preview, setPreview] = useState('');

  const handleFileSelect = (e) => {
    const file = e.target.files[0];
    if (!file) return;

    // Validate file type
    const validTypes = ['image/jpeg', 'image/png', 'image/gif'];
    if (!validTypes.includes(file.type)) {
      setError('Please upload a valid image (JPEG, PNG, GIF)');
      return;
    }

    // Validate file size (10MB max)
    if (file.size > 10 * 1024 * 1024) {
      setError('Image size must be less than 10MB');
      return;
    }

    // Create preview
    const reader = new FileReader();
    reader.onload = (e) => {
      setPreview(e.target.result);
    };
    reader.readAsDataURL(file);

    // Upload image
    uploadImage(file);
  };

  const uploadImage = async (file) => {
    setUploading(true);
    setError('');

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
        if (onAnalysis) {
          onAnalysis(response.data);
        }
        
        if (onTextExtracted && response.data.extracted_text) {
          onTextExtracted(response.data.extracted_text);
        }
      } else {
        setError(response.data.error || 'Failed to analyze image');
      }
    } catch (err) {
      setError(err.response?.data?.detail || 'Error uploading image');
    } finally {
      setUploading(false);
    }
  };

  const handleDragOver = (e) => {
    e.preventDefault();
    e.stopPropagation();
  };

  const handleDrop = (e) => {
    e.preventDefault();
    e.stopPropagation();
    
    const files = e.dataTransfer.files;
    if (files.length > 0) {
      handleFileSelect({ target: { files } });
    }
  };

  return (
    <div className="image-upload">
      <div
        className={`border-2 border-dashed rounded-lg p-6 text-center transition-colors ${
          uploading ? 'border-blue-300 bg-blue-50' : 'border-gray-300 hover:border-medical-blue hover:bg-gray-50'
        }`}
        onDragOver={handleDragOver}
        onDrop={handleDrop}
      >
        <input
          type="file"
          id="image-upload-input"
          accept="image/*"
          onChange={handleFileSelect}
          className="hidden"
          disabled={uploading}
        />
        
        {preview ? (
          <div className="mb-4">
            <img
              src={preview}
              alt="Preview"
              className="max-h-48 mx-auto rounded"
            />
            <button
              onClick={() => setPreview('')}
              className="mt-2 text-sm text-red-600 hover:text-red-800"
            >
              Remove Image
            </button>
          </div>
        ) : (
          <div className="py-8">
            <svg className="w-12 h-12 text-gray-400 mx-auto mb-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M4 16l4.586-4.586a2 2 0 012.828 0L16 16m-2-2l1.586-1.586a2 2 0 012.828 0L20 14m-6-6h.01M6 20h12a2 2 0 002-2V6a2 2 0 00-2-2H6a2 2 0 00-2 2v12a2 2 0 002 2z" />
            </svg>
            <p className="text-gray-600 mb-2">
              Drag & drop an image here, or click to browse
            </p>
            <p className="text-sm text-gray-500">
              Supports JPEG, PNG, GIF (Max 10MB)
            </p>
          </div>
        )}

        <label
          htmlFor="image-upload-input"
          className={`inline-block px-4 py-2 rounded-lg cursor-pointer transition-colors ${
            uploading
              ? 'bg-gray-300 text-gray-500 cursor-not-allowed'
              : 'bg-medical-blue text-white hover:bg-blue-700'
          }`}
        >
          {uploading ? 'Uploading...' : preview ? 'Upload Another' : 'Choose Image'}
        </label>

        {uploading && (
          <div className="mt-4">
            <div className="spinner mx-auto"></div>
            <p className="text-sm text-gray-600 mt-2">Analyzing image...</p>
          </div>
        )}

        {error && (
          <div className="mt-4 p-3 bg-red-50 border border-red-200 text-red-600 text-sm rounded">
            {error}
          </div>
        )}
      </div>

      <div className="mt-4 text-sm text-gray-600">
        <p className="font-medium mb-1">What can I analyze?</p>
        <ul className="list-disc list-inside space-y-1">
          <li>Prescriptions (extract medication details)</li>
          <li>Medical reports (text extraction)</li>
          <li>Symptom photos (basic analysis)</li>
        </ul>
        <p className="mt-2 text-xs text-gray-500">
          Note: This is for informational purposes only. Always consult a healthcare professional.
        </p>
      </div>
    </div>
  );
}

export default ImageUpload;