@echo off
title OSIRIS - Operational Signal Integration, Reporting & Intelligence Synthesis
color 0A

echo.
echo  ██████  ███████ ██ ██████  ██ ███████
echo ██    ██ ██      ██ ██   ██ ██ ██
echo ██    ██ ███████ ██ ██████  ██ ███████
echo ██    ██      ██ ██ ██   ██ ██      ██
echo  ██████  ███████ ██ ██   ██ ██ ███████
echo.
echo  Operational Signal Integration, Reporting ^& Intelligence Synthesis v1.4.0
echo.

:: Check Python
python --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python not found. Install Python 3.11+ from python.org
    pause
    exit /b 1
)

:: Check Node
node --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Node.js not found. Install Node.js 20+ from nodejs.org
    pause
    exit /b 1
)

:: Check .env
if not exist ".env" (
    echo [WARN] No .env file found. Copying from .env.example...
    copy .env.example .env >nul
    echo [INFO] Edit .env to add your API keys (optional - demo data works without keys)
)

:: Create data directory
if not exist "data" mkdir data

:: Install Python deps if needed
echo [1/4] Checking Python dependencies...
pip install -q pydantic-settings fastapi "uvicorn[standard]" sqlalchemy aiosqlite httpx apscheduler feedparser anthropic networkx websockets 2>nul

:: Install Node deps if needed
echo [2/4] Checking Node.js dependencies...
cd frontend
if not exist "node_modules" (
    echo       Installing frontend packages...
    npm install --silent 2>nul
)
cd ..

:: Start Backend
echo [3/4] Starting backend on port 8000...
start "OSIRIS Backend" cmd /c "python -m uvicorn backend.main:app --host 0.0.0.0 --port 8000"

:: Wait for backend
timeout /t 3 /nobreak >nul

:: Start Frontend
echo [4/4] Starting frontend on port 3004...
start "OSIRIS Frontend" cmd /c "cd frontend && npm run dev"

:: Wait for frontend
timeout /t 5 /nobreak >nul

echo.
echo ══════════════════════════════════════════════════════
echo   OSIRIS is running!
echo   Dashboard:    http://localhost:3004
echo   API Docs:     http://localhost:8000/docs
echo   Health:       http://localhost:8000/api/health
echo   Integrations: http://localhost:8000/api/integrations/status
echo ══════════════════════════════════════════════════════
echo.
echo   Close the Backend/Frontend windows to stop.
echo.

:: Open browser
start http://localhost:3004

pause
