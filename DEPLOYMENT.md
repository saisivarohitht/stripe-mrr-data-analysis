# Deployment Guide

## Architecture Overview

```
┌─────────────────┐     ┌─────────────────┐     ┌─────────────────┐
│   Vercel        │────▶│   Render        │────▶│   BigQuery      │
│   (Frontend)    │     │   (Backend API) │     │   (Database)    │
│   React + Vite  │     │   Flask + Python│     │   Google Cloud  │
└─────────────────┘     └─────────────────┘     └─────────────────┘
```

---

## Backend Deployment (Render)

### Prerequisites
1. A [Render](https://render.com) account
2. Google Cloud service account with BigQuery access
3. Service account JSON key

### Steps

#### 1. Prepare Service Account Credentials

Convert your service account JSON to a single-line string for environment variables:

```bash
# Mac/Linux
cat service-account-key.json | jq -c . | pbcopy

# Or manually minify the JSON
```

#### 2. Deploy to Render

**Option A: Using Render Dashboard**

1. Go to [Render Dashboard](https://dashboard.render.com)
2. Click "New" → "Web Service"
3. Connect your GitHub/GitLab repo
4. Configure:
   - **Name**: `mrr-analytics-api`
   - **Root Directory**: `backend`
   - **Environment**: `Docker`
   - **Dockerfile Path**: `./Dockerfile`
   - **Plan**: Free (or Starter for production)

5. Add Environment Variables:
   ```
   GOOGLE_CLOUD_PROJECT_ID=your-project-id
   BQ_DATASET_ID=stripe_mrr_analytics
   GOOGLE_APPLICATION_CREDENTIALS_JSON={"type":"service_account",...}
   CORS_ORIGINS=https://your-frontend.vercel.app
   PORT=5001
   ```

6. Click "Create Web Service"

**Option B: Using render.yaml (Blueprint)**

1. Push the `backend/render.yaml` to your repo
2. Go to Render Dashboard → Blueprints
3. Connect your repo and deploy

#### 3. Verify Deployment

```bash
# Check health endpoint
curl https://your-api.onrender.com/api/health

# Expected response:
# {"status": "healthy", "bigquery": "connected"}
```

---

## Frontend Deployment (Vercel)

### Prerequisites
1. A [Vercel](https://vercel.com) account
2. Backend API URL from Render deployment

### Steps

#### 1. Deploy to Vercel

**Option A: Using Vercel CLI**

```bash
cd frontend

# Install Vercel CLI
npm i -g vercel

# Deploy
vercel

# Follow prompts:
# - Link to existing project or create new
# - Set root directory to `frontend`
```

**Option B: Using Vercel Dashboard**

1. Go to [Vercel Dashboard](https://vercel.com/dashboard)
2. Click "Add New" → "Project"
3. Import your Git repository
4. Configure:
   - **Framework Preset**: Vite
   - **Root Directory**: `frontend`
   - **Build Command**: `npm run build`
   - **Output Directory**: `dist`

5. Add Environment Variables:
   ```
   VITE_API_URL=https://your-api.onrender.com
   ```

6. Click "Deploy"

#### 2. Update CORS on Backend

After getting your Vercel URL, update the Render environment:

```
CORS_ORIGINS=https://your-app.vercel.app
```

---

## Local Development with Docker

### Run Backend Locally

```bash
cd backend

# Build
docker build -t mrr-api .

# Run with environment variables
docker run -p 5001:5001 \
  -e GOOGLE_CLOUD_PROJECT_ID=your-project-id \
  -e BQ_DATASET_ID=stripe_mrr_analytics \
  -e GOOGLE_APPLICATION_CREDENTIALS_JSON='{"type":"service_account",...}' \
  mrr-api
```

### Run Frontend Locally

```bash
cd frontend

# Build
docker build -t mrr-dashboard --build-arg VITE_API_URL=http://localhost:5001 .

# Run
docker run -p 3000:80 mrr-dashboard
```

### Docker Compose (Full Stack)

Create `docker-compose.yml` in project root:

```yaml
version: '3.8'

services:
  api:
    build: ./backend
    ports:
      - "5001:5001"
    environment:
      - GOOGLE_CLOUD_PROJECT_ID=${GOOGLE_CLOUD_PROJECT_ID}
      - BQ_DATASET_ID=stripe_mrr_analytics
      - GOOGLE_APPLICATION_CREDENTIALS_JSON=${GOOGLE_APPLICATION_CREDENTIALS_JSON}
      - CORS_ORIGINS=http://localhost:3000

  frontend:
    build:
      context: ./frontend
      args:
        - VITE_API_URL=http://localhost:5001
    ports:
      - "3000:80"
    depends_on:
      - api
```

Run:
```bash
docker-compose up --build
```

---

## Environment Variables Reference

### Backend (Render)

| Variable | Required | Description |
|----------|----------|-------------|
| `GOOGLE_CLOUD_PROJECT_ID` | Yes | Your GCP project ID |
| `BQ_DATASET_ID` | Yes | BigQuery dataset name |
| `GOOGLE_APPLICATION_CREDENTIALS_JSON` | Yes* | Service account JSON (stringified) |
| `GOOGLE_APPLICATION_CREDENTIALS` | Yes* | Path to service account file |
| `CORS_ORIGINS` | Yes | Allowed frontend origins (comma-separated) |
| `PORT` | No | Server port (default: 5001) |

*One of these is required

### Frontend (Vercel)

| Variable | Required | Description |
|----------|----------|-------------|
| `VITE_API_URL` | Yes | Backend API URL |

---

## Troubleshooting

### Backend Issues

**"BigQuery authentication failed"**
- Verify `GOOGLE_APPLICATION_CREDENTIALS_JSON` is valid JSON
- Check service account has BigQuery permissions
- Ensure project ID matches the service account

**"CORS error"**
- Add your frontend URL to `CORS_ORIGINS`
- Include both `http://` and `https://` if needed

### Frontend Issues

**"Failed to fetch" errors**
- Check `VITE_API_URL` is set correctly
- Verify backend is running and accessible
- Check browser console for CORS errors

**Build fails on Vercel**
- Ensure `package.json` has correct build script
- Check Node.js version compatibility

---

## Security Checklist

- [ ] Service account key is not committed to Git
- [ ] Environment variables are set via platform dashboards (not in code)
- [ ] CORS is restricted to specific origins in production
- [ ] HTTPS is enforced on both frontend and backend
- [ ] API rate limiting is configured (consider adding)

---

## Monitoring

### Render
- View logs: Dashboard → Your Service → Logs
- Set up alerts for downtime

### Vercel
- View logs: Dashboard → Your Project → Functions
- Enable Web Analytics for traffic insights

### BigQuery
- Monitor query costs in GCP Console
- Set up billing alerts
