"""K74 okunabilirlik (ön kayıt testseti/k74_on_kayit.md §6): örneklem ve kurul dosyası. K57 düzeni (k57_hazirla.py).

Uyarının tanımı kilitli koddaki hâlidir (K58): yerel model, değerlendirilen her paragrafa (en az MIN_CUMLE cümle,
kelime/cümle ≥ BOZUK_KELIME_CUMLE) KOLAY/UYGUN/ZOR der; ZOR olanlar işaretlenir. Bu yüzden:
  İ (işaretli)  : ölçülen koşunun okunabilirlik tespitleri (model ZOR dedi)
  D (işaretsiz) : modelin değerlendirip ZOR demediği paragraflar
Modelin cevap veremediği paragraflar (önbellekte yok) iki gruba da girmez; sayıları yazılır.
Kitap başına 15 İ + 15 D (tohum "20261219:okunabilirlik"); karışık sıra, nötr kimlik O01…

Çıktı: bagimsiz_degerlendirme8/KURUL_okunabilirlik.txt, veri/bagimsiz8/okunabilirlik_kurul_anahtar.json
"""
import json
import random

from k74_ortak import CIKTI, DERS_AD, KITAPLAR, PAKET, PROJE, TOHUM, json_oku, ortam_kontrol, sistem
from k53_ortak import json_yaz

ortam_kontrol()

from derskitabi.kayit import bloklari_yukle  # noqa: E402
from derskitabi.kriterler import okunabilirlik as O  # noqa: E402
from derskitabi.satirlar import birlesik_bloklar  # noqa: E402

ORNEK = 15
PARCA_SINIRI = 78 * 1024

TALIMAT = """Aşağıda iki MEB ortaokul ders kitabından alınmış {n} paragraf var. Her paragrafın başında hangi dersin hangi sınıf kitabından geldiği yazıyor. Görevin: o sınıftaki ortalama bir öğrencinin bu paragrafı okuyup anlamasının ne kadar zor olduğuna karar vermek.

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

ONBELLEK = json_oku(PROJE / "veri" / "okunabilirlik_onbellek.json")
rnd = random.Random(f"{TOHUM}:okunabilirlik")
maddeler, nufus = [], {}
for kitap in KITAPLAR:
    sinif = sistem(kitap, "ozet")["kitap"]["sinif"]
    onbellek = ONBELLEK  # K61'den beri ortak önbellek (veri/okunabilirlik_onbellek.json)
    isaretli = {(t["sayfa_no"], t["blok_no"]) for t in sistem(kitap, "okunabilirlik_tespitler")}
    bloklar = birlesik_bloklar(bloklari_yukle(PROJE / "veri" / "bagimsiz8" / f"{kitap}_bloklar.json"))
    adaylar = [(b, s) for b in bloklar if b.tur == "paragraf" and (s := O.skorla(b.metin))
               and s.cumle_sayisi >= O.MIN_CUMLE and s.kelime_cumle >= O.BOZUK_KELIME_CUMLE]
    I, D, cevapsiz = [], [], 0
    for b, s in adaylar:
        cevap = onbellek.get(O.onbellek_anahtari(sinif, b.metin))  # ürünün anahtarı (talimat sürümü dahil)
        if cevap is None:
            cevapsiz += 1
        elif cevap.get("karar") == "ZOR":
            I.append((b, s))
        else:
            D.append((b, s))
    if {(b.sayfa_no, b.blok_no) for b, _ in I} != isaretli:
        raise SystemExit(f"DUR: {kitap} işaretli paragraflar kilitli tespitlerle uyuşmuyor")
    nufus[kitap] = {"degerlendirilen": len(adaylar), "isaretli": len(I), "isaretsiz": len(D),
                    "cevapsiz": cevapsiz, "sinif": sinif}
    for kaynak, grup in (("I", I), ("D", D)):
        for b, s in rnd.sample(grup, min(ORNEK, len(grup))):
            maddeler.append({"kitap": kitap, "sinif": sinif, "kaynak": kaynak, "sayfa_no": b.sayfa_no,
                             "blok_no": b.blok_no, "metin": " ".join(b.metin.split()),
                             "skor": {k: round(getattr(s, k), 3) for k in ("atesman", "cetinkaya_uzun",
                                      "bezirci_yilmaz", "kelime_cumle", "hece_kelime", "cumle_sayisi")}})
rnd.shuffle(maddeler)
satirlar = []
for i, m in enumerate(maddeler, 1):
    m["kimlik"] = f"O{i:02d}"
    satirlar.append(f"{m['kimlik']} | {DERS_AD[m['kitap']]} {m['sinif']}. sınıf\n  {m['metin']}")

tam = TALIMAT.format(n=len(satirlar)) + "\n\n".join(satirlar) + "\n"
(PAKET / "KURUL_okunabilirlik.txt").write_text(tam, encoding="utf-8", newline="\n")
parca = max(1, -(-len(tam.encode("utf-8")) // PARCA_SINIRI))
if parca > 1:
    boy = -(-len(satirlar) // parca)
    for p in range(parca):
        dilim = satirlar[p * boy:(p + 1) * boy]
        bas = TALIMAT.format(n=len(dilim)).replace(
            "Aşağıda iki MEB", f"(Bölüm {p + 1}/{parca}: {dilim[0][:3]}–{dilim[-1][:3]}) Aşağıda iki MEB")
        (PAKET / f"KURUL_okunabilirlik_bolum{p + 1}.txt").write_text(bas + "\n\n".join(dilim) + "\n",
                                                                    encoding="utf-8", newline="\n")
json_yaz({"nufus": nufus, "maddeler": maddeler}, CIKTI / "okunabilirlik_kurul_anahtar.json")
print(nufus)
print(f"Kurula {len(maddeler)} paragraf; KURUL_okunabilirlik.txt {len(tam.encode('utf-8')) // 1024} KB, {parca} bölüm")
