import React, { useState, useEffect } from 'react';
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import Login from './pages/Login';
import LabTechnicianDashboard from './pages/LabTechnicianDashboard';
import DoctorDashboard from './pages/DoctorDashboard';
import ReportDetail from './pages/ReportDetail';
import { Toaster } from './components/ui/sonner';
import './App.css';

function App() {
  const [user, setUser] = useState(null);
  const [theme, setTheme] = useState('light');

  useEffect(() => {
    // Check for saved user in localStorage
    const savedUser = localStorage.getItem('neuroai_user');
    const savedToken = localStorage.getItem('neuroai_token');
    if (savedUser && savedToken) {
      const user = JSON.parse(savedUser);
      user.token = savedToken;
      setUser(user);
    }

    // Check for saved theme
    const savedTheme = localStorage.getItem('neuroai_theme') || 'light';
    setTheme(savedTheme);
    document.documentElement.classList.toggle('dark', savedTheme === 'dark');
  }, []);

  const handleLogin = (userData, token) => {
    setUser(userData);
    localStorage.setItem('neuroai_user', JSON.stringify(userData));
    localStorage.setItem('neuroai_token', token);
  };

  const handleLogout = () => {
    setUser(null);
    localStorage.removeItem('neuroai_user');
    localStorage.removeItem('neuroai_token');
  };

  const toggleTheme = () => {
    const newTheme = theme === 'light' ? 'dark' : 'light';
    setTheme(newTheme);
    localStorage.setItem('neuroai_theme', newTheme);
    document.documentElement.classList.toggle('dark', newTheme === 'dark');
  };

  return (
    <div className="App">
      <BrowserRouter>
        <Routes>
          <Route 
            path="/" 
            element={
              user ? 
                (user.role === 'lab_technician' ? 
                  <Navigate to="/lab" /> : 
                  <Navigate to="/doctor" />
                ) : 
                <Login onLogin={handleLogin} theme={theme} toggleTheme={toggleTheme} />
            } 
          />
          <Route 
            path="/lab" 
            element={
              user && user.role === 'lab_technician' ? 
                <LabTechnicianDashboard user={user} onLogout={handleLogout} theme={theme} toggleTheme={toggleTheme} /> : 
                <Navigate to="/" />
            } 
          />
          <Route 
            path="/doctor" 
            element={
              user && user.role === 'doctor' ? 
                <DoctorDashboard user={user} onLogout={handleLogout} theme={theme} toggleTheme={toggleTheme} /> : 
                <Navigate to="/" />
            } 
          />
          <Route 
            path="/report/:reportId" 
            element={
              user && user.role === 'doctor' ? 
                <ReportDetail user={user} onLogout={handleLogout} theme={theme} toggleTheme={toggleTheme} /> : 
                <Navigate to="/" />
            } 
          />
        </Routes>
      </BrowserRouter>
      <Toaster position="top-right" richColors />
    </div>
  );
}

export default App;
