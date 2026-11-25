"""H2 deneyi: açıklamalı turda "önce neyi anlatıyor, aynı şey mi?" sorusu yanlış alarmları azaltır mı, gerçek
çelişkileri korur mu? Yalnız geliştirme verisi kullanılır:

- Yanlış alarm tarafı: K53 kitaplarında (geliştirme verisi) hızlı turun "çelişki" dediği bütün çiftler
  (veri/gelistirme_h2/*_adaylar.json; eski istemin cevapları orada kayıtlı).
- Gerçek çelişki tarafı: K20 setinin 15 geliştirme maddesi (test maddelerine dokunulmaz) ve K53'te kurulun gerçek
  dediği, modelin yakalayabildiği Ç183.

Çıktı: veri/gelistirme_h2/hakem_dene.json ve ekrana karşılaştırma.
Kullanım: python testseti/araclar/h2_hakem_dene.py
"""
import json
import sys

from k53_ortak import CIKTI, KITAPLAR, PROJE, json_oku, json_yaz

from derskitabi import yerel_model
from derskitabi.degerlendirme import celiskileri_uygula, eklenen_mi, set_yukle
from derskitabi.kayit import bloklari_yukle
from derskitabi.kriterler import tutarlilik as T

GEL = PROJE / "veri" / "gelistirme_h2"
# İlk sürüm (evet/hayır "aynı şey mi" kapısı) hakem_dene_kapili.json: model farklı değeri "aynı şey değil"
# sayıp gerçek çelişkileri sildi (K20 B10, B12, B18); kapı kaldırıldı.
CIKTI_YOLU = GEL / "hakem_dene.json"

KONU_ISTEMI = """
Karar vermeden önce her cümlenin tam olarak neyi anlattığını yaz: hangi varlık, kavram ya da olay; hangi koşul, zaman, yer, tür ya da örnek için (ör. "kısa gün bitkileri, gece ışıkla kesilince", "21 Haziran'da Kuzey Yarım Küre", "haritadaki 2. örnek ölçek"). Geçtiği yer bilgisini kullan. Sonra açıklamada şunu değerlendir: iki cümle aynı şey ve aynı koşul hakkında mı? Farklı şeyler, türler, örnekler ya da koşullar hakkındaysa çelişki değildir. Aynı şey hakkında farklı değer (yer, tarih, sayı, ad, özellik) veriyorlarsa çelişkidir."""


def yeni_hakem(model: str, a: str, b: str, baglam: tuple[str, str]) -> dict:
    ozellikler = {"cumle1_neyi_anlatiyor": {"type": "string"}, "cumle2_neyi_anlatiyor": {"type": "string"},
                  "aciklama": {"type": "string"},
                  "karar": {"type": "string", "enum": list(T.KARARLAR)}}
    soru = (f"Cümle 1: {a}\nCümle 1'in geçtiği yer: {baglam[0]}\n\n"
            f"Cümle 2: {b}\nCümle 2'nin geçtiği yer: {baglam[1]}")
    sistem = T.SISTEM + T._BAGLAMLI + KONU_ISTEMI + T._ACIKLAMALI
    j = yerel_model.sohbet(model, sistem, soru, ozellikler, num_predict=600, num_ctx=4096)
    if j is None:
        return {"karar": "?"}
    j["celiski_sayilir"] = j.get("karar") == "celiski"
    return j


def eski_hakem(model, a, b, baglam):
    h = T.ollama_hakem(model, a, b, True, baglam)
    return {**h, "celiski_sayilir": h["karar"] == "celiski"}


def tespit(hakem, a, b, baglam) -> dict:
    """Ürün kuralı: gemma4 çelişki derse tespit; Turkish-Gemma da derse güven 1,0, demezse 0,5."""
    h1 = hakem(T.HAKEM_MODELI, a, b, baglam)
    if not h1["celiski_sayilir"]:
        return {"guven": 0, "hakem": h1}
    h2 = hakem(T.IKINCI_GORUS_MODELI, a, b, baglam)
    return {"guven": 1.0 if h2["celiski_sayilir"] else 0.5, "hakem": h1, "ikinci": h2}


