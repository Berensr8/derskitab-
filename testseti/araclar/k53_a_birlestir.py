"""K53 adım 3: A okuyucularının (Gemini, ChatGPT; ek olarak DeepSeek) çelişki listelerini okur, cümleleri kitapta yerleştirir,
aynı çiftleri birleştirir (ön kayıt testseti/k53_on_kayit.md §2).

Girdi: bagimsiz_degerlendirme5/A_<kitap>_<okuyucu>.txt ya da <kitap>_<okuyucu>.txt (ör. coğrafya_gpt.txt)
Çıktı: veri/bagimsiz5/A_birlesik.json (kurula gidecek A çiftleri + dayanaksız satırlar ve sebepleri)
"""
import re
import unicodedata

from k53_ortak import CIKTI, KITAPLAR, PAKET, json_yaz
from k53_cumle import ayni_cift, yerlestir

OKUYUCULAR = ["gemini", "chatgpt", "deepseek"]  # deepseek ön kayıtta yok: ek okuyucu, ölçüt dışında raporlanır
ON_KAYITLI = ("gemini", "chatgpt")
DOSYA_KITAP = {"tarih9": ("tarih",), "cografya9": ("cografya", "coğrafya"), "biyoloji12": ("biyoloji",)}
DOSYA_OKUYUCU = {"gemini": ("gemini",), "chatgpt": ("gpt",), "deepseek": ("deepseek",)}


def hucreler(satir: str) -> list[str]:
    s = satir.strip().strip("|")
    return [x.strip() for x in re.split(r"\t|\|", s)]


def sayfa_no(h: str) -> int | None:
    m = re.search(r"\d+", h)
    return int(m.group()) if m else None


def temiz(h: str) -> str:
    return h.strip().strip("\"“”«»'").strip()


def dosya(kitap: str, okuyucu: str):
    """A_<kitap>_<okuyucu>.txt ya da öğrencinin verdiği ad (ör. coğrafya_gpt.txt)."""
    adaylar = [p for p in PAKET.glob("*.txt") if not p.name.startswith(("A_talimat", "KURUL"))
               and p.name not in {f"A_{k}.txt" for k in DOSYA_KITAP}
               and any(unicodedata.normalize("NFC", p.stem.lower()).startswith(("a_" + k, k))
                       for k in (kitap,) + DOSYA_KITAP[kitap])
               and any(o in p.stem.lower() for o in DOSYA_OKUYUCU[okuyucu])]
    if len(adaylar) > 1:
        raise SystemExit(f"DUR: {kitap}/{okuyucu} için birden çok dosya: {adaylar}")
    return adaylar[0] if adaylar else None


def satirlar(kitap: str, okuyucu: str) -> list[dict]:
    yol = dosya(kitap, okuyucu)
    if yol is None:
        return []
    metin = yol.read_text(encoding="utf-8")
    if "\t" not in metin and "|" not in metin:
        raise SystemExit(f"DUR: {yol.name} içinde sütun ayracı yok (kopyalarken tablo biçimi kaybolmuş)")
    sonuc = []
    for satir in metin.splitlines():
        h = hucreler(satir)
        if len(h) < 6 or not re.fullmatch(r"\d{1,3}", h[0]):
            continue
        sonuc.append({"okuyucu": okuyucu, "no": int(h[0]), "s1": sayfa_no(h[1]), "c1": temiz(h[2]),
                      "s2": sayfa_no(h[3]), "c2": temiz(h[4]), "neden": h[5],
                      "kendi": h[6] if len(h) > 6 else "", "emin": h[7] if len(h) > 7 else ""})
    return sonuc


maddeler, dayanaksiz, sayac = [], [], {}
for kitap in KITAPLAR:
    for okuyucu in OKUYUCULAR:
        if dosya(kitap, okuyucu) is None:
            print(f"UYARI: {kitap}/{okuyucu} cevabı yok")
        ham = satirlar(kitap, okuyucu)
        sayac[f"{kitap}/{okuyucu}"] = len(ham)
        for r in ham:
            c1, sk1 = yerlestir(kitap, r["s1"], r["c1"]) if r["s1"] else (None, 0.0)
            c2, sk2 = yerlestir(kitap, r["s2"], r["c2"]) if r["s2"] else (None, 0.0)
            kaynak = {"okuyucu": okuyucu, "no": r["no"], "kendi": r["kendi"], "emin": r["emin"],
                      "neden": r["neden"]}
            if c1 is None or c2 is None:
                dayanaksiz.append({"kitap": kitap, **kaynak, "s1": r["s1"], "c1": r["c1"], "skor1": round(sk1, 2),
                                   "s2": r["s2"], "c2": r["c2"], "skor2": round(sk2, 2),
                                   "sebep": "cümle kitapta bulunamadı"})
                continue
            if c1 == c2:
                dayanaksiz.append({"kitap": kitap, **kaynak, "s1": r["s1"], "c1": r["c1"], "s2": r["s2"],
                                   "c2": r["c2"], "sebep": "iki taraf aynı cümle"})
                continue
            ayni = next((m for m in maddeler if m["kitap"] == kitap
                         and ayni_cift(m["_c1"], m["_c2"], (c1.sayfa, c1.metin), (c2.sayfa, c2.metin))), None)
            if ayni:
                ayni["kaynaklar"].append(kaynak)
            else:
                maddeler.append({"kitap": kitap, "_c1": c1, "_c2": c2, "kaynaklar": [kaynak]})

cikti = [{"kitap": m["kitap"], "kaynaklar": m["kaynaklar"],
          "a": {"sayfa_no": m["_c1"].sayfa, "metin": m["_c1"].metin},
          "b": {"sayfa_no": m["_c2"].sayfa, "metin": m["_c2"].metin}} for m in maddeler]
json_yaz({"sayac": sayac, "maddeler": cikti, "dayanaksiz": dayanaksiz}, CIKTI / "A_birlesik.json")
print("Okunan satır:", sayac)
print(f"Yerleştirilen benzersiz çift: {len(cikti)}; dayanaksız: {len(dayanaksiz)}")
for kitap in KITAPLAR:
    print(f"  {kitap}: {sum(m['kitap'] == kitap for m in cikti)} çift")
