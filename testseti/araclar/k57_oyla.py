"""K57 adım 2: kurul oyları (ChatGPT, Gemini, DeepSeek) → çoğunluk; ön kayıttaki ölçüler ve ölçütler
(testseti/k57_on_kayit.md §2–3). Claude ve öğrenci etiket koymaz; oylar mekanik sayılır.

Girdi: bagimsiz_degerlendirme6/KURUL_<model>.txt, veri/bagimsiz6/kurul_anahtar.json
Çıktı: veri/bagimsiz6/sonuc.json (ve ekrana özet)
"""
import math
import re
from collections import Counter

from k53_ortak import PROJE, json_oku, json_yaz

CIKTI = PROJE / "veri" / "bagimsiz6"
PAKET = PROJE / "bagimsiz_degerlendirme6"
# Sapma (sayımdan önce yazıldı, bagimsiz6_kilit.txt): DeepSeek'in kullanım hakkı bittiği için üçüncü üye Claude (yeni,
# bağlamsız sohbet). Sağlamlık için sonuç ayrıca yalnız ChatGPT ve Gemini'nin hemfikir olduğu paragraflarla verilir.
KURUL = {"chatgpt": ("gpt",), "gemini": ("gemini",), "claude": ("claude",)}
IKILI = ("chatgpt", "gemini")
KARAR = re.compile(r"(O\d{2})[\s|*\t]*(KOLAY|UYGUN|ZOR)[\s|*\t]*(UZUN CÜMLE|TERİM|SOYUT|DİĞER|-|—)?", re.I)


def kucuk(s: str) -> str:
    return s.replace("İ", "i").lower().replace("ı", "i")


def dosya(ad: str):
    adaylar = [p for p in PAKET.glob("KURUL_*.txt") if not p.name.startswith("KURUL_talimat")
               and any(k in kucuk(p.stem) for k in KURUL[ad])]
    if len(adaylar) != 1:
        raise SystemExit(f"DUR: {ad} için kurul dosyası bulunamadı ya da birden çok: {adaylar}")
    return adaylar[0]


def oku(ad: str) -> dict:
    oy = {}
    for m in KARAR.finditer(dosya(ad).read_text(encoding="utf-8")):
        oy.setdefault(m.group(1).upper(), (m.group(2).upper(), (m.group(3) or "-").upper()))
    return oy


def wilson(k: int, n: int, z: float = 1.95996) -> list[float]:
    if n == 0:
        return [0.0, 0.0]
    p, d = k / n, 1 + z * z / n
    c, h = (p + z * z / (2 * n)) / d, z * math.sqrt((p * (1 - p) + z * z / (4 * n)) / n) / d
    return [round(max(0.0, c - h), 3), round(min(1.0, c + h), 3)]


def fisher_tek_yonlu(a: int, b: int, c: int, d: int) -> float:
    """[[a, b], [c, d]] tablosunda (İ zor, İ değil; D zor, D değil) İ'nin daha çok zor olma p değeri."""
    n, r1, k = a + b + c + d, a + b, a + c

    def olas(x):
        return math.comb(r1, x) * math.comb(n - r1, k - x) / math.comb(n, k)
    return round(sum(olas(x) for x in range(a, min(r1, k) + 1)), 5)


def auc(pozitif: list[float], negatif: list[float]) -> float | None:
    if not pozitif or not negatif:
        return None
    s = sum((p > q) + 0.5 * (p == q) for p in pozitif for q in negatif)
    return round(s / (len(pozitif) * len(negatif)), 3)


anahtar = {m["kimlik"]: m for m in json_oku(CIKTI / "kurul_anahtar.json")["maddeler"]}
oylar = {a: oku(a) for a in KURUL}
for a in KURUL:
    eksik = sorted(set(anahtar) - set(oylar[a]))
    assert not eksik, f"{a}: {len(oylar[a])} karar, eksik {eksik[:8]}"


def cogunluk(k: str) -> str:
    c = Counter(oylar[a][k][0] for a in KURUL)
    return "ZOR" if c["ZOR"] >= 2 else "DEGIL" if c["KOLAY"] + c["UYGUN"] >= 2 else "BELIRSIZ"


sonuc = {k: cogunluk(k) for k in anahtar}
n = len(KURUL)
P, toplam = 0.0, Counter()
for k in anahtar:
    c = Counter(oylar[a][k][0] for a in KURUL)
    P += (sum(v * v for v in c.values()) - n) / (n * (n - 1))
    toplam.update(c)
P /= len(anahtar)
Pe = sum((toplam[x] / (len(anahtar) * n)) ** 2 for x in ("KOLAY", "UYGUN", "ZOR"))
R = {"kurul_uyumu_fleiss": round((P - Pe) / (1 - Pe), 3), "kurul_dagilimi": {a: dict(Counter(v[0] for v in oylar[a].values())) for a in KURUL}}


def oran(secim: list[dict]) -> dict:
    s = Counter(sonuc[m["kimlik"]] for m in secim)
    z, d = s["ZOR"], s["DEGIL"]
    return {"zor": z, "degil": d, "belirsiz": s["BELIRSIZ"], "oran": round(z / (z + d), 3) if z + d else None,
            "wilson": wilson(z, z + d)}


