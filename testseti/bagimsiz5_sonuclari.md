# Bağımsız Değerlendirme 5 (K53, tutarlılık) — Sonuçlar

- **Tarih:** 2026-11-25
- **Ön kayıt:** `testseti/k53_on_kayit.md` (commit `38f4478`, tohum `20261125`)
- **Kilit:** `testseti/bagimsiz5_kilit.txt`. Sistem çıktısı ve örneklem `d1955f6`; A cevapları, A birleştirmesi ve
  kurul anahtarı `480c4f5`; çevre düzeltmesi `6f8c2a5`. Bu üçü de kurula gitmeden önce kilitlendi. Kurul cevapları
  `91af047`'de, sayımdan önce kilitlendi.
- **Ölçülen kod:** `1af6d4d` (ürünün tutarlılık hattı; `derskitabi/` Tarih 9 koşusunda `38f4478`, öteki iki
  kitapta `076349c` ile aynı)
- **Kitaplar:** Tarih 9, Coğrafya 9, Biyoloji 12 (tutarlılık geliştirilirken hiç kullanılmadılar)
- **Betikler:** `testseti/araclar/k53_*.py`. Sayım `k53_oyla.py` ile yapıldı → `veri/bagimsiz5/sonuc.json`.
- **Kurul:** ChatGPT, Gemini, DeepSeek. 209 çift oylandı (sistem örneklemi 148 + A 61; ikisinde ortak çift yok).
  Bir çiftin sonucu için 3 oydan en az 2'si gerekti. Üç cevapta da 209 kararın hepsi var.
- **Kurul uyumu:** Fleiss κ = 0,267. İkili ham uyum %86–%91 (ChatGPT–Gemini %88, κ 0,38; ChatGPT–DeepSeek %86,
  κ 0,18; Gemini–DeepSeek %91, κ 0,24). κ'nın düşük olması çiftlerin çok büyük kısmının "çelişki değil" olmasından
  kaynaklanıyor: modeller az sayıdaki "çelişki" ve "emin değilim" kararlarında ayrışıyor.

---

## 1. Ön kayıt ölçütleri

| # | Ölçüt | Sonuç | Tuttu mu? |
|---|---|---|---|
| 1 | Kitap başına yanlış alarm ≤ 1 (toplam ≤ 3) | **57 yanlış alarm, kitap başına 19** (Tarih 32, Coğrafya 12, Biyoloji 13) | ✗ |
| 2 | İsabet ≥ %50 | **0/57 = %0** (%95 Wilson %0–%6,3); 1 çift belirsiz | ✗ |
| 3 | Bulma ≥ %30 (yalnız Gemini + ChatGPT çiftleri) | **0/5 = %0** (%0–%43,4) | ✗ |

**Önceden sabitlenen kararlar:**

- Ürün metinleri K20'nin yanına K53'ün gerçek kitap sayılarını yazar.
- Ölçüt 1 tutmadı. Bu yüzden H2'nin iyileştirmesi önce yanlış alarm türlerine yapılır.
- Ölçüt 3 tutmadı ve A'da gerçek çelişki var. Bu yüzden iyileştirme, gerçek çelişkinin kaybolduğu aşamaya da
  yapılır: aday çift seçimi (§3).
- K53 verisi bundan sonra **geliştirme verisi** olur. İyileştirmelerin gerçek etkisi K52'de, yeni kitaplarda
  ölçülür.

---

## 2. İsabet ve yanlış alarm (T1: sistemin gösterdiği tespitler)

