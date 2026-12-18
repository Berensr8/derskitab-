"""K62 müfredat ölçümü: okuyucu paketi. Ön kayıt testseti/k62_on_kayit.md, kilit testseti/k62_kilit.txt.

Sistem çıktısını yeniden üretip kilitle karşılaştırır, doğrulama listesini (K52 §6 kuralı, tohum
"20261213:mufredat:<kitap>") kurar ve öğrencinin yapay zekâlara taşıyacağı dosyaları yazar:
  bagimsiz_degerlendirme8/   talimat, cilt metinleri, NASIL.txt, cevaplar/ (boş cevap dosyaları)
  veri/k62/anahtar.json      gizli: hangi kavram "bildirilen", hangisi "kontrol" (okuyucuya gitmez)
Claude kitap metnini okumaz; metinler betikle dosyaya yazılır.
"""
import hashlib
import json
import random
import re
import subprocess
import sys
import unicodedata
from pathlib import Path

import pymupdf

PROJE = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJE))
sys.stdout.reconfigure(encoding="utf-8")

from derskitabi.kriterler import mufredat  # noqa: E402
from derskitabi.pdf_cikarma import bloklari_cikar  # noqa: E402
from derskitabi.satirlar import grup_metni, satir_gruplari  # noqa: E402

OLCULEN = "00337b0"  # ön kayıt §7 sapma 1
VERI = PROJE / "veri"
CIKTI = VERI / "k62"
PAKET = PROJE / "bagimsiz_degerlendirme8" / "eski_k62_mufredat"  # 18 Aralık: K74 paketi aynı klasöre geldiği için taşındı
KITAPLAR = {"fen6": ("Fen Bilimleri 6", "Fen Bilimleri", 6, ["fenbilimleri6-1", "fenbilimleri6-2"]),
            "sosyal5": ("Sosyal Bilgiler 5", "Sosyal Bilgiler", 5, ["sosyalbilgiler5-1", "sosyalbilgiler5-2"])}
OKUYUCULAR = ["chatgpt", "gemini", "claude"]

if subprocess.run(["git", "diff", OLCULEN, "--stat", "--", "derskitabi"], capture_output=True, text=True,
                  cwd=PROJE).stdout.strip():
    sys.exit(f"DUR: derskitabi/ ölçülen sürümden ({OLCULEN}) farklı.")
kilit = dict(s.split() for s in (PROJE / "testseti" / "k62_kilit.txt").read_text(encoding="utf-8").splitlines()[1:]
             if s.strip())

TALIMAT = """Ekteki dosya, bir MEB ders kitabının ({ad}, {cilt}. kitap / {cilt}. cilt) bütün metnidir. Her sayfa "=== SAYFA n ===" satırıyla başlar; n sayfanın numarasıdır.

Aşağıda {sinif}. sınıf {ders} öğretim programının anahtar kavramlarından bir liste var. Görevin: her kavramın bu kitapta işlenip işlenmediğine kitabın metnine bakarak karar vermek. Bütün metni tara; ana metin, kutular, tablolar, görsel altı yazıları ve etkinlikler de dahil.

Her kavram için kararlardan birini seç:
- İŞLENİYOR: kavram kitapta konu olarak anlatılıyor (tanımı, açıklaması ya da üzerine bir bölüm var).
- YALNIZ GEÇİYOR: kavram kitapta geçiyor ama konu olarak anlatılmıyor (yalnız adı anılıyor; ya da yalnız kapak, içindekiler, tema giriş sayfası veya bir soru içinde geçiyor).
- GEÇMİYOR: kavram bu kitapta hiç geçmiyor.

Kavramın ek almış ya da biraz farklı biçimde (çoğul, tamlama içinde, parantez içindeki kısaltmasıyla) geçmesi de geçmek sayılır. Kitap aynı şeyi başka bir terimle anlatıyorsa kararını ver ve kullanılan terimi "Not" sütununa yaz. Uydurma; emin olmadığın yerde sayfaya tekrar bak.

KAVRAMLAR:
{kavramlar}

Cevabını yalnız şu tabloyla ver, başka açıklama ekleme; listedeki her kimlik için bir satır yaz:
Kimlik | Karar (İŞLENİYOR / YALNIZ GEÇİYOR / GEÇMİYOR) | Sayfa(lar) (en çok 3) | Not (kısa, gerekirse)
"""

CEVAP_BASLIK = "# {ad}, {cilt}. cilt — {okuyucu}. Yapay zekânın verdiği tabloyu bu satırın altına olduğu gibi yapıştır.\n"


def goster(metin: str) -> str:
    """K52 ile aynı: bitişik harfler açılır, kavrama yapışmış sonraki büyük harfli başlık atılır."""
    metin = re.sub(r"\s+", " ", unicodedata.normalize("NFKC", metin)).strip()
    return re.sub(r"(?:\s+[A-ZÇĞİÖŞÜ]{2,})+$", "", metin)