I = [m for m in anahtar.values() if m["kaynak"] == "I"]
D = [m for m in anahtar.values() if m["kaynak"] == "D"]
R["I"], R["D"] = oran(I), oran(D)
R["kitap"] = {k: {"I": oran([m for m in I if m["kitap"] == k]), "D": oran([m for m in D if m["kitap"] == k])}
              for k in sorted({m["kitap"] for m in anahtar.values()})}
fark = (R["I"]["oran"] or 0) - (R["D"]["oran"] or 0)
R["fark_puan"] = round(100 * fark, 1)
R["fisher_p"] = fisher_tek_yonlu(R["I"]["zor"], R["I"]["degil"], R["D"]["zor"], R["D"]["degil"])
karar_verilen_I = R["I"]["zor"] + R["I"]["degil"]


def ikili(k: str) -> str:
    """Sağlamlık: yalnız ChatGPT ve Gemini; ikisi aynı yöndeyse o karar, değilse belirsiz."""
    yon = {"ZOR" if oylar[a][k][0] == "ZOR" else "DEGIL" for a in IKILI}
    return yon.pop() if len(yon) == 1 else "BELIRSIZ"


sonuc_uc = sonuc
sonuc = {k: ikili(k) for k in anahtar}
R["ikili_chatgpt_gemini"] = {"I": oran(I), "D": oran(D)}
R["ikili_chatgpt_gemini"]["fark_puan"] = round(100 * ((R["ikili_chatgpt_gemini"]["I"]["oran"] or 0)
                                                     - (R["ikili_chatgpt_gemini"]["D"]["oran"] or 0)), 1)
R["ikili_chatgpt_gemini"]["fisher_p"] = fisher_tek_yonlu(
    R["ikili_chatgpt_gemini"]["I"]["zor"], R["ikili_chatgpt_gemini"]["I"]["degil"],
    R["ikili_chatgpt_gemini"]["D"]["zor"], R["ikili_chatgpt_gemini"]["D"]["degil"])
sonuc = sonuc_uc
R["olcut"] = {
    "1_isaretli_zor_orani": ("ölçülemedi" if karar_verilen_I < 20 else "tuttu" if R["I"]["oran"] >= 0.6 else "tutmadı"),
    "2_fark": "tuttu" if R["fark_puan"] >= 20 and R["fisher_p"] < 0.05 else "tutmadı",
}

# --- Tanı (ölçüt değil) ---
sebepler = Counter(oylar[a][k][1] for k in anahtar for a in KURUL if oylar[a][k][0] == "ZOR")
R["zor_sebepleri"] = dict(sebepler)
sik = set()
yol = PROJE / "kaynaklar" / "tr_50k.txt"
for i, satir in enumerate(yol.read_text(encoding="utf-8").splitlines()):
    if i >= 10_000:
        break
    if satir.split():
        sik.add(satir.split()[0])


def seyrek_orani(metin: str) -> float:
    k = [kucuk(w) for w in re.findall(r"[^\W\d_]+", metin)]
    return sum(w not in sik for w in k) / max(1, len(k))


kararli = [m for m in anahtar.values() if sonuc[m["kimlik"]] in ("ZOR", "DEGIL")]
zor = [m for m in kararli if sonuc[m["kimlik"]] == "ZOR"]
degil = [m for m in kararli if sonuc[m["kimlik"]] == "DEGIL"]
olculer = {"atesman (düşük=zor)": lambda m: -m["skor"]["atesman"],
           "cetinkaya_uzun (düşük=zor)": lambda m: -m["skor"]["cetinkaya_uzun"],
           "bezirci_yilmaz": lambda m: m["skor"]["bezirci_yilmaz"],
           "kelime/cümle": lambda m: m["skor"]["kelime_cumle"], "hece/kelime": lambda m: m["skor"]["hece_kelime"],
           "seyrek kelime oranı (ilk 10.000 dışı)": lambda m: seyrek_orani(m["metin"])}
R["auc"] = {ad: auc([f(m) for m in zor], [f(m) for m in degil]) for ad, f in olculer.items()}
R["madde_sonuclari"] = [{"kimlik": k, "kitap": m["kitap"], "kaynak": m["kaynak"], "sonuc": sonuc[k],
                         "oylar": {a: oylar[a][k] for a in KURUL}, "sayfa_no": m["sayfa_no"]}
                        for k, m in sorted(anahtar.items())]
json_yaz(R, CIKTI / "sonuc.json")
print("Kurul uyumu (Fleiss κ):", R["kurul_uyumu_fleiss"], R["kurul_dagilimi"])
print("İşaretli:", R["I"], "| İşaretsiz:", R["D"], "| fark", R["fark_puan"], "puan, Fisher p", R["fisher_p"])
for k, v in R["kitap"].items():
    print(f"  {k}: İ {v['I']} D {v['D']}")
print("Sağlamlık (yalnız ChatGPT+Gemini hemfikir):", R["ikili_chatgpt_gemini"])
print("ZOR sebepleri:", R["zor_sebepleri"])
print("Ayırt etme (AUC, kurulun ZOR kararı):", R["auc"])
print("Ölçütler:", R["olcut"])
