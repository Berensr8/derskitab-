# K62 ön kaydı: müfredat denetiminin yeni ve tam kitaplarda ölçümü

- **Tarih:** 2026-12-13 (bu belge, sistem bu kitaplarda çalıştırılmadan önce commit edilir).
- **Neden:** K52'de müfredat kavram isabeti 5/7 (%71,4) çıktı ama örnek çok küçüktü (tek kitaptan 7 kavram) ve
  kitaplar 1. ciltti; 2. ciltteki temalar "başka ciltte olabilir" notu aldı. K62 aynı yöntemi projede hiç
  kullanılmamış iki tam kitapta (iki cilt birlikte) tekrarlar.
- **Ölçülen ürün kodu:** `acbdfa7` (bu belgeden önceki son ürün commit'i). Ölçüm boyunca `derskitabi/`
  değişmez; betik denetler.

## 1. Kitaplar

MEB TYMM 2026-2027 baskısı, kullanıcı onayıyla `cdn.eba.gov.tr/temel-egitim/yayin/2026-2027/ktp/` adresinden
(bağlantılar tymm.meb.gov.tr kitap sayfalarında):

| Kimlik | Kitap | Dosyalar |
|---|---|---|
| `fen6` | Fen Bilimleri 6 | `fenbilimleri6-1.pdf` + `fenbilimleri6-2.pdf` |
| `sosyal5` | Sosyal Bilgiler 5 | `sosyalbilgiler5-1.pdf` + `sosyalbilgiler5-2.pdf` |

- İki cilt sırayla tek PDF'te birleştirilir (`veri/fen6.pdf`, `veri/sosyal5.pdf`); denetim bütün kitaba bakar.
- Seçim gerekçesi: projede hiç kullanılmamış iki sınıf (5, 6), iki ders; ikisinin programı yüklü. Fen 6 ile Fen 7
  aynı programın farklı sınıfları; Sosyal 5 ile Sosyal 6/7 de öyle (sınırlama olarak yazılır).
- Claude kitapların metnini okumaz: yalnız sayfa sayısı ve metin katmanı denetlenir.

## 2. Sistem

`mufredat.program_bul(bloklar, sinif)` (sınıf 6 ve 5 verilir) ve `mufredat.kavram_kontrolu` — üründe olduğu gibi.
Çıktı `veri/k62/<kitap>/mufredat_tespitler.json`; koşudan sonra kilit dosyasına (`testseti/k62_kilit.txt`) SHA-256
ile yazılır.

## 3. Doğrulama listesi (K52 §6 ile aynı)

- Sistemin bildirdiği bütün "kavram yok" maddeleri + aynı sayıda kontrol kavramı (sistemin "geçiyor" dediği,
  bildirilen kavramların temalarından; bildirilen yoksa kitap başına 10). Tohum `20261213:mufredat:<kitap>`.
  Sıra karışık, nötr kimlik (`M01…`).
- "Tema yok" notları varsa: temalar ayrıca EVET / HAYIR ile sorulur.

## 4. Doğrulayan

- Üç okuyucu: ChatGPT, Gemini, Claude (claude.ai Sonnet, gizli sohbet, proje dışı). Programın cevabını görmezler.
- Her okuyucu **her cildi ayrı sohbette** okur (kitap başına 2 sohbet; toplam 2 kitap × 2 cilt × 3 = 12 sohbet).
  Cilt metni K52'deki gibi "=== SAYFA n ===" satırlarıyla verilir. Kararlar: **İŞLENİYOR / YALNIZ GEÇİYOR /
  GEÇMİYOR**; temalar için **EVET / HAYIR**.
- **Ciltlerin birleştirilmesi (mekanik):** bir okuyucunun kitap kararı, iki cildin en güçlüsüdür
  (İŞLENİYOR > YALNIZ GEÇİYOR > GEÇMİYOR; tema için bir ciltte EVET → EVET).
- Çoğunluk 2/3; çoğunluk yoksa "belirsiz" (karar verilenlere girmez). Sağlamlık: yalnız ChatGPT + Gemini
  hemfikir olanlarla ikinci hesap.
- Etiketi ne Claude ne öğrenci koyar; sayım betikle yapılır.

## 5. Ölçüler ve ölçüt

- **M2 (ana):** bildirilen kavramlarda GEÇMİYOR / karar verilen. **Ölçüt: ≥ %60.** Karar verilen bildirilen
  kavram 5'ten azsa "ölçülemedi".
- Ayrıca yazılır: YALNIZ GEÇİYOR sayısı; kontrol kavramlarında GEÇMİYOR oranı (sistemin "geçiyor" dediği hâlde
  kitapta olmayan; K52'de 3/8); tema notlarının doğruluğu; K52 + K62 birleşik oran.

## 6. Sonuca göre yapılacak (önceden sabit)

- Sonuç ne olursa olsun slayt 13'ün müfredat satırı, konuşma notları ve sunum anlatım dosyası K62 sayılarını
  yazar (K52 geçmiş olarak kalır). Kontrol kavramlarındaki oran da notta söylenir.
- Ürün kodu bu ölçüm yüzünden değiştirilmez (sunum öncesi kod donması).

## 7. Sapmalar (okuyuculara gitmeden, hiçbir oy görülmeden yazıldı; 2026-12-14)

1. **Ölçülen kod `acbdfa7` → `00337b0`.** İlk sistem koşusunda Fen 6'nın 4 "kavram yok" notunun 3'ü programın
   kendi ayrıştırma hatasıydı: parantez içindeki virgül kavramı bölüyordu ("eşeysiz üreme (vejetatif"), programın
   sayfa numarası kavrama yapışıyordu ("beyaz ve renkli görünmesi 128"). Bu, kavram listesinden mekanik olarak
   görülüyor; kitap metnine ya da bir doğruluk bilgisine bakılmadı. Düzeltildi; önceki 7 kitabın (fen7, sosyal7,
   biyoloji9–12, kitap) notları değişmedi. İlk koşu ve sayısı (4 not, 3'ü ayrıştırma hatası) sonuçta ayrıca yazılır.
2. **Kontrol kavramı sayısı her kitapta 10.** Düzeltilmiş koşuda Fen 6'da 1, Sosyal 5'te 0 bildirilen kavram var;
   §3 kuralıyla Fen 6'ya yalnız 1 kontrol kavramı düşüyordu. Kontrol kavramları kitap başına 10, Fen 6'da bildirilen
   kavramın temalarından değil bütün temalardan (tohum aynı). Okuyucu iş yükü değişmez (12 sohbet).
3. Bildirilen kavram 5'ten az olduğundan M2 ön kayıt gereği **"ölçülemedi"** olacak; K52 + K62 birleşik oran
   ek bilgi olarak yazılır. Bu ölçümün ana sayısı kontrol kavramlarındaki GEÇMİYOR oranıdır.
