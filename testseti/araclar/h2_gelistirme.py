"""H2 (tutarlılık iyileştirmesi) geliştirme koşusu: güncel ürün kodu K53'ün üç kitabında; sonuç K53 kurul etiketleriyle
karşılaştırılır. K53 bundan sonra geliştirme verisidir: buradaki sayılar "şişkin"dir, gerçek etki K52'de ölçülür.

K53'ün kilitli çıktıları (veri/bagimsiz5/) değişmez. Model cevapları onların önbelleğinden kopyalanır; yalnız yeni
aday çiftler modele sorulur.

Çıktı: veri/gelistirme_h2/<kitap>_tutarlilik_{adaylar,tespitler,onbellek}.json ve ekrana karşılaştırma.
Kullanım: python testseti/araclar/h2_gelistirme.py [--yalniz-say] [kitap ...]
  --yalniz-say: modele sormadan, var olan çıktıları yeniden sayar.
"""
import shutil
import sys
import time
from collections import Counter

from k53_ortak import CIKTI, KITAP_AD, KITAPLAR, PROJE, _git, json_oku, json_yaz

GEL = PROJE / "veri" / "gelistirme_h2"
argv = [a for a in sys.argv[1:] if not a.startswith("--")]
yalniz_say = "--yalniz-say" in sys.argv
kitaplar = argv or KITAPLAR

from derskitabi.kayit import bloklari_yukle, tespitleri_kaydet
from derskitabi.kriterler import tutarlilik


def log(m: str) -> None:
    print(time.strftime("%H:%M:%S"), m, flush=True)


if not yalniz_say:
    # K53 kilidi (ortam_kontrol) burada uygulanmaz: amaç güncel kodu denemek. Commit ve kirli dosyalar kayda geçer.
    log(f"Kod: {_git('rev-parse', 'HEAD').strip()}; değişmiş: {_git('status', '--porcelain', '--', 'derskitabi').strip() or 'yok'}")
    GEL.mkdir(parents=True, exist_ok=True)
    for kitap in kitaplar:
        onbellek_yolu = GEL / f"{kitap}_tutarlilik_onbellek.json"
        if not onbellek_yolu.exists():
            shutil.copyfile(CIKTI / f"{kitap}_tutarlilik_onbellek.json", onbellek_yolu)
        onbellek = json_oku(onbellek_yolu)
        once = len(onbellek)
        bloklar = bloklari_yukle(PROJE / "veri" / f"{kitap}_bloklar.json")
        kayit, t0 = [], time.time()
        try:
            tespitler = tutarlilik.analiz_et(bloklar, kayit=kayit, onbellek=onbellek, ilerleme=lambda m: log("  " + m),
                                             haric=tutarlilik.alinti_haric(bloklar, PROJE / "veri" / f"{kitap}.pdf"))
        finally:
            json_yaz(onbellek, onbellek_yolu)
        json_yaz(kayit, GEL / f"{kitap}_tutarlilik_adaylar.json")
        tespitleri_kaydet(tespitler, GEL / f"{kitap}_tutarlilik_tespitler.json")
        log(f"{kitap}: {len(kayit)} aday, {len(tespitler)} tespit; modele yeni soru {len(onbellek) - once} "
            f"({round(time.time() - t0)} sn)")

# --- K53 kurul etiketleriyle karşılaştırma ---
sonuc = json_oku(CIKTI / "sonuc.json")["cift_sonuclari"]
etiket = {}
for c in sonuc:
    for x, y in ((c["a"], c["b"]), (c["b"], c["a"])):
        etiket[(c["kitap"], x["sayfa_no"], x["metin"], y["sayfa_no"], y["metin"])] = c["sonuc"]
gercek = [c for c in sonuc if c["sonuc"] == "CELISKI"]

toplam = Counter()
for kitap in kitaplar:
    once = json_oku(CIKTI / f"{kitap}_tutarlilik_adaylar.json")
    sonra = json_oku(GEL / f"{kitap}_tutarlilik_adaylar.json")
    goster = [x for x in sonra if x.get("guven")]
    say = Counter(etiket.get((kitap, x["a"]["sayfa_no"], x["a"]["metin"], x["b"]["sayfa_no"], x["b"]["metin"]),
                             "kurulda yok") for x in goster)
    toplam.update(say)
    print(f"{KITAP_AD[kitap]}: aday {len(once)} → {len(sonra)}; tespit {sum(1 for x in once if x.get('guven'))} → "
          f"{len(goster)} {dict(say)}")
    for x in goster:
        e = etiket.get((kitap, x["a"]["sayfa_no"], x["a"]["metin"], x["b"]["sayfa_no"], x["b"]["metin"]), "kurulda yok")
        print(f"   [{x['guven']}] {e:11} s.{x['a']['sayfa_no']} {x['a']['metin'][:60]} | s.{x['b']['sayfa_no']} "
              f"{x['b']['metin'][:60]}")
    adaydaki = {(x["a"]["sayfa_no"], x["a"]["metin"], x["b"]["sayfa_no"], x["b"]["metin"]) for x in sonra}
    adaydaki |= {(b, bm, a, am) for a, am, b, bm in adaydaki}
    for c in gercek:
        if c["kitap"] == kitap:
            ad = (c["a"]["sayfa_no"], c["a"]["metin"], c["b"]["sayfa_no"], c["b"]["metin"]) in adaydaki
            print(f"   gerçek {c['kimlik']}: {'aday' if ad else 'aday değil'}")
print("Toplam tespit (K53 kurul etiketine göre):", dict(toplam))
