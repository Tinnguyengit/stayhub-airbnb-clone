@echo off
chcp 65001 >nul
set PYTHONUTF8=1
title StayHub - Tai anh that
cd /d "%~dp0"
backend\.venv\Scripts\python.exe tools\tai_anh_that.py > "%~dp0images_log.txt" 2>&1
echo IMAGES_DONE >> "%~dp0images_log.txt"
