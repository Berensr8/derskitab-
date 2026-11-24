# Bağımsız Değerlendirme 5 (K53) — Bilgi tutarsızlığı, gerçek kitaplarda ilk ölçüm — Ön Kayıt

- **Tarih:** 2026-11-24
- **Amaç:** Tutarlılık kriteri (kitap içi çelişki) şimdiye kadar yalnız bizim yazıp kitaplara eklediğimiz 35 yapay
  çelişkiyle ölçüldü (K20: 27/35 bulundu, yanlış alarm yok). Gerçek kitaplarda sistemin gösterdiklerinin kaçının
  gerçekten çelişki olduğu, kitap başına kaç yanlış alarm verdiği ve kitaptaki gerçek çelişkilerin kaçını bulduğu
  hiç ölçülmedi. Bu ölçüm bunu, tutarlılık denetiminin hiç çalıştırılmadığı üç kitapta, K42/K45/K49'daki bağımsız
  kurul yöntemiyle ölçer (iyileştirme planı 2, hafta 2).
- **Ölçülen ürün kodu:** `1af6d4d` (ölçüm boyunca `derskitabi/` değişmez; `k53_ortak.ortam_kontrol` denetler)
- **Ürün ayarı:** ürünün tutarlılık hattı, `arayuz/hat.py` ile aynı çağrı: `tutarlilik.analiz_et` (bge-m3 aday
  bulma, kademeli eşik 0,60/0,65/0,70; gemma4:12b-it-qat hızlı ve açıklamalı tur; Turkish-Gemma-9b ikinci görüş),
  alıntı blokları ve doğru/yanlış etkinlikleri hariç. Bütün kitap.
- **Rastgelelik tohumu:** `20261125`
- **Numara notu:** K52 iyileştirme planı 2'deki son bağımsız ölçüme (yeni kitaplar) ayrılmıştır; bu ölçüm K53'tür.
- **Bu belge, tutarlılık denetimi bu üç kitapta hiç çalıştırılmadan önce yazılıp commit edilmiştir.** Claude
  kitapların metnini okumamıştır (yazım ölçümleri K45/K49 için yalnız kurulun oyladığı aday satırları görülmüştür).

---

## 1. Kitaplar

Üçü de projede tutarlılık için hiç kullanılmadı (Tarih 9 ve Coğrafya 9 K49'da, Biyoloji 12 K45'te yalnız yazım
için kullanıldı). Üç farklı ders: tarih (tarih ve ad yoğun), coğrafya (sayı yoğun), biyoloji (kavram ve tanım yoğun).

| Dosya | Kitap | PDF sayfa | PDF SHA-256 (ilk 16) | Bloklar SHA-256 (ilk 16) |
|---|---|---:|---|---|
| `veri/tarih9.pdf` | Tarih 9 | 264 | `9ab184314386777d` | `0116451c7dec15b2` |
| `veri/cografya9.pdf` | Coğrafya 9 | 244 | `3aa58c1f46af9072` | `fc15704ec769276f` |
| `veri/biyoloji12.pdf` | Biyoloji 12 | 213 | `1f0a78b8d035d330` | `fd428da972873e41` |

---

## 2. Ölçüm yöntemi

### A okuması (sistemden bağımsız; bulma oranı için)
- Her kitabın bütün metni, sayfa işaretli tek bir düz metin dosyası olarak (`k53_a_hazirla.py`; ürünün paragraf
  birleştirmesiyle, satır sonu tireleri kaldırılmış) **Gemini** ve **ChatGPT**'ye verilir; talimat
  (`bagimsiz_degerlendirme5/A_talimat_<kitap>.txt`) değiştirilmez. Okuyucular çelişki çiftlerini sayfa ve aynen
  cümleleriyle listeler. Okuyucu dosyanın tamamını okuyamadığını söylerse bu, olduğu gibi raporlanır (dosya bölünmez).
- **Yerleştirme:** A satırının her iki cümlesi, belirtilen sayfa ve komşu sayfalarda (±1) kitabın cümleleri
  arasında aranır (küçük harf, harf-rakam dışı karakterler boşluk; `difflib` benzerliği ≥ 0,75 ya da biri
  diğerinin içinde ve en az 30 karakter). İki cümlesi de yerleştirilemeyen satır **dayanaksız** sayılır, kurula
  gitmez, ayrıca sayılır. İki tarafı aynı cümleye düşen satır atılır.

### Sistem tarafı: katmanlı örneklem (isabet ve aday çiftler içindeki kayıp için)
Sistemin bütün aday çiftleri (`<kitap>_tutarlilik_adaylar.json`) dört katmana ayrılır (`k53_ortak.katman`):

| Katman | Tanım | Kitap başına örnek |
|---|---|---|
| **T1 gösterilen** | gemma4 açıklamalı turda "çelişki" dedi; ürün gösterir (güven 1,0 ya da 0,5) | hepsi |
| **T2 ikinci bakışta elenen** | hızlı tur "çelişki", açıklamalı tur değil | en çok 15 |
| **T3 hızlı turda elenen, sayıları farklı** | hızlı tur "çelişki" demedi; iki cümlede de sayı var ve sayılar farklı | en çok 10 |
| **T4 hızlı turda elenen, diğer** | geri kalan aday çiftler | en çok 5 |

Seçim `k53_hazirla.py` ile (tohum `20261125:<kitap>:<katman>`). Sistem çıktısı ve örneklem kurul oylamasından önce
`testseti/bagimsiz5_kilit.txt` ile kilitlenir.

