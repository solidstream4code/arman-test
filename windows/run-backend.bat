@echo off
REM Start the Django backend with Waitress (Windows WSGI server) on port 8000.
REM Used for manual runs/testing. For always-on hosting, install as a service
REM with NSSM (see DEPLOYMENT-WINDOWS.md).

cd /d "%~dp0\..\backend"
call venv\Scripts\activate.bat
waitress-serve --listen=127.0.0.1:8000 --threads=8 config.wsgi:application
