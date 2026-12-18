# Bağımsız Değerlendirme 8 (K74, 9. ölçüm) — Sonuçlar

- **Tarih:** 2026-12-18
- **Ön kayıt:** `testseti/k74_on_kayit.md` (commit `693d1ac`, tohum `20261219`).
- **Kilit:** `testseti/bagimsiz8_kilit.txt`. Sistem çıktısı `d1e3c87`, A cevapları `c30aa0e`, A birleştirme ve kurul
  dosyaları `9c55284`, kurul cevapları `0e7e279`. Hepsi sayımdan önce.
- **Ölçülen kod:** `dbee2b8` (`9c5d22c` + sapma 1: özet adımında çökme düzeltmesi; tespit üretmeyen adım).
- **Kitaplar:** Fen Bilimleri 6 ve Sosyal Bilgiler 5, ikisi de 1. cilt. Yazım, tutarlılık ve okunabilirlik için
  geliştirmede hiç kullanılmadılar (K62'de yalnız müfredat ölçüldü).
- **Neyi ölçtü:** K52'den sonra K52 ve daha eski ölçümlere bakılarak yapılan iyileştirmeleri (K63–K73, K75).
- **Kurul:** ChatGPT, Gemini, Claude (Sonnet, gizli sohbet). Karar çoğunlukla (≥ 2/3); çoğunluk yoksa "belirsiz",
  paydan çıkar. 12 A ve 12 kurul cevabının hepsi eksiksiz.
- **Kurul uyumu (Fleiss κ):** yazım 0,55, tutarlılık 0,40, okunabilirlik 0,77 (K52: 0,50 / 0,33 / 0,66).
- **Betik:** `testseti/araclar/k74_oyla.py` → `veri/bagimsiz8/sonuc.json`

---

## 1. Ön kayıt ölçütleri

"İkili" sütunu sağlamlık hesabıdır: yalnız ChatGPT ve Gemini'nin aynı kararı verdiği maddeler.

| # | Ölçüt | Ana sonuç (3 üye) | | İkili | | K52 |
|---|---|---|---|---|---|---|
| Y1 | Yazım isabeti (B1) ≥ %35 | **20/41 = %48,8** (%34,3–%63,5) | ✓ | 20/40 = %50,0 | ✓ | %60,7 ✓ |
| Y2 | Yazım bulma (varsayılan, sayfa okuma açık) ≥ %30 | **11/33 = %33,3** (%19,8–%50,4) | ✓ | 7/27 = %25,9 | ✗ | %12,5 ✗ |
| Y3 | Güven 1,0 isabeti, 0,75'ten düşük değil | 5/5 = %100 ≥ 9/25 = %36,0 | ✓ | | ✓ | ✓ |
| Y4 | Sayfa okuma: p2 ≥ %30 ve katkı ≥ 3 ve ≥ %10 | p2 **23/60 = %38,3** (%27,1–%51,0); katkı **+6** (gereken ≥ 3 ve ≥ 3,3) | ✓ | p2 12/47 = %25,5; katkı +3 | ✗ | %31,0 ✓ |
| T1 | Öncelikli yanlış alarm kitap başına ≤ 1 | Fen 6: **5**, Sosyal 5: 0 | ✗ | 5 ve 0 | ✗ | 0 ve 0 ✓ |
| T2 | Öncelikli isabet ≥ %50 | **0/5 = %0** (%0–%43,4) | ✗ | 0/5 | ✗ | ölçülemedi |
| T3 | Tutarlılık bulma ≥ %30 | A'da gerçek çelişki 3 (< 5); bulunan 0 | ölçülemedi | 3; 0 | ölçülemedi | ölçülemedi (3; 0) |
| O1 | İşaretlilerin zor bulunma oranı ≥ %60 | **14/19 = %73,7** (%51,2–%88,2); karar verilen İ 19 < 20 | ölçülemedi | 12/16 = %75,0 | ölçülemedi | %43,3 ✗ |
| O2 | İ − D ≥ 20 puan ve Fisher p < 0,05 | D **2/30 = %6,7**; fark **67,0 puan**, p < 0,001 | ✓ | fark 68,3 | ✓ | ✓ (40,0) |

**İki hesabın ayrıştığı yerler:** Y2 ve Y4 ana hesapta tutuyor, ikili hesapta tutmuyor. İkisinde de üçüncü üyenin
(Claude) oyu sonucu eşiğin üstüne taşıyor: Y2'de ikili hesapta 10 A maddesi belirsiz kalıyor; Y4'te ikili hesapta 13
sayfa okuma maddesi belirsiz. K52'deki Y4 kırılganlığının benzeri. Ana sonuç 3 üyeli çoğunluktur (ön kayıt §3);
kırılganlık sunumda ve ürün metninde yazılır.

**O1:** Fen 6'da program yalnız 7 paragrafı zor buldu; ön kayıttaki "karar verilen İ ≥ 20" şartı tutmadı (19). Oran
eşiğin üstünde (%73,7, K52'de %43,3), ama ön kayıt gereği "ölçülemedi" yazılır.

---

## 2. Yazım ve noktalama

- **İsabet (B1, kurallar ve hakem):** 20/41 = %48,8. Güven grupları: 1,0 → 5/5; 0,75 → 9/25 = %36,0; 0,5 → 6/11 =
  %54,5. K52'de %60,7 idi; düştü ama eşiğin (%35) üstünde.
- **Sayfa okuma isabeti (B2):** 23/60 = %38,3 (108 öneriden rastgele 60). K52'de %31,0.
- **Bulma (A, 30 sayfa):** kurulun onayladığı 33 gerçek hata (Fen 6: 10, Sosyal 5: 23).
  - Sayfa okuma kapalı: 5/33 = %15,2 (K52 3/24 = %12,5).
  - Sayfa okuma açık (ürün varsayılanı): **11/33 = %33,3** (K52 6/24 = %25).
  - Düşük öncelikli tespitler dahil: 13/33.
  - Kurallarla bulunan 5 hata: "kağıt" ve "kase" (yeni şapka kuralı, K63/K75), "Anadolunun" (özel ad kesme),
    "bir kaç" (bitişik/ayrı), "birininin" (sözlükte yok). Sayfa okuma 6 hata daha ekledi.
- **B3 (yeni kural türleri, tanı):** boş. Kurallar ve hakemin gösterdiği 41 tespitin hepsi B1'e girdi.

## 3. Bilgi tutarsızlığı

- Program Fen 6'da 5 öncelikli, 2 düşük öncelikli; Sosyal 5'te 1 düşük öncelikli çelişki uyarısı verdi.
- Kurul öncelikli 5 uyarının **hiçbirini** çelişki saymadı (0/5); düşük öncelikli 3'ü de çelişki değil. K52'de program
  hiç uyarı vermemişti; bu ölçümde uyarı verdi ama hepsi yanlış alarm.
- A okumasında kurulun onayladığı 3 gerçek çelişki var (Fen 6: 2, Sosyal 5: 1); program hiçbirini bulmadı. Üçü de
  aday aşamasında kayboldu (cümleler birbirine yeterince benzemiyor). Sistemin elediği 30 aday çiftte de gerçek
  çelişki yok.
- Sonuç: K66, K67, K69 düzeltmeleri yeni kitapta işe yaramadı; çelişki kontrolü hâlâ projenin açık sorunu.

## 4. Okunabilirlik (zor paragraf)

- Program Fen 6'da 223 paragrafın 7'sini, Sosyal 5'te 209 paragrafın 12'sini zor buldu (cevapsız 0).
- Kurul işaretlilerin **14/19 = %73,7**'sini zor buldu (Fen 6: 5/7, Sosyal 5: 9/12); işaretsizlerin 2/30 = %6,7'sini.
  K52'de %43,3 ve %3,3 idi. K70 talimat değişikliği yeni kitapta da tuttu; ama örnek küçük (O1 ölçülemedi).

---

## 5. Sapmalar

1. **Sapma 1 (koşu sırasında):** Sosyal 5'in özet adımı çöktü (K64'te eklenen düşük öncelik sebebinin sade açıklaması
   yoktu). `dbee2b8` ile düzeltildi; Fen 6 yeniden koşuldu, eski çıktıyla karşılaştırıldı. Tek fark: ilk koşuda
   yapay zekânın cevap vermediği 2 sayfanın yeniden okunması (1 sayfa okuma tespiti fazla). Ayrıntı kilitte.
2. **Takvim:** ölçüm hafta sonu yerine Cuma yapıldı; düzen aynı.
3. **Betik uyarlama hataları (kurul öncesi, yalnız dosya yolları):** K52 betiklerinden uyarlanan betiklerde blok ve
   önbellek yolları ile cevap dosyası adları düzeltildi. Ayrıntı kilit 2'de.
4. **Y2 sayım satırı (sonuçtan sonra bulundu):** `k74_oyla.py` Y2'yi K52'deki gibi sayfa okuma *kapalı* bulmayla
   karşılaştırıyordu (5/33, "tutmadı"). K52'de ürün varsayılanı sayfa okuma kapalıydı; K74 ön kaydı (§4, `693d1ac`)
   Y2'yi açıkça "varsayılan, sayfa okuma açık" diye tanımlıyor. Satır ön kayıttaki tanıma çekildi (11/33, "tuttu").
   İki sayı da yukarıda yazılı; ikili hesapta Y2 her iki tanımla da tutmuyor.

## 6. Ön kayıt §7'ye göre yapılacaklar

- Y4 tuttu → sayfa okuma ürünün varsayılanında açık kalır (ikili hesapta tutmadığı yazılır).
- Y1 tuttu; B3 boş olduğu için hiçbir K63/K71/K72 türü "tutmadı" sayılmaz (ölçülemedi).
- Ürün metinleri (`ozet.py` GUVEN, `rapor.py` OLCULEN_BASARI), slaytlar ve konuşma notları K74 sayılarını en son
  ölçüm olarak yazar; K52 bir önceki ölçüm olarak yanında kalır.
- Sunumdan önce K74'e bakılarak ürün davranışı değiştirilmez.
