@echo off
chcp 65001 > nul
echo Starting Cascade of Care...
start "Cascade Backend" /min .venv\Scripts\python.exe -m uvicorn backend.main:app --port 8765 --workers 1
timeout /t 3 /nobreak > nul
npx electron .
