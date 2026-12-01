@echo off
chcp 65001 >nul
set PYTHONUTF8=1
set PYTHONIOENCODING=utf-8
title StayHub - Kiem thu tren SQL Server
cd /d "%~dp0backend"
set LOG=%~dp0kiemthu_log.txt
echo Dang chay kiem thu tren SQL Server (khoang 2 phut)...
.venv\Scripts\python.exe manage.py migrate --noinput > "%LOG%" 2>&1
.venv\Scripts\python.exe manage.py test tests --noinput -v 2 >> "%LOG%" 2>&1
if errorlevel 1 (echo TEST_FAILED >> "%LOG%" & echo Co ca kiem thu loi - xem kiemthu_log.txt) else (echo TEST_DONE >> "%LOG%" & echo Tat ca ca kiem thu DAT!)
pause
