@echo off
chcp 65001 >nul
echo ========================================
echo    Building Reze Viewer with Vite
echo ========================================
echo.

cd /d "%~dp0"

echo Building viewer bundle...
call npm run build:viewer

echo.
echo Build complete! Files are in the dist folder.
echo.
echo To start the server, run: start.bat
echo.

pause