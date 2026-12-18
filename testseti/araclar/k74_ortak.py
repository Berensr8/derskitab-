"""K74 ölçümü (son bağımsız ölçüm, dört kriter) için ortak yardımcılar. Ön kayıt: testseti/k74_on_kayit.md.

Ölçüm betikleri başta `ortam_kontrol()` çağırır; PyMuPDF sürümü, ölçülen ürün kodu (bagimsiz8_kilit.txt) ve kilitli
havuz aynı değilse durur.
"""
import hashlib
import json
import subprocess
import sys
from pathlib import Path

import pymupdf

PROJE = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(PROJE))
sys.stdout.reconfigure(encoding="utf-8")

BEKLENEN_PYMUPDF = "1.28.2"
OLCULECEK_SURUM = "dbee2b8"  # testseti/bagimsiz8_kilit.txt (9c5d22c + sapma 1: sade açıklama düzeltmesi)
TOHUM = 20261219
HAVUZ_SHA256 = "bfd7d652fa2fb7e84b925048af8867f2e3cf948396ce25b0ee9a8ad92c9ae9db"
CIKTI = PROJE / "veri" / "bagimsiz8"  # git dışı: sistem çıktıları, anahtarlar
PAKET = PROJE / "bagimsiz_degerlendirme8"  # git dışı: öğrencinin modellere taşıyacağı dosyalar
KITAPLAR = ["fen6c1", "sosyal5c1"]
KITAP_AD = {"fen6c1": "Fen Bilimleri 6", "sosyal5c1": "Sosyal Bilgiler 5"}
DERS_AD = {"fen6c1": "Fen Bilimleri", "sosyal5c1": "Sosyal Bilgiler"}


def _git(*arg) -> str:
    return subprocess.run(["git", *arg], capture_output=True, text=True, encoding="utf-8", cwd=PROJE).stdout


def sha256_dosya_lf(yol: Path) -> str:
    """Satır sonları LF'ye çevrilmiş içeriğin SHA-256'sı (Windows CRLF yazabildiği için)."""
    return hashlib.sha256(yol.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def json_oku(yol: Path):
    return json.loads(yol.read_text(encoding="utf-8"))


def ortam_kontrol() -> dict:
    """Yalnız ürün kodu (derskitabi/) ölçülen sürümle aynı olmalı; testseti/ değişebilir."""
    if OLCULECEK_SURUM == "KILIT":
        sys.exit("DUR: ölçülen sürüm henüz kilitlenmedi (bagimsiz8_kilit.txt).")
    if pymupdf.__version__ != BEKLENEN_PYMUPDF:
        sys.exit(f"DUR: PyMuPDF {pymupdf.__version__}; beklenen {BEKLENEN_PYMUPDF}. .venv Python'u kullanın.")
    if _git("diff", OLCULECEK_SURUM, "--stat", "--", "derskitabi").strip() or \
            _git("status", "--porcelain", "--untracked-files=no", "--", "derskitabi").strip():
        sys.exit(f"DUR: derskitabi/ kodu ölçülen sürümden ({OLCULECEK_SURUM}) farklı.")
    if sha256_dosya_lf(CIKTI / "havuz.json") != HAVUZ_SHA256:
        sys.exit("DUR: veri/bagimsiz8/havuz.json kilitli hâlinden farklı.")
    return {"commit": _git("rev-parse", "HEAD").strip(), "pymupdf": pymupdf.__version__}


def havuz() -> dict:
    return json_oku(CIKTI / "havuz.json")


def sistem(kitap: str, ad: str) -> list | dict:
    """Ölçülen koşunun çıktısı: sistem("fen6c1", "yazim_tespitler")."""
    return json_oku(CIKTI / kitap / f"{ad}.json")
