@echo off
cd /d "%~dp0"
if not exist auto_fishing.py (
    echo Please extract the zip first, then run START.bat again.
    pause
    exit /b
)
set PY=python
where py >nul 2>nul && set PY=py
%PY% --version >nul 2>nul
if errorlevel 1 (
    echo Python is not installed. Get it from https://www.python.org/downloads/
    echo Tick "Add Python to PATH" when you install it.
    pause
    exit /b
)
echo Checking the needed parts. The first time takes a few minutes...
%PY% -m pip install --quiet opencv-python mss numpy pydirectinput keyboard
if errorlevel 1 (
    echo Install failed. Check your internet and try again.
    pause
    exit /b
)
%PY% auto_fishing.py
pause
