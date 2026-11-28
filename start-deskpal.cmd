@echo off
cd /d "%~dp0"
if exist "%~dp0runtime\pythonw.exe" (
  start "" "%~dp0runtime\pythonw.exe" "%~dp0pet.py"
) else (
  start "" pythonw "%~dp0pet.py"
)