def k20_ciftleri() -> list[dict]:
    ogeler = [o for o in set_yukle() if o["set"] == "gelistirme"]
    ciftler = []
    for kitap in sorted({o["kitap"] for o in ogeler}):
        bl = celiskileri_uygula(bloklari_yukle(PROJE / "veri" / f"{kitap}_bloklar.json"),
                                [o for o in ogeler if o["kitap"] == kitap])
        cu = T.bilgi_cumleleri(bl, T.alinti_haric(bl, PROJE / "veri" / f"{kitap}.pdf"))
        for o in (o for o in ogeler if o["kitap"] == kitap):
            eklenen = next((c for c in cu if eklenen_mi(o, c.metin)), None)
            for k in o["kaynaklar"]:
                kaynak = next((c for c in cu if c.sayfa_no == k["sayfa_no"] and k["parca"] in c.metin), None)
                if eklenen and kaynak:
                    x, y = sorted((kaynak, eklenen), key=lambda c: (c.sayfa_no, c.blok_no))
                    ciftler.append({"kaynak": f"K20/{o['id']}", "a": x.metin, "b": y.metin, "baglam": [x.baglam, y.baglam]})
    return ciftler


def k53_ciftleri() -> list[dict]:
    sonuc = json_oku(CIKTI / "sonuc.json")["cift_sonuclari"]
    etiket = {}
    for c in sonuc:
        etiket[(c["a"]["metin"], c["b"]["metin"])] = etiket[(c["b"]["metin"], c["a"]["metin"])] = c["sonuc"]
    ciftler = []
    for kitap in KITAPLAR:
        for x in json_oku(GEL / f"{kitap}_tutarlilik_adaylar.json"):
            if x["hizli"] == "celiski":
                ciftler.append({"kaynak": f"K53/{kitap}", "a": x["a"]["metin"], "b": x["b"]["metin"],
                                "baglam": [x["a"]["baglam"], x["b"]["baglam"]],
                                "etiket": etiket.get((x["a"]["metin"], x["b"]["metin"]), "kurulda yok"),
                                "eski_guven": x.get("guven", 0)})
    # Ç183: gerçek, model yakalayabiliyor (aday değil; istemin onu koruduğunu görmek için)
    bl = bloklari_yukle(PROJE / "veri" / "biyoloji12_bloklar.json")
    cu = T.bilgi_cumleleri(bl, T.alinti_haric(bl, PROJE / "veri" / "biyoloji12.pdf"))
    a = next(c for c in cu if c.sayfa_no == 153 and c.metin.startswith("Sonuç: Oksin"))
    b = next(c for c in cu if c.sayfa_no == 153 and c.metin.startswith("Taşınmanın yönünü"))
    ciftler.append({"kaynak": "K53/Ç183", "a": a.metin, "b": b.metin, "baglam": [a.baglam, b.baglam],
                    "etiket": "CELISKI", "eski_guven": None})
    return ciftler


sys.stdout.reconfigure(encoding="utf-8")
sonuc = json_oku(CIKTI_YOLU) if CIKTI_YOLU.exists() else {}
for c in k20_ciftleri() + k53_ciftleri():
    anahtar = f"{c['a']}␞{c['b']}"
    if anahtar in sonuc:
        continue
    c["yeni"] = tespit(yeni_hakem, c["a"], c["b"], tuple(c["baglam"]))
    if c["kaynak"].startswith("K20") or c["eski_guven"] is None:
        c["eski"] = tespit(eski_hakem, c["a"], c["b"], tuple(c["baglam"]))
    sonuc[anahtar] = c
    json_yaz(sonuc, CIKTI_YOLU)
    print(c["kaynak"], c.get("etiket", "gerçek"), "eski", c.get("eski", {}).get("guven", c.get("eski_guven")),
          "yeni", c["yeni"]["guven"], c["a"][:50], "|", c["b"][:50], flush=True)

k20 = [c for c in sonuc.values() if c["kaynak"].startswith("K20")]
k53 = [c for c in sonuc.values() if c["kaynak"].startswith("K53/") and "Ç183" not in c["kaynak"]]
print("K20 geliştirme çiftleri (gerçek):", len(k20), "eski tespit", sum(c["eski"]["guven"] > 0 for c in k20),
      "yeni tespit", sum(c["yeni"]["guven"] > 0 for c in k20))
print("  madde bazında: eski", len({c["kaynak"] for c in k20 if c["eski"]["guven"] > 0}),
      "yeni", len({c["kaynak"] for c in k20 if c["yeni"]["guven"] > 0}), "/", len({c["kaynak"] for c in k20}))
print("K53 hızlı-çelişki çiftleri:", len(k53), "eski tespit", sum(c["eski_guven"] > 0 for c in k53),
      "yeni tespit", sum(c["yeni"]["guven"] > 0 for c in k53),
      "(yeni 1,0:", sum(c["yeni"]["guven"] == 1.0 for c in k53), ")")
print("Ç183:", [(c["eski"]["guven"], c["yeni"]["guven"]) for c in sonuc.values() if "Ç183" in c["kaynak"]])
for c in k53:
    if c["yeni"]["guven"] > 0:
        print("  yeni tespit:", c["etiket"], c["a"][:60], "|", c["b"][:60])
