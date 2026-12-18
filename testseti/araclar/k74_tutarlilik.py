"""K74 tutarlılık (ön kayıt testseti/k74_on_kayit.md §5): sistem örneklemi + A çiftlerinin birleştirilmesi + kurul
dosyası. K53 düzeni (k53_hazirla.py, k53_a_birlestir.py, k53_kurul.py); cümle havuzu, yerleştirme ve çevre kuralı
k53_cumle.py'nin aynısı.

Sistem katmanları: T1a öncelikli tespit (güven 1,0) hepsi; T1b düşük öncelikli tespit (tek model) hepsi; T2 açıklamalı
turda elenen ≤ 10; T3 hızlı turda elenen, sayıları farklı ≤ 5; T4 diğer ≤ 5 (tohum "20261219:<kitap>:<katman>").
A okuyucuları: ChatGPT, Gemini, Claude (kilit: DeepSeek yerine). Dosya adları öğrencinin verdiği gibi
(ör. "tutarlılık_fengpt.txt").

Çıktı: veri/bagimsiz8/tutarlilik_orneklem.json, tutarlilik_A_birlesik.json, tutarlilik_kurul_anahtar.json;
bagimsiz_degerlendirme8/KURUL_tutarlilik.txt (+ gerekirse bölümler). Ekrana yalnız sayılar yazılır.
"""
import ast
import random
import re
import unicodedata
from pathlib import Path

from k74_ortak import CIKTI, KITAP_AD, KITAPLAR, PAKET, TOHUM, json_oku, ortam_kontrol, sistem
import k53_cumle
from k53_cumle import ayni_cift, cevre, yerlestir
from k53_ortak import json_yaz, katman as k53_katman

k53_cumle.BLOK_YOLU.update({k: CIKTI / f"{k}_bloklar.json" for k in KITAPLAR})  # ön kayıttaki bloklar

ortam_kontrol()
SINIR = {"T2": 10, "T3": 5, "T4": 5}
OKUYUCULAR = {"chatgpt": ("gpt",), "gemini": ("gemini",), "claude": ("claude",)}
DOSYA_KITAP = {"fen6c1": ("fen",), "sosyal5c1": ("sosyal",)}
BOLUM_SINIRI = 78 * 1024  # ön kayıt §3: 80 KB'ı aşan dosya aynı sırayla bölümlere ayrılır (talimat başlığı için pay)


# ---------------------------------------------------------------- 1. sistem örneklemi
def katman(x: dict) -> str:
    """K53 katmanı; T1, ürünün kuralıyla (K22, K56) güvene göre T1a/T1b'ye ayrılır."""
    k = k53_katman(x)
    return ("T1a" if x.get("guven") == 1.0 else "T1b") if k == "T1" else k


def anahtar(x: dict) -> tuple:
    return (x["a"]["sayfa_no"], x["a"]["blok_no"], x["b"]["sayfa_no"], x["b"]["blok_no"], x["a"]["metin"],
            x["b"]["metin"])


def ozet(c: dict) -> dict:
    return {k: c[k] for k in ("metin", "sayfa_no", "blok_no", "basili_sayfa_no", "baglam")}


orneklem, nufus = [], {}
for kitap in KITAPLAR:
    adaylar = sorted(sistem(kitap, "tutarlilik_adaylar"), key=anahtar)
    tespit_sayisi = len(sistem(kitap, "tutarlilik_tespitler"))
    gruplar: dict[str, list] = {"T1a": [], "T1b": [], "T2": [], "T3": [], "T4": []}
    for x in adaylar:
        gruplar[katman(x)].append(x)
    assert len(gruplar["T1a"]) + len(gruplar["T1b"]) == tespit_sayisi, "T1 katmanı tespit sayısıyla uyuşmuyor"
    nufus[kitap] = {k: len(v) for k, v in gruplar.items()}
    for k, liste in gruplar.items():
        secilen = liste if k in ("T1a", "T1b") or len(liste) <= SINIR[k] else \
            random.Random(f"{TOHUM}:{kitap}:{k}").sample(liste, SINIR[k])
        for x in sorted(secilen, key=anahtar):
            orneklem.append({"kitap": kitap, "katman": k, "a": ozet(x["a"]), "b": ozet(x["b"]),
                             "benzerlik": x["benzerlik"], "hizli": x["hizli"],
                             "hakem": x.get("hakem", {}).get("karar"),
                             "ikinci_gorus": x.get("ikinci_gorus", {}).get("karar"), "guven": x.get("guven")})
json_yaz({"nufus": nufus, "orneklem": orneklem}, CIKTI / "tutarlilik_orneklem.json")
print("Sistem nüfusu:", nufus)
print("Örneklem:", {k: {t: sum(o["kitap"] == k and o["katman"] == t for o in orneklem) for t in nufus[k]}
                    for k in KITAPLAR})


