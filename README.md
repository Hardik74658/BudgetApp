# PulseBudget

Full-stack personal finance tracker featuring a FastAPI backend (MongoDB) and a React/Tailwind frontend. This README walks through environment variables, dependency installation, exact command lines (PowerShell) to run each service, and the steps required to configure Google OAuth.

## Prerequisites
- **Python 3.11+** (other 3.10+ versions may work but 3.11 is validated)
- **Node.js 18+** and **npm**
- **MongoDB** (Atlas cluster or local instance)
- A Google Cloud project with OAuth 2.0 credentials (for Google sign-in)

## Repository layout
```
BudgetApp/
├── backend/    # FastAPI service (FastAPI, Motor, MongoDB)
├── frontend/   # React app (CRA + Tailwind + shadcn ui pieces)
├── tests/      # Ancillary backend test utilities
└── README.md   # This guide
```

## 1. Backend setup (`backend/`)

### 1.1 Configure environment (`backend/.env`)
Copy `backend/.env` (already present) and update the placeholders:

| Variable | Description |
| --- | --- |
| `MONGO_URL` | MongoDB connection string (e.g. `mongodb://localhost:27017`). |
| `DB_NAME` | Optional database name (default `pulsebudget_db`). |
| `SECRET_KEY` | Long random string used to sign JWTs. **Do not** leave default in production. |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | Access token lifetime (default 45). |
| `REFRESH_TOKEN_EXPIRE_DAYS` | Refresh token lifetime (default 7). |
| `CORS_ORIGINS` | Comma-separated origins allowed to access the API. |
| `GOOGLE_CLIENT_ID` | Client ID from Google Cloud OAuth credentials. |
| `GOOGLE_CLIENT_SECRET` | Client secret from Google Cloud. |
| `OAUTH_REDIRECT_FRONTEND` | URL the backend will redirect to after Google login (e.g. `http://localhost:3000/auth/oauth-redirect`). |
| `BACKEND_BASE_URL` | External base URL of backend (used to craft callback URI). Leave `http://localhost:8000` for local dev. |
| `OAUTH_REDIRECT_URI` | Optional manual override for callback (defaults to `${BACKEND_BASE_URL}/api/auth/google/callback`). |

> Tip: keep `.env` files out of source control when adding real credentials.

### 1.2 Create virtual environment & install dependencies
Run in PowerShell from repository root:

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install --upgrade pip
pip install -r requirements.txt
```

### 1.3 Start the backend server
With the virtual environment still active and `.env` configured:

```powershell
# Adjust host/port if needed; keep --reload for dev auto-restart
uvicorn server:app --reload --host 0.0.0.0 --port 8000
```

The FastAPI docs will be available at <http://localhost:8000/docs> once running.

### 1.4 Helpful backend commands
- Run tests (if you later add PyTest coverage):
	```powershell
	pytest
	```
- Reformat code: `black .`
- Static type check: `mypy server.py`

## 2. Frontend setup (`frontend/`)

### 2.1 Configure environment (`frontend/.env`)
Set the backend URL and other options:

```properties
REACT_APP_BACKEND_URL=http://localhost:8000
WDS_SOCKET_PORT=443            # optional for hosted preview; can remove locally
REACT_APP_ENABLE_VISUAL_EDITS=false
ENABLE_HEALTH_CHECK=false
```

Ensure the value matches the backend host/port you are using.

### 2.2 Install dependencies
From repository root:

```powershell
cd frontend
npm install
```

### 2.3 Start the development server

```powershell
npm start
```

The React app will open at <http://localhost:3000>. The login page will call the backend defined in `REACT_APP_BACKEND_URL`.

### 2.4 Build for production

```powershell
npm run build
```

This outputs a production bundle to `frontend/build/`.

## 3. Google OAuth configuration

1. **Create/Select a Google Cloud project.**
2. **Enable the “Google People API”** (or “Google Identity Services” depending on console version).
3. **Configure OAuth consent screen** (External for production, Internal if only testing with workspace users).
4. **Create OAuth client credentials** → **Web application**. Use these URIs:
	 - Authorized redirect URI(s):
		 - `http://localhost:8000/api/auth/google/callback` (dev)
		 - `<production-backend-url>/api/auth/google/callback` (when deployed)
5. Copy the generated **Client ID** and **Client secret** into `backend/.env` (`GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET`).
6. Update `OAUTH_REDIRECT_FRONTEND` to the frontend route that captures tokens (default: `http://localhost:3000/auth/oauth-redirect`).
7. Restart the backend server so it picks up the new environment variables.

### OAuth flow in this project
1. Frontend hits `GET /api/auth/google` → backend redirects to Google.
2. User grants access → Google redirects to `/api/auth/google/callback`.
3. Backend exchanges the code, fetches user info, creates/finds user, issues JWTs.
4. Backend redirects to frontend `OAUTH_REDIRECT_FRONTEND` with tokens in the URL fragment.
5. Frontend stores tokens in `localStorage` and routes to `/dashboard`.

> In production, consider moving to HTTP-only cookies or a session store for the refresh token to avoid storing tokens in the browser.

## 4. Running the full stack

1. **Start MongoDB** (local service or ensure Atlas cluster reachable via `MONGO_URL`).
2. **Run backend** (`uvicorn` command above).
3. **Run frontend** (`npm start`).
4. Sign up or log in:
	 - Seeded demo credentials: `demo@pulsebudget.dev / demo12345`
	 - New email/password signup will auto-create default categories and accounts.
	 - Google login available once OAuth is configured.

The dashboard, transactions list, and owes view all surface per-user obligations with automatic settlement when IOU requests are accepted.

## 5. Environment variable quick reference

### Backend (`backend/.env`)
```
MONGO_URL=
DB_NAME=pulsebudget_db
SECRET_KEY=
ACCESS_TOKEN_EXPIRE_MINUTES=45
REFRESH_TOKEN_EXPIRE_DAYS=7
CORS_ORIGINS=http://localhost:3000
GOOGLE_CLIENT_ID=
GOOGLE_CLIENT_SECRET=
OAUTH_REDIRECT_FRONTEND=http://localhost:3000/auth/oauth-redirect
BACKEND_BASE_URL=http://localhost:8000
# OAUTH_REDIRECT_URI=optional override
```

### Frontend (`frontend/.env`)
```
REACT_APP_BACKEND_URL=http://localhost:8000
```

## 6. Troubleshooting
- **CORS errors (No `Access-Control-Allow-Origin`)**: confirm `CORS_ORIGINS` in backend `.env` contains the frontend origin; restart backend.
- **Google sign-in opens but returns 501**: backend missing `GOOGLE_CLIENT_ID` or `GOOGLE_CLIENT_SECRET`.
- **Google redirect mismatch**: ensure Google console redirect URI exactly matches backend callback URL (scheme, host, port).
- **Frontend still calling old backend URL**: restart `npm start` after editing `frontend/.env`; CRA only reads env vars at boot.
- **Mongo connection refused**: verify Mongo is running and IP whitelisting (if using Atlas) allows your machine.

## 7. Next steps / enhancements
- Persist refresh tokens and add revocation logic for improved security.
- Migrate to secure cookies/session storage for tokens in production.
- Expand UI polish using a component library (shadcn/ui) and add responsive layouts.
- Add automated tests (`pytest`, React Testing Library/Cypress) for auth and transaction flows.

Happy budgeting! Let me know if you need deployment guidance or additional automation.
