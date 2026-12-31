@echo off
rem Sunum baslaticisi: cift tiklayin ya da bir PDF'i bu dosyanin uzerine surukleyin.
chcp 65001 >nul
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
    echo Program henuz kurulmamis: once KURULUM.bat dosyasina cift tiklayin.
    pause
    exit /b 1
)
".venv\Scripts\python.exe" -m derskitabi.demo %*
echo.
pause
