@echo off
cd /d "%~dp0"
if exist ".venv\Scripts\python.exe" (
  ".venv\Scripts\python.exe" -B live.py
) else (
  python -B live.py
)
if errorlevel 1 pause
