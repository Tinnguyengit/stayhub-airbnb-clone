@echo off
chcp 65001 >nul
set PYTHONUTF8=1
set PYTHONIOENCODING=utf-8
title StayHub - Cap nhat
cd /d "%~dp0backend"
call .venv\Scripts\activate.bat
echo ===== [1/5] Cai thu vien Python moi =====
pip install -r requirements.txt -q > "%~dp0capnhat_log.txt" 2>&1
echo ===== [2/5] Cap nhat bang trong SQL Server (migrate) =====
python manage.py migrate >> "%~dp0capnhat_log.txt" 2>&1
echo ===== [3/5] Tao lai du lieu mau (loai phong, phong cu the) =====
python manage.py seed_data --reset >> "%~dp0capnhat_log.txt" 2>&1
echo ===== [4/5] Chay kiem thu tu dong tren SQL Server =====
python manage.py test >> "%~dp0capnhat_log.txt" 2>&1
echo ===== [5/5] Cai thu vien frontend moi =====
cd /d "%~dp0frontend"
call npm install >> "%~dp0capnhat_log.txt" 2>&1
echo CAPNHAT_DONE >> "%~dp0capnhat_log.txt"
echo.
echo Cap nhat xong! Chay CHAY_DU_AN.bat de mo website.
pause
