# Ders Kitaplarında İçerik ve Tutarlılık Hatalarının Otomatik Tespiti

PDF biçimindeki Türkçe ders kitaplarını dört kritere göre inceleyen program
(Ondokuz Mayıs Üniversitesi, Yazılım Geliştirme I dersi projesi; Beren Sarı).

1. **Yazım ve noktalama**: TDK kuralları, iki biçimbilim çözümleyicisi (Starlang, Zemberek), isteğe bağlı yerel yapay zekâ
2. **Dilsel karmaşıklık**: Türkçe okunabilirlik formülleri, isteğe bağlı yerel yapay zekâ
3. **Müfredat uyumu**: MEB öğretim programının anahtar kavramları kitapta geçiyor mu
4. **Bilgi tutarsızlığı**: aynı kitap içinde birbiriyle çelişen bilgi cümleleri (yerel yapay zekâ)

Her bulgu için sayfa, ilgili metin ve açıklama gösterilir. Sonuçlar tarayıcıda, kitabın üzerine not düşülmüş bir
PDF'te ve bir Excel raporunda verilir. Bulgular kesin hata değil, editörün bakması önerilen yerlerdir.

Program şunları denetlemez: bilgilerin dış kaynaklara göre doğruluğu, anlatım bozukluğu, görsel ve tablolar,
kitabın her yerde aynı biçimde tekrarladığı bir yanlış.

## Hızlı başlangıç (Windows)

**Gerekenler**

