"""K53 ölçümü (bilgi tutarsızlığı, gerçek kitaplarda ilk bağımsız ölçüm) için ortak yardımcılar.

Ön kayıt: testseti/k53_on_kayit.md. Ölçüm betikleri başta `ortam_kontrol()` çağırır; PyMuPDF sürümü ve ölçülen
ürün kodu ön kayıttakiyle aynı değilse durur.
"""
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

import pymupdf

PROJE = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(PROJE))
sys.stdout.reconfigure(encoding="utf-8")

BEKLENEN_PYMUPDF = "1.28.2"
OLCULECEK_SURUM = "1af6d4d"  # ölçülen ürün kodu (K51 sonu); derskitabi/ ölçüm boyunca değişmez
TOHUM = 20261125
CIKTI = PROJE / "veri" / "bagimsiz5"
PAKET = PROJE / "bagimsiz_degerlendirme5"
KITAPLAR = ["tarih9", "cografya9", "biyoloji12"]
KITAP_AD = {"tarih9": "Tarih 9", "cografya9": "Coğrafya 9", "biyoloji12": "Biyoloji 12"}
KITAP_KOD = {"tarih9": "TAR", "cografya9": "COG", "biyoloji12": "BIY"}

# Katman başına kitap başına en çok örnek (ön kayıt §3)
T2_SAYISI = 15
T3_SAYISI = 10
T4_SAYISI = 5

_SAYI = re.compile(r"\d+(?:[.,]\d+)*")


def sayilar(metin: str) -> frozenset:
    """Cümledeki sayılar (binlik noktası/ondalık virgülü dahil tek parça)."""
    return frozenset(_SAYI.findall(metin))


def sayi_farkli_mi(a: str, b: str) -> bool:
    """T3 tanımı: iki cümlede de en az bir sayı var ve sayı kümeleri farklı."""
    sa, sb = sayilar(a), sayilar(b)
    return bool(sa) and bool(sb) and sa != sb


def katman(aday: dict) -> str:
    """Bir aday çiftin ön kayıttaki katmanı (T1–T4)."""
    if aday.get("hakem", {}).get("karar") == "celiski":
        return "T1"
    if aday["hizli"] == "celiski":
        return "T2"
    if sayi_farkli_mi(aday["a"]["metin"], aday["b"]["metin"]):
        return "T3"
    return "T4"


def _git(*arg) -> str:
    return subprocess.run(["git", *arg], capture_output=True, text=True, encoding="utf-8", cwd=PROJE).stdout


def sha256_dosya_lf(yol: Path) -> str:
    """Satır sonları LF'ye çevrilmiş içeriğin SHA-256'sı (Windows CRLF yazabildiği için)."""
    return hashlib.sha256(yol.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def ortam_kontrol(sert: bool = True) -> dict:
    """sert=True: çalışma ağacı tamamen temiz olmalı. sert=False: yalnız ürün kodu (derskitabi/) değişmemiş olmalı."""
    if pymupdf.__version__ != BEKLENEN_PYMUPDF:
        sys.exit(f"DUR: PyMuPDF {pymupdf.__version__}; beklenen {BEKLENEN_PYMUPDF}. .venv Python'u kullanın.")
    if _git("diff", OLCULECEK_SURUM, "--stat", "--", "derskitabi").strip():
        sys.exit(f"DUR: derskitabi/ kodu ölçülecek sürümden ({OLCULECEK_SURUM}) farklı.")
    kirli = _git("status", "--porcelain", "--untracked-files=no", *([] if sert else ["--", "derskitabi"])).strip()
    if kirli:
        sys.exit("DUR: çalışma ağacı temiz değil:\n" + kirli)
    return {"commit": _git("rev-parse", "HEAD").strip(), "pymupdf": pymupdf.__version__}


def json_oku(yol: Path):
    return json.loads(yol.read_text(encoding="utf-8"))


def json_yaz(veri, yol: Path) -> None:
    yol.parent.mkdir(parents=True, exist_ok=True)
    yol.write_text(json.dumps(veri, ensure_ascii=False, indent=1, default=list), encoding="utf-8", newline="\n")
