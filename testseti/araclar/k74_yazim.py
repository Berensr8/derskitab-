"""K74 yazım (ön kayıt testseti/k74_on_kayit.md §4): B örneklemi + A maddelerinin birleştirilmesi + kurul dosyası.
K49 düzeni (k49_hazirla.py, k49_kurul.py); kurul talimatı K45/K49'unkiyle aynı.

B (isabet; A dışındaki sayfalar, gösterilen = güven ≥ 0,5, benzersiz (sayfa, blok, parça, alt tür)):
  B1 ürün varsayılanı (sayfa okuma dışı): 80'den fazlaysa rastgele 80 (tohum 20261219)
  B2 sayfa okuma: 60'tan fazlaysa rastgele 60 (tohum "20261219:sayfa_okuma")
  B3 kurallar: B1'e girmemiş, morfoloji ve sayfa okuma dışı; alt tür başına en çok 10 (tohum "20261219:<alt_tur>")

A (bulma; K49'da elle yapılan birleştirme burada MEKANİK kurallarla yapılır, Claude karar vermez):
  1. Satır: ilk hücresi bir sayfa kodu (S01…S30) olan tablo satırı; kopyalamada bölünmüş satırlar (ör. kaynak
     bağlantısı yüzünden) bir sonraki kodlu satıra kadar birleştirilir. Okuyucular ChatGPT, Gemini, Claude.
  2. Kod o kitabın A sayfası değilse → dayanaksız ("A sayfası değil").
  3. Önerilen yazım kitaptakiyle aynıysa (yalnız boşluk farkı yok sayılır; tırnak biçimi farkı bir hata iddiası
     olabilir) → dayanaksız ("öneri aynı").
  4. Kitaptaki yazım o sayfanın PDF metninde (satır sonu tireleri kaldırılmış) aranır (boşluklar ve kesme/tırnak
     biçimleri eşitlenir; bulunamazsa baştaki ve sondaki tırnak/noktalama atılarak bir kez daha); yine yoksa →
     dayanaksız ("sayfa metninde yok").
  5. Aynı sayfada metindeki yeri örtüşen satırlar tek madde olur (yer: örtüşenlerin birleşimi).
  6. Basılı sayfa (K41-ek, K50): maddenin sözcükleri sayfanın glif metninde yoksa "metin katmanı farkı": kurula gitmez.

Çıktı: veri/bagimsiz8/yazim_B_anahtar.json, yazim_B_nufus.json, yazim_A_birlesik.json, yazim_kurul_anahtar.json;
bagimsiz_degerlendirme8/KURUL_yazim.txt (+ gerekirse bölümler). Ekrana yalnız sayılar yazılır.
"""
import random
import re
import unicodedata
from pathlib import Path

import pymupdf

from k42_katman import katman_farki, sayfa_glif_metni
from k74_ortak import CIKTI, KITAP_AD, KITAPLAR, PAKET, PROJE, TOHUM, havuz, json_oku, ortam_kontrol, sistem
from k53_ortak import json_yaz

ortam_kontrol()
H = havuz()
SO = "sayfa_okuma"
B1_SAYISI, B2_SAYISI, KURAL_BASINA = 80, 60, 10
PARCA_SINIRI = 78 * 1024
OKUYUCULAR = {"chatgpt": ("gpt",), "gemini": ("gemini",), "claude": ("claude",)}

pdfler = {k: pymupdf.open(PROJE / "veri" / "bagimsiz8" / f"{k}.pdf") for k in KITAPLAR}
bloklar = {k: {(b["sayfa_no"], b["blok_no"]): b for b in json_oku(PROJE / "veri" / "bagimsiz8" / f"{k}_bloklar.json")}
           for k in KITAPLAR}
_glif: dict[tuple, str] = {}


def glif(k: str, s: int) -> str:
    if (k, s) not in _glif:
        _glif[(k, s)] = sayfa_glif_metni(pdfler[k][s - 1])
    return _glif[(k, s)]


