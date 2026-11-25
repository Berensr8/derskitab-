"""K53 adım 4: kurul talimatı (ön kayıt testseti/k53_on_kayit.md §2, "Karar kurulu").

Sistem örneklemi (orneklem.json, kilitli) ve A çiftleri (A_birlesik.json) birleştirilir; aynı çift bir kez gider.
Çiftler karışık sırada, nötr kimlikle sunulur; kaynak, katman ve model kararları gösterilmez. Her cümlenin çevresi
ikisi için de aynı kuralla (k53_cumle.cevre) üretilir.

Çıktı: bagimsiz_degerlendirme5/KURUL_talimat.txt, veri/bagimsiz5/kurul_anahtar.json
"""
import random

from k53_ortak import CIKTI, KITAP_AD, PAKET, TOHUM, json_oku, json_yaz
from k53_cumle import ayni_cift, cevre, yerlestir

TALIMAT = """Aşağıda üç MEB ders kitabından (Tarih 9, Coğrafya 9, Biyoloji 12) alınmış {n} cümle çifti var. Her çiftteki iki cümle aynı kitabın farklı yerlerinden. Görevin her çift için karar vermek: Kitap bu iki yerde birbiriyle ÇELİŞEN bilgi veriyor mu?

Her satırda: kimlik, kitap; sonra 1. cümle (« » içinde, PDF sayfa numarasıyla) ve geçtiği yerin çevresi; sonra 2. cümle ve çevresi. Çevre, cümlenin geçtiği sayfadan alınmıştır; içindeki « / » işareti ayrı satırları ya da kutuları (başlık, tablo hücresi, şık, madde, harita ya da görsel yazısı) ayırır.

KARAR SEÇENEKLERİ (yalnız birini yaz):
- ÇELİŞKİ: İki cümle AYNI ŞEY hakkında birbiriyle bağdaşmayan bilgi veriyor; ikisi birden doğru olamaz (ör. aynı olaya iki farklı tarih, aynı niceliğe iki farklı sayı, aynı kavrama birbirine aykırı tanım ya da özellik).
- ÇELİŞKİ DEĞİL: Bağdaşıyorlar. Farklı şeylerden, farklı zamanlardan, farklı koşullardan söz ediyorlar; biri diğerini ayrıntılandırıyor ya da sınırlıyor; fark yalnız yaklaşık değer ya da ifade farkı; açıkça farklı yıl ya da kaynağa ait değerler.
- ÇELİŞKİ DEĞİL (kitabın bilgisi değil): Cümlelerden biri kitabın kendi bilgisi değil: alıntı (imzalı metin, tarihî belge, şiir), bir karakterin sözü, bilerek yanlış verilmiş bir etkinlik maddesi (doğru/yanlış sorusu gibi), kitabın aktardığı bir görüş.
- EMİN DEĞİLİM: Çevre metin yetmiyor ya da karar gerçekten tartışmalı.

Kurallar:
- Yalnız bu iki cümlenin birbiriyle ilişkisini değerlendir. Cümlelerden biri tek başına yanlış olsa bile, diğeriyle çelişmiyorsa ÇELİŞKİ DEĞİL de.
- Kendi bilgine göre hangisinin doğru olduğu önemli değil; soru, kitabın kendi içinde tutarlı olup olmadığı.
- Tahmin etme; emin değilsen EMİN DEĞİLİM yaz. Çiftlerin çoğu çelişki olmayabilir; hepsi aynı karar olmak zorunda değil.

Cevabını yalnız şu tabloyla ver ({n} satır, sırayı bozma), başka açıklama ekleme. Cevap yarıda kesilirse kaldığın yerden devam edeceğim:
Kimlik | Karar | Gerekçe (tek kısa cümle)

ÇİFTLER:
"""


def taraf(kitap: str, sayfa: int, metin: str) -> dict:
    c, _ = yerlestir(kitap, sayfa, metin, komsu=0)
    return {"sayfa_no": sayfa, "metin": metin, "cevre": cevre(kitap, c) if c else metin, "_c": c}


