@echo off
rem Bilgi tutarsizligi ve yapay zeka destekli adimlar icin yerel modelleri indirir (yaklasik 15 GB).
rem Once Ollama kurulu ve acik olmali: https://ollama.com  (acmak icin bu klasordeki OLLAMA_BASLAT.bat)
chcp 65001 >nul
cd /d "%~dp0.."
title Ders Kitabi Inceleme - Yapay zeka modelleri

where ollama >nul 2>&1
if errorlevel 1 (
    echo Ollama kurulu degil. https://ollama.com adresinden kurup bu dosyayi yeniden calistirin.
    pause
    exit /b 1
)
ollama list >nul 2>&1
if errorlevel 1 (
    echo Ollama calismiyor. Once araclar klasorundeki OLLAMA_BASLAT.bat'i acin, o pencere acikken bu dosyayi yeniden calistirin.
    pause
    exit /b 1
)

echo Uc model indirilecek, toplam yaklasik 15 GB:
echo   bge-m3                      - cumle benzerligi
echo   gemma4:12b-it-qat           - ana karar modeli
echo   Turkish-Gemma-9b (YTU COSMOS) - ikinci gorus
echo Modeller ekran kartinda calisir; en az 8 GB ekran karti bellegi onerilir.
echo.
choice /c EH /m "Indirme baslasin mi (E = evet, H = hayir)"
if errorlevel 2 exit /b 0

ollama pull bge-m3 || goto hata
ollama pull gemma4:12b-it-qat || goto hata
ollama pull hf.co/ytu-ce-cosmos/Turkish-Gemma-9b-T1-GGUF:Q4_K_M || goto hata
echo.
echo Modeller hazir. Ana klasordeki INCELE.bat ile programi acabilirsiniz.
pause
exit /b 0

:hata
echo.
echo Indirme tamamlanamadi. Internet baglantisini ve disk alanini kontrol edip yeniden deneyin;
echo inmis olan modeller yeniden indirilmez.
pause
exit /b 1