# ---------------------------------------------------------------- 1. B örneklemi
def anahtar(t: dict) -> tuple:
    return (t["sayfa_no"], t["blok_no"], t["metin_parcasi"], t["alt_tur"])


def sira(ka) -> tuple:
    k, a = ka
    return (k, a[0], a[1], a[2] or "", a[3] or "")


nesne: dict[tuple, dict] = {}
for k in KITAPLAR:
    b_sf = set(H["B_havuz"][k])
    for t in sistem(k, "yazim_tespitler"):
        if t["guven_skoru"] >= 0.5 and t["sayfa_no"] in b_sf and t["metin_parcasi"]:
            nesne.setdefault((k, anahtar(t)), t)
n1 = sorted((ka for ka in nesne if ka[1][3] != SO), key=sira)
n2 = sorted((ka for ka in nesne if ka[1][3] == SO), key=sira)


def ornekle(aday: list, n: int, tohum) -> list:
    return sorted(random.Random(tohum).sample(aday, n), key=sira) if len(aday) > n else list(aday)


b1 = ornekle(n1, B1_SAYISI, TOHUM)
b2 = ornekle(n2, B2_SAYISI, f"{TOHUM}:{SO}")
secilen: dict[tuple, list[str]] = {}
for ka in b1:
    secilen.setdefault(ka, []).append("B1")
for ka in b2:
    secilen.setdefault(ka, []).append("B2")
kural_ozet = {}
for alt in sorted({ka[1][3] for ka in n1} - {"morfoloji"}):
    havuzda = [ka for ka in n1 if ka[1][3] == alt]
    aday = [ka for ka in havuzda if ka not in b1]
    ornek = ornekle(aday, KURAL_BASINA, f"{TOHUM}:{alt}")
    kural_ozet[alt] = {"havuzda": len(havuzda), "B1_icinde": len(havuzda) - len(aday), "B3_eklenen": len(ornek)}
    for ka in ornek:
        secilen.setdefault(ka, []).append(f"B3:{alt}")

B = []
for (k, a), katmanlar in secilen.items():
    t = nesne[(k, a)]
    m = " ".join(bloklar[k].get((t["sayfa_no"], t["blok_no"]), {"metin": ""})["metin"].split())
    p = " ".join(t["metin_parcasi"].split())
    i = m.find(p)
    bas, son = (max(0, i - 110), min(len(m), i + len(p) + 110)) if i >= 0 else (0, 240)
    B.append({"kitap": k, "sayfa_no": t["sayfa_no"], "basili": t["basili_sayfa_no"], "blok_no": t["blok_no"],
              "parca": t["metin_parcasi"],
              "baglam": ("…" if bas else "") + m[bas:son] + ("…" if son < len(m) else ""),
              "katman": katmanlar, "katman_farki": katman_farki(glif(k, t["sayfa_no"]), t["metin_parcasi"]),
              "gizli": {"alt_tur": t["alt_tur"], "aciklama": t["aciklama"], "guven": t["guven_skoru"]}})
B.sort(key=lambda x: (x["kitap"], x["sayfa_no"], x["blok_no"], x["parca"], x["gizli"]["alt_tur"] or ""))
for n, x in enumerate(B, 1):
    x["no"] = f"B{n:03d}"
json_yaz(B, CIKTI / "yazim_B_anahtar.json")
json_yaz({"N1": len(n1), "N2": len(n2), "N1_kitap": {k: sum(ka[0] == k for ka in n1) for k in KITAPLAR},
          "N2_kitap": {k: sum(ka[0] == k for ka in n2) for k in KITAPLAR}, "kurallar": kural_ozet},
         CIKTI / "yazim_B_nufus.json")
print(f"B havuzu gösterilen: varsayılan N1={len(n1)}, sayfa okuma N2={len(n2)}; B1 {len(b1)}, B2 {len(b2)}, "
      f"B3 {sum(v['B3_eklenen'] for v in kural_ozet.values())}; benzersiz B {len(B)}, "
      f"katman farkı {sum(bool(x['katman_farki']) for x in B)}")

