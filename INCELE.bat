@echo off
rem Ders Kitabi Inceleme: cift tiklayin, program tarayicida acilir.
rem Bu pencere acik kaldikca program calisir.
chcp 65001 >nul
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
    echo Program henuz kurulmamis: once KURULUM.bat dosyasina cift tiklayin.
    pause
    exit /b 1
)
title Ders Kitabi Inceleme
".venv\Scripts\python.exe" -m derskitabi.arayuz.sunucu %*
if errorlevel 1 pause
