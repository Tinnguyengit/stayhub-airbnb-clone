@echo off
chcp 65001 >nul
title StayHub - Khoi dong
start "StayHub Backend :8000" cmd /k "set PYTHONUTF8=1&& cd /d "%~dp0backend" && .venv\Scripts\python.exe manage.py runserver"
start "StayHub Frontend :5173" cmd /k "cd /d "%~dp0frontend" && npm run dev"
echo Dang khoi dong backend (8000) va frontend (5173)...
timeout /t 8 >nul
start "" http://localhost:5173
