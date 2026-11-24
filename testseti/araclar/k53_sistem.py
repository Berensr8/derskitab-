"""K53 adım 1: ürünün tutarlılık kriteri (arayuz/hat.py ile aynı çağrı) üç kitabın bütün sayfalarında.

Ön kayıt: testseti/k53_on_kayit.md, ölçülen kod 1af6d4d. Modeller yerel (Ollama): bge-m3, gemma4:12b-it-qat,
Turkish-Gemma-9b. Hakem cevapları kitap başına önbelleğe yazılır; yarıda kesilirse kaldığı yerden sürer.

Çıktılar veri/bagimsiz5/ altına (git dışı):
  <kitap>_tutarlilik_adaylar.json   : bütün aday çiftler ve her turun kararı (katmanlar buradan çıkar)
  <kitap>_tutarlilik_tespitler.json : ürünün gösterdiği tespitler
  <kitap>_tutarlilik_onbellek.json  : model cevapları
  <kitap>_sure.json                 : süre ve kod sürümü
Kullanım: python testseti/araclar/k53_sistem.py [kitap ...]
"""
import sys
import time

from k53_ortak import CIKTI, KITAPLAR, PROJE, json_oku, json_yaz, ortam_kontrol

bilgi = ortam_kontrol(sert=False)

from derskitabi.kayit import bloklari_yukle, tespitleri_kaydet
from derskitabi.kriterler import tutarlilik


def log(m: str) -> None:
    print(time.strftime("%H:%M:%S"), m, flush=True)


log(f"Kod: {bilgi}")
for kitap in (sys.argv[1:] or KITAPLAR):
    hedef = CIKTI / f"{kitap}_tutarlilik_tespitler.json"
    if hedef.exists():
        log(f"{kitap}: zaten bitmiş, atlandı")
        continue
    t0 = time.time()
    pdf = PROJE / "veri" / f"{kitap}.pdf"
    bloklar = bloklari_yukle(PROJE / "veri" / f"{kitap}_bloklar.json")
    onbellek_yolu = CIKTI / f"{kitap}_tutarlilik_onbellek.json"
    onbellek = json_oku(onbellek_yolu) if onbellek_yolu.exists() else {}
    kayit = []
    try:
        tespitler = tutarlilik.analiz_et(bloklar, kayit=kayit, onbellek=onbellek, ilerleme=lambda m: log("  " + m),
                                         haric=tutarlilik.alinti_haric(bloklar, pdf))
    finally:
        json_yaz(onbellek, onbellek_yolu)
    json_yaz(kayit, CIKTI / f"{kitap}_tutarlilik_adaylar.json")
    tespitleri_kaydet(tespitler, hedef)
    json_yaz({"sure_sn": round(time.time() - t0), "kod": bilgi, "aday": len(kayit), "tespit": len(tespitler)},
             CIKTI / f"{kitap}_sure.json")
    log(f"{kitap}: bitti; {len(kayit)} aday çift, {len(tespitler)} tespit ({round(time.time() - t0)} sn)")
