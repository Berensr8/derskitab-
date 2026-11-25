"""K53 adım 5: kurul oyları (ChatGPT, Gemini, DeepSeek) → çoğunluk; ön kayıttaki ölçüler ve ölçütler
(testseti/k53_on_kayit.md §3–4). Claude ve öğrenci etiket koymaz; oylar mekanik sayılır.

Girdi: bagimsiz_degerlendirme5/KURUL_<model>.txt, veri/bagimsiz5/kurul_anahtar.json, orneklem.json
Çıktı: veri/bagimsiz5/sonuc.json (ve ekrana özet)
"""
import math
import re
from collections import Counter

from k53_ortak import CIKTI, KITAP_AD, KITAPLAR, PAKET, PROJE, json_oku, json_yaz
from k53_cumle import ayni_cift, ayni_cumle, norm, yerlestir

KURUL = {"chatgpt": ("gpt",), "gemini": ("gemini",), "deepseek": ("deepseek",)}


def kucuk(s: str) -> str:
    """Türkçe büyük harfli dosya adları için (KURUL_GEMİNİ → kurul_gemini)."""
    return s.replace("İ", "i").lower().replace("ı", "i")


def dosya(ad: str):
    adaylar = [p for p in PAKET.glob("KURUL_*.txt") if not p.name.startswith("KURUL_talimat")
               and any(k in kucuk(p.stem) for k in KURUL[ad])]
    if len(adaylar) != 1:
        raise SystemExit(f"DUR: {ad} için kurul dosyası bulunamadı ya da birden çok: {adaylar}")
    return adaylar[0]


def etiket(karar: str) -> str | None:
    u = norm(karar)
    if u.startswith("çelişki değil"):
        return "DEGIL_IDDIA" if "kitab" in u else "DEGIL"
    if u.startswith("emin"):
        return "EMIN"
    if u.startswith("çelişki"):
        return "CELISKI"
    return None


# Kimlikten hemen sonra gelen karar. Kopyalarken sütun ayraçları kaybolabildiği için (ör. "Ç067ÇELİŞKİAynı…")
# satıra değil, metnin tamamına bakılır; aynı kimlik ikinci kez geçerse ilki sayılır.
KARAR = re.compile(r"([ÇC]\d{3})[\s|*\t]*(ÇELİŞKİ DEĞİL\s*\(kitab[ıi]n bilgisi değil\)|ÇELİŞKİ DEĞİL|ÇELİŞKİ|EMİN DEĞİLİM)")


def oku(ad: str) -> dict:
    oy = {}
    for m in KARAR.finditer(dosya(ad).read_text(encoding="utf-8")):
        oy.setdefault("Ç" + m.group(1)[1:], etiket(m.group(2)))
    return oy


anahtar = {m["kimlik"]: m for m in json_oku(CIKTI / "kurul_anahtar.json")}
oylar = {a: oku(a) for a in KURUL}
for a in KURUL:
    eksik = sorted(set(anahtar) - set(oylar[a]))
    assert not eksik, f"{a}: {len(oylar[a])} karar, eksik {eksik[:8]}"


def ana(e: str) -> str:
    return "DEGIL" if e.startswith("DEGIL") else e


def cogunluk(k: str) -> str:
    c = Counter(ana(oylar[a][k]) for a in KURUL)
    return "CELISKI" if c["CELISKI"] >= 2 else "DEGIL" if c["DEGIL"] >= 2 else "BELIRSIZ"


sonuc = {k: cogunluk(k) for k in anahtar}


def wilson(k: int, n: int, z: float = 1.95996) -> list[float]:
    if n == 0:
        return [0.0, 0.0]
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt((p * (1 - p) + z * z / (4 * n)) / n) / d
    return [round(max(0.0, c - h), 3), round(min(1.0, c + h), 3)]


def fleiss(kim: list[str]) -> float:
    n, p, P = 3, Counter(), 0.0
    for k in kim:
        c = Counter(ana(oylar[a][k]) for a in KURUL)
        P += (sum(v * v for v in c.values()) - n) / (n * (n - 1))
        p.update(c)
    P /= len(kim)
    Pe = sum((p[x] / (len(kim) * n)) ** 2 for x in ("CELISKI", "DEGIL", "EMIN"))
    return round((P - Pe) / (1 - Pe), 3) if Pe < 1 else 1.0


