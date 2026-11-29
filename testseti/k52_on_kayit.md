# Bağımsız Değerlendirme 7 (K52) — Son bağımsız ölçüm, bütün kriterler — Ön Kayıt

- **Tarih:** 2026-11-29
- **Amaç:** İyileştirme planı 2'nin (docs/iyilestirme_plani_2026-11-24.md) son ölçümü. Şimdiye kadarki bütün
  bağımsız ölçümler (K39, K42, K45, K49, K53, K57) geliştirme verisi oldu; iyileştirmeler onlara bakılarak yapıldı.
  Bu ölçüm ürünün son hâlini hiç görülmemiş iki kitapta, dört kriterde (yazım, bilgi tutarsızlığı, okunabilirlik,
  müfredat) tek seferde ölçer. Final rapor ve ürün metinleri bu ölçümün sayılarını yazar.
- **Ölçülen ürün kodu:** sistem koşusundan hemen önceki commit; `testseti/bagimsiz7_kilit.txt`'e yazılır ve
  ölçüm boyunca `derskitabi/` değişmez (betikler denetler). Bu belgeden sonra, koşudan önce `derskitabi/`'de yalnız
  **K57 sonucuna bağlı okunabilirlik değişikliği** yapılabilir (K57 ön kaydı §3); başka her değişiklik sonuç
  belgesine sapma olarak yazılır.
- **Ürün ayarı:** ürünün varsayılanı (yazım hakemi açık, sayfa okuma kapalı; K49 kararı). Sayfa okuma ayrıca açık
  çalıştırılır, yalnız kendi katmanı (B2) ve katkısı için.
- **Rastgelelik tohumu:** `20261129` (alt seçimler `20261129:<ad>`)
- **Kilitli havuz:** `veri/bagimsiz7/havuz.json` (`testseti/araclar/k52_havuz.py`), SHA-256
  `1ff4a7d369678dfe84186ac51ffcf302bc27f5595b154d0edb369e2e7c57b74b`
- **Bu belge, ürün bu iki kitapta hiç çalıştırılmadan önce yazılıp commit edilmiştir.** Claude kitapların metnini
  okumamıştır; yalnız sayfa sayısı, metin katmanı, blok sayısı ve kapaktaki sınıf (ikisinde de 7) denetlenmiştir.

---

## 1. Kitaplar

Kullanıcı onayıyla 2026-11-29'da MEB'in resmî sitelerinden indirildi (KARARLAR "K52 hazırlık"). İkisi de 2026-2027
baskısı ve iki ciltlik kitapların 1. cildidir. Fen Bilimleri projede hiç kullanılmadı; Sosyal Bilgiler 6. sınıf
kitabı geliştirmede kullanılmıştı (K20), 7. sınıf kitabı ilk kez kullanılıyor (sınıf ve yazarlar farklı).

| Dosya | Kitap | PDF sayfa | Blok | PDF SHA-256 (ilk 16) | Bloklar SHA-256 (ilk 16, LF) |
|---|---|---:|---:|---|---|
| `veri/fen7.pdf` | Fen Bilimleri 7 (1. Kitap) | 153 | 2.888 | `e6c6ed51195dd776` | `ea5a7dac6bfb2522` |
| `veri/sosyal7.pdf` | Sosyal Bilgiler 7 (1. Kitap) | 166 | 3.760 | `f13ca1194269c6dd` | `b242317832ffa710` |

Bloklar `.venv` (PyMuPDF 1.28.2) ile `python -m derskitabi.pdf_cikarma` komutuyla çıkarıldı. Öğretim programları:
`veri/programlar/fen_programi.pdf` (SHA-256 ilk 16 `a56aab9c648f8293`) ve `veri/programlar/sosyal_programi.pdf`.

---

## 2. Ortak kurallar

- **Kurul:** ChatGPT, Gemini, DeepSeek. Her talimat yeni bir sohbette, değiştirilmeden verilir. Dosya 80 KB'ı
  aşarsa aynı sırayla bölümlere ayrılır (kimlikler değişmez). Bir modelin cevabında kimlik eksikse yalnız o bölüm
  yeniden sorulur. Karar çoğunlukla (en az 2/3); çoğunluk yoksa "belirsiz" (paydan çıkar, ayrıca yazılır).
- **A okuyucuları (sistemden bağımsız okuma):** ChatGPT, Gemini ve DeepSeek (K53'te DeepSeek sonradan eklenmişti;
  bu kez baştan ön kayıtlı). Okuyucu dosyanın tamamını okuyamadığını söylerse bu olduğu gibi raporlanır.
- **Körleme:** adaylar karışık sırada, nötr kimlikle; kaynak (sistem/A), katman, güven puanı ve sistemin önerisi
  gösterilmez.
