# Brain Tumor Detection - NeuroAI Diagnostics

AI-powered brain tumor detection platform with a React frontend and Python FastAPI backend.

## Overview

This project is a complete medical imaging diagnostic platform that uses deep learning to detect and classify brain tumors from MRI scans. The system includes user authentication, report generation, and AI-powered analysis.

**Note**: The trained model file with 98.9% accuracy is available for download from this Google Drive link: [Download Model File](https://drive.google.com/file/d/1dkBHFHABk9Xm79ZJIHR5ONZLtA05W1tl/view?usp=sharing). Please download this file and place it in the `backend/` directory before running the application.

## Features

- Role-based access (Lab Technicians and Doctors)
- Secure MRI image upload
- AI-powered tumor detection and classification
- Detailed diagnostic reports
- PDF report generation
- Dark/light mode support
- File-based storage for demo purposes

## Tech Stack

### Frontend
- React 19
- React Router
- Tailwind CSS
- Radix UI
- Axios for API calls

### Backend
- Python 3.8+
- FastAPI
- PyTorch for ML
- Supabase (PostgreSQL) / MongoDB
- JWT authentication

## Installation & Setup

### Prerequisites
- Python 3.8+ with virtual environment support
- Node.js 16+

### Create Virtual Environment

1. Create a virtual environment in the project root:
   ```bash
   python3.10 -m venv .venv
   ```

2. Activate the virtual environment:
   ```bash
   source .venv/bin/activate  # On Linux/Mac
   # or
   .venv\Scripts\activate    # On Windows
   ```

### Backend Setup

1. With the virtual environment activated, install Python dependencies:
   ```bash
   pip install -r backend/requirements.txt
   ```

2. Start the simplified backend server:
   ```bash
   python backend/simple_api.py
   ```

The backend will be accessible at `http://localhost:8000` with API documentation at `http://localhost:8000/docs`

### Frontend Setup

1. Open a new terminal and navigate to the frontend directory:
   ```bash
   cd frontend/
   ```

2. Install dependencies with legacy peer deps:
   ```bash
   npm install --legacy-peer-deps
   ```

3. Install additional dependencies if needed:
   ```bash
   npm install ajv --legacy-peer-deps
   ```

4. Start the development server:
   ```bash
   npm start
   ```

The frontend will be accessible at `http://localhost:3000`

### Running Both Servers

1. **Terminal 1 - Backend:**
   ```bash
   # Activate virtual environment
   source .venv/bin/activate
   # Run backend
   python backend/simple_api.py
   ```

2. **Terminal 2 - Frontend:**
   ```bash
   cd frontend/
   npm start
   ```

The application will be accessible at `http://localhost:3000` with the backend API running at `http://localhost:8000`.

## Supabase Setup

1. Create a Supabase project at https://supabase.io

2. Create the users table:
   ```sql
   CREATE TABLE users (
     id UUID DEFAULT gen_random_uuid() PRIMARY KEY,
     email TEXT UNIQUE NOT NULL,
     name TEXT NOT NULL,
     role TEXT NOT NULL, -- 'lab_technician' or 'doctor'
     password_hash TEXT NOT NULL,
     created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
   );
   ```

3. Create the reports table:
   ```sql
   CREATE TABLE reports (
     id UUID DEFAULT gen_random_uuid() PRIMARY KEY,
     patient_id TEXT NOT NULL,
     patient_name TEXT NOT NULL,
     age INTEGER NOT NULL,
     gender TEXT NOT NULL,
     referring_doctor_id UUID REFERENCES users(id),
     referring_doctor_name TEXT NOT NULL,
     submitted_by TEXT NOT NULL,
     mri_image TEXT, -- Base64 encoded image
     ai_prediction JSONB,
     status TEXT DEFAULT 'pending', -- 'pending' or 'reviewed'
     created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
     reviewed_at TIMESTAMP WITH TIME ZONE
   );
   ```

## Demo Credentials

### Lab Technician
- Email: `lab@neuroai.com`
- Password: `lab123`

### Doctors
- Email: `dr.patel@neuroai.com`, `dr.smith@neuroai.com`, `dr.kumar@neuroai.com`
- Password: `doctor123`

## API Endpoints

- `POST /api/auth/login` - User authentication
- `GET /api/doctors` - Get available doctors
- `POST /api/reports` - Submit new patient report
- `GET /api/reports` - Get reports for current doctor
- `GET /api/reports/{report_id}` - Get specific report
- `PUT /api/reports/{report_id}/review` - Mark report as reviewed
- `POST /api/predict` - Get AI prediction for MRI

## Project Structure & File Descriptions

### Root Directory
*   `.gitignore`: Specifies which files and folders to ignore in a git repository.
*   `backend_test.py`: A script for testing backend functionality.
*   `DEPLOYMENT.md`: Contains instructions for deploying the application.
*   `README.md`: The main documentation file for the project.
*   `SUPABASE_CONFIG.md`: Contains Supabase configuration details.
*   `test_result.md`: Contains test results.
*   `yarn.lock`: A lock file for yarn dependencies.

### `backend/` Directory
*   `.env`: Environment variables for the backend.
*   `best_brain_tumor_model.pth`: The trained PyTorch model for brain tumor detection. This is the best performing model after training with an accuracy of 98.9%.
*   `database.py`: Contains database-related functions using MongoDB.
*   `inference_back.py`: A script for model inference functionality.
*   `main_api.py`: The main FastAPI application file with full functionality.
*   `quick_check.py`: A script for quick checks of the system.
*   `requirements.txt`: A list of Python dependencies for the backend.
*   `server.py`: A simple server script for basic functionality.
*   `simple_api.py`: A simplified version of the API for development and testing.
*   `test_model.py`: A script that takes an image as an argument and provides model testing output. Usage: `python test_model.py <image_path>`
*   `test_tumor.jpeg`, `test_tumor4.jpeg`: Test images for model validation.
*   `train.py`: A script for training the brain tumor detection model.
*   `train2.py`: An alternative or updated training script.
*   `Brain_Tumor_MRI_Dataset/`: The dataset used for training and testing the model.
*   `uploads/`: A directory for storing uploaded images.

### `frontend/` Directory
*   `.env`: Environment variables for the frontend.
*   `components.json`: Configuration for UI components.
*   `craco.config.js`: Configuration for Craco (Create React App Configuration Override).
*   `jsconfig.json`: Configuration for JavaScript projects.
*   `package.json`: A file that contains metadata about the project and its dependencies.
*   `package-lock.json`: A lock file for npm dependencies.
*   `postcss.config.js`: Configuration for PostCSS.
*   `tailwind.config.js`: Configuration for Tailwind CSS.
*   `public/index.html`: The main HTML file for the React application.
*   `src/App.js`: The main component of the React application.
*   `src/index.js`: The entry point for the React application.
*   `src/pages/`: Contains the different pages of the application.
*   `src/components/`: Contains reusable UI components.
*   `src/hooks/`: Contains custom React hooks.
*   `src/lib/`: Contains utility functions and Supabase client configuration.
*   `env.txt`: Additional environment variables file.
*   `gitignore.txt`: Temporary gitignore file.
*   `plugins/`: Contains additional plugins used in the frontend.

## Model Analysis

### Accuracy Curve
![Accuracy Curve](analysis_graphs/resnet50_accuracy_curve.png)

### Loss Curve
![Loss Curve](analysis_graphs/resnet50_loss_curve.png)

### Class Distribution
![Class Distribution](analysis_graphs/resnet50_class_distribution.png)

### Early Stopping Monitor
![Early Stopping Monitor](analysis_graphs/resnet50_early_stopping_monitor.png)

### Learning Rate Schedule
![Learning Rate Schedule](analysis_graphs/resnet50_learning_rate_schedule.png)

### Overfitting Analysis
![Overfitting Analysis](analysis_graphs/resnet50_overfitting_analysis.png)

### Training History
![Training History](analysis_graphs/resnet50_training_history.png)

## Key Scripts

### test_model.py
The `test_model.py` script allows you to test the trained model with a single image. Usage:
```bash
python backend/test_model.py /path/to/your/image.jpg
```
This will output the predicted class, confidence score, and probabilities for each class.

### train.py
The `train.py` script is used to train the brain tumor detection model using PyTorch and the Brain Tumor MRI dataset.

### simple_api.py
The `simple_api.py` file contains a simplified API implementation that loads the trained model and provides endpoints for AI predictions.

## Key Improvements Made

1. **Consolidated Backend**: Combined authentication, reporting, and AI inference in a single API
2. **Supabase Integration**: Replaced MongoDB with Supabase for better cloud database management (original implementation)
3. **MongoDB Integration**: Updated to MongoDB for data management (current implementation)
4. **AI Model Integration**: Direct integration of the brain tumor detection model into the API
5. **Frontend Integration**: Connected React frontend with the new backend API
6. **Security**: Added proper authentication, authorization, and data protection

## Architecture Approach

The application is designed with a modern split architecture:
- **Frontend**: Handles user interface and connects to the backend API
- **Backend**: Focuses on AI model inference and sensitive operations
- This design reduces backend load while maintaining security for critical operations like medical AI analysis

## Deployment

For production deployment, refer to the DEPLOYMENT.md file for detailed instructions.

## Troubleshooting

- If you encounter dependency issues, use a virtual environment for the backend
- Ensure your Supabase credentials are valid and database tables exist
- Verify that the model file is properly formatted and accessible
- Check that frontend and backend are configured to communicate properly

## Security Considerations

- Change the default JWT secret in production
- Use HTTPS in production environments
- Implement proper input validation for file uploads
- Follow medical data privacy regulations in your jurisdiction

## License

This project is for educational purposes. If using in a medical setting, ensure proper validation and regulatory compliance.


***

Built by team Root@Hackers

***