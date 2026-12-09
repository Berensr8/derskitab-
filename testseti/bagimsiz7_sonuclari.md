# Bağımsız Değerlendirme 7 (K52, son bağımsız ölçüm) — Sonuçlar

- **Tarih:** 2026-12-09
- **Ön kayıt:** `testseti/k52_on_kayit.md` (commit `6aa51e8`, tohum `20261129`)
- **Kilit:** `testseti/bagimsiz7_kilit.txt`.
  - Sistem çıktısı `eba8c8d`'de kilitlendi.
  - A cevapları `eba8bd4`'te kilitlendi; Sosyal 7 yazım tekrarı ise kilit 2'nin başında.
  - A birleştirmesi ve kurul dosyaları `e8015f7`'de kilitlendi.
  - Kurul cevapları `8851ce4` ve `8980819`'da kilitlendi.
  - Hepsi sayımdan önce kilitlendi.
- **Ölçülen kod:** `0c8e100`. Ön kayıttan sonraki iki düzeltme (`7da8010`, `0c8e100`) aşağıda, Sapmalar bölümünde.
- **Kitaplar:** Fen Bilimleri 7 ve Sosyal Bilgiler 7, ikisi de 1. cilt. Geliştirmede hiç kullanılmadılar.
- **Kurul:** ChatGPT, Gemini ve Claude (Sonnet, gizli sohbet; DeepSeek yerine). Karar çoğunlukla (≥ 2/3) verildi;
  çoğunluk yoksa madde "belirsiz" sayıldı ve paydan çıkarıldı. 12 cevabın hepsi eksiksiz.
- **Kurul uyumu (Fleiss κ):** yazım 0,50, tutarlılık 0,33, okunabilirlik 0,66 (KOLAY/UYGUN/ZOR).
- **Betik:** `testseti/araclar/k52_oyla.py` → `veri/bagimsiz7/sonuc.json`

---

## 1. Ön kayıt ölçütleri

"İkili" sütunu sağlamlık hesabıdır: yalnız ChatGPT ve Gemini'nin aynı kararı verdiği maddeler sayılır. Kural,
Claude kurula girerken kilide yazıldı.

| # | Ölçüt | Ana sonuç (3 üye) | | İkili | |
|---|---|---|---|---|---|
| Y1 | Yazım isabeti (varsayılan, B1) ≥ %35 | **17/28 = %60,7** (%42,4–%76,4) | ✓ | 16/22 = %72,7 | ✓ |
| Y2 | Yazım bulma (varsayılan) ≥ %30 | **3/24 = %12,5** (%4,3–%31,0) | ✗ | 3/21 = %14,3 | ✗ |
| Y3 | Güven 1,0 isabeti, 0,75'ten düşük değil | 4/6 = %66,7 ≥ 7/15 = %46,7 | ✓ | grup < 5 | ölçülemedi |
| Y4 | Sayfa okuma: p2 ≥ %30 ve katkı ≥ 3 ve ≥ %10 | p2 **18/58 = %31,0**; katkı **+3** (gereken ≥ 3 ve ≥ 2,4) | ✓ | p2 10/49 = %20,4; katkı +2 | ✗ |
| T1 | Öncelikli yanlış alarm kitap başına ≤ 1 | 0 ve 0 (sistem hiç öncelikli tespit vermedi) | ✓ | 0 ve 0 | ✓ |
| T2 | Öncelikli isabet ≥ %50 | karar verilen T1a çifti 0 | ölçülemedi | 0 | ölçülemedi |
| T3 | Tutarlılık bulma ≥ %30 | A'da gerçek çelişki 3 (< 5); bulunan 0 | ölçülemedi | 1; 0 | ölçülemedi |
| O1 | İşaretlilerin zor bulunma oranı ≥ %60 | **13/30 = %43,3** (%27,4–%60,8) | ✗ | 8/22 = %36,4 | ✗ |
| O2 | İ − D ≥ 20 puan ve Fisher p < 0,05 | İşaretsiz **1/30 = %3,3**; fark **40,0 puan**, p = 0,0002 | ✓ | fark 36,4, p = 0,0007 | ✓ |
| M1 | Müfredat kavram isabeti ≥ %60 | **5/7 = %71,4** (%35,9–%91,8) | ✓ | 4/5 = %80,0 | ✓ |

