# Bağımsız Değerlendirme 8 (K74): K63–K73 iyileştirmelerinden sonra yazım, tutarlılık, okunabilirlik (ön kayıt)

- **Tarih:** 2026-12-17. Ölçüm 2026-12-19/20 hafta sonu yapılır.
- **Amaç:** K52'den sonra yapılan iyileştirmeleri (K63–K73) hiç görülmemiş kitaplarda ölçmek. Bu değişikliklerin
  hepsi K52 ya da daha önceki ölçümlerin bulgularına bakılarak yapıldı. O yüzden şimdiye kadar yazılan sayılar
  geliştirme gözlemidir, bağımsız ölçüm değildir:
  - **Yazım:** K63 (kaçan hatalardan dört kural), K64 (yanlış alarmlar), K71 (kurum adında gereksiz kesme),
    K72 (çok kelimeli adda eksik kesme), K73 (sayfa okuma süzgeçleri).
  - **Tutarlılık:** K66 (kopan satır, "Görsel …'te gördüğünüz gibi"), K67 (hızlı turda bağlam), K69 (boşluk
    doldurma maddesi).
  - **Okunabilirlik:** K70 (zorluk talimatında "Dikkat" maddeleri).
- **Düzen:** K52 düzeninin aynısıdır (`testseti/k52_on_kayit.md`, sonuçlar `testseti/bagimsiz7_sonuclari.md`). Böylece
  sayılar K52 ile yan yana konabilir. Farklar aşağıda tek tek yazılıdır.
- **Bu belge, ürün bu iki kitapta yazım, tutarlılık ya da okunabilirlik için hiç çalıştırılmadan önce yazılıp commit
  edilmiştir.** Claude bu kitapların metnini okumamıştır. Yalnız sayfa sayısı, metin katmanı ve blok sayısı
  denetlenmiştir.

---

## 1. Kitaplar

MEB TYMM 2026-2027 baskısı. Kitaplar K62 için kullanıcı onayıyla indirilmişti (`cdn.eba.gov.tr`). Bu ölçümde **yalnız
1. ciltler** kullanılır. Böylece boyut K52'ye yakın olur ve Ollama koşusu bir hafta sonuna sığar.

| Kimlik | Kitap | Kaynak dosya | PDF sayfa | Blok | PDF SHA-256 (ilk 16) | Bloklar SHA-256 (ilk 16, LF) |
|---|---|---|---:|---:|---|---|
| `fen6c1` | Fen Bilimleri 6 (1. Kitap) | `_fenbilimleri6-1.pdf` | 190 | 3.986 | `faaa32b50062ea46` | `594f0765142684c5` |
| `sosyal5c1` | Sosyal Bilgiler 5 (1. Kitap) | `_sosyalbilgiler5-1.pdf` | 154 | 5.366 | `b2fb4de0b833dc84` | `63a168bfc8675ad3` |

- Dosyalar `veri/bagimsiz8/` klasörüne kopyalandı. Bloklar `.venv` (PyMuPDF 1.28.2) ile
  `python -m derskitabi.pdf_cikarma` komutuyla çıkarıldı. Bloklar bilerek `veri/` köküne konmadı: geliştirme
  betikleri `veri/*_bloklar.json` dosyalarını taradığı için ölçüm kitapları geliştirmeye karışmasın.
- **Bu kitaplar daha önce ne için kullanıldı:** K62'de yalnız müfredat denetimi çalıştı. Okuyucular kavram listesini
  oyladı. K68 müfredat değişikliği Fen 6'daki 'soğurma' notuna bakılarak yapıldı. Yazım, tutarlılık ve okunabilirlik
  çıktısı bu kitaplar için hiç üretilmedi. Bu yüzden **müfredat bu ölçümde ölçülmez** (bkz. §9).
