@echo off
REM Trashcan Detection System Startup Script for Windows

echo Starting Trashcan Detection System...

REM Check if virtual environment exists
if not exist "venv" (
    echo Creating virtual environment...
    python -m venv venv
)

REM Activate virtual environment
echo Activating virtual environment...
call venv\Scripts\activate.bat

REM Install/upgrade dependencies
echo Installing dependencies...
pip install -r requirements.txt

REM Test the system
echo Running system tests...
python test_system.py

if %ERRORLEVEL% EQU 0 (
    echo Tests passed! Starting main system...
    echo.
    echo Usage options:
    echo   - Press Ctrl+C to stop
    echo   - Run 'python main.py --help' for more options
    echo.
    
    REM Start the main system
    python main.py
) else (
    echo Tests failed! Please fix the issues before running the main system.
    pause
    exit /b 1
)

