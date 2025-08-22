# Book2Summary Virtual Environment Setup Script
# Run with: powershell -ExecutionPolicy Bypass -File setup.ps1

Write-Host "=== Book2Summary Virtual Environment Setup ===" -ForegroundColor Cyan
Write-Host ""

# Check if Python is installed
Write-Host "Checking Python installation..." -ForegroundColor Yellow
try {
    # Try 'py' first (Windows Python Launcher)
    $pythonVersion = py --version 2>&1
    $pythonCmd = "py"
    if ($LASTEXITCODE -ne 0) {
        # Fallback to 'python'
        $pythonVersion = python --version 2>&1
        $pythonCmd = "python"
        if ($LASTEXITCODE -ne 0) {
            throw "Python not found"
        }
    }
    
    Write-Host "✓ Python found: $pythonVersion" -ForegroundColor Green
    
    # Check Python version (should be 3.10+)
    $versionMatch = [regex]::Match($pythonVersion, "Python (\d+)\.(\d+)")
    if ($versionMatch.Success) {
        $major = [int]$versionMatch.Groups[1].Value
        $minor = [int]$versionMatch.Groups[2].Value
        
        if ($major -eq 3 -and $minor -ge 10) {
            Write-Host "✓ Python version is compatible (3.10+)" -ForegroundColor Green
        } elseif ($major -gt 3) {
            Write-Host "✓ Python version is compatible (4.0+)" -ForegroundColor Green
        } else {
            Write-Host "⚠ Warning: Python 3.10+ recommended, found Python $major.$minor" -ForegroundColor Yellow
        }
    }
} catch {
    Write-Host "✗ Python not found in PATH" -ForegroundColor Red
    Write-Host ""
    Write-Host "Please install Python 3.10+ first:" -ForegroundColor Red
    Write-Host "1. Download from: https://www.python.org/downloads/" -ForegroundColor White
    Write-Host "2. During installation, check 'Add Python to PATH'" -ForegroundColor White
    Write-Host "3. Restart your terminal and run this script again" -ForegroundColor White
    Write-Host ""
    Write-Host "Alternatively, install via Microsoft Store or package manager:" -ForegroundColor White
    Write-Host "- Microsoft Store: Search for 'Python 3.11'" -ForegroundColor White
    Write-Host "- winget: winget install Python.Python.3.12" -ForegroundColor White
    Write-Host "- Chocolatey: choco install python" -ForegroundColor White
    exit 1
}

Write-Host ""

# Check if virtual environment already exists
if (Test-Path "venv") {
    Write-Host "Virtual environment already exists." -ForegroundColor Yellow
    $response = Read-Host "Do you want to recreate it? (y/N)"
    if ($response -eq 'y' -or $response -eq 'Y') {
        Write-Host "Removing existing virtual environment..." -ForegroundColor Yellow
        Remove-Item -Recurse -Force venv
    } else {
        Write-Host "Using existing virtual environment." -ForegroundColor Green
        Write-Host ""
        Write-Host "To activate manually, run:" -ForegroundColor Cyan
        Write-Host ".\venv\Scripts\Activate.ps1" -ForegroundColor White
        exit 0
    }
}

# Create virtual environment
Write-Host "Creating virtual environment..." -ForegroundColor Yellow
try {
    & $pythonCmd -m venv venv
    Write-Host "✓ Virtual environment created" -ForegroundColor Green
} catch {
    Write-Host "✗ Failed to create virtual environment" -ForegroundColor Red
    Write-Host "Error: $_" -ForegroundColor Red
    exit 1
}

# Activate virtual environment
Write-Host "Activating virtual environment..." -ForegroundColor Yellow
try {
    & .\venv\Scripts\Activate.ps1
    Write-Host "✓ Virtual environment activated" -ForegroundColor Green
} catch {
    Write-Host "✗ Failed to activate virtual environment" -ForegroundColor Red
    Write-Host "You may need to set execution policy:" -ForegroundColor Yellow
    Write-Host "Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser" -ForegroundColor White
    exit 1
}

# Upgrade pip
Write-Host "Upgrading pip..." -ForegroundColor Yellow
try {
    python -m pip install --upgrade pip --quiet
    Write-Host "✓ pip upgraded" -ForegroundColor Green
} catch {
    Write-Host "⚠ Warning: Could not upgrade pip" -ForegroundColor Yellow
}

# Install project dependencies
Write-Host "Installing Book2Summary dependencies..." -ForegroundColor Yellow
try {
    pip install -e . --quiet
    Write-Host "✓ Dependencies installed successfully" -ForegroundColor Green
} catch {
    Write-Host "✗ Failed to install dependencies" -ForegroundColor Red
    Write-Host "Error: $_" -ForegroundColor Red
    
    # Try fallback installation
    Write-Host "Trying alternative installation method..." -ForegroundColor Yellow
    try {
        pip install pymupdf pdfminer.six ebooklib lxml pydantic typer rich pyyaml requests regex --quiet
        Write-Host "✓ Core dependencies installed" -ForegroundColor Green
    } catch {
        Write-Host "✗ Failed to install core dependencies" -ForegroundColor Red
        exit 1
    }
}

# Test installation
Write-Host "Testing installation..." -ForegroundColor Yellow
try {
    $helpOutput = book2summary --help 2>&1
    if ($LASTEXITCODE -eq 0) {
        Write-Host "✓ book2summary command is working" -ForegroundColor Green
    } else {
        throw "Command failed"
    }
} catch {
    Write-Host "⚠ Warning: book2summary command not found" -ForegroundColor Yellow
    Write-Host "The package was installed but the command might not be in PATH" -ForegroundColor Yellow
}

Write-Host ""
Write-Host "=== Setup Complete! ===" -ForegroundColor Green
Write-Host ""
Write-Host "Virtual environment is activated and ready to use." -ForegroundColor White
Write-Host ""
Write-Host "Next steps:" -ForegroundColor Cyan
Write-Host "1. Install Ollama: https://ollama.ai" -ForegroundColor White
Write-Host "2. Pull a model: ollama pull llama3:8b-instruct" -ForegroundColor White
Write-Host "3. Start Ollama: ollama serve" -ForegroundColor White
Write-Host "4. Test the pipeline: python example.py" -ForegroundColor White
Write-Host ""
Write-Host "Available commands:" -ForegroundColor Cyan
Write-Host "- book2summary --help" -ForegroundColor White
Write-Host "- python example.py" -ForegroundColor White
Write-Host "- pytest tests/" -ForegroundColor White
Write-Host ""
Write-Host "To activate this environment later:" -ForegroundColor Cyan
Write-Host ".\venv\Scripts\Activate.ps1" -ForegroundColor White
Write-Host ""
Write-Host "To deactivate:" -ForegroundColor Cyan
Write-Host "deactivate" -ForegroundColor White 