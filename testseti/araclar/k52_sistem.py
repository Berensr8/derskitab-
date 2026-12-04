"""K52 adım 1: ürünün inceleme hattı (arayuz/hat.py, arayüzün çalıştırdığının aynısı) iki yeni kitabın bütün
sayfalarında, dört kriterle (ön kayıt testseti/k52_on_kayit.md).

Ayar: dört kriter, yazım hakemi açık, sayfa okuma AÇIK. Ürün varsayılanı sayfa okuma kapalıdır; sayfa okuma mevcut
tespitleri değiştirmediği için (K48 süzgeç 4) varsayılan hâl, `alt_tur == "sayfa_okuma"` tespitleri çıkarılarak
birebir elde edilir. Hat yarıda kesilirse yeniden çalıştırılır: model cevapları önbelleklerden okunur.

Çıktılar veri/bagimsiz7/<kitap>/ altına (git dışı): hattın bütün dosyaları (bloklar.json, yazim_tespitler.json,
tutarlilik_adaylar.json, tutarlilik_tespitler.json, okunabilirlik_*.json, mufredat_tespitler.json, ozet.json,
notlu PDF, Excel) ve gunluk.txt, sure.json.
Kullanım: python testseti/araclar/k52_sistem.py [kitap ...]
"""
import hashlib
import json
import subprocess
import sys
import time
from pathlib import Path

import pymupdf

PROJE = Path(__file__).resolve().parent.parent.parent
sys.stdout.reconfigure(encoding="utf-8")
OLCULECEK_SURUM = "0c8e100"  # K52 ön kaydı (6aa51e8) + izin verilen K58 okunabilirlik değişikliği (a16f199)
# + sapmalar (bagimsiz7_kilit.txt): inceleme sayfası çökme düzeltmesi (7da8010) ve kesme denetiminin Zemberek okuma
# sırasına bağlılığının giderilmesi (0c8e100). İlk koşuların çıktıları veri/bagimsiz7/eski/ altında.
BEKLENEN_PYMUPDF = "1.28.2"
CIKTI = PROJE / "veri" / "bagimsiz7"
KITAPLAR = {"fen7": "Fen Bilimleri 7", "sosyal7": "Sosyal Bilgiler 7"}
BLOK_SHA16 = {"fen7": "ea5a7dac6bfb2522", "sosyal7": "b242317832ffa710"}  # ön kayıt §1


def _git(*arg) -> str:
    return subprocess.run(["git", *arg], capture_output=True, text=True, encoding="utf-8", cwd=PROJE).stdout


def sha_lf(yol: Path) -> str:
    return hashlib.sha256(yol.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


if pymupdf.__version__ != BEKLENEN_PYMUPDF:
    sys.exit(f"DUR: PyMuPDF {pymupdf.__version__}; beklenen {BEKLENEN_PYMUPDF}")
if _git("diff", OLCULECEK_SURUM, "--stat", "--", "derskitabi").strip() or \
        _git("status", "--porcelain", "--", "derskitabi").strip():
    sys.exit(f"DUR: derskitabi/ kodu ölçülecek sürümden ({OLCULECEK_SURUM}) farklı")


def log(m: str) -> None:
    print(time.strftime("%H:%M:%S"), m, flush=True)


log(f"Kod: {_git('rev-parse', 'HEAD').strip()} (ölçülen {OLCULECEK_SURUM})")
for kitap in (sys.argv[1:] or KITAPLAR):
    klasor = CIKTI / kitap
    if (klasor / "ozet.json").exists():
        log(f"{kitap}: zaten bitmiş, atlandı")
        continue
    klasor.mkdir(parents=True, exist_ok=True)
    ayar = {"pdf": str(PROJE / "veri" / f"{kitap}.pdf"), "kitap_adi": KITAPLAR[kitap],
            "kriterler": ["yazim", "okunabilirlik", "mufredat", "tutarlilik"], "sayfalar": None, "sayfa_metni": None,
            "sinif": None, "yazim_hakemi": True, "sayfa_okuma": True, "cikti": str(klasor)}
    (klasor / "ayar.json").write_text(json.dumps(ayar, ensure_ascii=False, indent=1), encoding="utf-8")
    t0 = time.time()
    log(f"{kitap}: hat başladı")
    with open(klasor / "gunluk.txt", "a", encoding="utf-8") as gunluk:
        kod = subprocess.run([sys.executable, "-m", "derskitabi.arayuz.hat", str(klasor)], cwd=PROJE,
                             stdout=gunluk, stderr=subprocess.STDOUT).returncode
    sure = round(time.time() - t0)
    if kod != 0 or not (klasor / "ozet.json").exists():
        sys.exit(f"DUR: {kitap} hattı hata verdi (çıkış {kod}); {klasor / 'gunluk.txt'}'e bakın, yeniden çalıştırın.")
    # Hat PDF'i yeniden okur: blokların ön kayıttaki bloklar dosyasıyla aynı olduğu içerikten denetlenir
    sys.path.insert(0, str(PROJE))
    from derskitabi.kayit import bloklari_yukle
    ayni = ([b.__dict__ for b in bloklari_yukle(klasor / "bloklar.json")]
            == [b.__dict__ for b in bloklari_yukle(PROJE / "veri" / f"{kitap}_bloklar.json")])
    on_kayit_sha = sha_lf(PROJE / "veri" / f"{kitap}_bloklar.json")[:16] == BLOK_SHA16[kitap]
    (klasor / "sure.json").write_text(json.dumps(
        {"sure_sn": sure, "kod": _git("rev-parse", "HEAD").strip(), "pymupdf": pymupdf.__version__,
         "bloklar_on_kayitla_ayni": ayni and on_kayit_sha}, ensure_ascii=False, indent=1), encoding="utf-8")
    log(f"{kitap}: bitti ({sure} sn); bloklar ön kayıtla {'aynı' if ayni and on_kayit_sha else 'FARKLI'}")
