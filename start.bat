@echo off
setlocal
cd /d "%~dp0"
if exist ".venv\Scripts\python.exe" (
  ".venv\Scripts\python.exe" start.py %*
) else (
  where py >nul 2>nul
  if not errorlevel 1 (
    py -3 start.py %*
  ) else (
    where python >nul 2>nul
    if not errorlevel 1 (
      python start.py %*
    ) else (
      echo Python 3.13+ belum terpasang. Unduh dari https://www.python.org/downloads/ lalu centang "Add python.exe to PATH", dan jalankan start.bat lagi.
      pause
      exit /b 1
    )
  )
)
if errorlevel 1 pause
