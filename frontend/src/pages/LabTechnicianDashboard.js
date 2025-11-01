import React, { useState, useEffect } from 'react';
import { toast } from 'sonner';
import { Button } from '../components/ui/button';
import { Input } from '../components/ui/input';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '../components/ui/select';
import { Brain, Upload, LogOut, Sun, Moon, Loader2 } from 'lucide-react';

const LabTechnicianDashboard = ({ user, onLogout, theme, toggleTheme }) => {
  const [doctors, setDoctors] = useState([]);
  const [formData, setFormData] = useState({
    patient_name: '',
    age: '',
    gender: '',
    referring_doctor_id: ''
  });
  const [mriFile, setMriFile] = useState(null);
  const [mriPreview, setMriPreview] = useState(null);
  const [loading, setLoading] = useState(false);
  const [patientId, setPatientId] = useState('');

  useEffect(() => {
    fetchDoctors();
    generatePatientId();
  }, []);

  const generatePatientId = () => {
    const year = new Date().getFullYear();
    const random = Math.floor(Math.random() * 900) + 100;
    setPatientId(`PT-${year}-${random}`);
  };

  const fetchDoctors = async () => {
    try {
      const BACKEND_URL = process.env.REACT_APP_BACKEND_URL || 'http://localhost:8000';
      const response = await fetch(`${BACKEND_URL}/api/doctors`);
      
      if (!response.ok) {
        throw new Error('Failed to fetch doctors');
      }
      
      const data = await response.json();
      setDoctors(data);
    } catch (error) {
      console.error('Error fetching doctors:', error);
      toast.error('Failed to load doctors list');
    }
  };

  const handleFileChange = (e) => {
    const file = e.target.files[0];
    if (file) {
      if (!file.type.startsWith('image/')) {
        toast.error('Please select an image file');
        return;
      }
      
      // Check file size (max 10MB)
      if (file.size > 10 * 1024 * 1024) {
        toast.error('File size must be less than 10MB');
        return;
      }
      
      setMriFile(file);
      
      // Create preview
      const reader = new FileReader();
      reader.onloadend = () => {
        setMriPreview(reader.result);
      };
      reader.readAsDataURL(file);
    }
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    
    // Validation
    if (!mriFile) {
      toast.error('Please upload an MRI scan');
      return;
    }

    if (!formData.referring_doctor_id) {
      toast.error('Please select a referring doctor');
      return;
    }

    if (!formData.patient_name.trim()) {
      toast.error('Please enter patient name');
      return;
    }

    setLoading(true);
    try {
      // Convert image to base64
      const imageBuffer = await new Promise((resolve, reject) => {
        const reader = new FileReader();
        reader.onload = () => resolve(reader.result);
        reader.onerror = () => reject(new Error('Failed to read image file'));
        reader.readAsDataURL(mriFile);
      });

      // Get the referring doctor's name
      const referringDoctor = doctors.find(d => d.id === formData.referring_doctor_id);
      if (!referringDoctor) {
        throw new Error('Selected doctor not found');
      }

      // Submit the report to backend (WITHOUT AI prediction - doctor will run it manually)
      const BACKEND_URL = process.env.REACT_APP_BACKEND_URL || 'http://localhost:8000';
      const response = await fetch(`${BACKEND_URL}/api/reports`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          patient_name: formData.patient_name,
          age: parseInt(formData.age),
          gender: formData.gender,
          referring_doctor_id: formData.referring_doctor_id,
          mri_image: imageBuffer
        })
      });

      if (!response.ok) {
        const errorData = await response.json().catch(() => ({}));
        const errorMessage = errorData.detail || errorData.message || `Server error: ${response.status}`;
        throw new Error(errorMessage);
      }

      const responseData = await response.json();
      console.log('Report created successfully:', responseData);

      toast.success(`✅ Report successfully sent to ${referringDoctor.name}!`, {
        description: 'Doctor can now review and run AI analysis'
      });
      
      // Reset form
      setFormData({
        patient_name: '',
        age: '',
        gender: '',
        referring_doctor_id: ''
      });
      setMriFile(null);
      setMriPreview(null);
      generatePatientId();
      
      // Reset file input
      const fileInput = document.querySelector('input[type="file"]');
      if (fileInput) fileInput.value = '';
      
    } catch (error) {
      console.error('Error submitting report:', error);
      toast.error(error.message || 'Failed to submit report');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="page-container min-h-screen">
      {/* Header */}
      <div className="bg-white dark:bg-gray-800 shadow-sm border-b border-gray-200 dark:border-gray-700">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-4">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-3">
              <div className="bg-gradient-to-br from-teal-500 to-teal-600 p-2 rounded-lg">
                <Brain className="w-6 h-6 text-white" />
              </div>
              <div>
                <h1 className="text-xl font-bold text-gray-900 dark:text-white">
                  NeuroAI Diagnostics
                </h1>
                <p className="text-sm text-gray-600 dark:text-gray-400">
                  Lab Technician Portal
                </p>
              </div>
            </div>
            <div className="flex items-center gap-3">
              <span className="text-sm text-gray-700 dark:text-gray-300 font-medium">
                {user.name}
              </span>
              <button
                onClick={toggleTheme}
                className="p-2 rounded-lg bg-gray-100 dark:bg-gray-700 hover:bg-gray-200 dark:hover:bg-gray-600"
                data-testid="theme-toggle-button"
              >
                {theme === 'light' ? <Moon className="w-5 h-5" /> : <Sun className="w-5 h-5" />}
              </button>
              <Button
                onClick={onLogout}
                variant="outline"
                size="sm"
                data-testid="logout-button"
              >
                <LogOut className="w-4 h-4 mr-2" />
                Logout
              </Button>
            </div>
          </div>
        </div>
      </div>

      {/* Main Content */}
      <div className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        <div className="bg-white dark:bg-gray-800 rounded-2xl shadow-xl p-8">
          <div className="mb-8">
            <h2 className="text-3xl font-bold text-gray-900 dark:text-white mb-2">
              ➕ New Patient MRI Submission
            </h2>
            <p className="text-gray-600 dark:text-gray-400">
              Upload patient MRI scan and submit to referring doctor for AI analysis
            </p>
          </div>

          <form onSubmit={handleSubmit} className="space-y-6">
            {/* Patient ID (Read-only) */}
            <div>
              <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
                Patient ID
              </label>
              <Input
                type="text"
                value={patientId}
                readOnly
                className="bg-gray-50 dark:bg-gray-700"
                data-testid="patient-id-input"
              />
            </div>

            {/* Patient Name */}
            <div>
              <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
                Patient Name *
              </label>
              <Input
                type="text"
                value={formData.patient_name}
                onChange={(e) => setFormData({ ...formData, patient_name: e.target.value })}
                placeholder="Enter patient full name"
                required
                data-testid="patient-name-input"
              />
            </div>

            {/* Age and Gender */}
            <div className="grid grid-cols-2 gap-4">
              <div>
                <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
                  Age *
                </label>
                <Input
                  type="number"
                  value={formData.age}
                  onChange={(e) => setFormData({ ...formData, age: e.target.value })}
                  placeholder="Age"
                  min="1"
                  max="120"
                  required
                  data-testid="patient-age-input"
                />
              </div>
              <div>
                <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
                  Gender *
                </label>
                <Select
                  value={formData.gender}
                  onValueChange={(value) => setFormData({ ...formData, gender: value })}
                  required
                >
                  <SelectTrigger data-testid="gender-select">
                    <SelectValue placeholder="Select gender" />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="Male" data-testid="gender-male">Male</SelectItem>
                    <SelectItem value="Female" data-testid="gender-female">Female</SelectItem>
                    <SelectItem value="Other" data-testid="gender-other">Other</SelectItem>
                  </SelectContent>
                </Select>
              </div>
            </div>

            {/* Referring Doctor */}
            <div>
              <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
                Referring Doctor *
              </label>
              <Select
                value={formData.referring_doctor_id}
                onValueChange={(value) => setFormData({ ...formData, referring_doctor_id: value })}
                required
              >
                <SelectTrigger data-testid="doctor-select">
                  <SelectValue placeholder="Select referring doctor" />
                </SelectTrigger>
                <SelectContent>
                  {doctors.map((doctor) => (
                    <SelectItem key={doctor.id} value={doctor.id} data-testid={`doctor-option-${doctor.id}`}>
                      {doctor.name}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>

            {/* MRI Upload */}
            <div>
              <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
                MRI Scan Upload *
              </label>
              <div className="mt-2">
                {mriPreview ? (
                  <div className="relative">
                    <img
                      src={mriPreview}
                      alt="MRI Preview"
                      className="w-full h-64 object-cover rounded-lg"
                      data-testid="mri-preview-image"
                    />
                    <Button
                      type="button"
                      onClick={() => {
                        setMriFile(null);
                        setMriPreview(null);
                      }}
                      variant="destructive"
                      size="sm"
                      className="absolute top-2 right-2"
                      data-testid="remove-mri-button"
                    >
                      Remove
                    </Button>
                  </div>
                ) : (
                  <label className="flex flex-col items-center justify-center w-full h-64 border-2 border-dashed border-gray-300 dark:border-gray-600 rounded-lg cursor-pointer hover:border-teal-500 dark:hover:border-teal-500 transition-colors">
                    <div className="flex flex-col items-center justify-center pt-5 pb-6">
                      <Upload className="w-12 h-12 text-gray-400 mb-3" />
                      <p className="mb-2 text-sm text-gray-600 dark:text-gray-400">
                        <span className="font-semibold">Click to upload</span> or drag and drop
                      </p>
                      <p className="text-xs text-gray-500 dark:text-gray-400">
                        JPG, PNG (MAX. 10MB)
                      </p>
                    </div>
                    <input
                      type="file"
                      className="hidden"
                      accept="image/*"
                      onChange={handleFileChange}
                      data-testid="mri-upload-input"
                    />
                  </label>
                )}
              </div>
            </div>

            {/* Info Box */}
            <div className="bg-blue-50 dark:bg-blue-900/20 border border-blue-200 dark:border-blue-800 rounded-lg p-4">
              <p className="text-sm text-blue-800 dark:text-blue-200">
                ℹ️ <strong>Note:</strong> After submission, the referring doctor will review the MRI scan and run AI analysis when ready.
              </p>
            </div>

            {/* Submit Button */}
            <Button
              type="submit"
              disabled={loading}
              className="w-full h-12 bg-gradient-to-r from-teal-500 to-teal-600 hover:from-teal-600 hover:to-teal-700 text-white text-lg font-semibold"
              data-testid="submit-report-button"
            >
              {loading ? (
                <>
                  <Loader2 className="w-5 h-5 mr-2 animate-spin" />
                  Submitting Report...
                </>
              ) : (
                <>
                  📤 Submit to Doctor
                </>
              )}
            </Button>
          </form>
        </div>
      </div>
    </div>
  );
};

export default LabTechnicianDashboard;