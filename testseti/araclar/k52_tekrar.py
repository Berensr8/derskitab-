"""K52 tekrar denetimi: hat her kitapta farklı bir PYTHONHASHSEED ile ikinci kez koşar; tespit dosyaları ölçülen
koşununkilerle (veri/bagimsiz7/<kitap>/) birebir aynı olmalı. Sebep: ilk koşuda kesme denetimi Zemberek okuma sırasına
bağlıydı (0c8e100 düzeltmesi); bu betik başka sıra bağımlılığı kalmadığını gösterir.

Model önbellekleri kopyalanır (aynı model cevapları); önbellekte olmayan sorular yeniden sorulur, bu yüzden
sayfa okumada modelin geçerli cevap vermediği sayfalar farklı sonuç verebilir; böyle bir fark ayrıca raporlanır.
Çıktı: veri/bagimsiz7/tekrar/<kitap>/ ve ekrana dosya dosya AYNI/FARKLI.
Kullanım: python testseti/araclar/k52_tekrar.py [kitap ...]
"""
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

PROJE = Path(__file__).resolve().parent.parent.parent
sys.stdout.reconfigure(encoding="utf-8")
CIKTI = PROJE / "veri" / "bagimsiz7"
TOHUM = "20261129"
DOSYALAR = ["bloklar.json", "yazim_tespitler.json", "okunabilirlik_tespitler.json", "okunabilirlik_ozet.json",
            "mufredat_tespitler.json", "tutarlilik_adaylar.json", "tutarlilik_tespitler.json"]

for kitap in (sys.argv[1:] or ["fen7", "sosyal7"]):
    asil, tekrar = CIKTI / kitap, CIKTI / "tekrar" / kitap
    if tekrar.exists():
        shutil.rmtree(tekrar)
    tekrar.mkdir(parents=True)
    for ad in ("okunabilirlik_onbellek.json", "tutarlilik_onbellek.json"):
        shutil.copy(asil / ad, tekrar / ad)
    ayar = json.loads((asil / "ayar.json").read_text(encoding="utf-8"))
    ayar["cikti"] = str(tekrar)
    (tekrar / "ayar.json").write_text(json.dumps(ayar, ensure_ascii=False, indent=1), encoding="utf-8")
    with open(tekrar / "gunluk.txt", "w", encoding="utf-8") as gunluk:
        kod = subprocess.run([sys.executable, "-m", "derskitabi.arayuz.hat", str(tekrar)], cwd=PROJE,
                             stdout=gunluk, stderr=subprocess.STDOUT,
                             env={**os.environ, "PYTHONHASHSEED": TOHUM}).returncode
    if kod != 0:
        sys.exit(f"DUR: {kitap} tekrar koşusu hata verdi; {tekrar / 'gunluk.txt'}")
    for ad in DOSYALAR:
        ayni = (asil / ad).read_bytes() == (tekrar / ad).read_bytes()
        print(f"{kitap} {ad}: {'AYNI' if ayni else 'FARKLI'}", flush=True)
