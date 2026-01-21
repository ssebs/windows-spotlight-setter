@echo off
:: Check for admin privileges
net session >nul 2>&1
if %errorlevel% neq 0 (
    :: Create VBScript to elevate
    echo Set UAC = CreateObject^("Shell.Application"^) > "%temp%\elevate.vbs"
    echo UAC.ShellExecute "%~f0", "", "", "runas", 1 >> "%temp%\elevate.vbs"
    "%temp%\elevate.vbs"
    del "%temp%\elevate.vbs"
    exit /b
)

:: Run the script with admin privileges
cd /d "%~dp0"
python .\spotlight_lockscreen.py
pause