**İki hesap iki yerde ayrışıyor:**

- **Y3:** İkili hesapta güven 1,0 grubunda karar verilmiş aday 5'ten az kalıyor; ölçüt ölçülemiyor. Ters bir sonuç
  da çıkmıyor.
- **Y4:** Ana hesapta iki şart da sınırın hemen üstünde: p2 %31,0 ve katkı tam 3. İkili hesapta ikisi de sınırın
  altında. Y4'ün "tuttu" sonucu, kurulun üçüncü üyesine bağlı ve kırılgan.

**Önceden sabitlenen karar (ön kayıt §7):**

- Ana sonuç 3 üyeli çoğunluktur. Y4 tuttuğu için sayfa okuma ürünün varsayılanında açılır.
- Kırılganlık (ikili hesapta tutmaması) final raporda ve ürün metninde yazılır.
- Ürün metinleri, her kriterde K52 sayılarını ana sonuç olarak yazar.

---

## 2. Yazım ve noktalama

### İsabet (B: A dışındaki sayfalar)

- **Nüfus:** varsayılanda gösterilen tespit (sayfa okuma hariç) N1 = 31 (Fen 12, Sosyal 19). Hepsi kurula gitti
  (B1 = 31); B3 kural örneklemi bu yüzden boş. Sayfa okuma tespiti N2 = 85 (Fen 32, Sosyal 53); bunlardan rastgele
  60'ı kuruldaydı (B2). Metin katmanı farkı 0 aday.
- **Kitaba göre:**

| | Fen 7 | Sosyal 7 |
|---|---|---|
| B1 (varsayılan) | 6/11 = %54,5 (belirsiz 1) | 11/17 = %64,7 (belirsiz 2) |
| B2 (sayfa okuma) | 8/25 = %32,0 (belirsiz 1) | 10/33 = %30,3 (belirsiz 1) |

- **Güven (B1):** 1,0 → 4/6; 0,75 → 7/15; 0,5 → 6/7. 0,5 grubu en isabetli çıktı. Bu gruptaki tespitlerin hepsi
  kesme işareti ve "ya da" kurallarından geliyor (özel ad kesmesi 3/3, gereksiz kesme 2/3).
- **Yanlış alarmların sebebi:** B1'deki 11 "hata değil"in 8'i, sözlük dışı kelime (morfoloji, güven 0,75)
  tespitlerinden geliyor. Bunlar özel ad, okunuş ya da eski yazım: "newton", "nivtın", "yedikule", "örfî",
  "kilisesi'ne" gibi. Morfoloji tespiti 7 hata, 8 hata değil verdi.

### Bulma (A: 30 sayfa, üç okuyucu)

- Okuyucuların 76 satırı 40 maddede birleşti. Bunun 1 satırı dayanaksız sayıldı (sayfa metninde yok).
- Kurul 24 maddeye HATA dedi (Fen 10, Sosyal 14); 11'ine hata değil dedi, 5'i belirsiz kaldı.
- **Varsayılan ayarda (sayfa okuma kapalı) bulunan 3 madde:**
  - "yaştasın!(...)" — noktalama ve boşluk
  - "almıştır. (Görsel 3.38)." — parantez ve nokta
  - "faliyetler" — sözlük dışı kelime
- **Sayfa okuma açıkken eklenen 3 madde:** "gökcisimlerini", "ilişkilisini", "Mektebi Sanayi-1888". Toplam
  6/24 = %25,0 (%12,0–%44,9).
