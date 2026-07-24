@echo off
title IPSW Downloader Setup
echo Checking for Python installation...

python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo.
    echo [!] Python was not found on your system.
    echo Downloading official Python installer...
    echo.

    powershell -Command "Invoke-WebRequest -Uri 'https://www.python.org/ftp/python/3.11.8/python-3.11.8-amd64.exe' -OutFile '%temp%\python_installer.exe'"

    echo Running Python Installer...
    echo [IMPORTANT] Make sure to check "Add python.exe to PATH" during installation!
    echo.

    start /wait %temp%\python_installer.exe

    echo Please restart this script after Python installation completes.
    pause
    exit
)

echo [✔] Python detected!
echo Installing dependencies (rich)...
python -m pip install --upgrade pip
python -m pip install rich

echo.
echo Setup complete! You can now run main.py.
pause