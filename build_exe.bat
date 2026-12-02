@echo off
setlocal
cd /d "%~dp0"
python -m venv .venv-build
if errorlevel 1 exit /b 1
.venv-build\Scripts\python.exe -m pip install -r requirements-build.txt
if errorlevel 1 exit /b 1
.venv-build\Scripts\python.exe -m PyInstaller --noconfirm MetricBox.spec
if errorlevel 1 exit /b 1
echo Built: dist\MetricBox.exe
