# K62 sonuçları: müfredat denetimi, yeni ve tam kitaplar

- **Tarih:** 2026-12-14. Ön kayıt `testseti/k62_on_kayit.md` (5b7f04e; sapmalar §7), kilit `testseti/k62_kilit.txt`
  (16ebfea), ölçülen ürün `00337b0`. Sayım `testseti/araclar/k62_say.py` → `veri/k62/sonuc.json`.
- **Kitaplar:** Fen Bilimleri 6 (320 s., iki cilt), Sosyal Bilgiler 5 (304 s., iki cilt); projede ilk kez.
- **Okuyucular:** ChatGPT, Gemini, Claude (Sonnet, gizli sohbet); her cilt ayrı sohbet (12 sohbet). Sayım öncesi tek
  düzeltme: Claude'un tabloları `|` yerine sekmeyle ayrılmıştı; betik iki ayracı da okuyacak biçimde değişti
  (kararlar değişmedi).

## Sonuç

| Ölçü | Fen 6 | Sosyal 5 | Toplam |
|---|---|---|---|
| Sistemin "kavram yok" notu (bildirilen) | 1 (soğurma) | 0 | 1 |
| Bildirilende GEÇMİYOR | 0/1 (üç okuyucu: İŞLENİYOR; kitap "soğurulma" diyor) | — | 0/1 |
| **M2** | | | **ölçülemedi** (karar verilen < 5) |
| Kontrol kavramlarında GEÇMİYOR (sistem "geçiyor" dedi, gerçekte yok) | 0/10 | 0/10 | **0/20** |
| Kontrol kavramlarında İŞLENİYOR (çoğunluk) | 10/10 | 10/10 | 20/20 |

- Sağlamlık (yalnız ChatGPT + Gemini): aynı. Tek ayrışma: Fen 6 "zaman" (Claude YALNIZ GEÇİYOR, ikisi İŞLENİYOR).
- **İlk koşu (acbdfa7, ön kayıt §7 sapma 1):** Fen 6'da 4 not, 3'ü programın kendi ayrıştırma hatası (düzeltildi).

## K52 ile birlikte

| | K52 (Fen 7 + Sosyal 7, 1. ciltler) | K62 (Fen 6 + Sosyal 5, tam) | Birleşik |
|---|---|---|---|
| "Yok" dediklerinde gerçekten yok | 5/7 | 0/1 | **5/8 (%62,5)** |
| "Var" dediklerinde gerçekte yok | 3/8 | 0/20 | **3/28 (%10,7)** |

## Yorum (sınırlı)

- Tam kitaplarda program çok az "kavram yok" diyor (iki kitapta 1); o tek not da yanlıştı: kavram kitapta başka
  bir ekle ("soğurulma") anlatılıyor. Kavramın türetilmiş biçimlerini aramak sıradaki iyileştirme olabilir
  (sunum öncesi kod donması nedeniyle yapılmadı, ölçülmedi).
- "Var" tarafı yeni kitaplarda 20/20; K52'deki 3/8 hata Sosyal 7'nin soyut kavramlarındaydı.
- Okuyucular yapay zekâ; ölçülen, programın bu okuyucularla uyumu.
