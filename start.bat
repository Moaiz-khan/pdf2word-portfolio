@echo off
setlocal

echo PDF2Word Setup
echo =========================
echo.

echo Checking Python...
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo Python is not installed or not in your PATH.
    echo Please install Python 3.8+ and try again.
    pause
    exit /b 1
)

if not exist venv (
    echo Creating virtual environment...
    python -m venv venv
)

echo Activating virtual environment...
call venv\Scripts\activate.bat

if not exist venv\.installed (
    echo Installing required components...
    python -m pip install --upgrade pip >nul 2>&1
    python -m pip install -r requirements.txt
    if %errorlevel% equ 0 (
        type nul > venv\.installed
    )
) else (
    echo Dependencies already installed.
)

echo.
echo Starting PDF2Word...
python main.py
