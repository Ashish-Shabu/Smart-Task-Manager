@echo off
:: start.bat — Double-click to launch both servers.

SET ROOT=%~dp0

echo Starting Smart Task Manager...

:: Backend
start "Flask Backend" cmd /k "cd /d %ROOT%backend && set FLASK_ENV=development && python run.py"

:: Frontend
start "Vite Frontend" cmd /k "cd /d %ROOT%frontend && npm run dev"

echo.
echo Backend  -^> http://localhost:5000
echo Frontend -^> http://localhost:5173
echo.
echo Close the two terminal windows to stop both servers.
