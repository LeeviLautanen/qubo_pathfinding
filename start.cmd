@echo off
cd /d "%~dp0"

if not exist .venv\Scripts\python.exe python -m venv .venv
if errorlevel 1 goto failed

.venv\Scripts\python.exe -c "import pathfinding,test_selection,service,httpx" 2>nul
if errorlevel 1 (
    .venv\Scripts\python.exe -m pip install -r requirements.txt
    if errorlevel 1 goto failed
)

.venv\Scripts\python.exe service.py
if not errorlevel 1 exit /b

:failed
echo Setup or startup failed. See the error above.
pause