### Karar kurulu
- **ChatGPT, Gemini ve DeepSeek** bütün çiftleri oylar. Çiftler karışık sırada, nötr kimlikle (`Ç001`…) sunulur;
  kaynağı (A ya da sistem), katmanı, model kararları ve güven gösterilmez. Her çiftte iki cümle, kitap, PDF sayfası
  ve her cümlenin paragraf çevresi (cümlenin önünden ~300, ardından ~200 karakter; A ve sistem çiftleri için aynı
  kuralla) verilir.
- **Kararlar:** `ÇELİŞKİ` (aynı şey hakkında bağdaşmayan bilgi; ikisi birden doğru olamaz) · `ÇELİŞKİ DEĞİL` ·
  `ÇELİŞKİ DEĞİL (kitabın bilgisi değil)` (biri alıntı, karakter sözü, bilerek yanlış verilmiş etkinlik maddesi,
  aktarılan bir görüş) · `EMİN DEĞİLİM`.
- **Çoğunluk:** en az 2/3 aynı ana karar (iki "değil" seçeneği birlikte sayılır). Çoğunluk yoksa ya da çoğunluk
  `EMİN DEĞİLİM` ise çift **belirsiz**tir.
- **Aynı çift iki kaynaktan geldiyse** (iki A okuyucusu ya da A ve sistem): her iki tarafı aynı sayfada ve
  yerleştirme kuralıyla eşleşen çiftler tek çifttir; kurula bir kez gider, bütün kaynakları kayıtta tutulur.
- **Etiketi kim koymaz:** Claude ve öğrenci etiket koymaz; oylar mekanik olarak sayılır.

---

## 3. Ölçüler

- **İsabet:** T1'de kurulun `ÇELİŞKİ` dediği / (`ÇELİŞKİ` + iki "değil" kararı). Belirsizler paydan çıkar, ayrıca
  yazılır. Wilson %95 aralığı.
- **Kitap başına yanlış alarm:** T1'de "değil" çoğunluklu çift sayısı / 3 (kitap kitap ayrıca).
- **Bulma oranı:** A'dan gelip kurulun `ÇELİŞKİ` dediği çiftlerden, T1'deki bir çiftle (yerleştirme kuralıyla, aynı
  sayfalar) eşleşenlerin oranı. Bulunamayanlar için kayıp aşaması yazılır: aday çift değil (bilgi cümlesi seçilmedi
  ya da benzerlik eşiğinin altında) / hızlı turda elendi / açıklamalı turda elendi.
- **Aday çiftler içindeki kayıp (tanı):** T2–T4'te kurulun `ÇELİŞKİ` dediği çiftlerin katman nüfusuna ağırlıklı
  tahmini (kitap ve katman başına N/n). Ölçüt değildir; iyileştirmenin nereye yapılacağını gösterir.
- **Güven grupları:** T1'de güven 1,0 ve 0,5 gruplarının isabeti (grup başına 5'ten az çiftte "ölçülemedi").

---

## 4. Başarı ölçütleri (sonradan değişmez)

1. **Kitap başına yanlış alarm ≤ 1** (üç kitapta toplam ≤ 3).
2. **İsabet ≥ %50.** Kurulun karar verdiği T1 çifti 5'ten azsa "ölçülemedi".
3. **Bulma oranı ≥ %30.** A'da kurulun onayladığı gerçek çelişki 5'ten azsa "ölçülemedi"; sayılar yine yazılır.

### Sonuca göre yapılacak (önceden sabit)

- Sonuç ne olursa olsun ürün metinleri (`arayuz/ozet.py` GUVEN, `rapor.py` OLCULEN_BASARI) K20'nin yanına K53'ün
  gerçek kitap sayılarını yazar.
- **Ölçüt 1 tutmazsa:** hafta 2'nin iyileştirmesi önce yanlış alarm türlerine yapılır.
- **Ölçüt 3 tutmaz ya da ölçülemezse ama A'da gerçek çelişki varsa:** iyileştirme en çok gerçek çelişkinin kaybolduğu
  aşamaya yapılır.
- Bu ölçümden sonra K53 verisi **geliştirme verisi** olur (iyileştirmeler buna bakılarak yapılır, sonuçları
  "şişkin" yazılır). İyileştirmelerin gerçek etkisi yalnız K52'de, yeni kitaplarda ölçülür.

### Karşılaştırma ve sınırlamalar
- K20 (yapay çelişkiler: bulma 27/35, isabet 27/27) yan yana verilir. K20'nin çelişkilerini sistemi geliştiren
  taraf yazmıştı; K53'te çelişkiler kitabın kendisinden gelir ve kurul bağımsızdır.
- Gerçek kitaplarda çelişki seyrek olabilir; A'da az çelişki çıkarsa bulma oranının aralığı çok geniş olur.
- A okuyucuları ~200 sayfalık bir metni tek seferde okur; uzak sayfalar arasındaki çelişkileri kaçırabilirler.
  Bulma oranı "A'nın bulduğu gerçek çelişkiler içinde" bir orandır; kitaptaki bütün çelişkiler bilinmez.
- Kurul yalnız metni görür; tablo ve görseldeki bilgiye dayanan çiftlerde metin katmanı yetmeyebilir
  (K50 dersi). Bu ölçümde sayfa görüntüsü verilmez; böyle çiftler sonuç belgesinde ayrıca işaretlenir.
