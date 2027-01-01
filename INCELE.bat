@echo off
rem Ders Kitabi Inceleme: cift tiklayin, program tarayicida acilir.
rem Ilk acilista gereken kutuphaneler kendiliginden kurulur (internet gerekir, 2-3 dakika).
rem Bu pencere acik kaldikca program calisir.
chcp 65001 >nul
cd /d "%~dp0"
title Ders Kitabi Inceleme
if not exist ".venv\kurulum_tamam.txt" (
    echo Ilk acilis: program kuruluyor...
    echo.
    call "%~dp0araclar\KURULUM.bat" /icten
    if errorlevel 1 exit /b 1
)
".venv\Scripts\python.exe" -m derskitabi.arayuz.sunucu %*
if errorlevel 1 pause
