@echo off
chcp 65001 >nul
title StayHub - Day ma nguon len GitHub
cd /d "%~dp0"
set LOG=%~dp0github_log.txt
where git >nul 2>&1 || (echo Chua cai Git. Tai tai https://git-scm.com/download/win roi chay lai. & pause & exit /b 1)
echo ===== [1/4] Khoi tao kho Git =====
if not exist .git git init > "%LOG%" 2>&1
git config user.name >nul 2>&1 || git config user.name "Tinnguyengit"
git config user.email >nul 2>&1 || git config user.email "Tinnguyengit@users.noreply.github.com"
echo ===== [2/4] Commit ma nguon =====
git add -A >> "%LOG%" 2>&1
git commit -m "StayHub HTTT21 - Nhom 15" >> "%LOG%" 2>&1
git branch -M main >> "%LOG%" 2>&1
echo ===== [3/4] Ket noi repo GitHub =====
git remote remove origin >nul 2>&1
git remote add origin https://github.com/Tinnguyengit/stayhub-airbnb-clone.git >> "%LOG%" 2>&1
echo ===== [4/4] Day len GitHub (neu hien cua so dang nhap, hay chon Sign in with your browser) =====
git push -u origin main >> "%LOG%" 2>&1
if errorlevel 1 (echo PUSH_FAILED >> "%LOG%" & echo Day len that bai - xem github_log.txt) else (echo PUSH_DONE >> "%LOG%" & echo Da day len GitHub thanh cong!)
rem Render khong tu deploy (repo lien ket bang URL cong khai) - goi Deploy Hook neu co
if not exist "%~dp0render_deploy_hook.txt" goto :xong
set /p HOOK=<"%~dp0render_deploy_hook.txt"
curl -s -X POST "%HOOK%" >> "%LOG%" 2>&1
echo.>> "%LOG%"
echo DEPLOY_TRIGGERED >> "%LOG%"
echo Da yeu cau Render deploy lai (khoang 5-8 phut).
:xong
pause