# ---------------------------------------------------------------- 2. A çiftleri
def hucreler(satir: str) -> list[str]:
    return [x.strip() for x in re.split(r"\t|\|", satir.strip().strip("|"))]


def sayfa_no(h: str) -> int | None:
    m = re.search(r"\d+", h)
    return int(m.group()) if m else None


def temiz(h: str) -> str:
    return h.strip().strip("\"“”«»'").strip()


def dosya(kitap: str, okuyucu: str) -> Path | None:
    adaylar = []
    for p in (PAKET / "cevaplar").glob("*.txt"):  # NASIL: cevaplar/A_tutarlilik_<kitap>_<okuyucu>.txt
        ad = unicodedata.normalize("NFC", p.stem).lower()
        if "tutarl" in ad and any(k in ad for k in DOSYA_KITAP[kitap]) and any(o in ad for o in OKUYUCULAR[okuyucu]):
            adaylar.append(p)
    if len(adaylar) > 1:
        raise SystemExit(f"DUR: {kitap}/{okuyucu} için birden çok dosya: {adaylar}")
    return adaylar[0] if adaylar else None


def satirlar(yol: Path, okuyucu: str) -> list[dict]:
    metin = yol.read_text(encoding="utf-8")
    if "\t" not in metin and "|" not in metin:
        raise SystemExit(f"DUR: {yol.name} içinde sütun ayracı yok")
    sonuc = []
    for satir in metin.splitlines():
        h = hucreler(satir)
        if len(h) < 6 or not re.fullmatch(r"\d{1,3}", h[0]):
            continue
        sonuc.append({"okuyucu": okuyucu, "no": int(h[0]), "s1": sayfa_no(h[1]), "c1": temiz(h[2]),
                      "s2": sayfa_no(h[3]), "c2": temiz(h[4]), "neden": h[5],
                      "kendi": h[6] if len(h) > 6 else "", "emin": h[7] if len(h) > 7 else ""})
    return sonuc


a_maddeler, dayanaksiz, sayac = [], [], {}
for kitap in KITAPLAR:
    for okuyucu in OKUYUCULAR:
        yol = dosya(kitap, okuyucu)
        if yol is None:
            raise SystemExit(f"DUR: {kitap}/{okuyucu} tutarlılık cevabı yok")
        ham = satirlar(yol, okuyucu)
        sayac[f"{kitap}/{okuyucu}"] = len(ham)
        for r in ham:
            c1, sk1 = yerlestir(kitap, r["s1"], r["c1"]) if r["s1"] else (None, 0.0)
            c2, sk2 = yerlestir(kitap, r["s2"], r["c2"]) if r["s2"] else (None, 0.0)
            kaynak = {"okuyucu": okuyucu, "no": r["no"], "kendi": r["kendi"], "emin": r["emin"], "neden": r["neden"]}
            if c1 is None or c2 is None:
                dayanaksiz.append({"kitap": kitap, **kaynak, "s1": r["s1"], "c1": r["c1"], "skor1": round(sk1, 2),
                                   "s2": r["s2"], "c2": r["c2"], "skor2": round(sk2, 2),
                                   "sebep": "cümle kitapta bulunamadı"})
                continue
            if c1 == c2:
                dayanaksiz.append({"kitap": kitap, **kaynak, "s1": r["s1"], "c1": r["c1"], "s2": r["s2"],
                                   "c2": r["c2"], "sebep": "iki taraf aynı cümle"})
                continue
            ayni = next((m for m in a_maddeler if m["kitap"] == kitap
                         and ayni_cift(m["_c1"], m["_c2"], (c1.sayfa, c1.metin), (c2.sayfa, c2.metin))), None)
            if ayni:
                ayni["kaynaklar"].append(kaynak)
            else:
                a_maddeler.append({"kitap": kitap, "_c1": c1, "_c2": c2, "kaynaklar": [kaynak]})
json_yaz({"sayac": sayac, "maddeler": [{"kitap": m["kitap"], "kaynaklar": m["kaynaklar"],
                                         "a": {"sayfa_no": m["_c1"].sayfa, "metin": m["_c1"].metin},
                                         "b": {"sayfa_no": m["_c2"].sayfa, "metin": m["_c2"].metin}}
                                        for m in a_maddeler],
          "dayanaksiz": dayanaksiz}, CIKTI / "tutarlilik_A_birlesik.json")
print("A satırları:", sayac)
kitap_say = ", ".join(f"{k} {sum(m['kitap'] == k for m in a_maddeler)}" for k in KITAPLAR)
print(f"A: benzersiz çift {len(a_maddeler)} ({kitap_say}); "
      f"dayanaksız {len(dayanaksiz)} (bulunamadı {sum(d['sebep'] == 'cümle kitapta bulunamadı' for d in dayanaksiz)}, "
      f"aynı cümle {sum(d['sebep'] == 'iki taraf aynı cümle' for d in dayanaksiz)})")

