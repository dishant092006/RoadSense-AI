@echo off
setlocal
cd /d "%~dp0"

python -c "import sys; sys.exit(0 if sys.version_info[:2] == (3, 13) else 'RoadSense requires Python 3.13. Install it and add Python to PATH.')"
if errorlevel 1 exit /b 1

rem Recreate the interpreter paths if this folder was copied from another PC.
python -m venv .venv
if errorlevel 1 exit /b 1

".venv\Scripts\python.exe" -m pip install --disable-pip-version-check -r requirements.lock.txt
if errorlevel 1 exit /b 1

if not exist ".env" copy /y ".env.example" ".env" >nul

".venv\Scripts\python.exe" -m pip check
if errorlevel 1 exit /b 1

".venv\Scripts\python.exe" -m pipelines.restore
if errorlevel 1 exit /b 1

".venv\Scripts\python.exe" -c "from src.prediction.service import champion; champion(); print('Approved model verified.')"
if errorlevel 1 exit /b 1

echo.
echo Setup complete. Run .\start.bat to start RoadSense AI.
exit /b 0
