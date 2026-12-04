"""K52 adım 2: A okuması paketi (ön kayıt testseti/k52_on_kayit.md §3, §4, §6, §8). Sistem çıktısı kilitlendikten
(testseti/bagimsiz7_kilit.txt) sonra, A okumasından önce çalışır.

Üç iş, her biri kitap başına ayrı dosya ve üç okuyucu (ChatGPT, Gemini, DeepSeek), her biri yeni sohbette:
1. Yazım (§3): 15+15 kilitli A sayfası; kitap başına bir PDF (sol üstte kırmızı kod; Fen S01–S15, Sosyal S16–S30) ve
   PDF yüklenemezse yedek düz metin. Talimat testseti/bagimsiz/A_talimat.txt'in aynısı; yalnız sayfa sayısı ve kod
   aralığı dosyaya göre yazılır (ön kayıtta tek dosya değil kitap başına dosya öngörüldüğü için).
2. Tutarlılık (§4): kitabın bütün metni, sayfa işaretli (k53_a_hazirla.py düzeni ve talimatı).
3. Müfredat (§6): sistemin bildirdiği bütün "kavram yok" maddeleri + aynı sayıda kontrol kavramı (sistemin "geçiyor"
   dediği; bildirilen kavramların temalarından, yoksa diğer temalardan; tohum "20261129:mufredat"; bildirilen kavram
   yoksa kitap başına 10), karışık sırada M01…; ayrıca sistemin "tema yok" notları (TM1…). Okuyucu kitabın bütün
   metniyle (2. işteki dosya) karar verir.

Gizli dosyalar (CIKTI, okuyucuya gitmez): A sayfa listesi, sistemin A sayfalarındaki yazım çıktısı, müfredat anahtarı.
Claude kitap metinlerini ve A sayfalarını okumaz; betik yalnız sayıları yazdırır.
"""
import ast
import json
import random
import re
import shutil
import unicodedata
from pathlib import Path

import pymupdf

from k52_ortak import CIKTI, DERS_AD, KITAP_AD, KITAPLAR, PAKET, PROJE, TOHUM, havuz, ortam_kontrol, sistem

ortam_kontrol()

from derskitabi.kayit import bloklari_yukle  # noqa: E402
from derskitabi.kriterler import mufredat  # noqa: E402
from derskitabi.satirlar import grup_metni, satir_gruplari  # noqa: E402

# K53 A talimatı aynen (k53_a_hazirla.py çalıştırılmadan, kaynağından okunur)
_K53 = ast.parse((Path(__file__).parent / "k53_a_hazirla.py").read_text(encoding="utf-8"))
TUTARLILIK_TALIMAT = next(n.value.value for n in _K53.body if isinstance(n, ast.Assign)
                          and getattr(n.targets[0], "id", None) == "A_TALIMAT")

PAKET.mkdir(exist_ok=True)
H = havuz()
bloklar = {k: bloklari_yukle(PROJE / "veri" / f"{k}_bloklar.json") for k in KITAPLAR}

# ---------------------------------------------------------------- 1. yazım: A sayfaları
YAZIM_TALIMAT = (PROJE / "testseti" / "bagimsiz" / "A_talimat.txt").read_text(encoding="utf-8")
assert YAZIM_TALIMAT.count("30 sayfa var") == 1 and YAZIM_TALIMAT.count("(S01, S02 … S30)") == 1 \
    and YAZIM_TALIMAT.count("30 sayfanın") == 1 and YAZIM_TALIMAT.startswith("Ekteki PDF'te Türkçe ders kitaplarından")

sayfa_listesi, gizli, no = [], [], 0
for k in KITAPLAR:
    pdf = pymupdf.open(PROJE / "veri" / f"{k}.pdf")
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