def sistem_katman(m: dict) -> str | None:
    return next((k["sistem"] for k in m["kaynaklar"] if "sistem" in k), None)


def a_kaynakli(m: dict) -> bool:
    return any("A" in k for k in m["kaynaklar"])


R = {"kurul_uyumu_fleiss": fleiss(list(anahtar)), "cift_sayisi": len(anahtar),
     "kurul_dagilimi": {a: dict(Counter(oylar[a].values())) for a in KURUL}}

# --- T1: isabet, yanlış alarm, güven grupları ---
t1 = [m for m in anahtar.values() if sistem_katman(m) == "T1"]
kitap_t1 = {}
for kitap in KITAPLAR:
    s = Counter(sonuc[m["kimlik"]] for m in t1 if m["kitap"] == kitap)
    kitap_t1[kitap] = {"celiski": s["CELISKI"], "degil": s["DEGIL"], "belirsiz": s["BELIRSIZ"]}
c = sum(v["celiski"] for v in kitap_t1.values())
d = sum(v["degil"] for v in kitap_t1.values())
R["T1"] = {"kitap": kitap_t1, "celiski": c, "degil": d,
           "belirsiz": sum(v["belirsiz"] for v in kitap_t1.values()),
           "isabet": round(c / (c + d), 3) if c + d else None, "isabet_wilson": wilson(c, c + d),
           "kitap_basina_yanlis_alarm": round(d / len(KITAPLAR), 2),
           "guven": {str(g): dict(Counter(sonuc[m["kimlik"]] for m in t1 if m["sistem"]["guven"] == g))
                     for g in (1.0, 0.5)}}

# --- T2–T4: aday çiftler içindeki kayıp (ağırlıklı tahmin) ---
nufus = json_oku(CIKTI / "orneklem.json")["nufus"]
kayip = {}
for kitap in KITAPLAR:
    for kat in ("T2", "T3", "T4"):
        ornek = [m for m in anahtar.values() if m["kitap"] == kitap and sistem_katman(m) == kat]
        r = sum(sonuc[m["kimlik"]] == "CELISKI" for m in ornek)
        N = nufus[kitap][kat]
        kayip[f"{kitap}/{kat}"] = {"N": N, "n": len(ornek), "celiski": r,
                                   "belirsiz": sum(sonuc[m["kimlik"]] == "BELIRSIZ" for m in ornek),
                                   "tahmin": round(N * r / len(ornek), 1) if ornek else 0.0}
R["aday_ici_kayip"] = kayip
R["aday_ici_kayip_toplam_tahmin"] = round(sum(v["tahmin"] for v in kayip.values()), 1)

# --- A: bulma oranı ve kayıp aşaması ---
from derskitabi.kayit import bloklari_yukle
from derskitabi.kriterler import tutarlilik

bilgi = {}
for kitap in KITAPLAR:
    bl = bloklari_yukle(PROJE / "veri" / f"{kitap}_bloklar.json")
    bilgi[kitap] = tutarlilik.bilgi_cumleleri(bl, tutarlilik.alinti_haric(bl, PROJE / "veri" / f"{kitap}.pdf"))
adaylar = {k: json_oku(CIKTI / f"{k}_tutarlilik_adaylar.json") for k in KITAPLAR}

from k53_ortak import katman


def kayip_asamasi(m: dict) -> str:
    kat = sistem_katman(m)
    if kat:
        return kat
    ca, _ = yerlestir(m["kitap"], m["a"]["sayfa_no"], m["a"]["metin"], komsu=0)
    cb, _ = yerlestir(m["kitap"], m["b"]["sayfa_no"], m["b"]["metin"], komsu=0)
    for x in adaylar[m["kitap"]]:
        if ca and cb and ayni_cift(ca, cb, (x["a"]["sayfa_no"], x["a"]["metin"]), (x["b"]["sayfa_no"], x["b"]["metin"])):
            return katman(x)
    secildi = [any(ayni_cumle(c, b.sayfa_no, b.metin) for b in bilgi[m["kitap"]]) if c else False for c in (ca, cb)]
    return "aday değil: benzerlik eşiği altında" if all(secildi) else "aday değil: bilgi cümlesi seçilmedi"


