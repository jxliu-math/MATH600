@echo off
cd /d "%~dp0"
if "%~1"=="" (
  echo Usage: Restore.cmd backups\your-file.zip
  exit /b 1
)
python -B math600.py restore --file "%~1"
if errorlevel 1 pause
