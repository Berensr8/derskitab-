"""K50+ geliştirme ölçümü (iyileştirme planı 2, yazım haftası): ürünün yazım hattını K42, K45 ve K49'un etiketli
sayfalarında yeniden çalıştırır, kurul etiketleriyle karşılaştırır.

GELİŞTİRME VERİSİDİR: iyileştirmeler bu sayfalara bakılarak yapılıyor, sonuçlar şişkindir. Gerçek etki yalnız
yeni kitapta (K51) ölçülür.

- Hat: yazim.analiz_et → dusuk_oncelik.isaretle (PDF ile) → yazım hakemi (YALNIZ önbellekten; önbellekte olmayan
  kelimeye model çağrılmaz, "belirsiz" sayılır ve sayısı yazılır). Sayfa okuma varsayılan kapalı olduğu için yok.
- İsabet: kurulun etiketlediği bütün B adayları (hakemli/hakemsiz, örnek/kural) içinden yeni hattın gösterdiği
  (güven ≥ 0,5) adayların kaçı HATA. Etiketsiz yeni gösterilenler ayrıca sayılır (değerlendirilemez).
- Bulma: A'da kurulun HATA dediği hatalardan yeni hattın gösterdiği tespitle eşleşenler (k45/k49 eşleşme kuralı).
- Etiket düzeltmeleri (basılı sayfaya göre, K50): metin katmanı farkı olan adaylar "hata değil" (editör onları
  yanlış alarm olarak görür); TDE 10 s. 299'daki üç büyük harf kelimesi "hata değil" (basılı noktalı İ);
  Coğrafya 9 s. 236 'KÖRFEZI' "hata" (basılı sayfada noktasız).
"""
import json
import re
import sys
from collections import Counter
from pathlib import Path

PROJE = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(PROJE))
sys.stdout.reconfigure(encoding="utf-8")

import pymupdf  # noqa: E402

if pymupdf.__version__ != "1.28.2":
    sys.exit(f"DUR: PyMuPDF {pymupdf.__version__}; .venv Python'u kullanın.")

from derskitabi.kayit import bloklari_yukle  # noqa: E402
from derskitabi.kriterler import dusuk_oncelik, sayfa_okuma, yazim  # noqa: E402
from derskitabi.kriterler.yazim_hakem import hakemle  # noqa: E402

OLCUMLER = [
    ("K42", "bagimsiz2", ["biyoloji9", "biyoloji11", "turkdili10", "turkdili11", "turkdili12"]),
    ("K45", "bagimsiz3", ["biyoloji12", "inkilap12"]),
    ("K49", "bagimsiz4", ["tarih9", "cografya9"]),
]
DUZELTME = {("turkdili10", 299, "SEBEPLERI"): "DEGIL", ("turkdili10", 299, "BENZERLIKLER"): "DEGIL",
            ("turkdili10", 299, "BENZERLIKLERIN"): "DEGIL", ("cografya9", 236, "KÖRFEZI"): "HATA"}
onbellek = json.loads((PROJE / "veri" / "yazim_hakem_onbellek.json").read_text(encoding="utf-8"))
kacan_hakem = Counter()


def onbellek_hakemi(kelime, cumle, onceki):
    kacan_hakem[kelime] += 1
    return {"karar": "belirsiz", "aciklama": "", "oneri": ""}


def eslesir(t_parca: str, a_kitaptaki: str) -> bool:  # k45_oyla._parca_eslesir ile aynı
    if not t_parca:
        return False
    tp, ak = t_parca.strip(), a_kitaptaki.strip()
    if tp in ak or ak in tp:
        return True
    kt = [w for w in re.findall(r"\w+", tp.lower()) if len(w) >= 3]
    ka = [w for w in re.findall(r"\w+", ak.lower()) if len(w) >= 3]
    return bool(kt) and all(w in ka for w in kt)


def hat(kitap: str, sayfalar: set[int]) -> list[dict]:
    bloklar = bloklari_yukle(PROJE / "veri" / f"{kitap}_bloklar.json")
    t = yazim.analiz_et(bloklar, kitap_bloklari=bloklar)
    t = dusuk_oncelik.isaretle(PROJE / "veri" / f"{kitap}.pdf", bloklar, t)
    t = [x for x in t if x.sayfa_no in sayfalar]
    t = hakemle(t, bloklar, hakem=onbellek_hakemi, onbellek=onbellek, kitap_bloklari=bloklar)
    # Sayfa okuma (isteğe bağlı özellik): yalnız önbellekten; önbellekte olmayan sayfa atlanır
    pdf = PROJE / "veri" / f"{kitap}.pdf"
    t, _ = sayfa_okuma.uygula(t, bloklar, sayfalar=sayfalar, onbellek=so_onbellek, okuyucu=_cevrimdisi,
                              alintilar=sayfa_okuma.alintilari_bul(pdf, bloklar, sayfalar), kitap_adi=kitap,
                              pdf_yolu=pdf)
    return [x.sozluge() for x in t]


so_onbellek = sayfa_okuma.onbellek_yukle(PROJE / "veri" / sayfa_okuma.ONBELLEK_ADI)


def _cevrimdisi(baslik, metin):
    raise RuntimeError("önbellekte yok")


