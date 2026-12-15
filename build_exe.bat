@echo off
cd /d "%~dp0"
python -m PyInstaller --noconfirm --clean --windowed --onefile --name OSScheduler main.py
if errorlevel 1 (
  echo.
  echo Build failed. Read the error above.
  pause
  exit /b 1
)
echo.
echo EXE created at: dist\OSScheduler.exe
pause
