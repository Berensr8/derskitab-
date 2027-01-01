@echo off
rem Yapay zeka modellerini kurar (istege bagli; bir kez yapilir).
rem Bilgi tutarsizligi ve yapay zeka destekli adimlar icin gerekir; program bunlar olmadan da calisir.
rem Ne yapar: Ollama yoksa kurmayi teklif eder, kapaliysa acar, eksik modelleri indirir (toplam yaklasik 15 GB).
chcp 65001 >nul
cd /d "%~dp0"
title Yapay zeka modellerini kur

call :ollama_bul
if defined OLL goto acik_mi

echo Ollama kurulu degil. Ollama, yapay zeka modellerini bu bilgisayarin icinde calistiran
echo ucretsiz bir programdir; kitaplar internete gonderilmez.
echo.
where winget >nul 2>&1
if errorlevel 1 goto elle_kur
choice /c EH /m "Ollama simdi kurulsun mu (E = evet, H = hayir)"
if errorlevel 2 exit /b 0
winget install --id Ollama.Ollama -e --accept-source-agreements --accept-package-agreements
call :ollama_bul
if not defined OLL goto elle_kur

:acik_mi
"%OLL%" list >nul 2>&1
if not errorlevel 1 goto modeller
echo Ollama aciliyor...
start "Ollama" /min "%~dp0araclar\OLLAMA_BASLAT.bat"
for /l %%i in (1,1,40) do (
    ping -n 2 127.0.0.1 >nul
    "%OLL%" list >nul 2>&1 && goto modeller
)
echo Ollama acilamadi. Bilgisayari yeniden baslatip bu dosyayi tekrar calistirin.
pause
exit /b 1

:modeller
set "EKSIK=0"
call :var bge-m3
call :var gemma4:12b-it-qat
call :var hf.co/ytu-ce-cosmos/Turkish-Gemma-9b-T1-GGUF:Q4_K_M
if "%EKSIK%"=="0" goto bitti

echo.
echo Eksik modeller indirilecek (ucu birlikte yaklasik 15 GB):
echo   bge-m3                          cumle benzerligi
echo   gemma4:12b-it-qat               ana karar modeli
echo   Turkish-Gemma-9b, YTU COSMOS    ikinci gorus
echo Modeller ekran kartinda calisir; en az 8 GB ekran karti bellegi onerilir.
echo.
choice /c EH /m "Indirme baslasin mi (E = evet, H = hayir)"
if errorlevel 2 exit /b 0
call :cek bge-m3 || goto hata
call :cek gemma4:12b-it-qat || goto hata
call :cek hf.co/ytu-ce-cosmos/Turkish-Gemma-9b-T1-GGUF:Q4_K_M || goto hata

:bitti
echo.
echo ============================================================
echo  Yapay zeka modelleri hazir. Programi INCELE.bat ile acin.
echo ============================================================
echo Program kullanilirken Ollama acik olmali. Kapaliysa program ekranda soyler;
echo acmak icin araclar klasorundeki OLLAMA_BASLAT.bat yeterli.
echo.
pause
exit /b 0

:elle_kur
echo Ollama'yi https://ollama.com/download adresinden indirip kurun,
echo sonra bu dosyayi yeniden calistirin.
pause
exit /b 1

:hata
echo.
echo Indirme tamamlanamadi. Internet baglantisini ve disk alanini kontrol edip bu dosyayi
echo yeniden calistirin; inmis olan modeller yeniden indirilmez.
pause
exit /b 1

rem --- yardimcilar ---
:ollama_bul
set "OLL="
for /f "delims=" %%p in ('where ollama 2^>nul') do if not defined OLL set "OLL=%%p"
if not defined OLL if exist "%LOCALAPPDATA%\Programs\Ollama\ollama.exe" set "OLL=%LOCALAPPDATA%\Programs\Ollama\ollama.exe"
exit /b 0

:var
"%OLL%" list 2>nul | findstr /b /i /c:"%~1" >nul || set /a EKSIK+=1
exit /b 0

:cek
"%OLL%" list 2>nul | findstr /b /i /c:"%~1" >nul && echo %~1 zaten kurulu.&& exit /b 0
echo %~1 indiriliyor...
"%OLL%" pull %~1
exit /b %errorlevel%
