@echo off
setlocal
cd /d "%~dp0"

where py >nul 2>nul
if errorlevel 1 (
  echo Python Launcher was not found. Install Python 3.10 or 3.11 and enable Add Python to PATH.
  pause
  exit /b 1
)

py -3.10 -m venv .venv
if errorlevel 1 py -3.11 -m venv .venv
if errorlevel 1 (
  echo Could not create a virtual environment. Install Python 3.10 or 3.11.
  pause
  exit /b 1
)

call .venv\Scripts\activate.bat
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
if errorlevel 1 (
  echo Dependency installation failed. Review the error above.
  pause
  exit /b 1
)

echo.
echo Setup complete. Run run_windows.bat to launch the application.
pause
