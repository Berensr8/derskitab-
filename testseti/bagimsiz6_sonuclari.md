# Bağımsız Değerlendirme 6 (K57, okunabilirlik) — Sonuçlar

- **Tarih:** 2026-11-29
- **Ön kayıt:** `testseti/k57_on_kayit.md` (commit `b13dd3f`, tohum `20261126`)
- **Kilit:** `testseti/bagimsiz6_kilit.txt`. Örneklem, anahtar ve kurul dosyası `9fc7664`'te; kurul cevapları ve
  üçüncü üye sapması `4272b47`'de, ikisi de sayımdan önce kilitlendi.
- **Ölçülen kod:** `379c847` (okunabilirlik kodu ölçüm boyunca değişmedi)
- **Kitaplar:** Tarih 9, Coğrafya 9, Biyoloji 12 (okunabilirlik geliştirilirken hiç kullanılmadılar)
- **Örneklem:** kitap başına 15 işaretli (İ) ve 15 işaretsiz (D) paragraf, toplam 90; karışık sıra, nötr kimlik.
- **Kurul:** ChatGPT, Gemini, Claude (çoğunluk ≥ 2/3). Üç cevapta da 90 kararın hepsi var. Fleiss κ = 0,571.
- **Betik:** `testseti/araclar/k57_oyla.py` → `veri/bagimsiz6/sonuc.json`

---

## 1. Ön kayıt ölçütleri

| # | Ölçüt | Sonuç | Tuttu mu? |
|---|---|---|---|
| 1 | İşaretlilerin zor bulunma oranı ≥ %60 | **9/45 = %20,0** (%95 Wilson %10,9–%33,8) | ✗ |
| 2 | İ − D ≥ 20 puan ve Fisher p < 0,05 | İşaretsiz **8/45 = %17,8** (%9,3–%31,3); fark **2,2 puan**, p = 0,50 | ✗ |

**Sağlamlık (Claude hariç):** ChatGPT ve Gemini'nin hemfikir olduğu paragraflarda işaretli 6/36 (%16,7),
işaretsiz 8/44 (%18,2); fark −1,5 puan, p = 0,68. Sonuç üçüncü üyeye bağlı değil.

**Önceden sabitlenen karar:** ürün metinleri K57 sayılarını yazar; K57 geliştirme verisi olur; uyarı kurulun
verdiği sebeplere göre yeniden tanımlanır, gerçek etkisi K52'de ölçülür.

---

## 2. Kitap kitap

| Kitap | İşaretli zor | İşaretsiz zor |
|---|---|---|
| Tarih 9 | 4/15 | 2/15 |
| Coğrafya 9 | 2/15 | 4/15 |
| Biyoloji 12 | 3/15 | 2/15 |

---

## 3. Tanı (ölçüt değil)

- **Zor sebepleri (oy):** işaretli ve zor bulunan paragraflarda SOYUT 10, TERİM 7, UZUN CÜMLE 7. İşaretsiz ve zor
  bulunanlarda DİĞER 14, TERİM 6, SOYUT 2.
- **İşaretsizlerdeki "zor"ların çoğu paragraf değil:** işaretsiz 8 "zor" paragrafın 5'inde çoğunluğun sebebi DİĞER
  (ör. O01: "anlamlı bir metin yok, yalnızca bozuk çıkarılmış harf ve kısaltma parçaları var"). Bunlar PDF'ten
  bozuk çıkan blokların paragraf sayılmasından geliyor. Bunlar çıkarılınca işaretsizlerde gerçek zor oranı 3/40
  (%7,5) olur; işaretlilerde 9/45 (%20). Bu sonradan yapılmış bir hesaptır, ölçüt değildir.
- **Kolay bulunanlar:** çoğunluğun KOLAY dediği paragraf işaretlilerde 6, işaretsizlerde 18. İşaret, kolay
  paragrafları biraz ayırıyor ama zor paragrafı bulmuyor.
- **Ayırt etme gücü (AUC, kurulun ZOR kararına göre):** Ateşman 0,49; Çetinkaya-Uzun 0,49; Bezirci-Yılmaz 0,49;
  kelime/cümle 0,48; hece/kelime 0,43; sık kullanılmayan kelime oranı (Türkçe ilk 10.000 kelime dışı) 0,60.
  Klasik formüllerin hiçbiri kurulun "zor" yargısını yazı turadan iyi ayırt etmiyor.

---

## 4. Ön kayıttan sapmalar

1. **Üçüncü kurul üyesi Claude.** Ön kayıtta DeepSeek vardı. DeepSeek'in kullanım hakkı bittiği için öğrenci
   Claude'u yeni ve bağlamsız bir sohbette kullandı. Claude sistemi geliştiren modelle aynı aileden olduğu için
   bağımsızlığı daha zayıftır. Bu yüzden sayımdan önce bir sağlamlık kuralı yazıldı (yalnız ChatGPT ve Gemini
   hemfikir); iki hesap aynı sonucu verdi.

---

## 5. Sınırlamalar

- Kurul gerçek öğrenci değil; yapay zekâ modellerinin "sınıf düzeyine göre zorluk" yargısı.
- Paragraf kitaptaki yerinden ayrı okundu; daha önce öğretilmiş terimler görülmedi.
- Zor bulunan paragraf sayısı az (17/90); oranların aralıkları geniş.

---

## 6. Sonraki işler

1. Ürün metinleri K57 sayılarıyla güncellendi (`arayuz/ozet.py`, `rapor.py`).
2. Okunabilirlik uyarısını yeniden tanımlamak (geliştirme verisi K57): PDF'ten bozuk çıkan blokları paragraf
   saymamak; terim yoğunluğu gibi kurulun sebeplerine uygun ölçüleri denemek. Gerçek etki K52'de ölçülür.
