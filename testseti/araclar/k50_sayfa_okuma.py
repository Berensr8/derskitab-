"""K50 geliştirme: sayfa okuma süzgeçlerinin K49 B2 etiketlerine etkisi (önbellekten, model çağrılmaz).
GELİŞTİRME VERİSİ: süzgeçler bu yanlış alarmlara bakılarak yazıldı; sonuç şişkindir, gerçek etki K51'de.
Etiket düzeltmesi: 'metre/ saniye' (Coğrafya 9 s. 79) basılı sayfada satır sonu, boşluk yok → hata değil."""
import json
import re
import sys
from collections import Counter
from pathlib import Path

PROJE = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(PROJE))
sys.stdout.reconfigure(encoding="utf-8")

from derskitabi.kayit import bloklari_yukle  # noqa: E402
from derskitabi.model import Tespit  # noqa: E402
from derskitabi.kriterler import sayfa_okuma  # noqa: E402

V = PROJE / "veri" / "bagimsiz4"
B = json.loads((V / "B_anahtar.json").read_text(encoding="utf-8"))
kur = {m["kaynak_no"]: m["kimlik"] for m in json.loads((V / "kurul_anahtar.json").read_text(encoding="utf-8"))}
son = json.loads((V / "kurul_sonuc.json").read_text(encoding="utf-8"))["sonuc"]
DUZELTME = {("cografya9", 79, "metre/ saniye"): "DEGIL"}
etiket = {(x["kitap"], x["sayfa_no"], x["parca"]): DUZELTME.get((x["kitap"], x["sayfa_no"], x["parca"]), son[kur[x["no"]]])
          for x in B if "B2" in x["katman"]}
onbellek = sayfa_okuma.onbellek_yukle(PROJE / "veri" / sayfa_okuma.ONBELLEK_ADI)


def cevrimdisi(baslik, metin):
    raise RuntimeError("önbellekte yok")


toplam, sayaclar = Counter(), Counter()
for kitap in ("tarih9", "cografya9"):
    pdf = PROJE / "veri" / f"{kitap}.pdf"
    bloklar = bloklari_yukle(PROJE / "veri" / f"{kitap}_bloklar.json")
    taban = [Tespit.sozlukten(t) for t in json.loads((V / f"{kitap}_sistem.json").read_text(encoding="utf-8"))
             if t["alt_tur"] != "sayfa_okuma"]
    sayfalar = {s for (k, s, _p) in etiket if k == kitap}
    sonuc, sayac = sayfa_okuma.uygula(taban, bloklar, sayfalar=sayfalar, onbellek=onbellek, okuyucu=cevrimdisi,
                                      alintilar=sayfa_okuma.alintilari_bul(pdf, bloklar, sayfalar),
                                      kitap_adi=kitap, pdf_yolu=pdf)
    sayaclar.update(sayac)
    gos = {(kitap, t.sayfa_no, t.metin_parcasi): t.guven_skoru for t in sonuc if t.alt_tur == "sayfa_okuma"}
    for a, lab in etiket.items():
        if a[0] != kitap:
            continue
        g = gos.get(a)
        durum = "gösterilen" if g is not None and g >= 0.5 else ("alıntı (0,25)" if g is not None else "süzüldü")
        toplam[(durum, lab)] += 1
        if durum != "gösterilen":
            print(f"  {durum:14} {lab:8} {kitap} s.{a[1]} «{a[2][:60]}»")
h = toplam[("gösterilen", "HATA")]
n = sum(v for (d, _), v in toplam.items() if d == "gösterilen")
print(dict(toplam))
print(f"B2 isabet (gösterilen): {h}/{n} = %{100 * h / n:.1f}  (K49'da 14/60 = %23,3)")
print("Süzgeç sayaçları:", {k: v for k, v in sayaclar.items() if k in sayfa_okuma.SURZGEC_ADLARI})
