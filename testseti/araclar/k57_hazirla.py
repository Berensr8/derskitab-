"""K57 adım 1: okunabilirlik örneklemi ve kurul dosyası (ön kayıt testseti/k57_on_kayit.md §2).

Kitap başına 15 işaretli (İ) ve 15 işaretsiz (D) paragraf; karışık sıra, nötr kimlik. Kaynak (İ/D) ve formül
puanları yalnız anahtar dosyasında durur.

Çıktı: bagimsiz_degerlendirme6/KURUL_talimat*.txt, veri/bagimsiz6/kurul_anahtar.json, testseti/bagimsiz6_kilit.txt
"""
import random
import sys

from k53_ortak import BEKLENEN_PYMUPDF, PROJE, _git, json_yaz, sha256_dosya_lf

import pymupdf

from derskitabi.kayit import bloklari_yukle
from derskitabi.kriterler import okunabilirlik as O
from derskitabi.satirlar import birlesik_bloklar

OLCULEN = "379c847"
TOHUM = 20261126
ORNEK = 15
KITAPLAR = {"tarih9": "Tarih 9", "cografya9": "Coğrafya 9", "biyoloji12": "Biyoloji 12"}
DERS = {"tarih9": "Tarih", "cografya9": "Coğrafya", "biyoloji12": "Biyoloji"}
CIKTI = PROJE / "veri" / "bagimsiz6"
PAKET = PROJE / "bagimsiz_degerlendirme6"
PARCA_SINIRI = 80_000  # bayt; aşılırsa bölümlere ayrılır

if pymupdf.__version__ != BEKLENEN_PYMUPDF:
    sys.exit(f"DUR: PyMuPDF {pymupdf.__version__}")
if _git("diff", OLCULEN, "--stat", "--", "derskitabi/kriterler/okunabilirlik.py", "derskitabi/satirlar.py").strip():
    sys.exit(f"DUR: okunabilirlik kodu {OLCULEN} sürümünden farklı")

TALIMAT = """Aşağıda üç MEB lise ders kitabından alınmış {n} paragraf var. Her paragrafın başında hangi dersin hangi sınıf kitabından geldiği yazıyor. Görevin: o sınıftaki ortalama bir öğrencinin bu paragrafı okuyup anlamasının ne kadar zor olduğuna karar vermek.

KARAR SEÇENEKLERİ (yalnız birini yaz):
- KOLAY: Bu sınıf için belirgin biçimde kolay; daha küçük sınıflar da rahat anlar.
- UYGUN: Bu sınıfın düzeyine uygun; dikkatle okuyan öğrenci anlar.
- ZOR: Bu sınıfın öğrencisi için anlaşılması belirgin biçimde zor.

ZOR dediysen ana sebebi de yaz (yalnız birini): UZUN CÜMLE (cümleler uzun ve iç içe) / TERİM (açıklanmamış ya da yoğun terim, yabancı kelime) / SOYUT (kavramsal olarak soyut, ön bilgi gerektiriyor) / DİĞER. ZOR değilse sebep sütununa - yaz.

Kurallar:
- Paragrafın doğru ya da yanlış olmasına değil, yalnız okunup anlaşılmasının zorluğuna bak.
- Paragraf kitaptaki yerinden ayrı verildi; görsel ya da önceki konu görünmüyor. Yalnız metne göre karar ver.
- Paragrafların çoğu zor olmayabilir; hepsi aynı karar olmak zorunda değil.

Cevabını yalnız şu tabloyla ver ({n} satır, sırayı bozma), başka açıklama ekleme. Cevap yarıda kesilirse kaldığın yerden devam edeceğim:
Kimlik | Karar | Sebep | Gerekçe (tek kısa cümle)

PARAGRAFLAR:
"""