- **Etiket:** Claude ve öğrenci etiket koymaz; oylar ve eşleşmeler betiklerle mekanik sayılır.
- **Kilit sırası:** sistem çıktısı → kilit → A okuması → A birleştirme ve kurul dosyaları → kilit → kurul →
  sayım. Her kilit, sonraki adım başlamadan commit edilir.
- **Basılı sayfa (plan 2, ilke 3):** her yazım adayının sözcükleri sayfanın glif düzeyindeki karakterlerinde aranır
  (K41-ek, K50). Bulunamayan aday "metin katmanı farkı" olarak kurula gitmez, ayrıca raporlanır. Planda önerilen
  "tartışmalı adaylara sayfa görüntüsü" uygulanmaz: K50'den beri büyük İ sorunu glif kontrolüyle mekanik
  çözülüyor ve görüntüyü üç modele yüklemek kurul yükünü çok artırır (plandan sapma, gerekçesiyle).

---

## 3. Yazım ve noktalama

K42/K45/K49 düzeni.

- **A sayfaları (bulma oranı, 30 sayfa, kilitli):**
  - Fen Bilimleri 7 (15): 18, 19, 23, 24, 29, 47, 52, 61, 71, 87, 95, 109, 113, 122, 139
  - Sosyal Bilgiler 7 (15): 14, 22, 32, 36, 70, 105, 108, 117, 119, 125, 129, 133, 142, 143, 146
  - Üç A okuyucusu bu sayfaları baştan sona okuyup hataları listeler (`testseti/bagimsiz/A_talimat.txt`).
- **B havuzu (isabet):** A dışındaki bütün sayfalar (Fen 138, Sosyal 151). Gösterilen (güven ≥ 0,5) benzersiz
  tespitler:
  - **B1 — ürün varsayılanı** (sayfa okuma dışı): 80'den fazlaysa rastgele 80 (`20261129`).
  - **B2 — sayfa okuma** (açık koşudaki `sayfa_okuma` tespitleri): 60'tan fazlaysa rastgele 60 (`20261129:sayfa_okuma`).
  - **B3 — kurallar** (tanı): B1'e girmemiş, morfoloji ve sayfa okuma dışı tespitler; alt tür başına en çok 10.
- **Ölçüler:** isabet (varsayılan) = B1'in kurul isabeti p1; sayfa okuma isabeti p2; bulma = A'daki gerçek
  hatalardan aynı sayfada gösterilen bir tespitle eşleşenlerin oranı (sayfa okuma kapalı ve açık); güven
  grupları (1,0 / 0,75 / 0,5); Wilson %95.
- **Ölçütler:**
  - Y1. İsabet (varsayılan) ≥ %35.
  - Y2. Bulma (varsayılan) ≥ %30.
  - Y3. Öncelik ters değil: B1'de güven 1,0 grubunun isabeti 0,75 grubununkinden düşük değil (grup < 5 ise
    "ölçülemedi").
  - Y4. Sayfa okuma: p2 ≥ %30 **ve** açıkken bulunan gerçek hata kapalıya göre en az 3 ve en az A gerçek hatalarının
    %10'u kadar fazla.

---

## 4. Bilgi tutarsızlığı

K53 düzeni; kurul çevresi K53'te oylamadan önce düzeltilmiş kuralla (`k53_cumle.cevre`: aynı sayfadaki komşu
satırlar " / " ile).

- **A okuması:** her kitabın bütün metni, sayfa işaretli tek düz metin (`k53_a_hazirla.py` düzeni); üç okuyucu
  çelişki çiftlerini sayfa ve aynen cümleleriyle listeler. Yerleştirme ve eşleşme K53 §2 kuralıyla (sayfa ±1,
  benzerlik ≥ 0,75 ya da ≥ 30 karakter içerme).
- **Sistem katmanları:** T1a öncelikli tespitler (güven 1,0) hepsi; T1b düşük öncelikli tespitler (tek model,
  K56) hepsi; T2 açıklamalı turda elenenler kitap başına ≤ 10; T3 hızlı turda elenen, sayıları farklı ≤ 5;
  T4 diğer ≤ 5 (`20261129:<kitap>:<katman>`).
- **Ölçüler:** isabet (T1a) ve kitap başına yanlış alarm (T1a); T1b isabeti ayrıca; bulma = A'dan gelip kurulun
  ÇELİŞKİ dediği çiftlerden T1a ∪ T1b'deki bir çiftle eşleşenlerin oranı; kayıp aşaması; aday içi kayıp (T2–T4).
