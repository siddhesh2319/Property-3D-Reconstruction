@echo off
setlocal
cd /d "%~dp0"
if not exist .venv\Scripts\activate.bat (
  echo Virtual environment not found. Run setup_windows.bat first.
  pause
  exit /b 1
)
call .venv\Scripts\activate.bat
python -m pip install --upgrade pyinstaller

set "MODEL_DATA="
if exist weights\best.pt set "MODEL_DATA=--add-data weights;weights"
if exist weights\yolov8n.pt set "MODEL_DATA=--add-data weights;weights"

python -m PyInstaller --noconfirm --clean --windowed --onedir ^
  --name MicroIntegratedObjectDetector ^
  --collect-all ultralytics --collect-all torch --collect-all torchvision ^
  --add-data "config.json;." ^
  --add-data "assets;assets" ^
  --add-data "database;database" ^
  %MODEL_DATA% ^
  main.py
if errorlevel 1 (
  echo PyInstaller build failed. Review the error output.
  pause
  exit /b 1
)

echo.
echo EXE folder created: dist\MicroIntegratedObjectDetector
echo Copy setup.iss and the dist folder to a Windows machine with Inno Setup to build the installer.
pause
