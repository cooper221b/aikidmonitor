@echo off
REM AikidMonitor Startup Script for Windows

echo =========================================
echo   AikidMonitor - Daycare Safety System
echo =========================================
echo.

REM Check if virtual environment exists
if not exist "venv\" (
    echo Creating virtual environment...
    python -m venv venv
)

REM Activate virtual environment
echo Activating virtual environment...
call venv\Scripts\activate.bat

REM Check if dependencies are installed
if not exist "venv\Scripts\uvicorn.exe" (
    echo Installing dependencies...
    pip install -r requirements.txt
)

REM Create necessary directories
if not exist "logs\" mkdir logs
if not exist "models\" mkdir models
if not exist "output\" mkdir output

REM Check if .env exists
if not exist ".env" (
    echo Creating .env file from template...
    copy .env.example .env
    echo Warning: Please edit .env file with your settings
)

REM Start the application
echo.
echo Starting AikidMonitor API server...
echo API will be available at: http://localhost:8000
echo API Documentation: http://localhost:8000/docs
echo Dashboard: Open web\dashboard.html in your browser
echo.
echo Press Ctrl+C to stop the server
echo.

python -m uvicorn src.api.app:app --host 0.0.0.0 --port 8000 --reload
