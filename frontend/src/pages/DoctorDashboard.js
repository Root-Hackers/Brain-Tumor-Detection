import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { toast } from 'sonner';
import { Button } from '../components/ui/button';
import { Input } from '../components/ui/input';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '../components/ui/select';
import { Brain, LogOut, Sun, Moon, Eye, Search, FileText } from 'lucide-react';
import mockDataService from '../lib/supabaseClient';

const DoctorDashboard = ({ user, onLogout, theme, toggleTheme }) => {
  const navigate = useNavigate();
  const [reports, setReports] = useState([]);
  const [filteredReports, setFilteredReports] = useState([]);
  const [loading, setLoading] = useState(true);
  const [searchTerm, setSearchTerm] = useState('');
  const [statusFilter, setStatusFilter] = useState('All');

  useEffect(() => {
    fetchReports();
  }, []);

  useEffect(() => {
    filterReports();
  }, [reports, searchTerm, statusFilter]);

  const fetchReports = async () => {
    try {
      const BACKEND_URL = process.env.REACT_APP_BACKEND_URL || 'http://localhost:8000';
      const response = await fetch(`${BACKEND_URL}/api/reports?doctor_id=${user.id}`);
      const data = await response.json();
      setReports(data);
    } catch (error) {
      console.error('Error fetching reports:', error);
      toast.error('Failed to load reports');
    } finally {
      setLoading(false);
    }
  };

  const filterReports = () => {
    let filtered = [...reports];

    // Search filter
    if (searchTerm) {
      filtered = filtered.filter(report =>
        report.patient_name.toLowerCase().includes(searchTerm.toLowerCase()) ||
        report.patient_id.toLowerCase().includes(searchTerm.toLowerCase())
      );
    }

    // Status filter
    if (statusFilter !== 'All') {
      if (statusFilter === 'Pending Review') {
        filtered = filtered.filter(report => report.status === 'pending');
      } else if (statusFilter === 'Reviewed') {
        filtered = filtered.filter(report => report.status === 'reviewed');
      }
    }

    setFilteredReports(filtered);
  };

  const getStatusBadge = (report) => {
    if (report.status === 'reviewed') {
      const prediction = report.ai_prediction?.classification;
      if (prediction === 'No Tumor Detected') {
        return {
          text: '🟢 Reviewed – No Tumor',
          className: 'bg-green-100 text-green-800 dark:bg-green-900 dark:text-green-200'
        };
      } else {
        const risk = report.ai_prediction?.risk_level;
        if (risk === 'High') {
          return {
            text: '🔴 Tumor Detected – High Risk',
            className: 'bg-red-100 text-red-800 dark:bg-red-900 dark:text-red-200'
          };
        } else {
          return {
            text: '🟠 Tumor Detected – Medium Risk',
            className: 'bg-amber-100 text-amber-800 dark:bg-amber-900 dark:text-amber-200'
          };
        }
      }
    } else {
      return {
        text: '🟡 Pending Review',
        className: 'bg-yellow-100 text-yellow-800 dark:bg-yellow-900 dark:text-yellow-200'
      };
    }
  };

  const formatDate = (dateString) => {
    return new Date(dateString).toLocaleDateString('en-US', {
      year: 'numeric',
      month: 'short',
      day: 'numeric',
      hour: '2-digit',
      minute: '2-digit'
    });
  };

  return (
    <div className="page-container min-h-screen">
      {/* Header */}
      <div className="bg-white dark:bg-gray-800 shadow-sm border-b border-gray-200 dark:border-gray-700">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-4">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-3">
              <div className="bg-gradient-to-br from-blue-900 to-blue-700 p-2 rounded-lg">
                <Brain className="w-6 h-6 text-white" />
              </div>
              <div>
                <h1 className="text-xl font-bold text-gray-900 dark:text-white">
                  NeuroAI Diagnostics
                </h1>
                <p className="text-sm text-gray-600 dark:text-gray-400">
                  Doctor Portal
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
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        <div className="mb-8">
          <h2 className="text-3xl font-bold text-gray-900 dark:text-white mb-2">
            📋 Referred Patient Reports
          </h2>
          <p className="text-gray-600 dark:text-gray-400">
            Review MRI scans and AI-generated diagnostic reports
          </p>
        </div>

        {/* Search and Filter */}
        <div className="bg-white dark:bg-gray-800 rounded-xl shadow-md p-4 mb-6">
          <div className="flex flex-col md:flex-row gap-4">
            <div className="flex-1 relative">
              <Search className="absolute left-3 top-1/2 transform -translate-y-1/2 text-gray-400 w-5 h-5" />
              <Input
                type="text"
                placeholder="Search by patient name or ID..."
                value={searchTerm}
                onChange={(e) => setSearchTerm(e.target.value)}
                className="pl-10"
                data-testid="search-input"
              />
            </div>
            <div className="w-full md:w-64">
              <Select value={statusFilter} onValueChange={setStatusFilter}>
                <SelectTrigger data-testid="status-filter-select">
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="All" data-testid="filter-all">All Reports</SelectItem>
                  <SelectItem value="Pending Review" data-testid="filter-pending">Pending Review</SelectItem>
                  <SelectItem value="Reviewed" data-testid="filter-reviewed">Reviewed</SelectItem>
                </SelectContent>
              </Select>
            </div>
          </div>
        </div>

        {/* Reports List */}
        {loading ? (
          <div className="flex items-center justify-center py-20">
            <div className="text-center">
              <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-900 mx-auto mb-4"></div>
              <p className="text-gray-600 dark:text-gray-400">Loading reports...</p>
            </div>
          </div>
        ) : filteredReports.length === 0 ? (
          <div className="bg-white dark:bg-gray-800 rounded-xl shadow-md p-12 text-center">
            <FileText className="w-16 h-16 text-gray-400 mx-auto mb-4" />
            <h3 className="text-xl font-semibold text-gray-900 dark:text-white mb-2">
              No Reports Found
            </h3>
            <p className="text-gray-600 dark:text-gray-400">
              {searchTerm || statusFilter !== 'All'
                ? 'Try adjusting your search or filter criteria'
                : 'No patient reports have been referred to you yet'}
            </p>
          </div>
        ) : (
          <div className="grid gap-4">
            {filteredReports.map((report) => {
              const statusBadge = getStatusBadge(report);
              return (
                <div
                  key={report.id}
                  className="bg-white dark:bg-gray-800 rounded-xl shadow-md hover:shadow-lg transition-shadow p-6 card-hover"
                  data-testid={`report-card-${report.id}`}
                >
                  <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-4">
                    <div className="flex-1">
                      <div className="flex items-start justify-between mb-3">
                        <div>
                          <h3 className="text-xl font-semibold text-gray-900 dark:text-white mb-1">
                            {report.patient_name}
                          </h3>
                          <p className="text-sm text-gray-600 dark:text-gray-400">
                            ID: {report.patient_id} • Age: {report.age} • Gender: {report.gender}
                          </p>
                        </div>
                      </div>
                      
                      <div className="flex flex-wrap items-center gap-3 mb-2">
                        <span className={`inline-flex items-center px-3 py-1 rounded-full text-sm font-medium ${statusBadge.className}`} data-testid={`status-badge-${report.id}`}>
                          {statusBadge.text}
                        </span>
                        {report.ai_prediction && (
                          <span className="text-sm text-gray-600 dark:text-gray-400">
                            Classification: <strong>{report.ai_prediction.classification}</strong>
                          </span>
                        )}
                      </div>
                      
                      <p className="text-sm text-gray-500 dark:text-gray-400">
                        Submitted: {formatDate(report.created_at)}
                      </p>
                    </div>

                    <Button
                      onClick={() => navigate(`/report/${report.id}`)}
                      className="bg-blue-900 hover:bg-blue-800"
                      data-testid={`view-report-button-${report.id}`}
                    >
                      <Eye className="w-4 h-4 mr-2" />
                      View Full Report
                    </Button>
                  </div>
                </div>
              );
            })}
          </div>
        )}
      </div>
    </div>
  );
};

export default DoctorDashboard;
