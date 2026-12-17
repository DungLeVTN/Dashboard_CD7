@echo off
rem =====================================================================
rem  Chay Dashboard XLDV-Fiber tren may chu noi bo (Windows, khong can internet)
rem  - Co Node.js (cai san, hoac giai nen vao may-chu-noi-bo\node\): day du chuc nang
rem    (trang, du lieu, thong bao, quan tri, dang du lieu).
rem  - Khong co Node.js: dung may chu tinh bang PowerShell (chi xem trang va du lieu).
rem  Huong dan: HUONG_DAN_MAY_CHU_NOI_BO.md
rem =====================================================================
setlocal
cd /d "%~dp0"
title Dashboard XLDV-Fiber - may chu noi bo

if exist "may-chu-noi-bo\node\node.exe" (
  "may-chu-noi-bo\node\node.exe" may-chu-noi-bo\server.js
  goto :het
)
where node >nul 2>nul
if %errorlevel%==0 (
  node may-chu-noi-bo\server.js
  goto :het
)

echo Khong thay Node.js: chay may chu tinh bang PowerShell (chi xem trang, khong co Quan tri).
echo De co day du chuc nang, xem muc "Cai Node.js khong can internet" trong HUONG_DAN_MAY_CHU_NOI_BO.md
powershell -NoProfile -ExecutionPolicy Bypass -File "may-chu-noi-bo\may-chu-tinh.ps1"

:het
echo.
echo May chu da dung.
pause
