"""K74 adım 2: A okuması paketi (ön kayıt testseti/k74_on_kayit.md §3–5, §8). Sistem çıktısı kilitlendikten
(testseti/bagimsiz8_kilit.txt) sonra, A okumasından önce çalışır.

İki iş, her biri kitap başına ayrı dosya ve üç okuyucu (ChatGPT, Gemini, Claude), her biri yeni sohbette:
1. Yazım (§4): 15+15 kilitli A sayfası; kitap başına bir PDF (sol üstte kırmızı kod; Fen S01–S15, Sosyal S16–S30) ve
   PDF yüklenemezse yedek düz metin. Talimat testseti/bagimsiz/A_talimat.txt'in aynısı; yalnız sayfa sayısı ve kod
   aralığı dosyaya göre yazılır.
2. Tutarlılık (§5): kitabın bütün metni, sayfa işaretli (k53_a_hazirla.py düzeni ve talimatı).
Müfredat bu ölçümde yok (ön kayıt §9).

Gizli dosyalar (CIKTI, okuyucuya gitmez): A sayfa listesi, sistemin A sayfalarındaki yazım çıktısı.
Claude kitap metinlerini ve A sayfalarını okumaz; betik yalnız sayıları yazdırır.
"""
import ast
import json
import shutil
from pathlib import Path

import pymupdf

from k74_ortak import CIKTI, DERS_AD, KITAP_AD, KITAPLAR, PAKET, PROJE, TOHUM, havuz, ortam_kontrol, sistem

ortam_kontrol()

from derskitabi.kayit import bloklari_yukle  # noqa: E402
from derskitabi.satirlar import grup_metni, satir_gruplari  # noqa: E402

# K53 A talimatı aynen (k53_a_hazirla.py çalıştırılmadan, kaynağından okunur)
_K53 = ast.parse((Path(__file__).parent / "k53_a_hazirla.py").read_text(encoding="utf-8"))
TUTARLILIK_TALIMAT = next(n.value.value for n in _K53.body if isinstance(n, ast.Assign)
                          and getattr(n.targets[0], "id", None) == "A_TALIMAT")

PAKET.mkdir(exist_ok=True)
H = havuz()
bloklar = {k: bloklari_yukle(PROJE / "veri" / "bagimsiz8" / f"{k}_bloklar.json") for k in KITAPLAR}

# ---------------------------------------------------------------- 1. yazım: A sayfaları
YAZIM_TALIMAT = (PROJE / "testseti" / "bagimsiz" / "A_talimat.txt").read_text(encoding="utf-8")
assert YAZIM_TALIMAT.count("30 sayfa var") == 1 and YAZIM_TALIMAT.count("(S01, S02 … S30)") == 1 \
    and YAZIM_TALIMAT.count("30 sayfanın") == 1 and YAZIM_TALIMAT.startswith("Ekteki PDF'te Türkçe ders kitaplarından")

sayfa_listesi, gizli, no = [], [], 0
for k in KITAPLAR:
    pdf = pymupdf.open(PROJE / "veri" / "bagimsiz8" / f"{k}.pdf")
    birlesik, metin, kodlar = pymupdf.open(), [], []
    yazim = sistem(k, "yazim_tespitler")
    for s in sorted(H["A"][k]):
        no += 1
        kod = f"S{no:02d}"
        kodlar.append(kod)
        birlesik.insert_pdf(pdf, from_page=s - 1, to_page=s - 1)
        birlesik[-1].insert_text((20, 18), f"{kod}  |  {KITAP_AD[k]}, PDF s.{s}", fontsize=11,
                                 color=(0.64, 0.14, 0.1), fontname="helv")
        metin.append(f"===== {kod} | {KITAP_AD[k]}, PDF s.{s} =====\n" + pdf[s - 1].get_text())
        sayfa_listesi.append({"kod": kod, "kitap": k, "sayfa_no": s})
        gizli.append({"sayfa": kod, "kitap": k, "sayfa_no": s, "sistem": [t for t in yazim if t["sayfa_no"] == s]})
    birlesik.save(PAKET / f"A_yazim_{k}.pdf", garbage=3, deflate=True)
    (PAKET / f"A_yazim_{k}_metin.txt").write_text("\n\n".join(metin), encoding="utf-8", newline="\n")
    talimat = (YAZIM_TALIMAT
               .replace("Ekteki PDF'te Türkçe ders kitaplarından alınmış 30 sayfa",
                        "Ekteki PDF'te bir Türkçe ders kitabından alınmış 15 sayfa")
               .replace("(S01, S02 … S30)", f"({kodlar[0]}, {kodlar[1]} … {kodlar[-1]})")
               .replace("30 sayfanın", "15 sayfanın"))
    (PAKET / f"A_yazim_talimat_{k}.txt").write_text(talimat, encoding="utf-8", newline="\n")
    print(f"yazım {k}: {len(kodlar)} sayfa ({kodlar[0]}–{kodlar[-1]}), "
          f"PDF {(PAKET / f'A_yazim_{k}.pdf').stat().st_size // 2**20} MB")
(CIKTI / "A_sayfa_listesi.json").write_text(json.dumps(sayfa_listesi, ensure_ascii=False, indent=1), encoding="utf-8")
(CIKTI / "A_sistem_gizli.json").write_text(json.dumps(gizli, ensure_ascii=False, indent=1), encoding="utf-8")


# ---------------------------------------------------------------- 2. tutarlılık: kitabın bütün metni
def kitap_metni(bl) -> str:
    sayfa_parcalari: dict[int, list[str]] = {}
    for grup in satir_gruplari(bl):
        metin, _ = grup_metni(grup)
        if metin.strip():
            sayfa_parcalari.setdefault(grup[0].sayfa_no, []).append(metin.strip())
    return "\n\n".join(f"=== SAYFA {s} ===\n" + "\n".join(p) for s, p in sorted(sayfa_parcalari.items())) + "\n"


for k in KITAPLAR:
    yol = PAKET / f"A_metin_{k}.txt"
    yol.write_text(kitap_metni(bloklar[k]), encoding="utf-8", newline="\n")
    (PAKET / f"A_tutarlilik_talimat_{k}.txt").write_text(TUTARLILIK_TALIMAT.format(ad=KITAP_AD[k]),
                                                         encoding="utf-8", newline="\n")
    print(f"metin {k}: {yol.stat().st_size // 1024} KB")

shutil.copyfile(PROJE / "testseti" / "bagimsiz8_NASIL.md", PAKET / "NASIL.md")
print("Paket:", PAKET)
