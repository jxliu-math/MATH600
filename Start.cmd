@echo off
cd /d "%~dp0"
echo MATH 600 - http://127.0.0.1:8601/
echo Keep this window open. Press Ctrl+C to stop.
python -B math600.py serve --port 8601
if errorlevel 1 pause