# ---------------------------------------------------------------- 3. kurul dosyası
_K53 = ast.parse((Path(__file__).parent / "k53_kurul.py").read_text(encoding="utf-8"))
TALIMAT = next(n.value.value for n in _K53.body if isinstance(n, ast.Assign)
               and getattr(n.targets[0], "id", None) == "TALIMAT")
ESKI = "üç MEB ders kitabından (Tarih 9, Coğrafya 9, Biyoloji 12)"
assert TALIMAT.count(ESKI) == 1
TALIMAT = TALIMAT.replace(ESKI, "iki MEB ders kitabından (Fen Bilimleri 6, Sosyal Bilgiler 5)")


def taraf(kitap: str, sayfa: int, metin: str) -> dict:
    c, _ = yerlestir(kitap, sayfa, metin, komsu=0)
    return {"sayfa_no": sayfa, "metin": metin, "cevre": cevre(kitap, c) if c else metin, "_c": c}


maddeler = []
for o in orneklem:
    maddeler.append({"kitap": o["kitap"], "kaynaklar": [{"sistem": o["katman"]}], "sistem": o,
                     "a": taraf(o["kitap"], o["a"]["sayfa_no"], o["a"]["metin"]),
                     "b": taraf(o["kitap"], o["b"]["sayfa_no"], o["b"]["metin"])})
eslesen_a = 0
for m in a_maddeler:
    a = taraf(m["kitap"], m["_c1"].sayfa, m["_c1"].metin)
    b = taraf(m["kitap"], m["_c2"].sayfa, m["_c2"].metin)
    ayni = next((x for x in maddeler if x["kitap"] == m["kitap"] and x["a"]["_c"] and x["b"]["_c"]
                 and ayni_cift(x["a"]["_c"], x["b"]["_c"], (a["sayfa_no"], a["metin"]), (b["sayfa_no"], b["metin"]))),
                None)
    if ayni:
        ayni["kaynaklar"] += [{"A": k} for k in m["kaynaklar"]]
        eslesen_a += 1
    else:
        maddeler.append({"kitap": m["kitap"], "kaynaklar": [{"A": k} for k in m["kaynaklar"]], "a": a, "b": b})

random.Random(f"{TOHUM}:tutarlilik:kurul").shuffle(maddeler)
bloklar_metin = []
for i, m in enumerate(maddeler, 1):
    m["kimlik"] = f"Ç{i:03d}"
    if random.Random(f"{TOHUM}:tutarlilik:sira:{m['kimlik']}").random() < 0.5:  # sistemde a hep önceki sayfa
        m["a"], m["b"] = m["b"], m["a"]
    bloklar_metin.append(f"{m['kimlik']} | {KITAP_AD[m['kitap']]}\n"
                         f"  1. cümle (PDF s.{m['a']['sayfa_no']}): «{m['a']['metin']}» | Çevresi: {m['a']['cevre']}\n"
                         f"  2. cümle (PDF s.{m['b']['sayfa_no']}): «{m['b']['metin']}» | Çevresi: {m['b']['cevre']}")

tam = TALIMAT.format(n=len(maddeler)) + "\n".join(bloklar_metin) + "\n"
parca = max(1, -(-len(tam.encode("utf-8")) // BOLUM_SINIRI))
# bölüm varsa tam dosya pakete konmaz (yanlışlıkla o yapıştırılmasın); anahtarın yanında durur
(PAKET / "KURUL_tutarlilik.txt").unlink(missing_ok=True)
(PAKET if parca == 1 else CIKTI).joinpath("KURUL_tutarlilik.txt").write_text(tam, encoding="utf-8", newline="\n")
if parca > 1:
    boy = -(-len(bloklar_metin) // parca)
    for p in range(parca):
        dilim = bloklar_metin[p * boy:(p + 1) * boy]
        bas = TALIMAT.format(n=len(dilim)).replace(
            "Aşağıda iki MEB", f"(Bölüm {p + 1}/{parca}: {dilim[0][:4]}–{dilim[-1][:4]}) Aşağıda iki MEB")
        (PAKET / f"KURUL_tutarlilik_bolum{p + 1}.txt").write_text(bas + "\n".join(dilim) + "\n",
                                                                 encoding="utf-8", newline="\n")
for m in maddeler:
    for t in ("a", "b"):
        m[t].pop("_c")
json_yaz(maddeler, CIKTI / "tutarlilik_kurul_anahtar.json")
print(f"Kurula {len(maddeler)} çift: sistem örneklemi {len(orneklem)}, A {len(a_maddeler)} "
      f"(bunların {eslesen_a}'i sistem örnekleminde zaten vardı); "
      f"KURUL_tutarlilik.txt {len(tam.encode('utf-8')) // 1024} KB, {parca} bölüm")
