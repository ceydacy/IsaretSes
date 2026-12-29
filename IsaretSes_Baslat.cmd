@echo off
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
    echo Python sanal ortami bulunamadi. Once proje kurulumunu tamamlayin.
    pause
    exit /b 1
)
".venv\Scripts\python.exe" "scripts\start_local.py"
if errorlevel 1 pause