Sistem üç kitapta 58 tespit gösterdi (Tarih 9'da 32, Coğrafya 9'da 13, Biyoloji 12'de 13). 58'inin hepsi kurula
gitti.

| Kitap | Tespit | Çelişki | Çelişki değil | Belirsiz |
|---|---:|---:|---:|---:|
| Tarih 9 | 32 | 0 | 32 | 0 |
| Coğrafya 9 | 13 | 0 | 12 | 1 |
| Biyoloji 12 | 13 | 0 | 13 | 0 |
| **Toplam** | **58** | **0** | **57** | **1** |

- **Oy dağılımı:** 58 tespitin 57'sinde üç modelden hiçbiri "çelişki" demedi. Kalan Ç087'de yalnız ChatGPT
  "çelişki" dedi; Gemini ve DeepSeek "kitabın bilgisi değil" dedi.
- **Güven grupları:** güven 1,0 olan 44 tespitin 43'ü "değil", 1'i belirsiz. Güven 0,5 olan 14 tespitin 14'ü de
  "değil". İki grupta da isabet %0, yani güven puanı gerçek çelişkiyi ayırt etmiyor.
- **Belirsiz çift (Ç119, Coğrafya 9 s. 212):** "Afetle ilgili çalışmalar daha çok afet sonrası yapılır." ile "…daha
  çok afet öncesi yapılır." ChatGPT ve Gemini "emin değilim", DeepSeek "değil" dedi. İlk cümle büyük olasılıkla bir
  doğru/yanlış maddesi; kurul metinden kesin karar veremedi.
- **"Kitabın bilgisi değil" payı:** 57 yanlış alarmın 3'ünde en az iki model bu gerekçeyi seçti (alıntı, etkinlik
  maddesi ya da soru şıkkı). 26'sında tek model seçti. Kalanlarda çiftler bağdaşan bilgi (farklı şey, farklı zaman,
  ayrıntılandırma) olarak değerlendirildi. Yanlış alarm türlerinin dökümü H2 iyileştirmesinin ilk işi; K53 artık
  geliştirme verisi olduğu için bu inceleme sonuçları "şişkin" sayılır.

**K20 ile karşılaştırma:** K20'de, sistemi geliştiren tarafın bilerek eklediği 35 çelişkinin 27'si bulunmuş ve
yanlış alarm görülmemişti. Gerçek ve yeni kitaplarda ise sistemin gösterdiği 58 tespitin hiçbiri bağımsız kurulca
çelişki sayılmadı. Yapay test seti, gerçek kitaplardaki yanlış alarm yükünü göstermemiş.

---

## 3. Bulma oranı (A: okuyucuların bulduğu gerçek çelişkiler)

A okuyucuları (Gemini, ChatGPT; ek olarak DeepSeek) 63 çift önerdi. 61'i kitapta yerleştirildi; 2 ChatGPT satırı
kitapta bulunamadı. Kurul 61 çiftin 5'ini çelişki saydı:

| Kimlik | Kitap | Öneren | Sistem | Kayıp aşaması |
|---|---|---|---|---|
| Ç047 | Tarih 9 (s. 36 / s. 30, "olgu" tanımı) | Gemini, ChatGPT | aday çift, gösterilmedi | T2 (hızlı tur "çelişki" dedi, açıklamalı tur eledi) |
| Ç052 | Biyoloji 12 (s. 135, trake / trakeit çeperi) | ChatGPT | aday değil | benzerlik eşiği altında |
| Ç101 | Biyoloji 12 (s. 22, tam sarmalda 10 nükleotit / 10 baz çifti) | Gemini, ChatGPT, DeepSeek | aday değil | benzerlik eşiği altında |
| Ç183 | Biyoloji 12 (s. 153, oksinin taşınma yönü) | ChatGPT | aday değil | benzerlik eşiği altında |
| Ç193 | Biyoloji 12 (s. 168 / s. 136, arkadaş hücreleri) | ChatGPT | aday değil | benzerlik eşiği altında |

- **Bulma (ölçüt 3, Gemini + ChatGPT):** 0/5. DeepSeek dahil edilince de 0/5 (DeepSeek'in bulduğu tek gerçek
  çelişki Ç101; onu öteki iki okuyucu da bulmuştu).
- **Okuyucu başına:** ChatGPT 51 çiftle 5 gerçek çelişki, Gemini 15 çiftle 2, DeepSeek 9 çiftle 1.
- **Nerede kayboluyor:** 5 çelişkinin 4'ünde iki cümle de sistemin bilgi cümlesi olarak seçildi. Ama çift, aday
  olacak kadar benzer bulunmadı. 3'ü aynı sayfada. Kayıp, aday çift seçiminin benzerlik eşiğinde. Ç047 aday oldu ve
  hızlı tur "çelişki" dedi, ama açıklamalı tur eledi.

### Aday çiftler içindeki kayıp (tanı, ölçüt değil)

