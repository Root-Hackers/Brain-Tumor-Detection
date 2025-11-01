import React, { useState, useEffect, useRef } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { toast } from 'sonner';
import { Button } from '../components/ui/button';
import { Progress } from '../components/ui/progress';
import { Brain, LogOut, Sun, Moon, ArrowLeft, Download, Eye, EyeOff, Sparkles } from 'lucide-react';
import html2canvas from 'html2canvas';
import jsPDF from 'jspdf';

const ReportDetail = ({ user, onLogout, theme, toggleTheme }) => {
  const { reportId } = useParams();
  const navigate = useNavigate();
  const [report, setReport] = useState(null);
  const [loading, setLoading] = useState(true);
  const [showOverlay, setShowOverlay] = useState(false);
  const [generatingPdf, setGeneratingPdf] = useState(false);
  const [runningAI, setRunningAI] = useState(false);
  const pdfRef = useRef(null);

  useEffect(() => {
    fetchReport();
  }, [reportId]);

  const fetchReport = async () => {
    try {
      const BACKEND_URL = process.env.REACT_APP_BACKEND_URL || 'http://localhost:8000';
      const response = await fetch(`${BACKEND_URL}/api/reports/${reportId}`);
      
      if (!response.ok) {
        throw new Error('Report not found');
      }
      
      const reportData = await response.json();
      
      if (!reportData || reportData.referring_doctor_id !== user.id) {
        throw new Error('Report not found');
      }
      
      setReport(reportData);
      
      // Mark as reviewed if pending
      if (reportData.status === 'pending') {
        await markAsReviewed(reportId);
      }
    } catch (error) {
      console.error('Error fetching report:', error);
      toast.error('Failed to load report');
      navigate('/doctor');
    } finally {
      setLoading(false);
    }
  };
  
  // Function to run AI prediction on the image
  const runAIPrediction = async () => {
    if (!report || !report.mri_image) {
      toast.error('No MRI image available');
      return;
    }

    setRunningAI(true);
    toast.info('Running AI analysis... This may take a few moments');

    try {
      const BACKEND_URL = process.env.REACT_APP_BACKEND_URL || 'http://localhost:8000';
      
      // Step 1: Get AI prediction
      console.log('Requesting AI prediction...');
      const predictionResponse = await fetch(`${BACKEND_URL}/api/predict`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({ mri_image: report.mri_image })
      });

      if (!predictionResponse.ok) {
        const errorText = await predictionResponse.text();
        console.error('Prediction error:', errorText);
        let errorData;
        try {
          errorData = JSON.parse(errorText);
        } catch (e) {
          throw new Error(`AI prediction failed: ${predictionResponse.status}`);
        }
        throw new Error(errorData.detail || 'AI prediction failed');
      }

      const aiPrediction = await predictionResponse.json();
      console.log('AI Prediction received:', aiPrediction);
      
      // Step 2: Update the report with the AI prediction
      console.log('Updating report with prediction...');
      const updateResponse = await fetch(`${BACKEND_URL}/api/reports/${reportId}/ai_prediction`, {
        method: 'PUT',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify(aiPrediction)
      });

      if (!updateResponse.ok) {
        const errorText = await updateResponse.text();
        console.error('Update error:', errorText);
        throw new Error('Failed to save AI prediction to report');
      }

      const updateResult = await updateResponse.json();
      console.log('Update result:', updateResult);
      
      // Step 3: Update local state
      setReport({ ...report, ai_prediction: aiPrediction });
      
      toast.success('AI analysis completed successfully!', {
        description: `Detected: ${aiPrediction.classification} (${aiPrediction.confidence}% confidence)`
      });
    } catch (error) {
      console.error('AI prediction error:', error);
      toast.error(error.message || 'Failed to perform AI analysis');
    } finally {
      setRunningAI(false);
    }
  };

  const markAsReviewed = async (reportId) => {
    try {
      const BACKEND_URL = process.env.REACT_APP_BACKEND_URL || 'http://localhost:8000';
      await fetch(`${BACKEND_URL}/api/reports/${reportId}/review`, {
        method: 'PUT',
      });
    } catch (error) {
      console.error('Error marking report as reviewed:', error);
    }
  };

  const generatePDF = async () => {
    if (!report.ai_prediction) {
      toast.error('Please run AI analysis before generating PDF');
      return;
    }

    setGeneratingPdf(true);
    toast.info('Generating PDF report...');

    try {
      const element = pdfRef.current;
      
      if (!element) {
        throw new Error('PDF template not found');
      }

      // Configure html2canvas
      const canvas = await html2canvas(element, {
        scale: 2,
        backgroundColor: '#ffffff',
        logging: false,
        useCORS: true,
        allowTaint: false,
        imageTimeout: 15000,
      });

      const imgData = canvas.toDataURL('image/png');
      const pdf = new jsPDF('p', 'mm', 'a4');
      const pdfWidth = pdf.internal.pageSize.getWidth();
      const pdfHeight = (canvas.height * pdfWidth) / canvas.width;

      // Handle multi-page if needed
      let heightLeft = pdfHeight;
      let position = 0;

      pdf.addImage(imgData, 'PNG', 0, position, pdfWidth, pdfHeight);
      heightLeft -= pdf.internal.pageSize.getHeight();

      while (heightLeft > 0) {
        position = heightLeft - pdfHeight;
        pdf.addPage();
        pdf.addImage(imgData, 'PNG', 0, position, pdfWidth, pdfHeight);
        heightLeft -= pdf.internal.pageSize.getHeight();
      }

      pdf.save(`NeuroAI_Report_${report.patient_id}.pdf`);
      
      toast.success('PDF report downloaded successfully!');
    } catch (error) {
      console.error('PDF Generation Error:', error);
      toast.error('Failed to generate PDF: ' + error.message);
    } finally {
      setGeneratingPdf(false);
    }
  };

  const getRiskBadge = (riskLevel) => {
    switch (riskLevel) {
      case 'High':
        return 'bg-red-100 text-red-800 dark:bg-red-900 dark:text-red-200';
      case 'Medium':
        return 'bg-amber-100 text-amber-800 dark:bg-amber-900 dark:text-amber-200';
      case 'Low':
        return 'bg-green-100 text-green-800 dark:bg-green-900 dark:text-green-200';
      default:
        return 'bg-gray-100 text-gray-800 dark:bg-gray-900 dark:text-gray-200';
    }
  };

  const formatDate = (dateString) => {
    return new Date(dateString).toLocaleDateString('en-US', {
      year: 'numeric',
      month: 'long',
      day: 'numeric',
      hour: '2-digit',
      minute: '2-digit'
    });
  };

  if (loading) {
    return (
      <div className="page-container min-h-screen flex items-center justify-center">
        <div className="text-center">
          <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-900 mx-auto mb-4"></div>
          <p className="text-gray-600 dark:text-gray-400">Loading report...</p>
        </div>
      </div>
    );
  }

  if (!report) return null;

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
                  MRI Report Analysis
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
        {/* Action Buttons */}
        <div className="flex items-center justify-between mb-6">
          <Button
            onClick={() => navigate('/doctor')}
            variant="outline"
            data-testid="back-to-patients-button"
          >
            <ArrowLeft className="w-4 h-4 mr-2" />
            Back to Patients
          </Button>
          <div className="flex gap-3">
            {!report.ai_prediction && (
              <Button
                onClick={runAIPrediction}
                disabled={runningAI}
                className="bg-purple-600 hover:bg-purple-700"
                data-testid="run-ai-analysis-button"
              >
                <Sparkles className="w-4 h-4 mr-2" />
                {runningAI ? 'Running AI Analysis...' : 'Run AI Analysis'}
              </Button>
            )}
            {report.ai_prediction && (
              <Button
                onClick={generatePDF}
                disabled={generatingPdf}
                className="bg-teal-600 hover:bg-teal-700"
                data-testid="generate-pdf-button"
              >
                <Download className="w-4 h-4 mr-2" />
                {generatingPdf ? 'Generating PDF...' : 'Generate PDF Report'}
              </Button>
            )}
          </div>
        </div>

        {/* Report Content */}
        <div className="grid lg:grid-cols-2 gap-6">
          {/* Left Column - Visual Analysis */}
          <div className="space-y-6">
            <div className="bg-white dark:bg-gray-800 rounded-xl shadow-lg p-6">
              <h3 className="text-xl font-semibold text-gray-900 dark:text-white mb-4">
                MRI Scan Analysis
              </h3>
              
              <div className="relative mri-container mb-4">
                <img
                  src={report.mri_image}
                  alt="MRI Scan"
                  className="w-full rounded-lg"
                  data-testid="mri-scan-image"
                />
                {showOverlay && report.ai_prediction && report.ai_prediction.predicted_class !== 'notumor' && (
                  <div className="mri-overlay" data-testid="mri-overlay"></div>
                )}
              </div>

              {report.ai_prediction && report.ai_prediction.predicted_class !== 'notumor' && (
                <Button
                  onClick={() => setShowOverlay(!showOverlay)}
                  variant="outline"
                  className="w-full"
                  data-testid="toggle-overlay-button"
                >
                  {showOverlay ? (
                    <>
                      <EyeOff className="w-4 h-4 mr-2" />
                      Hide AI Overlay
                    </>
                  ) : (
                    <>
                      <Eye className="w-4 h-4 mr-2" />
                      Show AI-Enhanced Overlay
                    </>
                  )}
                </Button>
              )}
            </div>
          </div>

          {/* Right Column - Clinical Report */}
          <div className="space-y-6">
            {/* Patient Information */}
            <div className="bg-white dark:bg-gray-800 rounded-xl shadow-lg p-6">
              <h3 className="text-xl font-semibold text-gray-900 dark:text-white mb-4">
                Patient Information
              </h3>
              <div className="space-y-3">
                <div className="flex justify-between">
                  <span className="text-gray-600 dark:text-gray-400">Name:</span>
                  <span className="font-medium text-gray-900 dark:text-white" data-testid="patient-name">
                    {report.patient_name}
                  </span>
                </div>
                <div className="flex justify-between">
                  <span className="text-gray-600 dark:text-gray-400">Patient ID:</span>
                  <span className="font-medium text-gray-900 dark:text-white" data-testid="patient-id">
                    {report.patient_id}
                  </span>
                </div>
                <div className="flex justify-between">
                  <span className="text-gray-600 dark:text-gray-400">Age:</span>
                  <span className="font-medium text-gray-900 dark:text-white">{report.age}</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-gray-600 dark:text-gray-400">Gender:</span>
                  <span className="font-medium text-gray-900 dark:text-white">{report.gender}</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-gray-600 dark:text-gray-400">Referred by:</span>
                  <span className="font-medium text-gray-900 dark:text-white">
                    {report.referring_doctor_name}
                  </span>
                </div>
                <div className="flex justify-between">
                  <span className="text-gray-600 dark:text-gray-400">Submitted:</span>
                  <span className="font-medium text-gray-900 dark:text-white">
                    {formatDate(report.created_at)}
                  </span>
                </div>
              </div>
            </div>

            {/* AI Diagnostic Summary */}
            {!report.ai_prediction ? (
              <div className="bg-white dark:bg-gray-800 rounded-xl shadow-lg p-6">
                <div className="text-center py-8">
                  <Sparkles className="w-16 h-16 mx-auto mb-4 text-purple-600" />
                  <h3 className="text-xl font-semibold text-gray-900 dark:text-white mb-2">
                    AI Analysis Not Yet Performed
                  </h3>
                  <p className="text-gray-600 dark:text-gray-400 mb-6">
                    Click the "Run AI Analysis" button above to generate diagnostic predictions
                  </p>
                </div>
              </div>
            ) : (
              <div className="bg-white dark:bg-gray-800 rounded-xl shadow-lg p-6">
                <h3 className="text-xl font-semibold text-gray-900 dark:text-white mb-4">
                  AI Diagnostic Summary
                </h3>
                
                {/* Classification */}
                <div className="mb-6">
                  <label className="block text-sm font-medium text-gray-600 dark:text-gray-400 mb-2">
                    Classification
                  </label>
                  <div className="inline-flex items-center px-4 py-2 bg-blue-100 dark:bg-blue-900 text-blue-900 dark:text-blue-100 rounded-lg text-lg font-bold" data-testid="classification-result">
                    {report.ai_prediction.classification}
                  </div>
                </div>

                {/* Confidence */}
                <div className="mb-6">
                  <div className="flex justify-between items-center mb-2">
                    <label className="text-sm font-medium text-gray-600 dark:text-gray-400">
                      AI Confidence Level
                    </label>
                    <span className="text-2xl font-bold text-gray-900 dark:text-white" data-testid="confidence-score">
                      {report.ai_prediction.confidence}%
                    </span>
                  </div>
                  <Progress value={report.ai_prediction.confidence} className="h-3" />
                </div>

                {/* Tumor Size */}
                {report.ai_prediction.tumor_size > 0 && (
                  <div className="mb-6">
                    <label className="block text-sm font-medium text-gray-600 dark:text-gray-400 mb-2">
                      Estimated Tumor Size
                    </label>
                    <div className="text-xl font-semibold text-gray-900 dark:text-white" data-testid="tumor-size">
                      {report.ai_prediction.tumor_size} cm³
                    </div>
                  </div>
                )}

                {/* Risk Level */}
                <div className="mb-6">
                  <label className="block text-sm font-medium text-gray-600 dark:text-gray-400 mb-2">
                    Risk Level
                  </label>
                  <span className={`inline-flex items-center px-4 py-2 rounded-lg text-lg font-bold ${getRiskBadge(report.ai_prediction.risk_level)}`} data-testid="risk-level">
                    {report.ai_prediction.risk_level === 'High' && '🔴'}
                    {report.ai_prediction.risk_level === 'Medium' && '🟠'}
                    {report.ai_prediction.risk_level === 'Low' && '🟢'}
                    {' '}{report.ai_prediction.risk_level}
                  </span>
                </div>

                {/* Clinical Note */}
                <div>
                  <label className="block text-sm font-medium text-gray-600 dark:text-gray-400 mb-2">
                    AI-Generated Clinical Note
                  </label>
                  <div className="bg-gray-50 dark:bg-gray-700 rounded-lg p-4 text-gray-800 dark:text-gray-200 leading-relaxed" data-testid="clinical-note">
                    {Array.isArray(report.ai_prediction.clinical_note) ? (
                      <ul className="space-y-2">
                        {report.ai_prediction.clinical_note.map((note, index) => (
                          <li key={index} className="flex items-start">
                            <span className="mr-2">•</span>
                            <span>{note}</span>
                          </li>
                        ))}
                      </ul>
                    ) : (
                      <p>{report.ai_prediction.clinical_note}</p>
                    )}
                  </div>
                </div>
              </div>
            )}
          </div>
        </div>

        {/* PDF Template (hidden) - FIXED VERSION */}
        <div style={{ position: 'fixed', left: '-9999px', top: '0', width: '210mm' }}>
          <div ref={pdfRef} style={{ 
            width: '210mm', 
            minHeight: '297mm',
            backgroundColor: '#ffffff',
            padding: '48px',
            fontFamily: 'Arial, sans-serif'
          }}>
            {/* PDF Header */}
            <div style={{ 
              textAlign: 'center', 
              borderBottom: '2px solid #d1d5db', 
              paddingBottom: '24px', 
              marginBottom: '24px' 
            }}>
              <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'center', marginBottom: '12px' }}>
                <span style={{ fontSize: '40px', marginRight: '8px' }}>🧠</span>
                <h1 style={{ fontSize: '28px', fontWeight: 'bold', color: '#1e3a8a', margin: 0 }}>
                  NeuroAI Diagnostics
                </h1>
              </div>
              <h2 style={{ fontSize: '20px', fontWeight: '600', color: '#374151', margin: '8px 0' }}>
                AI-ASSISTED RADIOLOGY REPORT
              </h2>
              <p style={{ fontSize: '12px', color: '#6b7280', marginTop: '8px' }}>
                Generated on {formatDate(new Date().toISOString())}
              </p>
            </div>

            {/* Patient Details */}
            <div style={{ marginBottom: '24px' }}>
              <h3 style={{ 
                fontSize: '16px', 
                fontWeight: 'bold', 
                color: '#1f2937', 
                marginBottom: '12px', 
                borderBottom: '1px solid #d1d5db', 
                paddingBottom: '8px' 
              }}>
                PATIENT DETAILS
              </h3>
              <table style={{ width: '100%', fontSize: '13px', color: '#1f2937', borderCollapse: 'collapse' }}>
                <tbody>
                  <tr>
                    <td style={{ padding: '6px 0', width: '50%' }}>
                      <strong>Name:</strong> {report.patient_name}
                    </td>
                    <td style={{ padding: '6px 0', width: '50%' }}>
                      <strong>Patient ID:</strong> {report.patient_id}
                    </td>
                  </tr>
                  <tr>
                    <td style={{ padding: '6px 0' }}>
                      <strong>Age:</strong> {report.age} years
                    </td>
                    <td style={{ padding: '6px 0' }}>
                      <strong>Gender:</strong> {report.gender}
                    </td>
                  </tr>
                  <tr>
                    <td colSpan="2" style={{ padding: '6px 0' }}>
                      <strong>Referring Physician:</strong> {report.referring_doctor_name}
                    </td>
                  </tr>
                  <tr>
                    <td colSpan="2" style={{ padding: '6px 0' }}>
                      <strong>Report Date:</strong> {formatDate(report.created_at)}
                    </td>
                  </tr>
                </tbody>
              </table>
            </div>

            {/* MRI Scan */}
            <div style={{ marginBottom: '24px' }}>
              <h3 style={{ 
                fontSize: '16px', 
                fontWeight: 'bold', 
                color: '#1f2937', 
                marginBottom: '12px', 
                borderBottom: '1px solid #d1d5db', 
                paddingBottom: '8px' 
              }}>
                MRI SCAN
              </h3>
              <div style={{ display: 'flex', justifyContent: 'center' }}>
                <img
                  src={report.mri_image}
                  alt="MRI Scan"
                  style={{ 
                    maxWidth: '400px',
                    maxHeight: '300px',
                    border: '2px solid #d1d5db',
                    borderRadius: '8px',
                    objectFit: 'contain'
                  }}
                />
              </div>
            </div>

            {report.ai_prediction && (
              <>
                {/* AI Findings */}
                <div style={{ marginBottom: '24px' }}>
                  <h3 style={{ 
                    fontSize: '16px', 
                    fontWeight: 'bold', 
                    color: '#1f2937', 
                    marginBottom: '12px', 
                    borderBottom: '1px solid #d1d5db', 
                    paddingBottom: '8px' 
                  }}>
                    AI FINDINGS
                  </h3>
                  <table style={{ width: '100%', fontSize: '13px', color: '#1f2937' }}>
                    <tbody>
                      <tr>
                        <td style={{ padding: '6px 0' }}>
                          <strong>Classification:</strong> {report.ai_prediction.classification}
                        </td>
                      </tr>
                      <tr>
                        <td style={{ padding: '6px 0' }}>
                          <strong>Confidence Level:</strong> {report.ai_prediction.confidence}%
                        </td>
                      </tr>
                      {report.ai_prediction.tumor_size > 0 && (
                        <tr>
                          <td style={{ padding: '6px 0' }}>
                            <strong>Estimated Tumor Size:</strong> {report.ai_prediction.tumor_size} cm³
                          </td>
                        </tr>
                      )}
                      <tr>
                        <td style={{ padding: '6px 0' }}>
                          <strong>Risk Level:</strong> {report.ai_prediction.risk_level}
                        </td>
                      </tr>
                    </tbody>
                  </table>
                </div>

                {/* Clinical Summary */}
                <div style={{ marginBottom: '24px' }}>
                  <h3 style={{ 
                    fontSize: '16px', 
                    fontWeight: 'bold', 
                    color: '#1f2937', 
                    marginBottom: '12px', 
                    borderBottom: '1px solid #d1d5db', 
                    paddingBottom: '8px' 
                  }}>
                    CLINICAL SUMMARY
                  </h3>
                  {Array.isArray(report.ai_prediction.clinical_note) ? (
                    <div style={{ fontSize: '13px', color: '#1f2937', lineHeight: '1.6' }}>
                      {report.ai_prediction.clinical_note.map((note, index) => (
                        <div key={index} style={{ display: 'flex', marginBottom: '6px' }}>
                          <span style={{ marginRight: '8px', fontWeight: 'bold' }}>•</span>
                          <span style={{ flex: 1 }}>{note}</span>
                        </div>
                      ))}
                    </div>
                  ) : (
                    <p style={{ fontSize: '13px', color: '#1f2937', lineHeight: '1.6', margin: 0 }}>
                      {report.ai_prediction.clinical_note}
                    </p>
                  )}
                </div>
              </>
            )}

            {/* Disclaimer */}
            <div style={{ 
              borderTop: '2px solid #d1d5db', 
              paddingTop: '16px', 
              marginTop: '32px' 
            }}>
              <div style={{ 
                backgroundColor: '#fef3c7', 
                border: '2px solid #fbbf24', 
                borderRadius: '8px', 
                padding: '16px' 
              }}>
                <h4 style={{ 
                  fontSize: '13px', 
                  fontWeight: 'bold', 
                  color: '#92400e', 
                  marginBottom: '8px',
                  margin: 0
                }}>
                  ⚠️ IMPORTANT DISCLAIMER
                </h4>
                <p style={{ 
                  fontSize: '11px', 
                  color: '#1f2937', 
                  lineHeight: '1.5', 
                  marginBottom: '8px' 
                }}>
                  This report has been generated using artificial intelligence (AI) technology for diagnostic support purposes only. 
                  AI predictions are not infallible and should not be considered as definitive medical diagnoses.
                </p>
                <p style={{ 
                  fontSize: '11px', 
                  color: '#1f2937', 
                  lineHeight: '1.5', 
                  marginBottom: '8px' 
                }}>
                  <strong>This AI analysis is NOT always accurate and may contain errors.</strong> Final interpretation and 
                  diagnosis must be performed by a qualified radiologist or medical professional with appropriate clinical context.
                </p>
                <p style={{ 
                  fontSize: '11px', 
                  color: '#1f2937', 
                  lineHeight: '1.5',
                  margin: 0
                }}>
                  This report is not a substitute for professional medical advice, diagnosis, or treatment. Always consult with 
                  qualified healthcare providers regarding any medical condition or treatment decisions.
                </p>
              </div>
            </div>

            {/* Footer */}
            <div style={{ 
              textAlign: 'center', 
              marginTop: '24px', 
              fontSize: '11px', 
              color: '#6b7280' 
            }}>
              <p style={{ margin: '4px 0' }}>NeuroAI Diagnostics - AI-Powered Medical Imaging Analysis</p>
              <p style={{ margin: '4px 0' }}>For internal use only • Confidential Medical Record</p>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};

export default ReportDetail;