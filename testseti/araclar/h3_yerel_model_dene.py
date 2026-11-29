"""H3 deneyi (geliştirme verisi K57): yerel model (gemma4) paragrafın sınıf düzeyine göre zorluğuna karar verebilir mi?

K57'nin 90 paragrafı (kurul kararları biliniyor) gemma4'e kurula verilen ölçütle tek tek sorulur. Kurulun çoğunluk
kararıyla uyum ölçülür. Sayılar şişkindir (aynı veriye bakılarak tasarlanıyor); gerçek etki K52'de ölçülür.

Çıktı: veri/gelistirme_h3/yerel_model_dene.json ve ekrana özet.
Kullanım: python testseti/araclar/h3_yerel_model_dene.py
"""
import json
import sys
from collections import Counter

from k53_ortak import PROJE, json_oku, json_yaz

from derskitabi import yerel_model

MODEL = "gemma4:12b-it-qat"
GEL = PROJE / "veri" / "gelistirme_h3"
YOL = GEL / "yerel_model_dene.json"
DERS = {"tarih9": "Tarih", "cografya9": "Coğrafya", "biyoloji12": "Biyoloji"}
SISTEM = """Sen bir MEB ders kitabı editörüsün. Sana bir ders kitabından alınmış bir paragraf ve kitabın sınıfı verilecek. Görevin: o sınıftaki ortalama bir öğrencinin bu paragrafı okuyup anlamasının ne kadar zor olduğuna karar vermek.
- KOLAY: Bu sınıf için belirgin biçimde kolay; daha küçük sınıflar da rahat anlar.
- UYGUN: Bu sınıfın düzeyine uygun; dikkatle okuyan öğrenci anlar.
- ZOR: Bu sınıfın öğrencisi için anlaşılması belirgin biçimde zor.
ZOR ise ana sebebi: UZUN_CUMLE (cümleler uzun ve iç içe), TERIM (açıklanmamış ya da yoğun terim, yabancı kelime), SOYUT (kavramsal olarak soyut, ön bilgi gerektiriyor), DIGER. ZOR değilse sebep YOK.
Paragrafın doğru ya da yanlış olmasına değil, yalnız okunup anlaşılmasının zorluğuna bak. Paragraf kitaptaki yerinden ayrı verildi; yalnız metne göre karar ver. Önce tek cümlelik gerekçe yaz, sonra kararını ver."""
OZELLIKLER = {"gerekce": {"type": "string"},
              "karar": {"type": "string", "enum": ["KOLAY", "UYGUN", "ZOR"]},
              "sebep": {"type": "string", "enum": ["UZUN_CUMLE", "TERIM", "SOYUT", "DIGER", "YOK"]}}

sys.stdout.reconfigure(encoding="utf-8")
anahtar = json_oku(PROJE / "veri" / "bagimsiz6" / "kurul_anahtar.json")["maddeler"]
kurul = {m["kimlik"]: m["sonuc"] for m in json_oku(PROJE / "veri" / "bagimsiz6" / "sonuc.json")["madde_sonuclari"]}
sonuc = json_oku(YOL) if YOL.exists() else {}
for m in anahtar:
    if m["kimlik"] in sonuc:
        continue
    soru = f"Kitap: {DERS[m['kitap']]} {m['sinif']}. sınıf\nParagraf: {m['metin']}"
    j = yerel_model.sohbet(MODEL, SISTEM, soru, OZELLIKLER, num_predict=200, num_ctx=4096) or {"karar": "?"}
    sonuc[m["kimlik"]] = {**j, "kurul": kurul[m["kimlik"]], "kaynak": m["kaynak"]}
    json_yaz(sonuc, YOL)


def auc(p, q):
    return round(sum((a > b) + .5 * (a == b) for a in p for b in q) / (len(p) * len(q)), 3) if p and q else None


puan = {"KOLAY": 0, "UYGUN": 1, "ZOR": 2}
kararli = [v for v in sonuc.values() if v["kurul"] in ("ZOR", "DEGIL") and v["karar"] in puan]
zor = [v for v in kararli if v["kurul"] == "ZOR"]
degil = [v for v in kararli if v["kurul"] == "DEGIL"]
dedi = [v for v in kararli if v["karar"] == "ZOR"]
print("gemma4 dağılımı:", dict(Counter(v["karar"] for v in sonuc.values())))
print(f"AUC (kurul ZOR'u ayırt etme): {auc([puan[v['karar']] for v in zor], [puan[v['karar']] for v in degil])}")
print(f"gemma4 ZOR dediklerinde kurul da ZOR: {sum(v['kurul'] == 'ZOR' for v in dedi)}/{len(dedi)}; "
      f"kurulun ZOR'larından gemma4'ün yakaladığı: {sum(v['karar'] == 'ZOR' for v in zor)}/{len(zor)}")
for kaynak in ("I", "D"):
    s = [v for v in kararli if v["kaynak"] == kaynak and v["karar"] == "ZOR"]
    print(f"  {kaynak}: gemma4 ZOR {len(s)}, kurul da ZOR {sum(v['kurul'] == 'ZOR' for v in s)}")
