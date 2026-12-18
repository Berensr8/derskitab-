"""K62 sayım: okuyucu cevapları → kitap kararı → çoğunluk. Ön kayıt testseti/k62_on_kayit.md §4–5, §7.

Claude ve öğrenci etiket koymaz: kararlar okuyucuların tablolarından mekanik okunur.
- Okuyucunun kitap kararı: iki cildin en güçlüsü (İŞLENİYOR > YALNIZ GEÇİYOR > GEÇMİYOR).
- Çoğunluk 2/3 (yoksa "belirsiz"); sağlamlık: yalnız ChatGPT + Gemini hemfikir olanlar.
Çıktı: veri/k62/sonuc.json ve ekrana özet. Kullanım: python testseti/araclar/k62_say.py
"""
import json
import re
import sys
import unicodedata
from collections import Counter
from pathlib import Path

PROJE = Path(__file__).resolve().parents[2]
sys.stdout.reconfigure(encoding="utf-8")
CEVAP = PROJE / "bagimsiz_degerlendirme8" / "eski_k62_mufredat" / "cevaplar"  # 18 Aralık: taşındı
CIKTI = PROJE / "veri" / "k62"
OKUYUCULAR = ["chatgpt", "gemini", "claude"]
GUC = {"GEÇMİYOR": 0, "YALNIZ GEÇİYOR": 1, "İŞLENİYOR": 2}
SATIR = re.compile(r"^\s*\|?\s*\**\s*(M\d{2})\s*\**\s*[|\t]\s*([^|\t]+)[|\t]")  # | ya da sekme ayraçlı tablo


def sade(metin: str) -> str:
    """Büyük/küçük harf ve Türkçe işaretlerden bağımsız biçim ("İŞLENİYOR", "işleniyor" → "isleniyor")."""
    metin = metin.replace("İ", "i").replace("I", "ı").lower().replace("ı", "i")
    return "".join(c for c in unicodedata.normalize("NFKD", metin) if not unicodedata.combining(c))


def karar_oku(hucre: str) -> str:
    h = sade(hucre.replace("*", ""))
    if "yalniz" in h:
        return "YALNIZ GEÇİYOR"
    if "gecmiyor" in h:
        return "GEÇMİYOR"
    if "isleniyor" in h:
        return "İŞLENİYOR"
    raise ValueError(f"tanınmayan karar: {hucre!r}")


def cevap_oku(yol: Path, kimlikler: set[str]) -> dict[str, str]:
    kararlar = {}
    for satir in yol.read_text(encoding="utf-8").splitlines():
        m = SATIR.match(satir)
        if m and m.group(1) in kimlikler:
            kararlar[m.group(1)] = karar_oku(m.group(2))
    eksik = kimlikler - set(kararlar)
    if eksik:
        sys.exit(f"DUR: {yol.name} dosyasında eksik kimlik: {sorted(eksik)}")
    return kararlar


def cogunluk(oylar: list[str]) -> str:
    sayi = Counter(oylar).most_common(1)[0]
    return sayi[0] if sayi[1] >= 2 else "belirsiz"


anahtar = json.loads((CIKTI / "anahtar.json").read_text(encoding="utf-8"))
sonuc = {}
for kitap, a in anahtar.items():
    kimlikler = {m["kimlik"] for m in a["maddeler"]}
    oy = {}
    for o in OKUYUCULAR:
        ciltler = [cevap_oku(CEVAP / f"{kitap}_cilt{c}_{o}.txt", kimlikler) for c in (1, 2)]
        oy[o] = {k: max((c[k] for c in ciltler), key=GUC.get) for k in kimlikler}
    maddeler = []
    for m in sorted(a["maddeler"], key=lambda x: x["kimlik"]):
        k = m["kimlik"]
        ikili = oy["chatgpt"][k] if oy["chatgpt"][k] == oy["gemini"][k] else "belirsiz"
        maddeler.append({"kimlik": k, "kavram": m["kavram"], "rol": m["rol"],
                         "oylar": {o: oy[o][k] for o in OKUYUCULAR},
                         "sonuc": cogunluk([oy[o][k] for o in OKUYUCULAR]), "ikili": ikili})
    sonuc[kitap] = maddeler


def ozet(anahtar_ad: str) -> dict:
    r = {}
    for rol in ("bildirilen", "kontrol"):
        L = [m[anahtar_ad] for ms in sonuc.values() for m in ms if m["rol"] == rol]
        karar = [x for x in L if x != "belirsiz"]
        r[rol] = {"sayi": len(L), "dagilim": dict(Counter(L)), "karar_verilen": len(karar),
                  "gecmiyor": sum(x == "GEÇMİYOR" for x in karar)}
    return r


R = {"maddeler": sonuc, "cogunluk": ozet("sonuc"), "ikili": ozet("ikili")}
b = R["cogunluk"]["bildirilen"]
R["M2"] = "ölçülemedi" if b["karar_verilen"] < 5 else round(b["gecmiyor"] / b["karar_verilen"], 3)
(CIKTI / "sonuc.json").write_text(json.dumps(R, ensure_ascii=False, indent=1), encoding="utf-8")
for kitap, ms in sonuc.items():
    for m in ms:
        print(kitap, m["kimlik"], m["rol"], m["kavram"], "→", m["sonuc"], m["oylar"])
print("çoğunluk:", R["cogunluk"])
print("ikili   :", R["ikili"])
print("M2:", R["M2"])