- **Ölçütler:**
  - T1. Öncelikli yanlış alarm kitap başına ≤ 1 (toplam ≤ 2).
  - T2. Öncelikli isabet ≥ %50 (kurulun karar verdiği T1a çifti 5'ten azsa "ölçülemedi").
  - T3. Bulma ≥ %30 (A'da kurulun onayladığı gerçek çelişki 5'ten azsa "ölçülemedi"; sayılar yine yazılır).

---

## 5. Okunabilirlik

K57 düzeni; uyarının tanımı kilitli koddaki hâlidir (K57 sonucuna göre değişmiş olabilir; sonuç belgesinde yazılır).

- Kitap başına işaretli (İ) 15 ve işaretsiz (D) 15 paragraf (`20261129:okunabilirlik`); toplam 60. Kurul: KOLAY /
  UYGUN / ZOR (+ ZOR sebebi), hedef sınıf 7.
- **Ölçütler:**
  - O1. İşaretlilerin zor bulunma oranı ≥ %60 (karar verilen İ 20'den azsa "ölçülemedi").
  - O2. İ − D ≥ 20 puan **ve** tek yönlü Fisher p < 0,05.

---

## 6. Müfredat

Ürünün denetimi: programın 7. sınıf anahtar kavramı kitabın konu anlatımında hiç geçmiyorsa "kavram yok"; bir
temanın kavramlarının çoğu yoksa tek "tema yok / başka ciltte olabilir" notu.

- **Doğrulama listesi:** sistemin bildirdiği bütün "kavram yok" maddeleri + aynı sayıda kontrol kavramı (sistemin
  "geçiyor" dediği, bildirilen kavramların temalarından ya da yoksa kitaptaki diğer temalardan, `20261129:mufredat`;
  bildirilen kavram yoksa kitap başına 10 kontrol kavramı). Sıra karışık, nötr kimlik (`M01…`).
- **Doğrulayan:** üç A okuyucusu, kitabın bütün metniyle (tutarlılık A okumasından ayrı sohbette). Her kavram için:
  **İŞLENİYOR** (konu olarak anlatılıyor) / **YALNIZ GEÇİYOR** / **GEÇMİYOR**, varsa sayfa. "Tema yok" notları için:
  bu cilt temayı içeriyor mu: **EVET / HAYIR**. Çoğunluk 2/3.
- **Ölçüler:** kavram isabeti = bildirilen kavramlarda GEÇMİYOR / (karar verilen); YALNIZ GEÇİYOR ayrıca yazılır;
  kontrol kavramlarında GEÇMİYOR oranı (sistemin "geçiyor" dediği hâlde gerçekte olmayan); tema notlarının doğruluğu.
- **Ölçüt:** M1. Kavram isabeti ≥ %60 (karar verilen bildirilen kavram 5'ten azsa "ölçülemedi").

---

## 7. Sonuca göre yapılacak (önceden sabit)

- Sonuç ne olursa olsun ürün metinleri (`arayuz/ozet.py` GUVEN, `rapor.py` OLCULEN_BASARI) her kriterde K52
  sayılarını **ana sonuç** olarak yazar; önceki ölçümler geçmiş olarak kalır. Final rapor ana sayıları K52'den alır.
- **Y4 tutarsa** sayfa okuma ürünün varsayılanında açılır; tutmazsa kapalı kalır.
- K52'den sonra ürünün davranışı değiştirilmez (yalnız metinler); yeni iyileştirme yapılırsa final raporda
  "ölçülmemiş" diye ayrılır.
- Tutmayan ölçüt de sonuçtur: sayılar olduğu gibi yazılır (plan 2, ilke 4).

---

## 8. Kurul yükü (öğrenciden)

1. A okuması: yazım 30 sayfa (2 dosya × 3 model), tutarlılık kitap metni (2 × 3), müfredat listesi (2 × 3).
2. Kurul: yazım adayları, tutarlılık çiftleri, okunabilirlik paragrafları (her biri × 3 model, gerekirse bölümlü).

Sistem koşusu (Ollama, kitap başına ~1–2 saat; sayfa okumayla daha uzun) A okumasından önce yapılır ve kilitlenir.

---

## 9. Sınırlamalar

- Kurul gerçek uzman ya da öğrenci değildir; üç yapay zekâ modelinin çoğunluk yargısıdır. Kurul yalnız metni görür.
- İki kitap, tek sınıf düzeyi (7) ve ortaokul; lise kitaplarına genelleme sınırlıdır (geliştirme çoğunlukla lise
  kitaplarıyla yapıldı).
- İki kitap da 1. cilttir; müfredatta 2. cildin temaları "başka ciltte olabilir" notu alır ve bu ayrıca raporlanır.
- A okuyucuları uzun metinde uzak sayfalar arasındaki çelişkileri kaçırabilir; bulma oranları "A'nın bulduğu
  içinde" bir orandır.
