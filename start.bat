@echo off
start "Mathlytic backend" /d "%~dp0backend" cmd /k "call venv\Scripts\activate.bat && uvicorn app.main:app --reload"
start "Mathlytic frontend" /d "%~dp0frontend" cmd /k "npm run dev"
echo Starting Mathlytic. The website opens in a few seconds.
timeout /t 8 /nobreak >nul
start "" http://localhost:5173
