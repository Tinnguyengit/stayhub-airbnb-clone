@echo off
chcp 65001 >nul
set PYTHONUTF8=1
set PYTHONIOENCODING=utf-8
title StayHub - Thuc nghiem
cd /d "%~dp0backend"
set LOG=%~dp0thucnghiem_log.txt
echo ===== [0/4] Khoi dong lai backend (8000 SQL Server, 8001 SQLite) =====
for /f "tokens=5" %%a in ('netstat -ano ^| findstr ":8000 :8001" ^| findstr LISTENING') do taskkill /F /PID %%a >nul 2>&1
echo ===== [1/4] Chay test API tren SQL Server =====
echo ===== TEST TREN SQL SERVER ===== > "%LOG%"
.venv\Scripts\python.exe manage.py test tests --noinput -v 2 >> "%LOG%" 2>&1
start "StayHub Backend :8000" /min cmd /k "set PYTHONUTF8=1&& .venv\Scripts\python.exe manage.py runserver 8000"
echo ===== [2/4] Chuan bi CSDL SQLite de so sanh =====
echo ===== CHUAN BI SQLITE ===== >> "%LOG%"
set DB_ENGINE=sqlite
.venv\Scripts\python.exe manage.py migrate -v 0 >> "%LOG%" 2>&1
.venv\Scripts\python.exe manage.py seed_data --reset >> "%LOG%" 2>&1
start "StayHub SQLite :8001" /min cmd /c "set DB_ENGINE=sqlite&& set PYTHONUTF8=1&& .venv\Scripts\python.exe manage.py runserver 8001 --noreload"
set DB_ENGINE=
timeout /t 10 >nul
echo ===== [3/4] Do hieu nang va thu dat phong dong thoi =====
echo ===== THUC NGHIEM ===== >> "%LOG%"
.venv\Scripts\python.exe "%~dp0tools\thuc_nghiem.py" >> "%LOG%" 2>&1
echo ===== [4/4] Xong =====
echo EXPERIMENT_DONE >> "%LOG%"
