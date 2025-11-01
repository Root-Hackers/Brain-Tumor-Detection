# File-Based Storage Configuration Guide

This guide provides detailed instructions for setting up the NeuroAI Diagnostics platform with file-based storage for demo purposes.

## Overview

The application now uses file-based storage instead of Supabase for demo purposes. All data is stored locally using browser localStorage for the frontend and JSON files for the backend.

## Backend Data Storage

The backend uses in-memory data structures that are persisted using JSON files:
- User data: Stored in memory and persists during runtime
- Report data: Stored in memory and persists during runtime
- Data is persisted using localStorage in the mock service

## Frontend Data Storage

The frontend uses a mock data service that replaces Supabase functionality:
- User authentication is handled through mock data
- Reports are stored in localStorage
- All CRUD operations are performed on local data

## Local Development Setup

### Backend (.env)
```
CORS_ORIGINS="*"
JWT_SECRET="neuroai-secret-key-change-in-production"
```

### Frontend (.env)
```
REACT_APP_BACKEND_URL=http://localhost:8000
```

## Data Schema

The application maintains the same data structure as before but with file-based storage:

### Users Schema
```json
{
  "id": "string",
  "email": "string",
  "name": "string",
  "role": "string", // 'lab_technician' or 'doctor'
  "password_hash": "string",
  "created_at": "string"
}
```

### Reports Schema
```json
{
  "id": "string",
  "patient_id": "string",
  "patient_name": "string",
  "age": "number",
  "gender": "string",
  "referring_doctor_id": "string",
  "referring_doctor_name": "string",
  "submitted_by": "string",
  "mri_image": "string", // base64 encoded image
  "ai_prediction": "object",
  "status": "string", // 'pending' or 'reviewed'
  "created_at": "string",
  "reviewed_at": "string"
}
```

## Demo Credentials

### Lab Technician
- Email: `lab@neuroai.com`
- Password: `lab123`

### Doctors
- Email: `dr.patel@neuroai.com`, `dr.smith@neuroai.com`, `dr.kumar@neuroai.com`
- Password: `doctor123`

## Running the Application

1. Backend: Run `python backend/simple_api.py`
2. Frontend: Run `npm start` in the frontend directory
3. The application will use file-based storage instead of Supabase

## Migration from Supabase

If you wish to reintegrate Supabase in the future:
1. Reinstall Supabase dependencies
2. Update the mock data service to use Supabase client
3. Restore Supabase environment variables
4. Reconfigure API endpoints to use Supabase

## Security Considerations for Demo

1. **Data is stored locally** - not suitable for production use
2. **No server-side validation** in the mock implementation
3. **Passwords are stored in plain text** - for demo purposes only
4. **Data is persistent in localStorage** - will remain until cleared

## Troubleshooting

### Common Issues:
- **Data not persisting**: Check browser localStorage settings
- **Authentication issues**: Verify demo credentials are correct
- **Report submission fails**: Ensure backend API is running
- **Local storage full**: Clear browser data if needed

## Benefits of File-Based Approach for Demo

1. **No external dependencies**: Runs completely offline
2. **Faster development**: No network calls to external services
3. **Easy setup**: No database configuration required
4. **Complete control**: All data is local to the application