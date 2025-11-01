import React, { useState } from 'react';
import { toast } from 'sonner';
import { Button } from '../components/ui/button';
import { Input } from '../components/ui/input';
import { Brain, Sun, Moon, Stethoscope, FlaskConical } from 'lucide-react';
import mockDataService from '../lib/supabaseClient';

const Login = ({ onLogin, theme, toggleTheme }) => {
  const [selectedRole, setSelectedRole] = useState(null);
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [loading, setLoading] = useState(false);

  const handleRoleSelect = (role) => {
    setSelectedRole(role);
    // Pre-fill demo credentials
    if (role === 'lab_technician') {
      setEmail('lab@neuroai.com');
      setPassword('lab123');
    } else if (role === 'doctor') {
      setEmail('dr.patel@neuroai.com');
      setPassword('doctor123');
    }
  };

  const handleLogin = async (e) => {
    e.preventDefault();
    if (!selectedRole) {
      toast.error('Please select a role');
      return;
    }

    setLoading(true);
    try {
      // Try to sign in with mock service
      let { data: { user }, error: authError } = await mockDataService.signInWithPassword({
        email: email,
        password: password,
      });

      if (authError) {
        throw authError;
      }

      // Fetch user's role from the users table using mock service
      const allUsers = mockDataService.getUsers();
      const userData = allUsers.find(u => u.email === email);

      if (!userData) {
        throw new Error('User not found in database');
      }

      if (userData.role !== selectedRole) {
        throw new Error('Invalid role selected for this user');
      }

      // Create a mock token for frontend consistency
      const mockToken = `mock-jwt-${userData.id}`;

      toast.success(`Welcome back, ${userData.name}!`);
      onLogin({
        id: userData.id,
        email: userData.email,
        name: userData.name,
        role: userData.role
      }, mockToken);
    } catch (error) {
      console.error('Login error:', error);
      // More specific error messages
      let errorMessage = 'Login failed. Please check your credentials.';
      if (error.message && error.message.includes('Invalid role')) {
        errorMessage = error.message;
      } else if (error.message && (error.message.includes('does not exist') || error.message.toLowerCase().includes('email') || error.message.toLowerCase().includes('password'))) {
        errorMessage = 'Invalid email or password.';
      } else if (error.message) {
        errorMessage = error.message;
      }
      
      toast.error(errorMessage);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="page-container min-h-screen flex items-center justify-center p-4">
      {/* Theme Toggle */}
      <button
        onClick={toggleTheme}
        className="fixed top-6 right-6 p-3 rounded-full bg-white dark:bg-gray-800 shadow-lg hover:shadow-xl z-50"
        data-testid="theme-toggle-button"
      >
        {theme === 'light' ? (
          <Moon className="w-5 h-5 text-gray-700" />
        ) : (
          <Sun className="w-5 h-5 text-yellow-400" />
        )}
      </button>

      <div className="w-full max-w-md fade-in">
        {/* Logo and Header */}
        <div className="text-center mb-8">
          <div className="flex items-center justify-center mb-4">
            <div className="bg-gradient-to-br from-blue-900 to-teal-600 p-4 rounded-2xl shadow-lg">
              <Brain className="w-12 h-12 text-white" />
            </div>
          </div>
          <h1 className="text-4xl font-bold text-gray-900 dark:text-white mb-2">
            NeuroAI Diagnostics
          </h1>
          <p className="text-gray-600 dark:text-gray-400">
            AI-Powered Brain Tumor Detection Platform
          </p>
        </div>

        {/* Login Card */}
        <div className="bg-white dark:bg-gray-800 rounded-2xl shadow-xl p-8">
          {!selectedRole ? (
            <div className="space-y-4">
              <h2 className="text-2xl font-semibold text-center text-gray-900 dark:text-white mb-6">
                Select Your Role
              </h2>
              
              <Button
                onClick={() => handleRoleSelect('lab_technician')}
                className="w-full h-24 bg-gradient-to-r from-teal-500 to-teal-600 hover:from-teal-600 hover:to-teal-700 text-white text-lg font-semibold rounded-xl shadow-lg"
                data-testid="lab-technician-login-button"
              >
                <FlaskConical className="w-8 h-8 mr-3" />
                Lab Technician Login
              </Button>

              <Button
                onClick={() => handleRoleSelect('doctor')}
                className="w-full h-24 bg-gradient-to-r from-blue-900 to-blue-700 hover:from-blue-800 hover:to-blue-600 text-white text-lg font-semibold rounded-xl shadow-lg"
                data-testid="doctor-login-button"
              >
                <Stethoscope className="w-8 h-8 mr-3" />
                Doctor Login
              </Button>
            </div>
          ) : (
            <form onSubmit={handleLogin} className="space-y-6">
              <div className="text-center mb-6">
                <h2 className="text-2xl font-semibold text-gray-900 dark:text-white">
                  {selectedRole === 'lab_technician' ? 'Lab Technician' : 'Doctor'} Login
                </h2>
              </div>

              <div className="space-y-4">
                <div>
                  <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
                    Email Address
                  </label>
                  <Input
                    type="email"
                    value={email}
                    onChange={(e) => setEmail(e.target.value)}
                    placeholder="Enter your email"
                    required
                    className="w-full"
                    data-testid="email-input"
                  />
                </div>

                <div>
                  <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
                    Password
                  </label>
                  <Input
                    type="password"
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                    placeholder="Enter your password"
                    required
                    className="w-full"
                    data-testid="password-input"
                  />
                </div>
              </div>

              <div className="flex gap-3">
                <Button
                  type="button"
                  onClick={() => setSelectedRole(null)}
                  variant="outline"
                  className="flex-1"
                  data-testid="back-button"
                >
                  Back
                </Button>
                <Button
                  type="submit"
                  disabled={loading}
                  className={`flex-1 ${selectedRole === 'lab_technician' ? 'bg-teal-600 hover:bg-teal-700' : 'bg-blue-900 hover:bg-blue-800'}`}
                  data-testid="login-submit-button"
                >
                  {loading ? 'Logging in...' : 'Login'}
                </Button>
              </div>

              <div className="mt-4 p-4 bg-blue-50 dark:bg-gray-700 rounded-lg">
                <p className="text-xs text-gray-600 dark:text-gray-400 text-center">
                  <strong>Demo Credentials:</strong><br />
                  {selectedRole === 'lab_technician' ? (
                    <>
                      lab@neuroai.com / lab123
                    </>
                  ) : (
                    <>
                      dr.patel@neuroai.com / doctor123<br />
                      dr.smith@neuroai.com / doctor123<br />
                      dr.kumar@neuroai.com / doctor123
                    </>
                  )}
                </p>
              </div>
            </form>
          )}
        </div>

        <p className="text-center text-sm text-gray-500 dark:text-gray-400 mt-6">
          AI-assisted diagnostic tool for medical professionals
        </p>
      </div>
    </div>
  );
};

export default Login;
