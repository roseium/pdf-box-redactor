@echo off
setlocal
cd /d "%~dp0"

if not exist ".venv\Scripts\python.exe" (
    echo Creating virtual environment...
    python -m venv .venv || exit /b 1
    echo Installing RFQ Box Redactor...
    ".venv\Scripts\python.exe" -m pip install --upgrade pip || exit /b 1
    ".venv\Scripts\python.exe" -m pip install -e . || exit /b 1
)

".venv\Scripts\python.exe" -m rfq_redactor %*