- Hedef sınıf: Fen 6 → 6, Sosyal 5 → 5. Fen 6'da basılı sayfa numarası yalnız 7 sayfada bulundu. Paketlerde sayfa her
  zaman PDF sayfasıdır (K52'deki gibi).

---

## 2. Ölçülen kod

- **Ölçülen kod, sistem koşusundan hemen önceki commit'tir.** `testseti/bagimsiz8_kilit.txt` dosyasına yazılır. Ölçüm
  boyunca `derskitabi/` değişmez; betikler bunu denetler (K52 `ortam_kontrol` düzeni).
- Bu belgeden sonra, **sistem koşusu başlayana kadar** `derskitabi/` değişebilir (Ollama'sız iyileştirmeler). Şart:
  geliştirme yalnız eski kitaplarla (`veri/*_bloklar.json`, K49/K52/K57 verileri) yapılır. Bu iki kitabın metnine,
  bloklarına ya da çıktısına bakılmaz. Her değişiklik KARARLAR'da yazılır ve sonuç belgesinde "K74'ten önce yapılan,
  bu ölçüme giren değişiklikler" listesine girer.
- Koşu başladıktan sonra yapılan her kod değişikliği **sapmadır**. Gerekçesiyle sonuç belgesine yazılır ve K52'deki gibi
  eski çıktılarla bayt bayt karşılaştırılır.
- **Ürün ayarı:** ürünün varsayılanı: yazım hakemi açık, sayfa okuma açık (K52 Y4 kararı). Kural tespitleri ile sayfa
  okuma tespitleri ayrı katmanlarda sayılır (§4).
- **Rastgelelik tohumu:** `20261219`. Alt seçimler `20261219:<ad>` biçimindedir.
- **Kilitli havuz:** `veri/bagimsiz8/havuz.json` (`testseti/araclar/k74_havuz.py`), SHA-256
  `bfd7d652fa2fb7e84b925048af8867f2e3cf948396ce25b0ee9a8ad92c9ae9db`.

---

## 3. Ortak kurallar

- **Kurul:** ChatGPT, Gemini ve Claude (claude.ai Sonnet, gizli sohbet, proje dışı). K52'deki üyelerin aynısıdır. Her
  talimat yeni bir sohbette, değiştirilmeden verilir.
  - Dosya 80 KB'ı aşarsa aynı sırayla bölümlere ayrılır; kimlikler değişmez.
  - Bir modelin cevabında kimlik eksikse yalnız o bölüm yeniden sorulur.
  - Karar çoğunlukla verilir (en az 2/3). Çoğunluk yoksa madde "belirsiz" olur: paydan çıkar, ayrıca yazılır.
- **Sağlamlık hesabı:** yalnız ChatGPT ve Gemini'nin aynı kararı verdiği maddelerle ikinci hesap yapılır (K52'deki
  "ikili" sütun).
- **A okuyucuları (sistemden bağımsız okuma):** kurulun aynı üç modeli. Okuyucu dosyanın tamamını okuyamadığını
  söylerse bu olduğu gibi raporlanır.
- **Körleme:** adaylar karışık sırada ve nötr kimlikle verilir. Kaynak (sistem/A), katman, güven puanı ve sistemin
  önerisi gösterilmez.
- **Etiket:** Claude ve öğrenci etiket koymaz. Oylar ve eşleşmeler betiklerle mekanik sayılır.
- **Kilit sırası:** sistem çıktısı → kilit → A okuması → A birleştirme ve kurul dosyaları → kilit → kurul → sayım.
  Her kilit, sonraki adım başlamadan commit edilir.
- **Basılı sayfa kontrolü:** her yazım adayının sözcükleri sayfanın glif düzeyindeki karakterlerinde aranır (K50).
  Bulunamayan aday "metin katmanı farkı" olarak kurula gitmez, ayrıca raporlanır.

---

## 4. Yazım ve noktalama

K52 §3 ile aynıdır.

- **A sayfaları (bulma oranı, 30 sayfa, kilitli havuzdan):**
  - Fen 6 (15): 56, 58, 60, 85, 93, 94, 105, 107, 113, 121, 127, 129, 130, 131, 170
  - Sosyal 5 (15): 34, 37, 40, 57, 68, 74, 95, 104, 113, 115, 116, 121, 128, 133, 134
  - Üç A okuyucusu bu sayfaları baştan sona okuyup hataları listeler (`testseti/bagimsiz/A_talimat.txt`).
- **B havuzu (isabet):** A dışındaki bütün sayfalar (Fen 175, Sosyal 139). Gösterilen (güven ≥ 0,5) benzersiz
  tespitler üç katmanda toplanır:
  - **B1, kurallar ve hakem** (sayfa okuma dışı, K52 B1 ile karşılaştırılabilir): 80'den fazlaysa rastgele 80
    (`20261219`).
  - **B2, sayfa okuma:** 60'tan fazlaysa rastgele 60 (`20261219:sayfa_okuma`).
  - **B3, kurallar** (tanı): B1'e girmemiş, morfoloji ve sayfa okuma dışı tespitler; alt tür başına en çok 10. K63,
    K71 ve K72 türleri (`donem_adi_buyuk`, `sifat_fiil_noktali_virgul`, `tirnak_uyumsuz`, `sapka`,
    `kurum_adi_kesme`, `cok_kelimeli_ad_kesme`) burada ayrıca görünür.
- **Ölçüler:**
  - p1: B1'in kurul isabeti.
  - p2: sayfa okuma isabeti (B2).
  - Bulma: A'daki gerçek hatalardan aynı sayfada gösterilen bir tespitle eşleşenlerin oranı. Sayfa okuma açık
    (varsayılan) ve kapalı olarak iki kez hesaplanır.
  - Güven grupları (1,0 / 0,75 / 0,5).
  - K63/K71/K72 türlerinin isabeti, B3'ten (tanı, ölçüt değil).
  - Wilson %95 güven aralığı.
- **Ölçütler (K52 ile aynı eşikler):**
  - **Y1.** İsabet (B1) ≥ %35.
  - **Y2.** Bulma (varsayılan, sayfa okuma açık) ≥ %30. K52'de 3/24 = %12,5 idi; K63 ve K72 bu ölçüt için yapıldı.
  - **Y3.** Öncelik ters değil: B1'de güven 1,0 grubunun isabeti 0,75 grubununkinden düşük değil. Grup 5'ten küçükse
    "ölçülemedi".
  - **Y4.** Sayfa okuma: p2 ≥ %30 **ve** açıkken bulunan gerçek hata kapalıya göre en az 3 ve en az A gerçek
    hatalarının %10'u kadar fazla. K52'de p2 %31,0 idi; K73 bu ölçüt için yapıldı.

---

## 5. Bilgi tutarsızlığı

K52 §4 ile aynıdır.

- **A okuması:** her kitabın 1. cildinin bütün metni, sayfa işaretli tek düz metin olarak verilir (`k52_a_hazirla.py`
  düzeni). Üç okuyucu çelişki çiftlerini sayfa ve aynen cümleleriyle listeler. Eşleşme K53 §2 kuralıyladır: sayfa ±1,
  benzerlik ≥ 0,75 ya da ≥ 30 karakter içerme.
- **Sistem katmanları:** T1a öncelikli tespitler (güven 1,0) hepsi; T1b düşük öncelikli tespitler hepsi; T2
  açıklamalı turda elenenler kitap başına ≤ 10; T3 hızlı turda elenen, sayıları farklı ≤ 5; T4 diğer ≤ 5
  (`20261219:<kitap>:<katman>`).
- **Ölçüler:** isabet (T1a) ve kitap başına yanlış alarm (T1a); T1b isabeti ayrıca; bulma = A'dan gelip kurulun
  ÇELİŞKİ dediği çiftlerden T1a ∪ T1b'deki bir çiftle eşleşenlerin oranı; kaybın hangi aşamada olduğu. Hızlı turda
  "çelişki" diyen çift sayısı da yazılır (K67'nin geliştirmede indirdiği sayı).
- **Ölçütler:**
  - **T1.** Öncelikli yanlış alarm kitap başına ≤ 1 (toplam ≤ 2).
  - **T2.** Öncelikli isabet ≥ %50. Kurulun karar verdiği T1a çifti 5'ten azsa "ölçülemedi".
  - **T3.** Bulma ≥ %30. A'da kurulun onayladığı gerçek çelişki 5'ten azsa "ölçülemedi"; sayılar yine yazılır.

---

## 6. Okunabilirlik

K52 §5 ve K57 düzenidir. Uyarının tanımı kilitli koddaki hâlidir (K70 talimatı, `ZORLUK_TALIMAT_SURUMU = 2`).

- Kitap başına işaretli (İ) 15 ve işaretsiz (D) 15 paragraf seçilir (`20261219:okunabilirlik`); toplam 60 paragraf.
  Kurul her paragrafa KOLAY / UYGUN / ZOR der (ZOR ise sebebiyle). Hedef sınıf Fen 6 için 6, Sosyal 5 için 5'tir.
- **Ölçütler:**
  - **O1.** İşaretlilerin zor bulunma oranı ≥ %60. Karar verilen İ 20'den azsa "ölçülemedi". K52'de %43,3 idi; K70 bu
    ölçüt için yapıldı.
  - **O2.** İ − D ≥ 20 puan **ve** tek yönlü Fisher p < 0,05.

---

## 7. Sonuca göre yapılacak (önceden sabit)

- Sonuç ne olursa olsun ürün metinleri (`arayuz/ozet.py` GUVEN, `rapor.py` OLCULEN_BASARI), slaytlar ve konuşma
  notları her kriterde **K74 sayılarını en son ölçüm olarak** yazar. K52 bir önceki ölçüm olarak yanında kalır.
  "Henüz ölçülmedi" notları kaldırılır.
- **Y4 tutmazsa** sayfa okuma ürünün varsayılanında kapatılır; tutarsa açık kalır.
- **Y1 tutmazsa** ya da B3'te bir K63/K71/K72 türünün kurulca karar verilen en az 5 maddesinin yarısından azı HATA
  çıkarsa: o tür sunumda "ölçüldü, tutmadı" diye anlatılır. Kod sunumdan önce değiştirilmez.
- Sunumdan önce K74'e bakılarak ürün davranışı değiştirilmez (yalnız metinler). Sonra yapılan iyileştirmeler
  "ölçülmemiş" diye ayrılır.
- Tutmayan ölçüt de sonuçtur: sayılar olduğu gibi yazılır.

---

## 8. Kurul yükü (öğrenciden) ve zaman

1. **Sistem koşusu (Claude, Ollama):** iki kitap, sayfa okuma açık. Kitap başına birkaç saat sürer. Cumartesi
   başlar, Beren'in bilgisayarı o sürede Ollama'ya ayrılır.
2. **A okuması (Beren):**
   - Yazım: 30 sayfa (2 dosya × 3 model = 6 sohbet).
   - Tutarlılık: kitap metni (2 × 3 = 6 sohbet).
3. **Kurul (Beren):** yazım adayları, tutarlılık çiftleri ve okunabilirlik paragrafları (3 dosya × 3 model = 9 sohbet;
   gerekirse bölümlü).

Toplam yaklaşık 21 sohbet (K52'de müfredat dahil 27 idi). Paketler sistem koşusundan ve kilitten sonra hazırlanır.

---

## 9. Sınırlamalar

- **Kurul:** gerçek uzman ya da öğrenci değildir; üç yapay zekâ modelinin çoğunluk yargısıdır ve yalnız metni görür.
- **Kitaplar:**
  - İki kitap, ortaokulun iki sınıfı (5, 6). Geliştirme çoğunlukla lise kitaplarıyla yapıldı; lise kitaplarına
    genelleme sınırlıdır.
  - Fen 6 ile Fen 7 aynı programın farklı sınıflarıdır; Sosyal 5 ile Sosyal 7 de öyle. Yazarlar ve metinler farklıdır.
  - Yalnız 1. ciltler kullanılır. Ciltler arası çelişkiler ölçülmez.
- **Kapsam dışı:** müfredat bu ölçümde yok. Bu iki kitapta K62 ve K68 yüzünden bağımsız değildir. K65 ve K68
  değişiklikleri ölçülmemiş olarak kalır. Yeni bir kitap indirmek ayrıca onay gerektirir.
- **Bulma oranları:** A okuyucuları uzun metinde uzak sayfalar arasındaki çelişkileri kaçırabilir. Bulma oranları
  "A'nın bulduğu içinde" bir orandır.
- **İstatistik:** iki kitapta örnekler küçüktür. Wilson aralıkları geniş olacaktır; K52 ile fark tek başına kanıt
  sayılmaz.
