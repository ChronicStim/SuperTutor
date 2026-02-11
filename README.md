# SuperTutor

SuperTutor is a full-stack AI tutoring app scaffold built for local development and remote deployment.

## Features implemented
- User sign-up/login with JWT auth.
- Session creation/listing.
- Subject syllabus generation.
- Topic selection + generation of at least 10 study questions.
- PDF upload endpoint for extracting question-like chunks.
- Question answering with correctness checks and iterative hint generation.
- Dashboard metrics for progress tracking by subject.

## Tech stack
- Backend: Flask + SQLAlchemy
- Frontend: React + Vite
- Database: SQLite by default (switchable via `DATABASE_URL`)
- Containerized local development via Docker Compose

## Run locally without Docker
### Backend
```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python run.py
```

### Frontend
```bash
cd frontend
npm install
npm run dev
```

## Run with Docker
```bash
docker compose up
```

Then open:
- Frontend: http://localhost:5173
- Backend health: http://localhost:5000/api/health

## Key API endpoints
- `POST /api/auth/signup`
- `POST /api/auth/login`
- `GET /api/sessions`
- `POST /api/sessions`
- `POST /api/sessions/{sessionId}/syllabus`
- `POST /api/sessions/{sessionId}/questions/generate`
- `POST /api/sessions/{sessionId}/questions/upload-pdf`
- `GET /api/sessions/{sessionId}/questions`
- `POST /api/questions/{questionId}/answer`
- `POST /api/questions/{questionId}/hint`
- `GET /api/dashboard`

## Notes
- The `LLMService` is intentionally deterministic and local for now. Replace methods in `backend/app/services.py` with OpenAI or another provider for production.
- For remote deployment, run backend and frontend as separate services and provide environment variables (`DATABASE_URL`, `JWT_SECRET_KEY`, etc.).
