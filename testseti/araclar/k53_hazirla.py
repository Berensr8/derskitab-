"""K53 adım 2: sistem çıktısından katmanlı örneklem ve kilit (ön kayıt testseti/k53_on_kayit.md §3).

Katmanlar (k53_ortak.katman):
  T1 gösterilen        : gemma4 açıklamalı turda "çelişki" dedi (ürün gösteriyor; güven 1,0 ya da 0,5) — hepsi
  T2 ikinci bakışta elenen : hızlı tur "çelişki", açıklamalı tur değil — kitap başına en çok T2_SAYISI
  T3 hızlı turda elenen, sayıları farklı : kitap başına en çok T3_SAYISI
  T4 hızlı turda elenen, diğer          : kitap başına en çok T4_SAYISI
Rastgelelik: random.Random(f"{TOHUM}:{kitap}:{katman}").sample, aday listesi sabit bir anahtarla sıralandıktan sonra.

Çıktı: veri/bagimsiz5/orneklem.json ve testseti/bagimsiz5_kilit.txt (parmak izleri; commit edilir).
"""
import random
from collections import Counter

from k53_ortak import (CIKTI, KITAP_AD, KITAPLAR, OLCULECEK_SURUM, PROJE, T2_SAYISI, T3_SAYISI, T4_SAYISI, TOHUM,
                       json_oku, json_yaz, katman, ortam_kontrol, sha256_dosya_lf)

bilgi = ortam_kontrol(sert=False)
SINIR = {"T2": T2_SAYISI, "T3": T3_SAYISI, "T4": T4_SAYISI}


def anahtar(x: dict) -> tuple:
    return (x["a"]["sayfa_no"], x["a"]["blok_no"], x["b"]["sayfa_no"], x["b"]["blok_no"], x["a"]["metin"],
            x["b"]["metin"])


def ozet(c: dict) -> dict:
    return {k: c[k] for k in ("metin", "sayfa_no", "blok_no", "basili_sayfa_no", "baglam")}


orneklem, nufus, satirlar = [], {}, []
for kitap in KITAPLAR:
    adaylar = sorted(json_oku(CIKTI / f"{kitap}_tutarlilik_adaylar.json"), key=anahtar)
    gruplar: dict[str, list] = {"T1": [], "T2": [], "T3": [], "T4": []}
    for x in adaylar:
        gruplar[katman(x)].append(x)
    nufus[kitap] = {k: len(v) for k, v in gruplar.items()}
    for k, liste in gruplar.items():
        secilen = liste if k == "T1" or len(liste) <= SINIR[k] else random.Random(f"{TOHUM}:{kitap}:{k}").sample(
            liste, SINIR[k])
        for x in sorted(secilen, key=anahtar):
            orneklem.append({"kitap": kitap, "katman": k, "a": ozet(x["a"]), "b": ozet(x["b"]),
                             "benzerlik": x["benzerlik"], "hizli": x["hizli"],
                             "hakem": x.get("hakem", {}).get("karar"),
                             "ikinci_gorus": x.get("ikinci_gorus", {}).get("karar"), "guven": x.get("guven")})
    satirlar.append(f"| {KITAP_AD[kitap]} | {len(adaylar)} | "
                    + " | ".join(f"{nufus[kitap][k]} → {sum(1 for o in orneklem if o['kitap'] == kitap and o['katman'] == k)}"
                                 for k in ("T1", "T2", "T3", "T4")) + " |")

json_yaz({"nufus": nufus, "orneklem": orneklem}, CIKTI / "orneklem.json")

dosyalar = [CIKTI / f"{k}_tutarlilik_{t}.json" for k in KITAPLAR for t in ("adaylar", "tespitler")]
dosyalar.append(CIKTI / "orneklem.json")
kilit = [
    "# Bağımsız değerlendirme 5 (K53, tutarlılık) — sistem çıktısı kilidi",
    "",
    f"- Ölçülen ürün kodu: `{OLCULECEK_SURUM}`; kilit anındaki commit: `{bilgi['commit'][:7]}`; tohum `{TOHUM}`",
    "- Bu dosya kurul oylamasından önce commit edilir; aşağıdaki dosyalar sonradan değişmez.",
    "",
    "| Kitap | Aday çift | T1 nüfus → örnek | T2 | T3 | T4 |",
    "|---|---:|---|---|---|---|",
    *satirlar,
    "",
    "Parmak izleri (SHA-256, LF):",
    "",
    *[f"- `{d.relative_to(PROJE).as_posix()}`: `{sha256_dosya_lf(d)}`" for d in dosyalar],
    "",
]
(PROJE / "testseti" / "bagimsiz5_kilit.txt").write_text("\n".join(kilit), encoding="utf-8", newline="\n")
print("\n".join(kilit))
print(Counter(o["katman"] for o in orneklem))