# ---------------------------------------------------------------- 3. müfredat doğrulama listesi
MUFREDAT_TALIMAT = """Ekteki dosya, bir MEB ders kitabının ({ad}, 1. kitap) bütün metnidir. Her sayfa "=== SAYFA n ===" satırıyla başlar; n sayfanın numarasıdır.

Aşağıda 7. sınıf {ders} öğretim programının anahtar kavramlarından bir liste var. Görevin: her kavramın bu kitapta işlenip işlenmediğine kitabın metnine bakarak karar vermek. Bütün kitabı tara; ana metin, kutular, tablolar, görsel altı yazıları ve etkinlikler de dahil.

Her kavram için kararlardan birini seç:
- İŞLENİYOR: kavram kitapta konu olarak anlatılıyor (tanımı, açıklaması ya da üzerine bir bölüm var).
- YALNIZ GEÇİYOR: kavram kitapta geçiyor ama konu olarak anlatılmıyor (yalnız adı anılıyor; ya da yalnız kapak, içindekiler, tema giriş sayfası veya bir soru içinde geçiyor).
- GEÇMİYOR: kavram kitapta hiç geçmiyor.

Kavramın ek almış ya da biraz farklı biçimde (çoğul, tamlama içinde, parantez içindeki kısaltmasıyla) geçmesi de geçmek sayılır. Kitap aynı şeyi başka bir terimle anlatıyorsa kararını ver ve kullanılan terimi "Not" sütununa yaz. Uydurma; emin olmadığın yerde sayfaya tekrar bak.

KAVRAMLAR:
{kavramlar}
{tema_bolumu}
Cevabını yalnız şu tabloyla ver, başka açıklama ekleme; listedeki her kimlik için bir satır yaz:
Kimlik | Karar (İŞLENİYOR / YALNIZ GEÇİYOR / GEÇMİYOR) | Sayfa(lar) (en çok 3) | Not (kısa, gerekirse)
{tema_tablosu}"""

TEMA_BOLUMU = """
TEMALAR: Aşağıdaki temalar aynı programdan. Her biri için karar ver: bu kitap (bu cilt) temayı içeriyor mu?
- EVET: temanın konusu kitapta bir ünite ya da bölüm olarak işleniyor.
- HAYIR: kitapta bu temanın konusu işlenmiyor (başka bir ciltte olabilir).

{temalar}
"""
TEMA_TABLOSU = """
Temalar için ikinci bir tablo yaz; her tema kimliği için bir satır:
Kimlik | Karar (EVET / HAYIR) | Sayfa(lar) (en çok 3) | Not (kısa, gerekirse)
"""

def goster(metin: str) -> str:
    """Okuyucuya gösterilen biçim: bitişik harfler açılır ("ﬂ" → "fl"), program ayrıştırmasında kavrama yapışmış
    sonraki başlık atılır ("elektroskop ÖĞRENCİ PROFİLİ" → "elektroskop"; ürünün gözlenen hatası, anahtarda
    ürünün gördüğü hâli kalır)."""
    metin = re.sub(r"\s+", " ", unicodedata.normalize("NFKC", metin)).strip()
    return re.sub(r"(?:\s+[A-ZÇĞİÖŞÜ]{2,})+$", "", metin)


