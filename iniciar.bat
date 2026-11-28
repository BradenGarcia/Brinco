@echo off
rem Inicia Brinco sin dejar una consola abierta.
cd /d "%~dp0"
if not exist ".venv\Scripts\pythonw.exe" (
    echo Primero instala las dependencias:
    echo   python -m venv .venv
    echo   .venv\Scripts\pip install -r requirements.txt
    pause
    exit /b 1
)
start "" ".venv\Scripts\pythonw.exe" -m brinco
