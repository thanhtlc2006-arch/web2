@echo off
REM Script chạy Ứng dụng Quản lý Lớp Học
setlocal enabledelayedexpansion

cls
echo ========================================
echo.   Ung Dung Quan Ly Lop Hoc - Flask
echo ========================================
echo.

REM Kiểm tra Python
python --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python khong duoc cai dat!
    echo Tai tu: https://www.python.org/downloads/
    pause
    exit /b 1
)

REM Kiểm tra database
if not exist "classroom.db" (
    echo [INFO] Database khong tim thay. Tao moi...
    python init_db.py
    if errorlevel 1 (
        echo [ERROR] Loi khi tao database!
        pause
        exit /b 1
    )
)

REM Chạy Flask app
echo.
echo [OK] Dang khoi dong ung dung...
echo.
echo http://localhost:5000
echo.
echo [INFO] Nhan Ctrl+C de dung ung dung
echo.

python app.py
pause