# ---------------------------------------------------------------- 2. A maddeleri (mekanik)
SAYFALAR = {x["kod"]: x for x in json_oku(CIKTI / "A_sayfa_listesi.json")}
KOD = re.compile(r"^\s*\|?\s*S\s*0?(\d{1,2})\b")


def n(s: str) -> str:
    """Karşılaştırma biçimi; harf sayısını değiştirmez (dizinler asıl metinle aynı kalır)."""
    return s.replace("’", "'").replace("‘", "'").replace("`", "'").replace("“", '"').replace("”", '"')


def tek(s: str) -> str:
    return " ".join(n(s).split())


def sayfa_metni(kod: str) -> str:
    """Sayfanın PDF metni, boşluklar tekleştirilmiş ve satır sonu tireleri kaldırılmış ("Kongresi- ni" → "Kongresini";
    tire harften sonra ve küçük harften önceyse)."""
    x = SAYFALAR[kod]
    metin = " ".join(pdfler[x["kitap"]][x["sayfa_no"] - 1].get_text().split())
    return re.sub(r"(?<=[^\W\d_])- (?=[a-zçğıöşüâîû])", "", metin)


def dosya(kitap: str, okuyucu: str) -> Path | None:
    adaylar = [p for p in (PAKET / "cevaplar").glob("*.txt")  # NASIL: cevaplar/A_yazim_<kitap>_<okuyucu>.txt
               if re.fullmatch(rf"a_yazim_{kitap}_({'|'.join(OKUYUCULAR[okuyucu])})", unicodedata.normalize("NFC", p.stem).lower())]
    return adaylar[0] if len(adaylar) == 1 else None


def satirlar(yol: Path) -> list[list[str]]:
    sonuc, simdiki = [], None
    for satir in yol.read_text(encoding="utf-8").splitlines():
        if set(satir.strip()) <= set("|-: \t"):
            continue
        if KOD.match(satir):
            if simdiki:
                sonuc.append(simdiki)
            simdiki = satir
        elif simdiki is not None:
            simdiki += " " + satir  # bölünmüş satırın devamı
    if simdiki:
        sonuc.append(simdiki)
    return [[h.strip() for h in re.split(r"\t|\|", s.strip().strip("|"))] for s in sonuc]


def bul(metin: str, aranan: str) -> tuple[int, int] | None:
    tm = n(metin)
    for a in (tek(aranan), tek(aranan).strip("\"'«»()[].,;:!? ")):
        if len(a) >= 2 and (j := tm.find(a)) >= 0:
            return j, j + len(a)
    return None


ham, dayanaksiz, sayac = [], [], {}
for kitap in KITAPLAR:
    kodlar = {kod for kod, x in SAYFALAR.items() if x["kitap"] == kitap}
    for okuyucu in OKUYUCULAR:
        yol = dosya(kitap, okuyucu)
        if yol is None:
            raise SystemExit(f"DUR: {kitap}/{okuyucu} yazım cevabı yok (beklenen ad: cevaplar/A_yazim_{kitap}_<gpt|gemini|claude>.txt)")
        satir_listesi = satirlar(yol)
        sayac[f"{kitap}/{okuyucu}"] = len(satir_listesi)
        for no, h in enumerate(satir_listesi, 1):
            kod = f"S{int(KOD.match(h[0]).group(1)):02d}"
            r = {"kitap": kitap, "okuyucu": okuyucu, "satir": no, "kod": kod,
                 "kitaptaki": h[1] if len(h) > 1 else "", "onerilen": h[2] if len(h) > 2 else "",
                 "tur": h[3] if len(h) > 3 else "", "alinti": h[4] if len(h) > 4 else "",
                 "emin": h[5] if len(h) > 5 else ""}
            if kod not in kodlar:
                dayanaksiz.append({**r, "sebep": "A sayfası değil"})
            elif not r["kitaptaki"] or " ".join(r["kitaptaki"].split()) == " ".join(r["onerilen"].split()):
                dayanaksiz.append({**r, "sebep": "öneri aynı"})
            elif (yer := bul(sayfa_metni(kod), r["kitaptaki"])) is None:
                dayanaksiz.append({**r, "sebep": "sayfa metninde yok"})
            else:
                ham.append({**r, "yer": yer})

