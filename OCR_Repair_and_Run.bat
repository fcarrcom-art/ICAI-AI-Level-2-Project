@echo off
setlocal
cd /d "%~dp0"
title Smart AI Document Translator - OCR Repair

echo =====================================================
echo Smart AI Document Translator - OCR Repair
echo =====================================================
echo.

if not exist ".venv\Scripts\python.exe" (
    echo Creating Python 3.12 virtual environment...
    py -3.12 -m venv .venv
    if errorlevel 1 (
        echo ERROR: Python 3.12 could not create the environment.
        pause
        exit /b 1
    )
)

echo Installing required Python OCR libraries...
".venv\Scripts\python.exe" -m pip install --upgrade Pillow pytesseract
if errorlevel 1 (
    echo ERROR: Could not install Pillow/pytesseract. Check internet connection.
    pause
    exit /b 1
)

echo.
echo Running detailed Tesseract diagnostic...
".venv\Scripts\python.exe" ocr_repair.py
if errorlevel 1 (
    echo.
    echo Repair could not complete. The detailed report is:
    echo %CD%\ocr_repair_log.txt
    pause
)
endlocal
