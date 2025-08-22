@echo off
REM Book2Summary Virtual Environment Setup (Windows Batch)
REM Run this from Command Prompt

echo === Book2Summary Virtual Environment Setup ===
echo.

REM Check if Python is installed
echo Checking Python installation...

REM Try 'py' first (Windows Python Launcher)
py --version >nul 2>&1
if %errorlevel% equ 0 (
    set PYTHON_CMD=py
    py --version
    echo Python found with 'py' command!
) else (
    REM Fallback to 'python'
    python --version >nul 2>&1
    if %errorlevel% equ 0 (
        set PYTHON_CMD=python
        python --version
        echo Python found with 'python' command!
    ) else (
        echo ERROR: Python not found in PATH
        echo.
        echo Please install Python 3.10+ first:
        echo 1. Download from: https://www.python.org/downloads/
        echo 2. During installation, check 'Add Python to PATH'
        echo 3. Restart your terminal and run this script again
        echo.
        pause
        exit /b 1
    )
)
echo.

REM Check if virtual environment exists
if exist venv (
    echo Virtual environment already exists.
    set /p "recreate=Do you want to recreate it? (y/N): "
    if /i "%recreate%"=="y" (
        echo Removing existing virtual environment...
        rmdir /s /q venv
    ) else (
        echo Using existing virtual environment.
        echo.
        echo To activate manually, run: venv\Scripts\activate.bat
        pause
        exit /b 0
    )
)

REM Create virtual environment
echo Creating virtual environment...
%PYTHON_CMD% -m venv venv
if %errorlevel% neq 0 (
    echo ERROR: Failed to create virtual environment
    pause
    exit /b 1
)
echo Virtual environment created successfully!

REM Activate virtual environment
echo Activating virtual environment...
call venv\Scripts\activate.bat

REM Upgrade pip
echo Upgrading pip...
python -m pip install --upgrade pip --quiet

REM Install dependencies
echo Installing Book2Summary dependencies...
pip install -e . --quiet
if %errorlevel% neq 0 (
    echo Warning: Failed to install with -e flag, trying requirements.txt...
    pip install -r requirements.txt --quiet
    if %errorlevel% neq 0 (
        echo ERROR: Failed to install dependencies
        pause
        exit /b 1
    )
)

echo.
echo === Setup Complete! ===
echo.
echo Virtual environment is activated and ready to use.
echo.
echo Next steps:
echo 1. Install Ollama: https://ollama.ai
echo 2. Pull a model: ollama pull llama3:8b-instruct
echo 3. Start Ollama: ollama serve
echo 4. Test the pipeline: python example.py
echo.
echo To activate this environment later: venv\Scripts\activate.bat
echo To deactivate: deactivate
echo.
pause 