orneklem = json_oku(CIKTI / "orneklem.json")["orneklem"]
a_maddeler = json_oku(CIKTI / "A_birlesik.json")["maddeler"]

maddeler = []
for o in orneklem:
    maddeler.append({"kitap": o["kitap"], "kaynaklar": [{"sistem": o["katman"]}], "sistem": o,
                     "a": taraf(o["kitap"], o["a"]["sayfa_no"], o["a"]["metin"]),
                     "b": taraf(o["kitap"], o["b"]["sayfa_no"], o["b"]["metin"])})
eslesen_a = 0
for m in a_maddeler:
    a = taraf(m["kitap"], m["a"]["sayfa_no"], m["a"]["metin"])
    b = taraf(m["kitap"], m["b"]["sayfa_no"], m["b"]["metin"])
    ayni = next((x for x in maddeler if x["kitap"] == m["kitap"] and x["a"]["_c"] and x["b"]["_c"]
                 and ayni_cift(x["a"]["_c"], x["b"]["_c"], (a["sayfa_no"], a["metin"]), (b["sayfa_no"], b["metin"]))),
                None)
    if ayni:
        ayni["kaynaklar"] += [{"A": k} for k in m["kaynaklar"]]
        eslesen_a += 1
    else:
        maddeler.append({"kitap": m["kitap"], "kaynaklar": [{"A": k} for k in m["kaynaklar"]], "a": a, "b": b})

random.Random(f"{TOHUM}:kurul").shuffle(maddeler)
satirlar = []
for i, m in enumerate(maddeler, 1):
    m["kimlik"] = f"Ç{i:03d}"
    if random.Random(f"{TOHUM}:sira:{m['kimlik']}").random() < 0.5:  # sistem çiftlerinde a hep önceki sayfa
        m["a"], m["b"] = m["b"], m["a"]
    satirlar.append(f"{m['kimlik']} | {KITAP_AD[m['kitap']]}\n"
                    f"  1. cümle (PDF s.{m['a']['sayfa_no']}): «{m['a']['metin']}» | Çevresi: {m['a']['cevre']}\n"
                    f"  2. cümle (PDF s.{m['b']['sayfa_no']}): «{m['b']['metin']}» | Çevresi: {m['b']['cevre']}")

(PAKET / "KURUL_talimat.txt").write_text(TALIMAT.format(n=len(maddeler)) + "\n".join(satirlar) + "\n",
                                         encoding="utf-8", newline="\n")
# Tek seferde verilemeyecek kadar uzun: aynı sırayla PARCA parçaya bölünür (ön kayıt §2 izin verir). Her parçada
# talimatın tamamı var; kimlikler değişmez. Cevaplar model başına tek dosyada (KURUL_<model>.txt) art arda durur.
PARCA = 4
boy = -(-len(satirlar) // PARCA)
for p in range(PARCA):
    dilim = satirlar[p * boy:(p + 1) * boy]
    bas = TALIMAT.format(n=len(dilim)).replace(
        "Aşağıda üç MEB", f"(Bölüm {p + 1}/{PARCA}: {dilim[0][:4]}–{dilim[-1][:4]}) Aşağıda üç MEB")
    (PAKET / f"KURUL_talimat_bolum{p + 1}.txt").write_text(bas + "\n".join(dilim) + "\n",
                                                          encoding="utf-8", newline="\n")
for m in maddeler:
    for t in ("a", "b"):
        m[t].pop("_c")
json_yaz(maddeler, CIKTI / "kurul_anahtar.json")
print(f"Kurula {len(maddeler)} çift: sistem örneklemi {len(orneklem)}, A {len(a_maddeler)} "
      f"(bunların {eslesen_a}'i sistem örnekleminde zaten vardı)")
print(f"KURUL_talimat.txt: {(PAKET / 'KURUL_talimat.txt').stat().st_size // 1024} KB; bölümler:",
      [f"{p.name} {p.stat().st_size // 1024} KB" for p in sorted(PAKET.glob("KURUL_talimat_bolum*.txt"))])
