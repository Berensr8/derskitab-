# İyileştirme planı 2: bütün kriterleri sıra sıra ölçütlere taşımak (2026-11-24)

Kullanıcı kararı: proje bitimine 4–5 hafta var; yeni özellik yerine her kriterin kalitesi, ön kayıtlı
ölçütleri tutacak düzeye getirilecek. Sıra: yazım → bilgi tutarsızlığı → okunabilirlik → müfredat → tek bir son
bağımsız ölçüm → final.

## İlkeler

1. **Geliştirme verisi ile ölçüm verisi ayrı.** Şimdiye kadarki bütün bağımsız ölçümler (K39, K42, K45, K49)
   artık geliştirme verisidir: iyileştirmeler bunlara bakılarak yapılır, sonuçları "şişkin" diye yazılır.
   Gerçek başarı yalnız sonda, hiç görülmemiş kitaplarda tek bir ölçümle (K51) gösterilir.
2. **Önce ön kayıt.** Her kriterin ölçütü ve ölçüm yöntemi, son ölçümden önce yazılıp commit edilir.
3. **Basılı sayfa esastır (K50 dersi).** Kurul yalnız metni gördüğü için PDF metin katmanı farkları iki yönde
   yanlış etiket üretebiliyor. Son ölçümde metin katmanı kontrolü glif kutusuyla da yapılır; tartışmalı adaylar
   için kurula sayfa görüntüsü de verilir.
4. **Ölçüt tutmazsa o da sonuçtur.** Sayılar olduğu gibi yazılır; ürün metinleri ölçülen sayılarla güncellenir.

## Kriterlerin şimdiki durumu

| Kriter | Bağımsız ölçüm | Şimdiki sonuç | Hedef (son ölçüm) |
|---|---|---|---|
| Yazım | K39, K42, K45, K49 | isabet %29 (mevcut hat), bulma 3/28; öncelik ters; sayfa okuma isabeti %23 | isabet ≥ %35, bulma ≥ %30, öncelik ters değil, sayfa okuma ≥ %30 |
| Bilgi tutarsızlığı | yok (yalnız bizim yazdığımız 35 yapay çelişki: 27/35) | gerçek kitapta isabet ve bulma bilinmiyor | gerçek kitapta isabet ≥ %50 (kitap başına ≤ 1 yanlış alarm) |
| Okunabilirlik | yok (formüller sınıfı ayırt etmiyor, K24/K30) | "dilsel karmaşıklık uyarısı" olarak sunuluyor | işaretlenen paragrafların kurulca "zor" bulunma oranı ≥ %60 ve işaretsizlerden anlamlı yüksek |
| Müfredat | yok (kural tabanlı, Biyoloji 11 ile ayar) | yalnız tamamen eksik kavram | bildirilen eksik kavramların isabeti ≥ %60 |

(Hedefler bu planda öneridir; her kriterin ön kaydında kesinleşir.)

## Takvim

| Hafta | Tarih | İş | Kullanıcıdan |
|---|---|---|---|
| 1 | 24–30 Kasım | **Yazım.** Yanlış alarm analizi (K49'da morfoloji 22/35 hata değil), kaçan türler için kurallar (ay-yıl kısa çizgisi, özel ada gelen ekin kesmesi, sık yapılan kelime yanlışları, düzeltme işareti), sayfa okumaya PDF bozulması ve tekrar eden başlık süzgeci. Geliştirme ölçümü (dört ölçümün ~100 gerçek hatası, ~300 etiketli uyarı). | — |
| 2 | 1–7 Aralık | **Bilgi tutarsızlığı.** Gerçek kitaplarda ilk bağımsız ölçüm (sistemin gösterdiği ve eşik altında kalan çiftlerden örnek, kurul oylaması), sonra iyileştirme. | 1 kurul turu |
| 3 | 8–14 Aralık | **Okunabilirlik ve müfredat.** Okunabilirlik: işaretli/işaretsiz paragraf çiftlerini kurulun karşılaştırması; ölçüte göre uyarı yeniden tanımlanır. Müfredat: bildirilen eksik kavramların kurulca doğrulanması, tema içinde arama denemesi. | 1 kurul turu |
| 4 | 15–21 Aralık | **K51 son bağımsız ölçüm.** Ön kayıt (bütün kriterler), 2 yeni kitap (indirme onayı), sistem koşusu, A okuması ve kurul. | indirme onayı, A okuması + kurul |
| 5 | 22–28 Aralık | Sonuçlar, ürün metinleri, final rapor ve sunum. | kişisel kısımlar |

Haftalık raporlar (H9 ve sonrası) bu planın ilerleyişinden doldurulur.
