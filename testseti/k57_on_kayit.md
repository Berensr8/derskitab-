# Bağımsız Değerlendirme 6 (K57) — Okunabilirlik, ilk bağımsız ölçüm — Ön Kayıt

- **Tarih:** 2026-11-25
- **Amaç:** Okunabilirlik kriteri her kitabın "en zor %10" paragraflarını işaretliyor (üç formülden en az ikisinin
  en zor diliminde olanlar). Şimdiye kadar yalnız formüllerin sınıf düzeyini ayırt edip etmediği ölçüldü (K24/K30:
  ayırt etmiyor). İşaretlenen paragrafların bir okur gözüyle gerçekten zor olup olmadığı hiç ölçülmedi. Bu ölçüm
  bunu bağımsız kurulla ölçer (iyileştirme planı 2, hafta 3).
- **Ölçülen ürün kodu:** `379c847` (`derskitabi/kriterler/okunabilirlik.py` ve `derskitabi/satirlar.py` ölçüm boyunca
  değişmez; `k57_hazirla.py` denetler). Ürün ayarı: `okunabilirlik.analiz_et`, hedef sınıf kapaktan; bütün kitap.
- **Rastgelelik tohumu:** `20261126`
- **Bu belge örneklem çekilmeden ve kurul dosyası üretilmeden önce yazılıp commit edilmiştir.** Okunabilirlik
  tespitleri bu kitaplar için ürün ekranında hiç incelenmedi; Claude işaretli paragrafların metnini okumamıştır.

---

## 1. Kitaplar

K53'ün üç kitabı (okunabilirlik geliştirilirken hiç kullanılmadılar; K24/K30'da Sosyal 6, TDE 9, Biyoloji 10,
Matematik 11 kullanıldı). Hedef sınıf: Tarih 9 → 9, Coğrafya 9 → 9, Biyoloji 12 → 12.

| Dosya | Kitap | Değerlendirilen paragraf (≥ 3 cümle) | İşaretli |
|---|---|---:|---:|
| `veri/tarih9_bloklar.json` | Tarih 9 | (betik yazar) | 45 |
| `veri/cografya9_bloklar.json` | Coğrafya 9 | (betik yazar) | 43 |
| `veri/biyoloji12_bloklar.json` | Biyoloji 12 | (betik yazar) | 42 |

---

## 2. Ölçüm yöntemi

### Örneklem
- Havuz: ürünün değerlendirdiği paragraflar (`analiz_et` içindeki "adaylar": birleştirilmiş paragraf, ≥ 3 cümle).
- **İ (işaretli):** kitap başına sistemin işaretlediği paragraflardan rastgele 15.
- **D (işaretsiz):** kitap başına havuzun işaretlenmeyen paragraflarından rastgele 15.
- Toplam 90 paragraf. Sıra karışık, kimlik nötr (`O01…`); kaynak (İ/D), formül puanları ve sayfa gösterilmez.

### Kurul
- **ChatGPT, Gemini, DeepSeek** (K49/K53 ile aynı üçlü). Her biri talimatı (`bagimsiz_degerlendirme6/KURUL_talimat*.txt`)
  yeni bir sohbette, değiştirilmeden alır. Talimat 80 KB'ı aşarsa aynı sırayla bölümlere ayrılır (kimlikler değişmez).
- Her paragraf için karar: **KOLAY / UYGUN / ZOR** — "{sınıf}. sınıf öğrencisinin bu paragrafı okuyup anlaması".
  ZOR ise ana sebep: **UZUN CÜMLE / TERİM / SOYUT / DİĞER**; tek kısa gerekçe.
- **Çoğunluk:** en az 2 model ZOR → ZOR; en az 2 model KOLAY ya da UYGUN → DEĞİL; kalanı BELİRSİZ (paydan çıkar,
  ayrıca yazılır). Oylar `k57_oyla.py` ile mekanik sayılır; Claude ve öğrenci etiket koymaz.

### Ölçüler
- **Zor oranı:** İ'de ve D'de ZOR / (ZOR + DEĞİL), Wilson %95 aralığı; kitap kitap da yazılır.
- **Fark:** İ − D (yüzde puan); tek yönlü Fisher kesin testi (İ > D).
- **Tanı (ölçüt değil):** ZOR sebeplerinin dağılımı; her formülün ve basit ölçülerin (cümle uzunluğu, hece/kelime,
  sık kullanılmayan kelime oranı — `kaynaklar/tr_50k.txt`) kurulun ZOR kararını ayırt etme gücü (AUC). Kurul uyumu
  (Fleiss κ).

---

## 3. Başarı ölçütleri (sonradan değişmez)

1. **İşaretlilerin zor bulunma oranı ≥ %60.** İ'de karar verilen paragraf 20'den azsa "ölçülemedi".
2. **İşaretliler işaretsizlerden anlamlı zor:** İ − D ≥ 20 puan **ve** Fisher p < 0,05.

### Sonuca göre yapılacak (önceden sabit)
- Sonuç ne olursa olsun ürün metinleri (`arayuz/ozet.py` GUVEN, `rapor.py` OLCULEN_BASARI) K57 sayılarını yazar.
- İkisi de tutarsa uyarı olduğu gibi kalır.
- Biri tutmazsa: K57 geliştirme verisi olur; uyarı kurulun verdiği sebeplere göre yeniden tanımlanır (ör. terim
  yoğunluğu). İyileştirmenin gerçek etkisi yalnız K52'de, yeni kitaplarda ölçülür.

---

## 4. Müfredat bu ölçümde yok

Ürünün müfredat denetimi (programın anahtar kavramı kitabın konu anlatımında hiç geçmiyorsa bildirir) programı
elde olan beş kitapta toplam 7 kavram bildiriyor (Biyoloji 9: 1, Biyoloji 10: 0, Biyoloji 11: 0, Biyoloji 12: 3,
Sosyal 6: 3 tema notu). Bu kadar az maddeyle isabet ölçülemez. K52'de yeni kitaplarda bildirilenler kurula verilir.

---

## 5. Sınırlamalar
- Kurul gerçek öğrenci değildir; yapay zekâ modellerinin "sınıf düzeyine göre zorluk" yargısıdır.
- Paragraf, kitaptaki yerinden (görsel, önceki konu) ayrı okunur; terimlerin daha önce öğretilmiş olması
  görülmez.
- İşaretleme kitabın kendi içinde görelidir ("kitabın en zor %10'u"); kurul ise sınıf düzeyine göre mutlak bir
  yargı verir. Ölçüt 2 (İ − D) göreli soruyu, ölçüt 1 mutlak soruyu ölçer.