ON_KAYITLI = ("gemini", "chatgpt")  # ölçüt 3 yalnız bunlarla; deepseek ön kayıt dışı ek okuyucu


def on_kayitli_a(m: dict) -> bool:
    return any(k.get("A", {}).get("okuyucu") in ON_KAYITLI for k in m["kaynaklar"])


a_hepsi = [m for m in anahtar.values() if a_kaynakli(m)]
a_list = [m for m in a_hepsi if on_kayitli_a(m)]
a_gercek = [m for m in a_list if sonuc[m["kimlik"]] == "CELISKI"]
bulunan = [m for m in a_gercek if sistem_katman(m) == "T1"]
a_gercek_hepsi = [m for m in a_hepsi if sonuc[m["kimlik"]] == "CELISKI"]
bulunan_hepsi = [m for m in a_gercek_hepsi if sistem_katman(m) == "T1"]
R["A_deepseek_dahil"] = {"cift": len(a_hepsi), "gercek": len(a_gercek_hepsi), "bulunan": len(bulunan_hepsi),
                         "bulma_wilson": wilson(len(bulunan_hepsi), len(a_gercek_hepsi)),
                         "kayip_asamasi": dict(Counter(kayip_asamasi(m) for m in a_gercek_hepsi
                                                       if m not in bulunan_hepsi))}
R["A"] = {"cift": len(a_list), "gercek": len(a_gercek), "bulunan": len(bulunan),
          "bulma": round(len(bulunan) / len(a_gercek), 3) if a_gercek else None,
          "bulma_wilson": wilson(len(bulunan), len(a_gercek)),
          "kitap": {k: {"gercek": sum(m["kitap"] == k for m in a_gercek),
                        "bulunan": sum(m["kitap"] == k for m in bulunan)} for k in KITAPLAR},
          "kayip_asamasi": dict(Counter(kayip_asamasi(m) for m in a_gercek if m not in bulunan)),
          "okuyucu": {o: {"cift": sum(any(k.get("A", {}).get("okuyucu") == o for k in m["kaynaklar"]) for m in a_hepsi),
                          "gercek": sum(any(k.get("A", {}).get("okuyucu") == o for k in m["kaynaklar"])
                                        for m in a_gercek_hepsi)} for o in ("gemini", "chatgpt", "deepseek")},
          "dayanaksiz": len(json_oku(CIKTI / "A_birlesik.json")["dayanaksiz"])}

# --- Ölçütler (ön kayıt §4) ---
R["olcut"] = {
    "1_yanlis_alarm": "tuttu" if d <= len(KITAPLAR) else "tutmadı",
    "2_isabet": ("ölçülemedi" if c + d < 5 else "tuttu" if c / (c + d) >= 0.5 else "tutmadı"),
    "3_bulma": ("ölçülemedi" if len(a_gercek) < 5 else
                "tuttu" if len(bulunan) / len(a_gercek) >= 0.3 else "tutmadı"),
}
R["cift_sonuclari"] = [{"kimlik": k, "kitap": m["kitap"], "kaynaklar": m["kaynaklar"], "sonuc": sonuc[k],
                        "oylar": {a: oylar[a][k] for a in KURUL},
                        "a": {x: m["a"][x] for x in ("sayfa_no", "metin")},
                        "b": {x: m["b"][x] for x in ("sayfa_no", "metin")}} for k, m in sorted(anahtar.items())]
json_yaz(R, CIKTI / "sonuc.json")

print(f"Kurul uyumu (Fleiss κ): {R['kurul_uyumu_fleiss']}; çift {len(anahtar)}")
print("T1:", {k: v for k, v in R["T1"].items() if k != "kitap"})
for k in KITAPLAR:
    print(f"  {KITAP_AD[k]}: {kitap_t1[k]}")
print("Aday içi kayıp:", kayip, "toplam tahmin", R["aday_ici_kayip_toplam_tahmin"])
print("A:", R["A"])
print("A (DeepSeek dahil, ölçüt dışı):", R["A_deepseek_dahil"])
print("Ölçütler:", R["olcut"])
