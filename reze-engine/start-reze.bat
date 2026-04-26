@echo off
chcp 65001 >nul
echo ========================================
echo    Reze Engine - Next.js Application
echo ========================================
echo.

echo [1/3] Checking Node.js installation...
where node >nul 2>&1
if %ERRORLEVEL% NEQ 0 (
    echo ERROR: Node.js is not installed. Please install Node.js from https://nodejs.org/
    pause
    exit /b 1
)

echo [2/3] Installing dependencies...
cd /d "%~dp0web"
call npm install

if %ERRORLEVEL% NEQ 0 (
    echo ERROR: Failed to install dependencies.
    pause
    exit /b 1
)

echo.
echo [3/3] Starting Next.js development server...
echo.
echo Server will start at http://localhost:4001
echo Please open this address in your browser
echo.
echo Press Ctrl+C to stop the server
echo.

npm run dev

pause