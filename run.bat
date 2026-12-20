@echo off
title Cafe Menu Server
cd /d "%~dp0" || exit /b 1

echo Checking and Activating Virtual Environment...
if exist ".venv\Scripts\activate.bat" (
    call .venv\Scripts\activate.bat
) else if exist "venv\Scripts\activate.bat" (
    call venv\Scripts\activate.bat
) else (
    echo [WARNING] No venv folder found! Running with global Python...
)

echo Starting Django Server on 0.0.0.0:8000 ...
python manage.py runserver 0.0.0.0:8000
pause
