@echo off
REM First-time backend setup on Windows.
REM Run this from the windows\ folder by double-clicking, or in a terminal.
REM Requires: Python 3.12+ installed (https://www.python.org/downloads/, tick "Add to PATH"),
REM and a backend\.env file already created (copy from backend\.env.example).

cd /d "%~dp0\..\backend"

echo === Creating virtual environment ===
py -m venv venv || python -m venv venv

call venv\Scripts\activate.bat

echo === Installing dependencies ===
python -m pip install --upgrade pip
pip install -r requirements.txt

echo === Database migrations ===
python manage.py migrate

echo === Collecting static files ===
python manage.py collectstatic --noinput

echo === Creating admin from .env (DJANGO_SUPERUSER_*) ===
python manage.py ensure_admin

echo.
echo Setup complete. You can now run run-backend.bat to start the server,
echo or install it as a Windows Service with NSSM (see DEPLOYMENT-WINDOWS.md).
pause