rnd = random.Random(TOHUM)
maddeler, havuz_sayisi = [], {}
for kitap, ad in KITAPLAR.items():
    bloklar = bloklari_yukle(PROJE / "veri" / f"{kitap}_bloklar.json")
    ozet, tespitler = O.analiz_et(bloklar)
    isaretli = {(t.sayfa_no, t.blok_no) for t in tespitler}
    havuz = [(b, s) for b in birlesik_bloklar(bloklar) if b.tur == "paragraf" and (s := O.skorla(b.metin))
             and s.cumle_sayisi >= O.MIN_CUMLE]
    I = [x for x in havuz if (x[0].sayfa_no, x[0].blok_no) in isaretli]
    D = [x for x in havuz if (x[0].sayfa_no, x[0].blok_no) not in isaretli]
    assert len(I) == len(isaretli), (kitap, len(I), len(isaretli))
    havuz_sayisi[kitap] = {"havuz": len(havuz), "isaretli": len(I), "sinif": ozet.hedef_sinif}
    for kaynak, grup in (("I", I), ("D", D)):
        for b, s in rnd.sample(grup, ORNEK):
            maddeler.append({"kitap": kitap, "sinif": ozet.hedef_sinif, "kaynak": kaynak, "sayfa_no": b.sayfa_no,
                             "blok_no": b.blok_no, "metin": " ".join(b.metin.split()),
                             "skor": {k: round(getattr(s, k), 3) for k in ("atesman", "cetinkaya_uzun",
                                      "bezirci_yilmaz", "kelime_cumle", "hece_kelime", "cumle_sayisi")}})
rnd.shuffle(maddeler)
satirlar = []
for i, m in enumerate(maddeler, 1):
    m["kimlik"] = f"O{i:02d}"
    satirlar.append(f"{m['kimlik']} | {DERS[m['kitap']]} {m['sinif']}. sınıf\n  {m['metin']}")

PAKET.mkdir(exist_ok=True)
tam = TALIMAT.format(n=len(satirlar)) + "\n\n".join(satirlar) + "\n"
dosyalar = []
if len(tam.encode("utf-8")) <= PARCA_SINIRI:
    (PAKET / "KURUL_talimat.txt").write_text(tam, encoding="utf-8", newline="\n")
    dosyalar.append(PAKET / "KURUL_talimat.txt")
else:
    parca = -(-len(tam.encode("utf-8")) // PARCA_SINIRI)
    boy = -(-len(satirlar) // parca)
    for p in range(parca):
        dilim = satirlar[p * boy:(p + 1) * boy]
        bas = TALIMAT.format(n=len(dilim)).replace(
            "Aşağıda üç MEB", f"(Bölüm {p + 1}/{parca}: {dilim[0][:3]}–{dilim[-1][:3]}) Aşağıda üç MEB")
        yol = PAKET / f"KURUL_talimat_bolum{p + 1}.txt"
        yol.write_text(bas + "\n\n".join(dilim) + "\n", encoding="utf-8", newline="\n")
        dosyalar.append(yol)
json_yaz({"havuz": havuz_sayisi, "maddeler": maddeler}, CIKTI / "kurul_anahtar.json")

kilit = PROJE / "testseti" / "bagimsiz6_kilit.txt"
kilit.write_text(
    "# K57 kilidi (kurul cevaplarından önce)\n\n"
    f"Ön kayıt: testseti/k57_on_kayit.md. Ölçülen kod {OLCULEN}; örneklem tohumu {TOHUM}.\n\n"
    + "".join(f"- {k}: havuz {v['havuz']}, işaretli {v['isaretli']}, hedef sınıf {v['sinif']}\n" for k, v in havuz_sayisi.items())
    + "\nParmak izleri (LF):\n\n"
    + "".join(f"- `{p.relative_to(PROJE).as_posix()}`: `{sha256_dosya_lf(p)}`\n"
              for p in [CIKTI / "kurul_anahtar.json", *dosyalar]),
    encoding="utf-8", newline="\n")
print(havuz_sayisi)
print("Kurul:", len(maddeler), "paragraf;", [f"{p.name} {p.stat().st_size // 1024} KB" for p in dosyalar])
