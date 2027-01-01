@echo off
title Francis Esan CV & Survey Platform
echo ========================================================
echo   Starting Francis Esan CV Documentation & Survey Web App
echo ========================================================
echo.
cd /d "%~dp0backend"

echo Checking Python installation...
py --version >nul 2>&1
if %errorlevel% neq 0 (
    echo Python 'py' launcher not found. Trying 'python'...
    python app.py
) else (
    py app.py
)

pause