T2'den kitap başına 15, T3'ten 10, T4'ten 5 çift kuruldan geçti. Hiçbiri çelişki sayılmadı, yani ağırlıklı tahmin 0.
Örneklenen elenmiş adaylarda kurulun bulduğu gerçek çelişki yok. Ç047 ise T2 nüfusundaydı (A'dan geldi) ama
örnekleme düşmedi; yani T2'de az da olsa gerçek çelişki var.

---

## 4. Ön kayıttan sapmalar

1. **DeepSeek ek A okuyucusu.** Ön kayıtta A okuyucuları yalnız Gemini ve ChatGPT'ydi. Beren DeepSeek ile de okudu.
   DeepSeek'in çiftleri kurula gitti; ölçüt 3 ön kayıttaki gibi yalnız Gemini + ChatGPT ile hesaplandı. DeepSeek
   dahil sonuç ayrıca yazıldı ve aynı çıktı (0/5).
2. **Kurul dosyası 4 bölüm.** Talimat tek mesaja sığmadığı için (322 KB) aynı sırayla 4 bölüme ayrıldı. Her bölümde
   talimatın tamamı vardı; kimlikler değişmedi. Ön kayıt §2 parçalamaya izin veriyor.
3. **Çevre kuralı genişletildi (oylamadan önce).** 209 çiftin 107'sinde en az bir cümlenin çevresi yalnız cümlenin
   kendisiydi: puanlama tablosu hücreleri, şıklar ve maddeler tek satırlık paragraf. T1'in 29/58'inde bu iki taraf
   için de geçerliydi. Çevreye aynı sayfadaki komşu satırlar " / " ile eklendi. Kural A ve sistem çiftleri için aynı,
   pencere yine ~300/~200 karakter. Bu düzeltme kurulun sistemin yanlış alarmlarını "çelişki" sayma olasılığını
   azaltır, yani isabeti düşürebilir yönde.
4. **Claude kurul metnini gördü.** Beren bölüm 2 dosyasını gönderdiği için Claude oylamadan önce 53 çiftin (Ç054–Ç106) metnini
   okudu. Etiket koymadı; kararlar yalnız üç modelden geldi ve mekanik sayıldı.
5. **ChatGPT cevabının zamanı.** ChatGPT dosyası düzeltilmiş bölümlerden 5 dakika sonra kaydedilmişti. Sayımdan önce
   bir kural yazıldı: eski dosyalarla yapıldıysa yeniden sorulacaktı. Beren yeni dosyalarla yaptığını söyledi.
   Gerekçelerde yalnız yeni çevrede geçen kelimeler de öteki modellerdeki kadar sık (19, 21, 21; ör. Ç064'te
   "yüksek ve alçak basınç alanları"). Cevap sayıldı.
6. **Okuma biçimi.** Gemini'nin kurul ve A cevaplarında kopyalama sırasında sütun ayraçları kaybolmuştu. A
   dosyaları ekran görüntülerine göre içerik değişmeden ayrıldı. Kurul kararı kimlikten hemen sonra gelen karar
   sözünden okundu (`k53_oyla.py`).

---

## 5. Sınırlamalar

- **Kurul yalnız metni gördü.** Sayfa görüntüsü verilmedi. Tablo ya da görsele dayanan çiftlerde metin yetmeyebilir:
  Ç041'de (lentisel tablosu, "Sadece su atar.") iki model "emin değilim" dedi. Ç101 bir görsele gönderme yapıyor
  (Görsel 1.15), ama kurul metinden karar verebildi.
- **Gerçek çelişki seyrek.** A'da kurulun onayladığı yalnız 5 çelişki var. Bulma oranının aralığı geniş (%0–%43).
- **A okuyucuları kitabın tamamını tek seferde okudu.** Uzak sayfalar arasındaki çelişkileri kaçırmış olabilirler.
  Bulma oranı "A'nın bulduğu çelişkiler içinde" bir oran.
- **Kurul uyumu orta-düşük (κ 0,27).** Ama sonuç uyumsuzluğa duyarlı değil: T1'in 57/58'inde hiçbir model
  "çelişki" demedi.

---

## 6. Sonraki işler

1. **Ürün metinleri:** `arayuz/ozet.py` GUVEN ve `rapor.py` OLCULEN_BASARI, K20'nin yanında K53 sayılarını yazar.
2. **H2 iyileştirmesi, önce yanlış alarm.** 57 yanlış alarmın türleri çıkarılır (geliştirme verisi). Gösterim
   eşiği, alıntı ve etkinlik dışlama, son tur talimatı ele alınır.
3. **Aday çift seçimi.** 5 gerçek çelişkinin 4'ü benzerlik eşiğinde kayboluyor. Aynı sayfa ve aynı terim çiftleri
   gözden geçirilir.
4. **Gerçek etki ölçümü:** iyileştirmeler K52'de, yeni kitaplarda ölçülür.
