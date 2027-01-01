@echo off
rem Ders Kitabi Inceleme - kurulum. INCELE.bat ilk acilista bunu kendisi calistirir;
rem elle calistirmak yalniz kurulumu onarmak icin gerekir. /icten: INCELE.bat'tan cagrildi.
rem Ne yapar: uygun Python'u bulur, proje klasorunde .venv sanal ortamini kurar,
rem requirements.txt'teki kutuphaneleri indirir (yaklasik 135 MB) ve calistigini dener.
chcp 65001 >nul
cd /d "%~dp0.."
set "ICTEN="
if /i "%~1"=="/icten" set "ICTEN=1"
if not defined ICTEN title Ders Kitabi Inceleme - Kurulum

set "PY="
for %%V in (3.11 3.12 3.10) do (
    if not defined PY (
        py -%%V -c "import sys" >nul 2>&1 && set "PY=py -%%V"
    )
)
if not defined PY (
    python -c "import sys; sys.exit(0 if (3, 10) <= sys.version_info[:2] <= (3, 12) else 1)" >nul 2>&1 && set "PY=python"
)
if not defined PY goto python_yok

echo Kullanilan Python:
%PY% --version
echo.

if exist ".venv\Scripts\python.exe" goto kutuphaneler
echo Sanal ortam kuruluyor: .venv
%PY% -m venv .venv
if errorlevel 1 goto hata

:kutuphaneler
echo Kutuphaneler indiriliyor ve kuruluyor; internet gerekir, birkac dakika surebilir...
".venv\Scripts\python.exe" -m pip install --disable-pip-version-check -r requirements.txt
if errorlevel 1 goto hata

echo.
echo Kurulum deneniyor...
".venv\Scripts\python.exe" -c "import pymupdf, zemberek, openpyxl, tkinter; from MorphologicalAnalysis.FsmMorphologicalAnalyzer import FsmMorphologicalAnalyzer; print('Kutuphaneler hazir.')"
if errorlevel 1 goto hata
echo tamam> ".venv\kurulum_tamam.txt"

if defined ICTEN (
    echo Kurulum tamam.
    echo.
    exit /b 0
)
echo.
echo ============================================================
echo  Kurulum tamam. Programi acmak icin ana klasordeki INCELE.bat'a cift tiklayin.
echo ============================================================
echo.
where ollama >nul 2>&1
if errorlevel 1 (
    echo Not: Ollama kurulu degil. Yazim, dilsel karmasiklik ve mufredat denetimi
    echo onsuz da calisir. Bilgi tutarsizligi ve yapay zeka destekli adimlar icin
    echo https://ollama.com adresinden Ollama'yi kurup araclar klasorundeki MODELLERI_INDIR.bat'i calistirin.
) else (
    echo Ollama kurulu. Gereken yapay zeka modelleri icin araclar klasorundeki MODELLERI_INDIR.bat'i calistirin.
)
echo.
pause
exit /b 0

:python_yok
echo Uygun Python bulunamadi. Bu proje Python 3.11 ile gelistirildi ve denendi.
echo 3.13 ve sonrasi olmaz: kullanilan numpy 1.26 surumu onlarda kurulmuyor.
echo.
echo 1. https://www.python.org/downloads/release/python-3119/ adresinden
echo    "Windows installer (64-bit)" dosyasini indirip kurun.
echo 2. Kurulumun ilk ekraninda "Add python.exe to PATH" kutusunu isaretleyin.
echo 3. INCELE.bat'a yeniden cift tiklayin.
echo.
pause
exit /b 1

:hata
echo.
echo Kurulum tamamlanamadi. Yukaridaki hata mesajina bakin; internet baglantisini
echo kontrol edip INCELE.bat'i yeniden acin; kurulum kaldigi yerden devam eder.
echo Sorun devam ederse proje klasorundeki .venv klasorunu silip yeniden deneyin.
echo.
pause
exit /b 1
