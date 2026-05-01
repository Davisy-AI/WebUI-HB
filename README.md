# Image Processing System

FastAPI + Vue3 + UniApp demo for:
- admin-approved user registration
- login and JWT auth
- per-user image upload and processing result isolation
- admin full management for users/images/results
- async edge detection pipeline (Celery + Redis)

## Deployment / 运维

For Aliyun ECS (Ubuntu, Docker Compose), pitfalls, and repeatable steps, see **[docs/OPS_RUNBOOK.md](docs/OPS_RUNBOOK.md)**.

## Quick Start

### Backend
1. `cd backend`
2. `python -m venv .venv`
3. `.venv\\Scripts\\activate` (Windows)
4. `pip install -r requirements.txt`
5. `uvicorn app.main:app --reload`
6. In another terminal: `celery -A app.tasks worker --loglevel=info`

Default admin account:
- username: `admin`
- password: `admin123`

### Web Frontend
1. `cd frontend-web`
2. `npm install`
3. `npm run dev`

### Mobile Frontend (UniApp)
- Use HBuilderX to open `frontend-mobile` and run to H5/Device.

## Core API
- `POST /api/v1/auth/register`
- `POST /api/v1/auth/login`
- `GET /api/v1/auth/me`
- `POST /api/v1/images/upload`
- `POST /api/v1/images/process/{image_id}`
- `GET /api/v1/images/jobs/{job_id}`
- `GET /api/v1/images/mine`
- `GET /api/v1/images/results/mine`
- `GET /api/v1/admin/users`
- `PATCH /api/v1/admin/users/{user_id}`
- `GET /api/v1/admin/images`

## Storage Isolation
- Originals: `backend/storage/original/{user_id}/...`
- Results: `backend/storage/result/{user_id}/...`
