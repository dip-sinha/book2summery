# Virtual Environment Setup for Book2Summary

## Prerequisites

You need Python 3.10 or higher installed on your system. If you don't have Python installed:

### Option 1: Download from python.org (Recommended)
1. Go to [python.org/downloads](https://www.python.org/downloads/)
2. Download Python 3.10 or later
3. During installation, **check "Add Python to PATH"**
4. Restart your terminal/PowerShell

### Option 2: Using Microsoft Store
1. Open Microsoft Store
2. Search for "Python 3.11" or "Python 3.12"
3. Install the official Python package

### Option 3: Using Chocolatey (if installed)
```powershell
choco install python
```

### Option 4: Using winget
```powershell
winget install Python.Python.3.12
```

## Virtual Environment Setup

Once Python is installed, follow these steps:

### 1. Create Virtual Environment

```powershell
# Navigate to project directory
cd C:\Users\user\Desktop\book2summery

# Create virtual environment
python -m venv venv
```

### 2. Activate Virtual Environment

**PowerShell:**
```powershell
.\venv\Scripts\Activate.ps1
```

**Command Prompt:**
```cmd
venv\Scripts\activate.bat
```

**Git Bash:**
```bash
source venv/Scripts/activate
```

### 3. Install Dependencies

```powershell
# Upgrade pip first
python -m pip install --upgrade pip

# Install the project in development mode
pip install -e .

# Or install dependencies manually
pip install -r requirements.txt
```

### 4. Verify Installation

```powershell
# Check if book2summary command is available
book2summary --help

# Check Python packages
pip list
```

## Alternative: Using requirements.txt

If you prefer using requirements.txt instead of pyproject.toml:

```powershell
# Create requirements.txt from pyproject.toml
pip install pip-tools
pip-compile pyproject.toml

# Install from requirements.txt
pip install -r requirements.txt
```

## Development Setup

For development with testing tools:

```powershell
# Install with development dependencies
pip install -e ".[dev]"

# Run tests
pytest

# Format code
black src/ tests/
isort src/ tests/

# Type checking
mypy src/
```

## Deactivating Virtual Environment

When you're done working:

```powershell
deactivate
```

## Troubleshooting

### PowerShell Execution Policy Issues
If you get execution policy errors:
```powershell
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
```

### Python Not Found
- Verify Python installation: `python --version`
- Check PATH: `echo $env:PATH` (PowerShell) or `echo %PATH%` (CMD)
- Reinstall Python with "Add to PATH" option checked

### Permission Errors
- Run PowerShell as Administrator
- Use `--user` flag: `pip install --user -e .`

## Quick Start Script

Save this as `setup.ps1` for automated setup:

```powershell
# Check Python installation
try {
    python --version
    Write-Host "Python found!" -ForegroundColor Green
} catch {
    Write-Host "Python not found. Please install Python 3.10+ first." -ForegroundColor Red
    exit 1
}

# Create virtual environment
python -m venv venv

# Activate virtual environment
.\venv\Scripts\Activate.ps1

# Upgrade pip
python -m pip install --upgrade pip

# Install project
pip install -e .

Write-Host "Setup complete! Virtual environment activated." -ForegroundColor Green
Write-Host "Try: book2summary --help" -ForegroundColor Yellow
```

Run with: `powershell -ExecutionPolicy Bypass -File setup.ps1` 