def cilt_metni(bloklar, ilk: int, son: int) -> str:
    """PDF sayfaları ilk..son (birleşik kitapta, 1'den) → cilt içi numarayla "=== SAYFA n ===" metni."""
    parcalar: dict[int, list[str]] = {}
    for grup in satir_gruplari([b for b in bloklar if ilk <= b.sayfa_no <= son]):
        metin, _ = grup_metni(grup)
        if metin.strip():
            parcalar.setdefault(grup[0].sayfa_no - ilk + 1, []).append(metin.strip())
    return "\n\n".join(f"=== SAYFA {s} ===\n" + "\n".join(p) for s, p in sorted(parcalar.items())) + "\n"


(PAKET / "cevaplar").mkdir(parents=True, exist_ok=True)
anahtar = {}
for k, (ad, ders, sinif, dosyalar) in KITAPLAR.items():
    bloklar = bloklari_cikar(VERI / f"{k}.pdf")
    yol, s, ciktilar = mufredat.program_bul(bloklar, sinif)
    kavram_sf = mufredat.kavram_sayfalari(sorted({kv for c in ciktilar for kv in c.kavramlar}), bloklar)
    tespit = mufredat.kavram_kontrolu(bloklar, ciktilar, kavram_sf)
    kilitli_yol = CIKTI / k / "mufredat_tespitler.json"
    if hashlib.sha256(kilitli_yol.read_bytes()).hexdigest() != kilit[k]:
        sys.exit(f"DUR: {k} kilitli çıktı değişmiş.")
    kilitli = json.loads(kilitli_yol.read_text(encoding="utf-8"))
    if [(t.alt_tur, t.metin_parcasi) for t in tespit] != [(t["alt_tur"], t["metin_parcasi"]) for t in kilitli]:
        sys.exit(f"DUR: {k} müfredat denetimi kilitli çıktıyı yeniden üretmiyor.")
    tema_of: dict[str, set[int]] = {}
    for c in ciktilar:
        for kv in c.kavramlar:
            tema_of.setdefault(kv, set()).add(c.tema)
    bildirilen = [t["metin_parcasi"] for t in kilitli if t["alt_tur"] == "kavram_yok"]
    assert not [t for t in kilitli if t["alt_tur"] == "tema_yok"], "tema notu var: ön kayıt §3 tema sorusu eklenmeli"
    gecen = sorted(kv for kv, sf in kavram_sf.items() if sf)
    aday, sayi = gecen, 10  # ön kayıt §7 sapma 2: kitap başına 10 kontrol, bütün temalardan
    kontrol = sorted(random.Random(f"20261213:mufredat:{k}").sample(aday, min(sayi, len(aday))))
    maddeler = [{"kavram": kv, "rol": "bildirilen"} for kv in bildirilen] + \
               [{"kavram": kv, "rol": "kontrol", "sistem_sayfalari": kavram_sf[kv]} for kv in kontrol]
    random.Random(f"20261213:mufredat:{k}:sira").shuffle(maddeler)
    for n, m in enumerate(maddeler, 1):
        m["kimlik"] = f"M{n:02d}"
        m["temalar"] = sorted(tema_of[m["kavram"]])
    kavram_satirlari = "\n".join(f"{m['kimlik']} | {goster(m['kavram'])}" for m in maddeler)

    ilk = 1
    for cilt, dosya in enumerate(dosyalar, 1):
        son = ilk + pymupdf.open(VERI / f"_{dosya}.pdf").page_count - 1
        (PAKET / f"{k}_cilt{cilt}_metin.txt").write_text(cilt_metni(bloklar, ilk, son), encoding="utf-8",
                                                          newline="\n")
        (PAKET / f"{k}_cilt{cilt}_talimat.txt").write_text(
            TALIMAT.format(ad=ad, cilt=cilt, sinif=sinif, ders=ders, kavramlar=kavram_satirlari),
            encoding="utf-8", newline="\n")
        for o in OKUYUCULAR:
            cevap = PAKET / "cevaplar" / f"{k}_cilt{cilt}_{o}.txt"
            if not cevap.exists():  # dolu cevabın üstüne yazma
                cevap.write_text(CEVAP_BASLIK.format(ad=ad, cilt=cilt, okuyucu=o), encoding="utf-8")
        print(f"{k} cilt {cilt}: PDF s.{ilk}–{son}, metin "
              f"{(PAKET / f'{k}_cilt{cilt}_metin.txt').stat().st_size // 1024} KB")
        ilk = son + 1
    anahtar[k] = {"program": yol.name, "sinif": s, "maddeler": maddeler, "kontrol_aday_sayisi": len(aday)}
    print(f"{k}: bildirilen {len(bildirilen)}, kontrol {len(kontrol)} (aday {len(aday)})")

(CIKTI / "anahtar.json").write_text(json.dumps(anahtar, ensure_ascii=False, indent=1), encoding="utf-8")
