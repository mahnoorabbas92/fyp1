@echo off
setlocal
echo Setting up Mathlytic. The first time this takes a few minutes.
echo.

cd /d "%~dp0backend"
if not exist venv\Scripts\python.exe (
  echo Creating the Python environment...
  python -m venv venv || goto fail
)
call venv\Scripts\activate.bat
echo Installing Python packages...
python -m pip install -r requirements.txt || goto fail

if not exist .env (
  copy .env.example .env >nul
  echo.
  echo A new file backend\.env was created.
  echo Open it, fill in DATABASE_URL and JWT_SECRET, then run setup.bat again.
  pause
  exit /b 1
)

echo Updating the database tables...
alembic upgrade head || goto fail

cd /d "%~dp0frontend"
echo Installing website packages...
call npm install || goto fail

echo.
echo Setup finished. Double-click start.bat to run Mathlytic.
pause
exit /b 0

:fail
echo.
echo Setup stopped because of the error above.
pause
exit /b 1
