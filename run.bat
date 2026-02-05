@echo off
REM Script chạy Flask app + Ngrok
echo ===================================
echo Flask App + Ngrok Launcher
echo ===================================

REM Kiểm tra Python
python --version >nul 2>&1
if errorlevel 1 (
    echo Error: Python not installed!
    exit /b 1
)

REM Cài đặt dependencies
echo Installing dependencies...
pip install -r requirements.txt

REM Kiểm tra Ngrok
ngrok --version >nul 2>&1
if errorlevel 1 (
    echo Warning: Ngrok not installed!
    echo Download from: https://ngrok.com/download
    echo Or install with: choco install ngrok
    pause
)

REM Chạy Flask
echo.
echo Starting Flask app on port 5000...
echo.
echo After Flask starts, run this in another terminal:
echo   ngrok http 5000
echo.
python app.py
pause
