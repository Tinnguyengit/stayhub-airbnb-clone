@echo off
chcp 65001 >nul
set PYTHONUTF8=1
set PYTHONIOENCODING=utf-8
title StayHub - Cai dat
cd /d "%~dp0backend"
if not exist .venv ( echo Tao moi truong ao Python... & python -m venv .venv )
call .venv\Scripts\activate.bat
echo ===== [1/5] Cai thu vien Python =====
pip install -r requirements.txt -q > "%~dp0setup_log.txt" 2>&1
echo ===== [2/5] Kiem tra bang token JWT =====
python manage.py repair_jwt_tables >> "%~dp0setup_log.txt" 2>&1
echo ===== [3/5] Tao bang trong SQL Server (migrate) =====
python manage.py migrate >> "%~dp0setup_log.txt" 2>&1
echo ===== [4/5] Tao du lieu mau (mat khoang 1 phut) =====
python manage.py seed_data --reset >> "%~dp0setup_log.txt" 2>&1
echo ===== [5/5] Cai thu vien frontend =====
cd /d "%~dp0frontend"
call npm install >> "%~dp0setup_log.txt" 2>&1
echo SETUP_DONE >> "%~dp0setup_log.txt"
echo.
echo Cai dat xong! Chay tiep file CHAY_DU_AN.bat de mo website.
pause