anahtar = {}
for k in KITAPLAR:
    ozet = sistem(k, "ozet")
    bulunan = mufredat.program_bul(bloklar[k], ozet["kitap"]["sinif"])
    yol, sinif, ciktilar = bulunan
    kavram_sf = mufredat.kavram_sayfalari(sorted({kv for c in ciktilar for kv in c.kavramlar}), bloklar[k])
    tespit = mufredat.kavram_kontrolu(bloklar[k], ciktilar, kavram_sf)
    kilitli = sistem(k, "mufredat_tespitler")
    if [(t.alt_tur, t.metin_parcasi, t.aciklama) for t in tespit] != \
            [(t["alt_tur"], t["metin_parcasi"], t["aciklama"]) for t in kilitli]:
        raise SystemExit(f"DUR: {k} müfredat denetimi kilitli çıktıyı yeniden üretmiyor")
    tema_of = {}
    for c in ciktilar:
        for kv in c.kavramlar:
            tema_of.setdefault(kv, set()).add(c.tema)
    bildirilen = [t["metin_parcasi"] for t in kilitli if t["alt_tur"] == "kavram_yok"]
    tema_notlari = [t for t in kilitli if t["alt_tur"] == "tema_yok"]
    tema_yok_no = {int(t["metin_parcasi"].rsplit(".", 1)[1]) for t in tema_notlari}
    gecen = sorted(kv for kv, sf in kavram_sf.items() if sf)
    if bildirilen:
        temalar = set().union(*(tema_of[kv] for kv in bildirilen))
        aday = [kv for kv in gecen if tema_of[kv] & temalar]
        kontrol_sayisi = len(bildirilen)
    else:
        aday = [kv for kv in gecen if tema_of[kv] - tema_yok_no]
        kontrol_sayisi = 10
    kontrol = sorted(random.Random(f"{TOHUM}:mufredat:{k}").sample(aday, min(kontrol_sayisi, len(aday))))
    maddeler = [{"kavram": kv, "rol": "bildirilen"} for kv in bildirilen] + \
               [{"kavram": kv, "rol": "kontrol", "sistem_sayfalari": kavram_sf[kv]} for kv in kontrol]
    random.Random(f"{TOHUM}:mufredat:{k}:sira").shuffle(maddeler)
    for n, m in enumerate(maddeler, 1):
        m["kimlik"] = f"M{n:02d}"
        m["temalar"] = sorted(tema_of[m["kavram"]])
    temalar_bilgi = []
    for n, t in enumerate(tema_notlari, 1):
        tema_no = int(t["metin_parcasi"].rsplit(".", 1)[1])
        grup = [c for c in ciktilar if c.tema == tema_no]
        kavramlar_t = list(dict.fromkeys(kv for c in grup for kv in c.kavramlar))
        temalar_bilgi.append({"kimlik": f"TM{n}", "on_ek": t["metin_parcasi"], "tema": tema_no,
                              "ciktilar": [c.ad for c in grup], "kavramlar": kavramlar_t})
    kavram_satirlari = "\n".join(f"{m['kimlik']} | {goster(m['kavram'])}" for m in maddeler)
    if temalar_bilgi:
        tema_satirlari = "\n\n".join(
            f"{t['kimlik']} | Öğrenme çıktıları: " + " / ".join(goster(a) for a in t["ciktilar"])
            + f"\n      Anahtar kavramlar: {', '.join(goster(kv) for kv in t['kavramlar'])}" for t in temalar_bilgi)
        tema_bolumu, tema_tablosu = TEMA_BOLUMU.format(temalar=tema_satirlari), TEMA_TABLOSU
    else:
        tema_bolumu, tema_tablosu = "", ""
    (PAKET / f"A_mufredat_talimat_{k}.txt").write_text(
        MUFREDAT_TALIMAT.format(ad=KITAP_AD[k], ders=DERS_AD[k], kavramlar=kavram_satirlari,
                                tema_bolumu=tema_bolumu, tema_tablosu=tema_tablosu),
        encoding="utf-8", newline="\n")
    anahtar[k] = {"program": yol.name, "sinif": sinif, "maddeler": maddeler, "temalar": temalar_bilgi,
                  "kontrol_aday_sayisi": len(aday)}
    print(f"müfredat {k}: program {yol.name} ({sinif}. sınıf), bildirilen {len(bildirilen)}, kontrol {len(kontrol)} "
          f"(aday {len(aday)}), tema notu {len(temalar_bilgi)}")
(CIKTI / "mufredat_anahtar.json").write_text(json.dumps(anahtar, ensure_ascii=False, indent=1), encoding="utf-8")

shutil.copyfile(PROJE / "testseti" / "bagimsiz7_NASIL.md", PAKET / "NASIL.md")
print("Paket:", PAKET)
