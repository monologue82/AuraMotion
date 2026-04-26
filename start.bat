@echo off
chcp 65001 >nul
echo ========================================
echo    AuraMotion - MMD Motion Capture System
echo ========================================
echo.

echo [1/3] Activating virtual environment...
call venv\Scripts\activate.bat

echo.
echo [2/3] Installing dependencies...
pip install -r requirements.txt

echo.
echo [3/3] Starting web server...
echo.
echo Server will start at http://localhost:5002
echo Please open this address in your browser
echo.
echo Press Ctrl+C to stop the server
echo.

cd src
python app.py

pause