- Windows 10 ya da 11
- [Python 3.11](https://www.python.org/downloads/release/python-3119/) ("Windows installer (64-bit)").
  Program 3.11 ile geliştirildi ve denendi (3.10 ve 3.12 denenmedi); **3.13 ve sonrası olmaz**, kullanılan numpy
  sürümü onlarda kurulmuyor.
  Kurulumun ilk ekranında **"Add python.exe to PATH"** kutusunu işaretleyin.
- Kurulum sırasında internet (kütüphaneler yaklaşık 135 MB; kurulum 2–3 dakika)
- İsteğe bağlı: yapay zekâ adımları için [Ollama](https://ollama.com), modeller için yaklaşık 15 GB disk ve
  en az 8 GB belleği olan bir ekran kartı

**Adımlar**

1. Projeyi indirin: GitHub sayfasında **Code → Download ZIP**, sonra ZIP'i bir klasöre çıkarın.
   Ya da: `git clone https://github.com/Berensr8/derskitab-.git`
2. Ana klasördeki **`INCELE.bat`** dosyasına çift tıklayın. Programı açmak için gereken tek dosya budur.
   - **İlk açılışta** önce kurulum kendiliğinden yapılır: Python bulunur, proje klasöründe `.venv` adlı bir sanal
     ortam kurulur, kütüphaneler indirilir (2–3 dakika). Uygun Python yoksa pencere ne yapılacağını yazar.
   - Sonra program tarayıcıda açılır (`http://127.0.0.1:8770`; yalnız bu bilgisayardan erişilir, kitap internete
     gönderilmez). Açılan siyah pencere açık kaldıkça program çalışır. Sonraki açılışlar doğrudan programı açar.
3. Tarayıcıda kitabın PDF'ini seçin, incelenecek sayfaları ve kriterleri işaretleyin, sonuçların kaydedileceği
   klasörü seçip incelemeyi başlatın. Adımlar ekranda ilerledikçe görünür.

Ders kitabı PDF'leri bu projede yok (telif ve boyut). MEB ders kitapları
[tymm.meb.gov.tr](https://tymm.meb.gov.tr) adresinden indirilebilir.

**Yapay zekâ adımları (isteğe bağlı)**

1. Ana klasördeki **`YAPAY_ZEKA_MODELLERINI_KUR.bat`** dosyasına çift tıklayın (bir kez). Ollama kurulu değilse
   kurmayı teklif eder ([Ollama](https://ollama.com): modelleri bu bilgisayarın içinde çalıştıran ücretsiz program),
   kapalıysa açar, sonra eksik modelleri onay sorarak indirir (yaklaşık 15 GB).
2. `INCELE.bat` ile programı açın; yapay zekâ adımları artık çalışır. Program kullanılırken Ollama açık olmalı;
   kapalıysa ekranda yazar, açmak için `araclar\OLLAMA_BASLAT.bat` yeterli.

Ollama olmadan da program açılır ve çalışır. Ollama kapalıysa ya da modeller eksikse ilgili adım atlanır ve ekranda
sebebi yazar.

| Kriter | Ollama olmadan | Ollama ile ek olarak |
|---|---|---|
| Yazım ve noktalama | Kurallar ve sözlüklerle çalışır | Şüpheli kelimeler yapay zekâya sorulur; istenirse her sayfa yapay zekâyla okunur |
| Dilsel karmaşıklık | Formüllerle en zor paragraflar işaretlenir | Paragrafların zorluğuna yapay zekâ karar verir |
| Müfredat uyumu | Çalışır (Biyoloji, Fen Bilimleri, Sosyal Bilgiler kitapları) | — |
| Bilgi tutarsızlığı | Çalışmaz | Çalışır |

Ollama olmadan bir kitap birkaç dakika sürer: 185 sayfalık Biyoloji 9 kitabı 2,5 dakikada incelendi.
Yapay zekâ adımları uzun sürer: 160–330 sayfalık üç kitapta bütün adımlar açıkken bir kitap 2 ile 5 saat arasında
sürdü (Intel i7-13650HX, 32 GB, RTX 4060 Laptop). Uzun işlerden önce bilgisayarı şarja takın.

## Başka sistemlerde ve terminalden çalıştırma

`.bat` dosyaları yalnız Windows içindir. Linux ya da macOS'ta (Python 3.11 ve tkinter kurulu olmalı):

```bash
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m derskitabi.arayuz.sunucu          # tarayıcıda açılır
```

Windows'ta elle kurulum: `py -3.11 -m venv .venv`, sonra `.venv\Scripts\python.exe -m pip install -r requirements.txt`.

## Testler

```bash
.venv\Scripts\python.exe -m unittest discover -s testler
```

Birim testleri yapay zekâ ya da kitap PDF'i gerektirmez; yaklaşık 20 saniyede biter.
Sistemin başarısını ölçen kilitli test setleri ve sonuçları `testseti/` klasöründedir (`*_sonuclari.md`).

## Klasör yapısı

| Klasör / dosya | İçerik |
|---|---|
| `derskitabi/` | Programın kodu: PDF'ten metin çıkarma, kriterler, raporlar, arayüz (`arayuz/`) |
| `testler/` | Birim testleri |
| `testseti/` | Kilitli test setleri, ön kayıtlar, ölçüm sonuçları ve bunları üreten betikler |
| `kaynaklar/` | Dış kaynaklar: kelime sıklık listesi, MEB öğretim programları (`programlar/`); kaynakları `BENIOKU.md`'de |
| `belgeler/` | Proje tanımı |
| `INCELE.bat` | Programı açar; ilk açılışta kurulumu da yapar |
| `YAPAY_ZEKA_MODELLERINI_KUR.bat` | İsteğe bağlı: Ollama'yı ve yapay zekâ modellerini kurar (bir kez) |
| `araclar/` | Gerekirse kullanılan yardımcılar (aşağıda) |

`araclar/` klasöründekiler:

| Dosya | Ne zaman |
|---|---|
| `OLLAMA_BASLAT.bat` | Ollama kapalıysa açar (bilgisayarı zorlamayacak ayarlarla) |
| `KURULUM.bat` | Kurulumu onarmak için; normalde INCELE.bat kendisi çalıştırır |
| `DEMO.bat` | Aynı incelemenin konsol sürümü (çıktılar `veri/demo/<kitap>/`) |
| `GECE_EGITIM.bat` | Yazım modeli deneyi (ürün kullanmaz; geliştirici için; `requirements-egitim.txt`) |

Program çalışırken iki klasör kendiliğinden oluşur, git'e eklenmez: `veri/` (yapay zekâ cevaplarının önbelleği)
ve `incelemeler/` (geçmiş incelemeler).

## Çıktılar

- **Ekranda özet:** her kriter için sade cümlelerle özet ve örnek alıntılar. Örneklerin yanındaki "s. 45 →"
  bağlantısı sayfa sayfa inceleme ekranında o sayfayı açar; "Tek tek incele" bütün bulguları önceliğe göre listeler.
  Bütün incelemeler **Geçmiş**'te kalır.
- **Notlu PDF** (`<kitap>_notlu.pdf`): kitabın kendisi, bulgular üzerinde standart PDF yorum notu olarak (Acrobat,
  Edge, Foxit… her okuyucuda açılır; kitabın metni değişmez). Kırmızı dalgalı çizgi = yazım, turuncu çerçeve = dilsel
  karmaşıklık, mor vurgu = çelişen cümleler (kenardaki "↔ s. 45" etiketi karşı cümleye götürür), yeşil not = müfredat.
- **Excel raporu** (`<kitap>_rapor.xlsx`): Özet sayfası (kriter başına bulgu sayıları, okunabilirlik puanları,
  sistemin ölçülmüş başarısı) ve Tespitler sayfası (her satır bir bulgu). Sarı "Editör kararı" sütunu
  (Hata / Hata değil / Emin değilim) doldurulunca özet isabet oranını kendisi hesaplar.

## Kriterlerin ayrıntısı

- **Yazım:** kelimeler iki biçimbilim çözümleyicisiyle denetlenir, TDK kuralları (de/da, ki, mi, büyük harf,
  noktalama işaretinden önce/sonra boşluk, tırnak ve kesme işareti) uygulanır. Kitabın kendi sözlüğünde açıklanan
  terimler, alıntılar (şiir, eski metin, replik) ve PDF'ten metin çıkarılırken parçalanan kelimeler silinmez,
  sebebiyle birlikte düşük önceliğe iner. Ollama hazırsa şüpheli kelimeler yerel modele danışılır; modelin
  "muhtemelen doğru" dediği bulgular soluk ve düşük öncelikli gösterilir.
- **Dilsel karmaşıklık:** Ateşman, Çetinkaya-Uzun ve Bezirci-Yılmaz formülleriyle kitabın genel düzeyi hesaplanır;
  kitabın en zor paragrafları işaretlenir.
- **Müfredat (K31):** kitabın MEB öğretim programı (`kaynaklar/programlar/`, TYMM) ve sınıfı (kapaktan) bulunur;
  programın anahtar kavramlarından kitabın konu anlatımında hiç geçmeyenler bildirilir. Bir temanın kavramlarının
  çoğu yoksa tek not verilir: "tema kitapta işlenmemiş ya da başka bir ciltte".
- **Bilgi tutarsızlığı:** benzer cümle çiftleri bulunur (bge-m3), iki ayrı yerel model (gemma4, Turkish-Gemma)
  çelişki olup olmadığına karar verir. İkisi de çelişki derse yüksek, yalnız biri derse düşük öncelik.
  Kitabın PDF'inin yanında önceden hesaplanmış sonuç (`<kitap>_tutarlilik_adaylar.json`) varsa o kullanılır.

## Adımları tek tek çalıştırma (geliştirici için)

```bash
# 1. PDF'ten blokları çıkar -> veri/kitap_bloklar.json
.venv\Scripts\python.exe -m derskitabi.pdf_cikarma veri\kitap.pdf
# 2. Okunabilirlik
.venv\Scripts\python.exe -m derskitabi.kriterler.okunabilirlik veri\kitap_bloklar.json
# 3. Yazım (--hakem: kelime bulguları yerel modele danışılır)
.venv\Scripts\python.exe -m derskitabi.kriterler.yazim veri\kitap_bloklar.json --hakem
# 4. Bilgi tutarsızlığı (Ollama gerekir)
.venv\Scripts\python.exe -m derskitabi.kriterler.tutarlilik veri\kitap_bloklar.json
# Müfredat (program ve sınıf otomatik bulunur)
.venv\Scripts\python.exe -m derskitabi.kriterler.mufredat veri\kitap.pdf

# Notlu PDF ve Excel raporu
.venv\Scripts\python.exe -m derskitabi.pdf_notlari veri\kitap.pdf --hakem
.venv\Scripts\python.exe -m derskitabi.rapor veri\kitap.pdf --hakem
# Editörün doldurduğu Excel raporunu okuyup isabet oranını yazmak
.venv\Scripts\python.exe -m derskitabi.rapor --oku veri\kitap_rapor.xlsx

# Sistemin gözünden PDF: bloklar, cümleler ve bulgular kitabın üzerine çizilir
.venv\Scripts\python.exe -m derskitabi.gorsellestir veri\kitap.pdf --sayfalar 28-35
# Etkileşimli inceleyici (tek HTML dosyası): her kelimede araçların kararı, karşılaştırılan cümleler
.venv\Scripts\python.exe -m derskitabi.inceleyici veri\kitap.pdf --sayfalar 13-32
# Modelin kararlarını terminalde adım adım gösterme
.venv\Scripts\python.exe -m derskitabi.karar_goster "incelemeler\<inceleme klasörü>"

# Değerlendirme (kilitli test setleri; ölçümde kullanılan kitap PDF'leri veri/ klasöründe olmalı)
.venv\Scripts\python.exe -m derskitabi.degerlendirme_yazim --set gelistirme --hakem
.venv\Scripts\python.exe -m derskitabi.degerlendirme_okunabilirlik
.venv\Scripts\python.exe -m derskitabi.degerlendirme --set gelistirme
```

## Lisans

AGPL-3.0 (metni: [LICENSE](LICENSE)). Sebebi kullanılan kütüphaneler: PyMuPDF AGPL-3.0, Starlang GPL-3.0
lisanslıdır; bunları kullanan proje de açık kaynak kalmalıdır. Diğerleri (Zemberek Apache 2.0, openpyxl MIT) buna
engel değildir. `kaynaklar/` içindeki dosyaların kaynakları ve lisansları `kaynaklar/BENIOKU.md`'dedir.
