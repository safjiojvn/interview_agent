@echo off
setlocal

REM Ensure UTF-8 console for Chinese paths/output
chcp 65001 >nul

REM Try to locate conda automatically
set "CONDA_BAT=%USERPROFILE%\miniconda3\condabin\conda.bat"
if not exist "%CONDA_BAT%" set "CONDA_BAT=%USERPROFILE%\miniconda3\Scripts\activate.bat"

if not exist "%CONDA_BAT%" (
  echo [ERROR] Cannot find conda activation script.
  echo Please check Miniconda installation path.
  pause
  exit /b 1
)

call "%CONDA_BAT%" activate asr
if errorlevel 1 (
  echo [ERROR] Failed to activate conda env: asr
  pause
  exit /b 1
)

cd /d "%~dp0"

python -m uvicorn main:app --host 0.0.0.0 --port 8001

pause
