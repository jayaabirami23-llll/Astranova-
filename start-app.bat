@echo off
echo Starting PrepPulse Backend (FastAPI on port 8000)...
start "PrepPulse Backend" cmd /k "cd /d "%~dp0backend" && .venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000"

echo Starting PrepPulse Frontend (Vite on port 5173)...
start "PrepPulse Frontend" cmd /k "cd /d "%~dp0frontend" && npm.cmd run dev"

echo Both servers are launching in separate windows. Open http://localhost:5173 in your browser.
