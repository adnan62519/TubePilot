@echo off
setlocal
cd /d "%~dp0"
python -m PyInstaller --clean --noconfirm --onefile --windowed --collect-all tzdata --manifest app.manifest --icon logo.ico --add-data "logo.ico:." --add-data "mark.png:." --name "Tube Pilot" app.py
if errorlevel 1 exit /b 1
start /wait "" "dist\Tube Pilot.exe" --smoke
if errorlevel 1 exit /b 1
python -m PyInstaller --clean --noconfirm --onefile --windowed --manifest app.manifest --icon logo.ico --add-data "logo.ico:." --add-data "dist\Tube Pilot.exe:." --name "Tube-Pilot-Setup" installer.py
if errorlevel 1 exit /b 1
start /wait "" "dist\Tube-Pilot-Setup.exe" --smoke
exit /b %errorlevel%