A = []
for r in sorted(ham, key=lambda r: (r["kod"], r["yer"])):
    m = next((m for m in A if m["kod"] == r["kod"] and r["yer"][0] < m["yer"][1] and m["yer"][0] < r["yer"][1]), None)
    if m:
        m["yer"] = (min(m["yer"][0], r["yer"][0]), max(m["yer"][1], r["yer"][1]))
        m["kaynaklar"].append({k: r[k] for k in ("okuyucu", "satir", "kitaptaki", "onerilen", "tur", "alinti", "emin")})
    else:
        A.append({"kod": r["kod"], "kitap": r["kitap"], "yer": r["yer"],
                  "kaynaklar": [{k: r[k] for k in ("okuyucu", "satir", "kitaptaki", "onerilen", "tur", "alinti", "emin")}]})
for i, m in enumerate(A, 1):
    metin = sayfa_metni(m["kod"])
    j, s = m["yer"]
    m["no"] = f"A{i:03d}"
    m["sayfa_no"] = SAYFALAR[m["kod"]]["sayfa_no"]
    m["ara"] = metin[j:s]
    m["baglam"] = ("…" if j > 90 else "") + metin[max(0, j - 90):s + 90] + ("…" if s + 90 < len(metin) else "")
    m["katman_farki"] = katman_farki(glif(m["kitap"], m["sayfa_no"]), m["ara"])
json_yaz({"sayac": sayac, "maddeler": A, "dayanaksiz": dayanaksiz}, CIKTI / "yazim_A_birlesik.json")
print("A satırları:", sayac)
kitap_say = ", ".join(f"{k} {sum(m['kitap'] == k for m in A)}" for k in KITAPLAR)
print(f"A: {len(ham)} satır yerleşti → {len(A)} madde ({kitap_say}); dayanaksız {len(dayanaksiz)} "
      f"{ {s: sum(d['sebep'] == s for d in dayanaksiz) for s in ('A sayfası değil', 'öneri aynı', 'sayfa metninde yok')} }; "
      f"katman farkı {sum(bool(m['katman_farki']) for m in A)}")

# ---------------------------------------------------------------- 3. kurul dosyası (K45/K49 talimatı)
maddeler, katman_haric = [], []
for x in A:
    if x["katman_farki"]:
        katman_haric.append(x["no"])
        continue
    maddeler.append({"kaynak_no": x["no"], "kitap": x["kitap"], "sayfa_no": x["sayfa_no"], "yazim": x["ara"],
                     "baglam": x["baglam"]})
for x in B:
    if x["katman_farki"]:
        katman_haric.append(x["no"])
        continue
    maddeler.append({"kaynak_no": x["no"], "kitap": x["kitap"], "sayfa_no": x["sayfa_no"], "yazim": x["parca"],
                     "baglam": x["baglam"]})
random.Random(f"{TOHUM}:yazim:kurul").shuffle(maddeler)
for i, m in enumerate(maddeler, 1):
    m["kimlik"] = f"K{i:03d}"
json_yaz({"maddeler": maddeler, "katman_haric": katman_haric}, CIKTI / "yazim_kurul_anahtar.json")

