# Deployment Instructions

This document provides instructions for deploying the Brain Tumor Detection application.

## Deployment Overview

The application is split into two parts: a React frontend and a Python FastAPI backend. They need to be deployed separately.

- **Frontend**: The React application is a static build that can be deployed to any static hosting service like Vercel, Netlify, or AWS S3.
- **Backend**: The FastAPI application is a Python server that needs to be deployed to a platform that supports Python applications, such as Heroku, AWS Elastic Beanstalk, or a virtual private server (VPS).

## Prerequisites

- An account with a cloud provider (e.g., Vercel, Heroku, AWS).
- A Supabase account and project or MongoDB instance for the current implementation.
- Git installed on your local machine.
- A trained model file (`best_brain_tumor_model.pth`)

## Backend Deployment (Heroku Example)

1.  **Create a Heroku Account:** If you don't have one, create a free account at [heroku.com](https://www.heroku.com/).

2.  **Install the Heroku CLI:** Follow the instructions at [devcenter.heroku.com/articles/heroku-cli](https://devcenter.heroku.com/articles/heroku-cli).

3.  **Login to Heroku:**

    ```bash
    heroku login
    ```

4.  **Create a Heroku App:**

    ```bash
    heroku create your-app-name
    ```

5.  **Add a Procfile:** Create a file named `Procfile` in the root of your project with the following content:

    ```
    web: uvicorn backend.simple_api:app --host 0.0.0.0 --port $PORT
    ```

6.  **Set Environment Variables:** In the Heroku dashboard for your app, go to "Settings" and then "Config Vars". Add the following environment variables:

    *   `SUPABASE_URL`: Your Supabase project URL (for the original implementation) or MongoDB connection string for current implementation.
    *   `SUPABASE_KEY`: Your Supabase project's `anon` key (for the original implementation).
    *   `JWT_SECRET`: A secret key for JWT authentication.
    *   `MONGO_DETAILS`: Your MongoDB connection string (for current implementation, e.g., `mongodb://username:password@host:port/database`)

7.  **Upload Model File:** You'll need to ensure your trained model file (`best_brain_tumor_model.pth`) is available in the deployed environment. This can be done by:
    *   Storing it in a cloud storage service and downloading during deployment
    *   Including it in the repository (not recommended for production due to size)
    *   Using a buildpack that supports large files

8.  **Push to Heroku:**

    ```bash
    git add .
    git commit -m "Prepare for deployment"
    git push heroku main
    ```

9.  **Check the Logs:**

    ```bash
    heroku logs --tail
    ```

## Frontend Deployment (Vercel Example)

1.  **Create a Vercel Account:** If you don't have one, create a free account at [vercel.com](https://vercel.com/).

2.  **Connect Your Git Repository:** In the Vercel dashboard, create a new project and connect it to your Git repository.

3.  **Configure the Project:** Vercel will automatically detect that it's a React project. You will need to set the following:

    *   **Build Command:** `npm run build`
    *   **Output Directory:** `build` (automatically set)
    *   **Install Command:** `npm install`

4.  **Set Environment Variables:** In the Vercel project settings, add the following environment variable:

    *   `REACT_APP_BACKEND_URL`: The URL of your deployed backend (e.g., `https://your-app-name.herokuapp.com`).

5.  **Deploy:** Click the "Deploy" button.

## Docker Deployment (Alternative)

For a simpler deployment approach, you can use Docker to containerize both applications:

### Backend Dockerfile
Create a `Dockerfile` in the backend directory:
```Dockerfile
FROM python:3.10-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

EXPOSE 8000

CMD ["uvicorn", "simple_api:app", "--host", "0.0.0.0", "--port", "8000"]
```

### Frontend Dockerfile
Create a `Dockerfile` in the frontend directory:
```Dockerfile
FROM node:16-alpine

WORKDIR /app

COPY package*.json ./
RUN npm install

COPY . .

RUN npm run build

FROM nginx:alpine
COPY --from=0 /app/build /usr/share/nginx/html
COPY nginx.conf /etc/nginx/nginx.conf

EXPOSE 3000

CMD ["nginx", "-g", "daemon off;"]
```

## Environment Variables

### Backend

*   `SUPABASE_URL`: The URL of your Supabase project (for original implementation).
*   `SUPABASE_KEY`: The `anon` key for your Supabase project (for original implementation).
*   `JWT_SECRET`: A secret key for JWT authentication.
*   `MONGO_DETAILS`: MongoDB connection string for current implementation (e.g., `mongodb://localhost:27017`).

### Frontend

*   `REACT_APP_BACKEND_URL`: The URL of your deployed backend API.

## Important Notes

1. **Model File:** Ensure your trained model (`best_brain_tumor_model.pth`) is available in the deployment environment.
2. **Dependencies:** Make sure all dependencies from `requirements.txt` are compatible with the deployment platform.
3. **Database:** The application can use either Supabase (original implementation) or MongoDB (current implementation), so ensure you have the correct database instance available.
4. **Security:** Change all default passwords and JWT secrets in production.
5. **SSL:** Use HTTPS in production environments for secure connections.
