@echo off
setlocal
title Stocks and Crypto Mentor Installer
cd /d "%~dp0"
if not exist "install\install-windows.ps1" (
  echo Installer files are missing. Unzip the whole folder first, then run Install-Windows.bat from inside it.
  echo.
  pause
  exit /b 1
)
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "install\install-windows.ps1"
if errorlevel 1 (
  echo.
  echo Installation did not finish. Read the message above.
  echo.
  pause
  exit /b 1
)
exit /b 0