- **Bulunamayan 18 maddenin çoğu sistemin kurallarının kapsamı dışında:**
  - noktalı virgül ve virgül kullanımı (7)
  - özel ad ve kurum adında büyük-küçük harf ("Bu Kongrede", "Katolik Kilisesi'nin", "Ayasofya medresesi",
    "Tanzimat döneminde")
  - "James Webb Uzay Teleskobundan" (kesme işareti eksik)
  - "arttırmak"
  - "Lâle Devri'nde"
  - tırnak uyumsuzluğu
  - "tüm gök cisimlerin" (ek eksik)
  - "kalınmaması vazettiği"

---

## 3. Bilgi tutarsızlığı

- **Sistem iki kitapta da hiç çelişki bildirmedi:** T1a ve T1b ikisi de 0. Aday çiftler var (Fen 1033,
  Sosyal 1302), ama yerel model hiçbirine "çelişki" demedi. Bu yüzden T1 kendiliğinden tuttu: hiç tespit yoksa
  yanlış alarm da olmaz. T2 ölçülemedi.
- **Aday içi kayıp:** elenen çiftlerden kurula giden 31 örnekte (T2 11, T3 10, T4 10) kurul hiç çelişki bulmadı.
  Tahmini kayıp 0.
- **A okuması:** üç okuyucu 66 benzersiz çift buldu. Okuyucuya göre: ChatGPT 51, Claude 40, Gemini 10 (bir çifti
  birden çok okuyucu bulabildiği için toplam 66'dan büyük). Kurul bunların yalnız **3'üne** ÇELİŞKİ dedi; 5'i
  belirsiz kaldı. Okuyucu çiftlerinin çoğunu kurul "kitabın bilgisi değil" diye ayırdı: ikinci cümle, öğrencinin
  doğru/yanlış diye işaretleyeceği bir etkinlik maddesi. Kuruldaki 96 çiftin tamamında üç üye bu kararı 47–49 kez
  verdi.
- **Üç gerçek çelişki ve sistemde kaybolduğu aşama:**
  - **Ç028**, Fen s.45, yıldız kümesi ile takımyıldızın tanımı. Sistem bu çifti aday olarak buldu, ama
    elemelerde (T4) düştü.
  - **Ç003**, Sosyal s.116 / s.101, Rönesans'ın başladığı yüzyıl. Aday değildi; benzerlik eşiğinin altında
    kaldı.
  - **Ç091**, Sosyal s.105 / s.157, Preveze kutlama tarihi. Aday değildi; bilgi cümlesi olarak seçilmedi.
- **Sonuç:** T3 ölçülemedi (gerçek çelişki < 5). Sayılar yine de yazılıyor: bulunan 0/3.
- **Kurula gitmeyen satır (Goddard):** A'da 8 satır kitaptaki bir cümleye yerleşmedi. Bunlardan biri, üç
  okuyucunun da bildirdiği Goddard satırı (Fen s.51, "(1942-2018)"). Kitapta başlık üç ayrı satıra bölünmüş: ad,
  okunuş ve yıllar. Okuyucunun yazdığı tek cümle bu satırların hiçbirine yeterince benzemedi. Kurul bu satırı
  görmediği için sayıma girmedi.
  - Goddard'ın yaşam yılları genel kaynaklarda 1882–1945'tir. Burada büyük ihtimalle kitapta bir bilgi hatası
    var, ama ölçümün dışında kaldı.
  - Sistem de bu hatayı bulamazdı: yıllar ayrı bir satırda duruyor ve "bilgi cümlesi" sayılmıyor.

---

## 4. Okunabilirlik

- **Değerlendirilen paragraflar:**
  - Fen 7: 245 paragraf, 20'si işaretli.
  - Sosyal 7: 236 paragraf, 22'si işaretli.
  - Modelin cevapsız bıraktığı paragraf yok.
- **Kitaba göre:**

| Kitap | İşaretli zor | İşaretsiz zor |
|---|---|---|
| Fen 7 | 5/15 | 0/15 |
| Sosyal 7 | 8/15 | 1/15 |

- **K57 ile karşılaştırma:** K57'de (eski tanım) işaretli %20,0 ve işaretsiz %17,8 zor bulunmuştu; uyarı zor
  paragrafı ayırt etmiyordu. K57'den sonra uyarı yeniden tanımlandı (K58). K52'de işaretli %43,3, işaretsiz %3,3:
  uyarı artık zor paragrafı belirgin biçimde ayırıyor (O2). Ama işaretlilerin yarıdan fazlası yine "zor" bulunmadı
  (O1 tutmadı).

---

## 5. Müfredat

Kurul yok; doğrulayan üç A okuyucusu (kitabın bütün metniyle).

- **Sosyal 7:**
  - **Bildirilen 8 kavram:**
    - GEÇMİYOR: yasama, laik devlet, kuvvetler ayrılığı, siyasi parti, bilimsel etik. Bunlarda sistem haklı.
    - İŞLENİYOR: cihad. Kitapta "gaza" adıyla anlatılıyor.
    - YALNIZ GEÇİYOR: girişimcilik.
    - Belirsiz: üretim-dağıtım-tüketim.
    - Kavram isabeti 5/7.
  - **8 kontrol kavramı** (sistem "geçiyor" demişti): 3'ü aslında GEÇMİYOR (kuvvetler birliği, genel oy ilkesi,
    hukuk devleti), 4'ü YALNIZ GEÇİYOR, 1'i İŞLENİYOR. Sistemin "geçiyor" kontrolü gevşek: kelime sözlükte ya da bir
    bulmaca ipucunda geçince kavramı var sayıyor.