def anahtar(kitap, t) -> tuple:
    return (kitap, t["sayfa_no"], t["blok_no"], t["metin_parcasi"] if "metin_parcasi" in t else t["parca"],
            t["alt_tur"] if "alt_tur" in t else t["gizli"]["alt_tur"])


def oran(h, n):
    return f"{h}/{n} = %{100 * h / n:.1f}" if n else "0/0"


genel = Counter()
for ad, klasor, kitaplar in OLCUMLER:
    V = PROJE / "veri" / klasor
    havuz = json.loads((V / "havuz.json").read_text(encoding="utf-8"))
    sonuc = json.loads((V / "kurul_sonuc.json").read_text(encoding="utf-8"))["sonuc"]
    kurul = {m["kaynak_no"]: m["kimlik"] for m in json.loads((V / "kurul_anahtar.json").read_text(encoding="utf-8"))}
    etiket = {}
    for x in json.loads((V / "B_anahtar.json").read_text(encoding="utf-8")):
        if x["kitap"] not in kitaplar:
            continue
        lab = "DEGIL" if x.get("katman_farki") else sonuc.get(kurul.get(x["no"]), None)
        lab = DUZELTME.get((x["kitap"], x["sayfa_no"], x["parca"]), lab)
        if lab:
            etiket[anahtar(x["kitap"], x)] = lab
    a_hata = [m for m in json.loads((V / "A_birlesik_anahtar.json").read_text(encoding="utf-8"))["maddeler"]
              if sonuc.get(kurul.get(m["no"])) == "HATA"]

    yeni = {}
    for k in kitaplar:
        sayfalar = set(havuz["A"].get(k, [])) | set(havuz["B_havuz"].get(k, []))
        yeni[k] = hat(k, sayfalar)
    gosterilen = {anahtar(k, t): t["guven_skoru"] for k in kitaplar for t in yeni[k] if t["guven_skoru"] >= 0.5
                  and t["alt_tur"] != "sayfa_okuma"}  # isabet: ürünün varsayılanı (sayfa okuma kapalı)

    gos_etiketli = [(a, lab) for a, lab in etiket.items() if a in gosterilen]
    h = sum(lab == "HATA" for _, lab in gos_etiketli)
    a_sayfa = {k: set(havuz["A"].get(k, [])) for k in kitaplar}
    etiketsiz = [a for a in gosterilen if a not in etiket and a[1] not in a_sayfa[a[0]]]
    gizlenen_hata = [a for a, lab in etiket.items() if lab == "HATA" and a not in gosterilen]
    grup = Counter((gosterilen[a], lab) for a, lab in gos_etiketli)
    tur = Counter((a[4], lab) for a, lab in gos_etiketli)

    bulunan, bulunan_so = [], []
    for m in a_hata:
        ts = [t for t in yeni[m["kitap"]] if t["sayfa_no"] == m["sayfa_no"] and t["guven_skoru"] >= 0.5]
        if any(eslesir(t["metin_parcasi"], m["kitaptaki"]) for t in ts if t["alt_tur"] != "sayfa_okuma"):
            bulunan.append(m["kitaptaki"])
        elif any(eslesir(t["metin_parcasi"], m["kitaptaki"]) for t in ts):
            bulunan_so.append(m["kitaptaki"])

    print(f"\n=== {ad} ({', '.join(kitaplar)}) ===")
    print(f"İsabet (etiketli gösterilen): {oran(h, len(gos_etiketli))}; etiketsiz yeni gösterilen (B sayfalarında): {len(etiketsiz)}")
    print(f"Gizlenen gerçek hata (etiketli HATA, artık gösterilmiyor): {len(gizlenen_hata)} {[a[3] for a in gizlenen_hata]}")
    print("Güven grupları:", {g: oran(grup[(g, 'HATA')], sum(v for (gg, _), v in grup.items() if gg == g)) for g in sorted({g for g, _ in grup}, reverse=True)})
    print("Türe göre (HATA/gösterilen):", {t: f"{tur[(t, 'HATA')]}/{sum(v for (tt, _), v in tur.items() if tt == t)}" for t in sorted({t for t, _ in tur})})
    print(f"Bulma: {oran(len(bulunan), len(a_hata))} {bulunan}")
    print(f"Bulma, sayfa okuma açıkken: {oran(len(bulunan) + len(bulunan_so), len(a_hata))}; sayfa okumanın eklediği {bulunan_so}")
    print("Kaçan (sayfa okuma açıkken de):", [m["kitaptaki"] for m in a_hata if m["kitaptaki"] not in bulunan + bulunan_so])
    print("Yanlış alarm (etiketli, gösterilen):", [(a[0], a[1], a[3], a[4], gosterilen[a]) for a, lab in gos_etiketli if lab != "HATA"])
    print("Etiketsiz yeni gösterilen örnekleri:", [(a[0], a[1], a[3], a[4]) for a in etiketsiz[:15]])
    genel.update({"h": h, "n": len(gos_etiketli), "bul": len(bulunan), "bul_so": len(bulunan) + len(bulunan_so),
                  "a": len(a_hata)})

print(f"\n=== TOPLAM (şişkin) === isabet {oran(genel['h'], genel['n'])}; bulma {oran(genel['bul'], genel['a'])}")
print(f"Hakem önbelleğinde olmayan kelime: {len(kacan_hakem)} {list(kacan_hakem)[:20]}")
