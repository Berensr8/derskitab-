@echo off
rem Sunum baslaticisi: cift tiklayin ya da bir PDF'i bu dosyanin uzerine surukleyin.
chcp 65001 >nul
rem Bu dosya araclar klasorunde; proje klasorune gecilir.
cd /d "%~dp0.."
if not exist ".venv\Scripts\python.exe" (
    echo Program henuz kurulmamis: once ana klasordeki INCELE.bat'i acin, ilk acilista kurulum yapilir.
    pause
    exit /b 1
)
".venv\Scripts\python.exe" -m derskitabi.demo %*
echo.
pause
