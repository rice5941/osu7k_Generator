@echo off
setlocal
cd /d "%~dp0"
if exist ".venv\Scripts\pythonw.exe" (
  start "" ".venv\Scripts\pythonw.exe" -X utf8 "tools\review\server.py"
) else (
  start "" pyw -3 -X utf8 "tools\review\server.py"
)
