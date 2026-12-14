@echo off
chcp 65001 >nul
cd /d "%~dp0"

if not exist ".venv" (
    echo [1/3] Creating Python virtual environment...
    python -m venv .venv
)

call .venv\Scripts\activate.bat

echo [2/3] Installing requirements...
pip install -r requirements.txt -q

echo [3/3] Starting CSPJ Hybrid Monitoring App at http://localhost:8080
uvicorn app:app --host 0.0.0.0 --port 8080
pause