TALIMAT = """Aşağıda Türkçe ders kitaplarından (MEB) alınmış {n} aday var. Her aday, kitapta yazım ya da noktalama hatası olabilecek bir yer. Bazıları gerçekten hata, bazıları değil. Görevin her biri için karar vermek. Ölçü: TDK Yazım Kılavuzu (güncel) ve Güncel Türkçe Sözlük.

Her satırda: kimlik, kitap ve sayfa, kitaptaki yazım (« » içinde; birden çok kelime verilmişse hepsi aynı sayfada ve aynı türden) ve metindeki çevresi.

KARAR SEÇENEKLERİ (yalnız birini yaz):
- HATA: Kitapta gerçekten yanlış yazılmış ya da noktalanmış.
- HATA DEĞİL: Doğru yazım (terim, özel ad, yabancı kelime, kısaltma, birim, formül dahil) ya da TDK'ya göre kabul edilebilir bir tercih.
- HATA DEĞİL (alıntı): Şiir, eski metin, halk ağzı ya da imzalı bir yazarın metni içinde; yazım, yazarın ya da dönemin özgün yazımı. MEB kuralı: bu farklar hata sayılmaz ve düzeltilmez.
- HATA DEĞİL (PDF): Metin PDF'ten çıkarılırken bozulmuş gibi görünüyor (harf kayması, özel işaret, satır sonunda bölünmüş kelime); basılı kitapta büyük ihtimalle sorun yok.
- EMİN DEĞİLİM: Bağlam yetmiyor ya da kural gerçekten tartışmalı.

ÖNEMLİ KURAL: Alıntı içinde olsa bile DİZGİ KAZASI hatadır: yanlış harf ya da rakam dizilmesi (O harfi yerine 0, küçük l yerine büyük I gibi), ters tırnak, kelime içine yanlışlıkla girmiş harf. Bunlara HATA de. Alıntıda yalnız yazarın/dönemin bilinçli yazım farkları (düzeltme işareti, eski kelime biçimi, eski kesme kullanımı vb.) HATA DEĞİL (alıntı) sayılır.

Diğer kurallar:
- Yalnız « » içindeki yazımı değerlendir; çevredeki başka şeyleri düzeltme.
- Birden çok kelime verilen satırda: kelimelerin çoğuna göre tek karar ver; ayrı düşünenleri gerekçede yaz.
- Tahmin etme; emin değilsen EMİN DEĞİLİM yaz. Bütün adaylar hata ya da hepsi hata değil olmak zorunda değil.

Cevabını yalnız şu tabloyla ver ({n} satır, sırayı bozma), başka açıklama ekleme. Cevap yarıda kesilirse kaldığın yerden devam edeceğim:
Kimlik | Karar | Alıntı içinde mi? (EVET/HAYIR/BİLİNMİYOR) | Doğrusu (yalnız HATA ise) | Gerekçe (tek kısa cümle)

ADAYLAR:
"""
satir_listesi = [f"{m['kimlik']} | {KITAP_AD[m['kitap']]}, PDF s.{m['sayfa_no']} | Kitaptaki: «{m['yazim']}» | "
                 f"Çevresi: {m['baglam']}" for m in maddeler]
tam = TALIMAT.format(n=len(satir_listesi)) + "\n".join(satir_listesi) + "\n"
(PAKET / "KURUL_yazim.txt").write_text(tam, encoding="utf-8", newline="\n")
parca = max(1, -(-len(tam.encode("utf-8")) // PARCA_SINIRI))
if parca > 1:
    boy = -(-len(satir_listesi) // parca)
    for p in range(parca):
        dilim = satir_listesi[p * boy:(p + 1) * boy]
        bas = TALIMAT.format(n=len(dilim)).replace(
            "Aşağıda Türkçe", f"(Bölüm {p + 1}/{parca}: {dilim[0][:4]}–{dilim[-1][:4]}) Aşağıda Türkçe")
        (PAKET / f"KURUL_yazim_bolum{p + 1}.txt").write_text(bas + "\n".join(dilim) + "\n", encoding="utf-8",
                                                            newline="\n")
print(f"Kurula {len(maddeler)} aday (katman farkıyla dışarıda {len(katman_haric)}); "
      f"KURUL_yazim.txt {len(tam.encode('utf-8')) // 1024} KB, {parca} bölüm")