- **Fen 7:**
  - Sistem kavram eksiği bildirmedi.
  - 10 kontrol kavramının 10'u da İŞLENİYOR.
  - 4 tema notunun 4'ü doğru: programın 4.–7. temaları bu ciltte yok, üç okuyucu da HAYIR dedi.

---

## 6. Sapmalar ve notlar

Hepsi sayımdan önce kilide yazıldı.

1. **Ölçülen kod:** ön kayıttan sonra iki düzeltme yapıldı. `7da8010`, inceleme ekranındaki bir çökmeyi
   düzeltiyor. `0c8e100`, özel ad kesmesinde çalıştırmadan çalıştırmaya değişen sonucu düzeltiyor; aynı girdi artık
   her seferinde aynı çıktıyı veriyor. Hat 8 farklı tohumla tekrarlandı ve çıktı aynı kaldı (`k52_tekrar.py`).
2. **Üçüncü okuyucu ve kurul üyesi:** DeepSeek'in yerine Claude (Sonnet, gizli sohbet). Sebep: DeepSeek'in kullanım
   hakkının çabuk bitmesi. Sağlamlık hesabı bu yüzden eklendi.
3. **Sosyal 7 yazım A okuması** önce yanlış dosyayla (kitabın bütün metni) yapıldı. Doğru PDF'le tekrarlandı; eski
   cevaplar kilitli tutuldu, ama kullanılmadı.
4. **K045:** ChatGPT'nin yazım cevabında K045 satırı yoktu. Yalnız o satır aynı sohbette yeniden soruldu.
5. **Yazım A birleştirmesi:** K49'da elle yapılmıştı, K52'de mekanik kurallarla yapıldı. Kurallar kurul
   cevaplarından önce iki kez düzeltildi: satır sonu tiresi ve tırnak biçimi. İkinci düzeltme olmasaydı, kurulun
   HATA dediği tırnak uyumsuzluğu (Sosyal s.32) elenmiş olacaktı.
6. **Gözlem (ürün değişmedi):** Fen programındaki "elektroskop" kavramına PDF'ten "ÖĞRENCİ PROFİLİ" başlığı
   yapışıyor. A dosyasında yalnız görünüm temizlendi.
