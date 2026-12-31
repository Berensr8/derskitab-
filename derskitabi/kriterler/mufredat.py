"""Müfredat uyumu (Faz 3, K31): kitabın MEB öğretim programındaki öğrenme çıktılarını karşılayıp karşılamadığı.

Girdi : kitabın blokları + Türkiye Yüzyılı Maarif Modeli öğretim programı (PDF, tymm.meb.gov.tr)
Çıktı : her öğrenme çıktısı için kapsam kararı ve kitaptaki sayfalar; karşılanmayan çıktılar ve kitapta
        geçmeyen anahtar kavramlar tespit olarak (kriter="mufredat")

İki parça:
  1. Anahtar kavram kontrolü (kural tabanlı): programın her çıktı grubu için verdiği anahtar kavramlar
     kitapta geçiyor mu, hangi sayfalarda.
  2. Çıktı kapsamı: çıktının adı ve içerik çerçevesi bge-m3 ile kitabın paragraflarına benzetilir; en
     yakın paragraflar sayfalarıyla gemma4'e sorulur: karşılanıyor / kısmen / karşılanmıyor. Beceri
     değil konu kapsamı sorulur (çıktılar "bilgi toplayabilme" gibi beceri diliyle yazılıyor).

Ürüne giren (K31 eki): yalnız anahtar kavram kontrolü. Çıktı kapsamı (dil modeli) önceden yazılan ölçütü
temiz doğrulamada geçmedi (Biyoloji 11 pozitif 0,82 < 0,85; eksik tema testi 5/10); --kapsam ile deneysel.

Kullanım:
    python -m derskitabi.kriterler.mufredat veri/biyoloji9.pdf            (program ve sınıf otomatik)
    python -m derskitabi.kriterler.mufredat veri/kitap.pdf --temalar 1-3 --kapsam
"""

import argparse
import json
import re
import sys
from collections.abc import Callable
from dataclasses import asdict, dataclass, field
from pathlib import Path

import numpy as np
import pymupdf

from .. import yerel_model
from ..donanim import Bekci
from ..kayit import bloklari_yukle, json_kaydet, tespitleri_kaydet
from ..model import Blok, Tespit
from ..satirlar import birlesik_bloklar
from . import yazim

HAKEM_MODELI = "gemma4:12b-it-qat"
EN_YAKIN = 5  # hakeme gösterilen paragraf sayısı
EN_AZ_KELIME = 12  # bu kadar kelimeden kısa bloklar paragraf sayılmaz (başlık, etiket)
KARARLAR = ("karsilaniyor", "kismen", "karsilanmiyor")
_CIKTI = re.compile(r"(?m)^\s*(?:ÖĞRENME ÇIKTILARI\s*\n\s*VE SÜREÇ BİLEŞENLERİ\s*)?"
                    r"((?:BİY|SB|FB)\.(\d+)\.(\d+)\.(\d+))\.\s+(.+?)\n\s*a\)", re.S)  # FB: Fen Bilimleri (K52)
_ICERIK = re.compile(r"İÇERİK\s+ÇERÇEVESİ(.*?)Anahtar\s+Kavramlar(.*?)ÖĞRENME\s*\n?\s*KANITLARI", re.S)
# Kitapta tanıtım sayfası işaretleri: "İÇERİK ÇERÇEVESİ" (tema kapağı), "BU ÖĞRENME ALANINDA" (Sosyal Bilgiler
# alan kapağı), "TEMA TEMA" (kapaktaki büyük yazı), "Tema sunusu", "Kitabın tanıtımı", "İçindekiler"
_TANITIM = re.compile(r"İÇERİK ÇERÇEVESİ|BU ÖĞRENME ALANINDA|\bTEMA\s+TEMA\b|(?i:öğrenilecek anahtar kavramlar|"
                      r"tema sunusu|kitabın tanıtımı|kitabımızı tanıyalım|^\s*içindekiler\s*$)", re.M)
_KUNYE = re.compile(r"(?i:yayın koordinatörü|görsel tasarım(?:cı)?|isbn\s*[\d-])")
_KAYNAKCA_BASLIK = re.compile(r"(?im)^\s*(?:kaynakça|kaynaklar|görsel.*?kaynakças?ı)\s*$|^\s*kaynakça\b")
_KAYNAKCA_ICERIK = re.compile(r"\(\d{4}\)|https?://|www\.|apa\s*6|genel ağ kaynakçası", re.I)


def kunye_kaynakca_sayfalari(bloklar: list[Blok]) -> set[int]:
    """Künye (kitabın ilk sayfaları) ve kaynakça sayfaları (kaynakça başlığı ve devamındaki alıntı listeleri).
    Bu sayfalar kavram ve çıktı aramasından hariç tutulur (K38)."""
    sayfa_bloklari: dict[int, list[Blok]] = {}
    for b in bloklar:
        sayfa_bloklari.setdefault(b.sayfa_no, []).append(b)

    sayfalar = set()
    for s, blist in sayfa_bloklari.items():
        if s <= 10:
            metin = " ".join(b.metin for b in blist)
            if _KUNYE.search(metin):
                sayfalar.add(s)

    kaynakca_baslangic = set()
    for s, blist in sayfa_bloklari.items():
        if s > 10:
            metin = " ".join(b.metin for b in blist)
            if any(_KAYNAKCA_BASLIK.search(b.metin.strip()) for b in blist):
                if _KAYNAKCA_ICERIK.search(metin):
                    kaynakca_baslangic.add(s)

    for s in sorted(kaynakca_baslangic):
        sayfalar.add(s)
        curr = s + 1
        while curr in sayfa_bloklari:
            metin = " ".join(b.metin for b in sayfa_bloklari[curr])
            if len(_KAYNAKCA_ICERIK.findall(metin)) >= 2:
                sayfalar.add(curr)
                curr += 1
            else:
                break
    return sayfalar


@dataclass
class Cikti:
    kod: str
    sinif: int
    tema: int
    ad: str
    icerik: str = ""
    kavramlar: list[str] = field(default_factory=list)


_ALTLIK = re.compile(r"\s*\d+\s+[^,\n]*?DERSİ ÖĞRETİM PROGRAMI")  # programın sayfa altlığı ("50 BİYOLOJİ DERSİ …")


def _sade(metin: str) -> str:
    return " ".join(_ALTLIK.sub(" ", metin.replace("-\n", "")).split())


def _icerigi_temizle(ham: str) -> str:
    """İçerik çerçevesinin sonundaki başlık parçaları atılır. Fen Bilimleri programında başlık
    "Genellemeler/ İlkeler/ Yasalar/ Anahtar Kavramlar/ Semboller vb." biçiminde bölünüyor (K52)."""
    return re.sub(r"(?:\s*(?:Genellemeler|İlkeler|Yasalar)/)+\s*$", "", _sade(ham))


def _kavramlari_ayikla(ham: str) -> list[str]:
    """Anahtar kavram listesi. Fen Bilimleri programında (K52 gözlemi, 2026-12-13'te düzeltildi):
    listenin ardından "ÖĞRENCİ PROFİLİ" başlığı geliyor ("elektroskop ÖĞRENCİ PROFİLİ" sanılıyordu); bölünmüş
    başlıkta asıl liste son "Anahtar Kavramlar"dan sonra ("İlkeler Kütlenin korunumu Anahtar Kavramlar metal")."""
    metin = _sade(ham).split("ÖĞRENCİ PROFİLİ")[0]
    metin = metin.split("Anahtar Kavramlar")[-1]
    metin = re.sub(r"^/?\s*Semboller vb\.\s*", "", metin.strip())
    return [k for k in (_kavram_adi(p) for p in _ust_duzey_parcalar(metin)) if k]


def _ust_duzey_parcalar(metin: str) -> list[str]:
    """Virgülle ayrılmış liste; parantez içindeki virgül bölmez (K62: "eşeysiz üreme (vejetatif, tomurcuklanma…)").
    Kapanan parantezden sonra virgülsüz yeni bir kavram başlıyorsa orada da bölünür ("…manto) canlı küre")."""
    parcalar, parca, derinlik = [], "", 0
    for i, ch in enumerate(metin):
        if ch == "," and derinlik == 0:
            parcalar.append(parca)
            parca = ""
            continue
        parca += ch
        if ch == "(":
            derinlik += 1
        elif ch == ")" and derinlik:
            derinlik -= 1
            if derinlik == 0 and metin[i + 1:].strip() and not metin[i + 1:].lstrip().startswith(","):
                parcalar.append(parca)
                parca = ""
    return parcalar + [parca]


def _kavram_adi(parca: str) -> str:
    """Aranan ad: parantezden önceki ana ad ("eşeysiz üreme (vejetatif, …)" → "eşeysiz üreme"); programın sayfa
    numarası atılır ("beyaz ve renkli görünmesi 128" → "beyaz ve renkli görünmesi"; K62)."""
    ad = re.sub(r"\s*\(.*$", "", parca.strip(), flags=re.S)
    return re.sub(r"\s+\d{1,3}$", "", ad).strip()


def program_ciktilari(pdf_yolu) -> list[Cikti]:
    """Programdaki öğrenme çıktıları; her biri ait olduğu grubun içerik çerçevesi ve anahtar kavramlarıyla."""
    with pymupdf.open(pdf_yolu) as belge:
        metin = "\n".join(s.get_text() for s in belge)
    ciktilar, grup = {}, []
    olaylar = sorted([(m.start(), "cikti", m) for m in _CIKTI.finditer(metin)] +
                     [(m.start(), "icerik", m) for m in _ICERIK.finditer(metin)], key=lambda x: x[0])
    for _, tur, m in olaylar:
        if tur == "cikti":
            kod = m.group(1)
            if kod not in ciktilar:  # ilk geçiş tanımdır; sonrakiler uygulama bölümündeki atıflar
                ciktilar[kod] = Cikti(kod, int(m.group(2)), int(m.group(3)), _sade(m.group(5)))
                grup.append(ciktilar[kod])
        else:
            icerik, kavramlar = _icerigi_temizle(m.group(1)), _kavramlari_ayikla(m.group(2))
            for c in grup:
                c.icerik, c.kavramlar = icerik, kavramlar
            grup = []
    return list(ciktilar.values())


def _kavram_deseni(kavram: str) -> re.Pattern:
    """Kavram, sonuna ek alabilecek şekilde aranır ("ökaryot" → "ökaryotlar"); çok kelimelide son kelime ek alır."""
    kelimeler = [re.escape(yazim.tr_kucuk(k)) for k in kavram.split()]
    return re.compile(r"(?<![^\W\d_])" + r"\s+".join(kelimeler) + r"[^\W\d_]{0,8}(?![^\W\d_])")


def tanitim_sayfalari(bloklar: list[Blok]) -> set[int]:
    """İçindekiler, kitabı tanıtım, tema / öğrenme alanı kapakları ve tema sunusu sayfaları. Bu sayfalar
    programın içerik çerçevesini ve anahtar kavramlarını aynen aktarıyor: konunun işlendiğini göstermezler."""
    return {b.sayfa_no for b in bloklar if _TANITIM.search(b.metin)}


def _tamlama_deseni(kavram: str) -> re.Pattern:
    """K65: çok kelimeli kavramın her kelimesi ek alabilir, ama kelimeler sırayla ve yan yana geçmeli
    ("kan basıncı dengesi" → "kan basıncının dengelenmesi", "kuvvetler birliği" → "kuvvetlerin birliği").
    Kısa kelimenin (≤ 4 harf) eki ünlü ya da yaygın ek ünsüzüyle başlamalı: 'ağı' 'ağızdan'ı tutmaz."""
    parcalar = []
    for k in yazim.tr_kucuk(kavram).split():
        if len(k) <= 4:
            parcalar.append(re.escape(k) + r"(?:[aeıioöuüâîûnlysdtmcçk][^\W\d_]*)?")
        else:
            parcalar.append(re.escape(k[:max(4, len(k) - 3)]) + r"[^\W\d_]*")
    return re.compile(r"(?<![^\W\d_])" + r"(?:['’][^\W\d_]*)?\s+".join(parcalar) + r"(?![^\W\d_])")


def _sayfa_metinleri(bloklar: list[Blok], tanitim: set[int], tanitim_mi: bool) -> dict[int, str]:
    sayfa_metni = {}
    for b in bloklar:
        if (b.sayfa_no in tanitim) == tanitim_mi:
            sayfa_metni[b.sayfa_no] = sayfa_metni.get(b.sayfa_no, "") + " " + yazim.tr_kucuk(b.metin)
    return sayfa_metni


def _sayfa_cumleleri(bloklar: list[Blok], haric: set[int]) -> dict[int, list[str]]:
    """Sayfa başına cümleler (blok sınırı da cümle sınırı sayılır: başlık sonraki cümleye eklenmez)."""
    cumleler: dict[int, list[str]] = {}
    for b in bloklar:
        if b.sayfa_no not in haric:
            cumleler.setdefault(b.sayfa_no, []).extend(
                c for c in _RE_CUMLE_SONU.split(yazim.tr_kucuk(b.metin)) if c.strip())
    return cumleler


_RE_CUMLE_SONU = re.compile(r"(?<=[.!?…])\s+|\n")


def kavram_sayfalari(kavramlar: list[str], bloklar: list[Blok]) -> dict[str, list[int]]:
    """{kavram: kitapta geçtiği sayfalar} (tanıtım sayfaları sayılmaz). Kavram aynen geçmiyorsa çok kelimeli
    kavramın kelimeleri ekli ama sırayla ve yan yana geçtiği sayfalar ("kan basıncı dengesi" ↔ "kan basıncının
    dengelenmesi"). K65: önce kelimelerin aynı sayfada herhangi bir yerde geçmesi yetiyordu; K52'de Sosyal 7'nin
    'hukuk devleti', 'genel oy ilkesi', 'kuvvetler birliği' kavramları böyle 'geçiyor' sayıldı (kurul: geçmiyor).
    Aynı cümle de yetmedi: "Osmanlı Devleti'nde hukuk…", "besinlerin ağızdan…" ('besin ağı')."""
    haric = tanitim_sayfalari(bloklar) | kunye_kaynakca_sayfalari(bloklar)
    sayfa_metni = _sayfa_metinleri(bloklar, haric, False)
    sayfa_cumleleri = None
    sonuc = {}
    for k in kavramlar:
        bulunan = set()
        for v in _bicimler(k):
            bulunan |= {s for s, m in sayfa_metni.items() if _kavram_deseni(v).search(m)}
            if not bulunan and len(v.split()) > 1:
                desen = _tamlama_deseni(v)
                sayfa_cumleleri = sayfa_cumleleri or _sayfa_cumleleri(bloklar, haric)
                bulunan |= {s for s, cs in sayfa_cumleleri.items() if any(desen.search(c) for c in cs)}
        if not bulunan:
            # K68: yalnız kavram adıyla hiç geçmiyorsa edilgen biçimine bakılır. Her zaman bakılınca Sosyal 7'de
            # 'yürütme' (yürütme gücü) "yürütülen çalışmalar" sayfalarını da topluyordu: anlamı başka.
            for v in _edilgen_bicimler(k):
                bulunan |= {s for s, m in sayfa_metni.items() if _kavram_deseni(v).search(m)}
        sonuc[k] = sorted(bulunan)
    return sonuc


def daginik_sayfalar(kavram: str, bloklar: list[Blok]) -> list[int]:
    """K65: çok kelimeli kavram adıyla geçmiyorsa kelimelerinin (ekli) aynı sayfada ayrı ayrı geçtiği sayfalar.
    Kavram başka adla işlenmiş olabilir ('ısı dengesi' ↔ 'vücut sıcaklığı dengelenir') ya da hiç işlenmemiş
    olabilir ('hukuk devleti' ↔ 'Osmanlı Devleti'nde hukuk'): sistem ayırt edemez, editöre sorulur."""
    haric = tanitim_sayfalari(bloklar) | kunye_kaynakca_sayfalari(bloklar)
    sayfa_metni = _sayfa_metinleri(bloklar, haric, False)
    bulunan = set()
    for v in _bicimler(kavram):
        kokler = [k if len(k) <= 4 else k[:max(4, len(k) - 3)] for k in yazim.tr_kucuk(v).split()]
        if len(kokler) > 1:
            desenler = [re.compile(r"(?<![^\W\d_])" + re.escape(k)) for k in kokler]
            bulunan |= {s for s, m in sayfa_metni.items() if all(d.search(m) for d in desenler)}
    return sorted(bulunan)


def _bicimler(kavram: str) -> list[str]:
    """Kavramın aranacak biçimleri: parantezsiz hâli ve parantez içi ("sivil toplum kuruluşu (STK)"); tireli
    sıralama kelimelere ayrılır ("üretim-dağıtım-tüketim" → "üretim dağıtım tüketim")."""
    ana = re.sub(r"\s*\([^)]*\)", "", kavram).strip()
    parantez = re.findall(r"\(([^)]*)\)", kavram)
    return [re.sub(r"(?<=\w)[-–](?=\w)", " ", b) for b in [ana, *parantez] if b]


def _edilgen_bicimler(kavram: str) -> list[str]:
    """K68: kavramın son kelimesi '-ma/-me' ile bitiyorsa edilgen biçimi ("soğurma" → "soğurulma")."""
    sonuc = []
    for b in _bicimler(kavram):
        *bas, son = b.split()
        edilgen = _edilgen(son)
        if edilgen:
            sonuc.append(" ".join([*bas, edilgen]))
    return sonuc


_UNLU_UYUMU = {**dict.fromkeys("aıâ", "ı"), **dict.fromkeys("eiî", "i"), **dict.fromkeys("ouû", "u"),
               **dict.fromkeys("öü", "ü")}


def _edilgen(kelime: str) -> str | None:
    """K68: '-ma/-me' ile biten kelimenin edilgen biçimi: kök + (ı/i/u/ü)l/n + ma/me ("soğurma" → "soğurulma",
    "boşaltma" → "boşaltılma"). K62'de Fen 6 'soğurma' kitapta yalnız "soğurulma" olarak geçtiği için yanlış
    "kavram yok" notu almıştı. Kök en az 4 harf: kısa köklerde edilgen başka anlama kayabiliyor ('yanma' ↔
    'yanılma')."""
    k = yazim.tr_kucuk(kelime)
    if not re.fullmatch(r"[^\W\d_]+m[ae]", k) or len(k) - 2 < 4:
        return None
    kok, ek = k[:-2], k[-2:]
    unluler = [h for h in kok if h in _UNLU_UYUMU]
    if not unluler:
        return None
    if kok[-1] in _UNLU_UYUMU:
        return kok + "n" + ek
    u = _UNLU_UYUMU[unluler[-1]]
    return kok + u + ("n" if kok[-1] == "l" else "l") + ek


def yalniz_tanitimda(kavram: str, bloklar: list[Blok]) -> list[int]:
    """Kavramın geçtiği tanıtım sayfaları (kapak, içindekiler): kavram kitapta yalnız orada anılıyor olabilir."""
    sayfa_metni = _sayfa_metinleri(bloklar, tanitim_sayfalari(bloklar), True)
    return [s for s, m in sorted(sayfa_metni.items()) if _kavram_deseni(kavram).search(m)]


def paragraflar(bloklar: list[Blok]) -> list[Blok]:
    tanitim = tanitim_sayfalari(bloklar) | kunye_kaynakca_sayfalari(bloklar)
    return [b for b in birlesik_bloklar(bloklar)
            if b.tur == "paragraf" and len(b.metin.split()) >= EN_AZ_KELIME and b.sayfa_no not in tanitim]


SISTEM = """Sen MEB öğretim programlarını bilen bir ders kitabı inceleme uzmanısın. Sana bir öğrenme çıktısı ve bir ders kitabından bu çıktıya en çok benzeyen paragraflar (sayfa numaralarıyla) verilecek. Görevin: kitabın bu çıktının KONUSUNU işleyip işlemediğine karar vermek. Çıktının beceri ifadesine (bilgi toplama, sorgulama vb.) değil, konusuna bak.
- "karsilaniyor": paragraflar çıktının konusunu açıkça ve doğrudan işliyor.
- "kismen": konuya değiniliyor ama eksik ya da yalnız dolaylı.
- "karsilanmiyor": paragraflar başka konulardan bahsediyor; çıktının konusu bu paragraflarda yok.
Önce kısa bir Türkçe gerekçe yaz (en fazla iki cümle), sonra kararını ver."""


def ollama_kapsam_hakemi(cikti: Cikti, adaylar: list[Blok]) -> dict:
    metinler = "\n\n".join(f"[s. {b.basili_sayfa_no or b.sayfa_no}] {b.metin[:700]}" for b in adaylar)
    soru = (f"Öğrenme çıktısı ({cikti.kod}): {cikti.ad}\nİçerik çerçevesi: {cikti.icerik[:600]}\n\n"
            f"Kitaptan en benzer paragraflar:\n{metinler}")
    j = yerel_model.sohbet(HAKEM_MODELI, SISTEM, soru, {"gerekce": {"type": "string"},
                                                       "karar": {"type": "string", "enum": list(KARARLAR)}},
                           num_predict=220, num_ctx=6144)
    if j is None or j.get("karar") not in KARARLAR:
        return {"karar": "?", "gerekce": ""}
    return {"karar": j["karar"], "gerekce": j.get("gerekce", "")}


Gomucu = Callable[[list[str]], np.ndarray]
Hakem = Callable[[Cikti, list[Blok]], dict]


def analiz_et(bloklar: list[Blok], ciktilar: list[Cikti], gomucu: Gomucu | None = None,
              hakem: Hakem | None = None, onbellek: dict | None = None, bekci: Bekci | None = None,
              ilerleme: Callable[[str], None] | None = None) -> tuple[list[dict], list[Tespit]]:
    """(çıktı başına kayıt, tespitler). onbellek: hakem cevapları (aynı soru yeniden sorulmaz)."""
    if gomucu is None:
        from .tutarlilik import ollama_gomucu
        gomucu = ollama_gomucu
    if hakem is None:
        hakem = ollama_kapsam_hakemi
        bekci = bekci or Bekci(ilerleme or print)
    onbellek = {} if onbellek is None else onbellek
    yaz = ilerleme or (lambda _m: None)
    paras = paragraflar(bloklar)
    pv = gomucu([b.metin[:1500] for b in paras])
    cv = gomucu([f"{c.ad}. {c.icerik}" for c in ciktilar])
    pv = pv / np.linalg.norm(pv, axis=1, keepdims=True)
    cv = cv / np.linalg.norm(cv, axis=1, keepdims=True)
    benzerlik = cv @ pv.T
    kavramlar = kavram_sayfalari(sorted({k for c in ciktilar for k in c.kavramlar}), bloklar)
    kayit, tespitler = [], []
    for i, c in enumerate(ciktilar):
        sira = np.argsort(-benzerlik[i])[:EN_YAKIN]
        adaylar = [paras[j] for j in sira]
        anahtar = json.dumps([HAKEM_MODELI, c.kod, c.ad, [b.metin[:200] for b in adaylar]], ensure_ascii=False)
        if anahtar not in onbellek:
            if bekci:
                bekci.adim()
            onbellek[anahtar] = hakem(c, adaylar)
        k = onbellek[anahtar]
        eksik = [kv for kv in c.kavramlar if not kavramlar.get(kv)]
        kayit.append({**asdict(c), "karar": k["karar"], "gerekce": k["gerekce"],
                      "sayfalar": [b.sayfa_no for b in adaylar], "basili": [b.basili_sayfa_no for b in adaylar],
                      "benzerlik": [round(float(benzerlik[i][j]), 3) for j in sira], "eksik_kavramlar": eksik})
        if k["karar"] == "karsilanmiyor":
            b = adaylar[0]
            tespitler.append(Tespit(b.sayfa_no, b.blok_no, b.bbox, "mufredat",
                                    f"Öğrenme çıktısı {c.kod} ({c.ad}) kitapta karşılanmıyor olabilir. "
                                    f"En yakın paragraf s. {b.basili_sayfa_no or b.sayfa_no}. Dil modeli (gemma4): {k['gerekce']}",
                                    0.5, b.basili_sayfa_no, alt_tur="cikti_karsilanmiyor", metin_parcasi=c.kod))
        yaz(f"  {c.kod}: {k['karar']}")
    tespitler += kavram_kontrolu(bloklar, ciktilar, kavramlar)
    return kayit, tespitler


def kavram_listesi(ciktilar: list[Cikti], kavramlar: dict[str, list[int]]) -> list[dict]:
    """Programın anahtar kavramları program sırasıyla, kitapta geçtiği sayfalarla (sonuç ekranı ve Excel için).
    "Geçiyor" kavramın kitapta bir yerde (etkinlik, soru, sözlük dahil) geçtiği anlamına gelir; anlatıldığını
    göstermez (K62 sonrası, 2026-12-14)."""
    sahipler: dict[str, list[str]] = {}
    for c in ciktilar:
        for k in c.kavramlar:
            sahipler.setdefault(k, []).append(c.kod)
    return [{"kavram": k, "ciktilar": kodlar, "sayfalar": list(kavramlar.get(k, []))} for k, kodlar in sahipler.items()]


TEMA_YOK_ORANI = 0.5  # bir temanın anahtar kavramlarının en az yarısı yoksa tema kitapta yok sayılır
TEMA_YOK_EN_AZ = 3


def kavram_kontrolu(bloklar: list[Blok], ciktilar: list[Cikti],
                    kavramlar: dict[str, list[int]] | None = None) -> list[Tespit]:
    """Ürüne giren müfredat denetimi (K31 eki): programın anahtar kavramları kitabın konu anlatımında geçiyor mu.
    Bir temanın kavramlarının çoğu yoksa kavram kavram değil, tema için tek not verilir (tema kitapta
    işlenmemiş ya da başka bir ciltte: Sosyal Bilgiler 6 "1. Kitap" ilk üç öğrenme alanını kapsıyor)."""
    if kavramlar is None:
        kavramlar = kavram_sayfalari(sorted({k for c in ciktilar for k in c.kavramlar}), bloklar)
    temalar: dict[tuple[int, int], list[Cikti]] = {}
    for c in ciktilar:
        temalar.setdefault((c.sinif, c.tema), []).append(c)
    tespitler, bildirilen = [], set()
    for (sinif, tema), grup in sorted(temalar.items()):
        tema_kavramlari = list(dict.fromkeys(k for c in grup for k in c.kavramlar))
        eksik = [k for k in tema_kavramlari if not kavramlar.get(k)]
        on_ek = grup[0].kod.rsplit(".", 1)[0]
        if len(tema_kavramlari) >= TEMA_YOK_EN_AZ and len(eksik) >= TEMA_YOK_ORANI * len(tema_kavramlari):
            tespitler.append(Tespit(1, 0, (0, 0, 0, 0), "mufredat",
                                    f"Programın {sinif}. sınıf {tema}. tema / öğrenme alanı ({on_ek}.*, {len(grup)} öğrenme "
                                    f"çıktısı) anahtar kavramlarının {len(eksik)}/{len(tema_kavramlari)} tanesi kitapta "
                                    f"geçmiyor: {', '.join(eksik[:8])}{'…' if len(eksik) > 8 else ''}. Bu tema kitapta "
                                    "işlenmemiş ya da başka bir ciltte olabilir.",
                                    1.0, None, alt_tur="tema_yok", metin_parcasi=on_ek))
            bildirilen.update(eksik)
            continue
        for kv in eksik:
            if kv in bildirilen:
                continue
            bildirilen.add(kv)
            sahipler = [c.kod for c in ciktilar if kv in c.kavramlar]
            kapak = yalniz_tanitimda(kv, bloklar)
            daginik = daginik_sayfalar(kv, bloklar)
            if daginik:
                ornek = ", ".join(map(str, daginik[:5])) + ("…" if len(daginik) > 5 else "")
                ad_yeri = (f"konu anlatımında bu adla geçmiyor (adıyla yalnız tanıtım/kapak sayfasında: PDF s. "
                           f"{', '.join(map(str, kapak))})" if kapak else "kitapta bu adla geçmiyor")
                tespitler.append(Tespit(daginik[0], 0, (0, 0, 0, 0), "mufredat",
                                        f"Programın anahtar kavramı '{kv}' ({', '.join(sahipler)}) {ad_yeri}; "
                                        f"kelimeleri ayrı ayrı geçiyor (PDF s. {ornek}). Konu başka adla "
                                        "işlenmiş olabilir, kontrol edin.",
                                        0.5, None, alt_tur="kavram_adi_yok", metin_parcasi=kv))
                continue
            yer = (f"yalnız tanıtım/kapak sayfasında geçiyor (PDF s. {', '.join(map(str, kapak))}), konu "
                   f"anlatımında geçmiyor" if kapak else "kitapta geçmiyor")
            tespitler.append(Tespit(kapak[0] if kapak else 1, 0, (0, 0, 0, 0), "mufredat",
                                    f"Programın anahtar kavramı '{kv}' ({', '.join(sahipler)}) {yer}.",
                                    1.0, None, alt_tur="kavram_yok", metin_parcasi=kv))
    return tespitler


PROGRAMLAR = Path(__file__).resolve().parents[2] / "kaynaklar" / "programlar"
EN_AZ_ESLESME = 0.5  # programın o sınıf kavramlarının en az yarısı kitapta geçmeli


def program_bul(bloklar: list[Blok], sinif: int | None = None,
                klasor: Path = PROGRAMLAR) -> tuple[Path, int, list[Cikti]] | None:
    """Kitabın öğretim programı: o sınıfın anahtar kavramlarının en çoğu kitapta geçen program (en az yarısı).
    sinif verilmezse kapaktan bulunur; bulunamazsa None (sınıf tahmin edilmez: alt sınıfların genel kavramları
    — "istek", "dayanışma" — her kitapta geçiyor, Sosyal 6 kitabı 4. sınıfa benziyordu). Ders kitabı ile program
    ayrımı belirgin: Biyoloji 9–11 ve Sosyal 6 kendi programlarıyla 0,75–1,0; TDE ve Matematik kitapları
    Biyoloji programıyla 0,05–0,38. TDE programı beceri temelli: çıktı kodu ayrıştırılmıyor, hiç eşleşmez."""
    if sinif is None:
        from .okunabilirlik import hedef_sinifi_bul
        sinif = hedef_sinifi_bul(bloklar)
        if sinif is None:
            return None
    en_iyi, en_iyi_oran = None, EN_AZ_ESLESME
    for yol in sorted(klasor.glob("*_programi.pdf")) if klasor.exists() else []:
        ciktilar = [c for c in program_ciktilari(yol) if c.sinif == sinif]
        kavramlar = sorted({k for c in ciktilar for k in c.kavramlar})
        if not kavramlar:
            continue
        oran = sum(bool(v) for v in kavram_sayfalari(kavramlar, bloklar).values()) / len(kavramlar)
        if oran >= en_iyi_oran:
            en_iyi, en_iyi_oran = (yol, sinif, ciktilar), oran
    return en_iyi


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description="Müfredat uyumu (K31): programın anahtar kavramları kitapta geçiyor mu")
    ap.add_argument("pdf", type=Path)
    ap.add_argument("--program", type=Path, help="Öğretim programı PDF'i (verilmezse kaynaklar/programlar'dan bulunur)")
    ap.add_argument("--sinif", type=int, help="Kitabın sınıfı (verilmezse programla birlikte bulunur)")
    ap.add_argument("--temalar", help='Kitabın kapsadığı temalar ("1-3"); verilmezse hepsi')
    ap.add_argument("--kapsam", action="store_true",
                    help="Deneysel: öğrenme çıktısı kapsamını dil modeline de sor (K31: ölçütü geçmedi, ürün değil)")
    arg = ap.parse_args()
    kok = arg.pdf.with_suffix("")
    bloklar = bloklari_yukle(f"{kok}_bloklar.json")
    if arg.program:
        ciktilar = [c for c in program_ciktilari(arg.program) if arg.sinif is None or c.sinif == arg.sinif]
    elif (bulunan := program_bul(bloklar, arg.sinif)) is None:
        sys.exit("Kitaba uyan öğretim programı bulunamadı (kaynaklar/programlar).")
    else:
        yol, sinif, ciktilar = bulunan
        print(f"Program: {yol.name}, {sinif}. sınıf")
    if arg.temalar:
        a, _, b = arg.temalar.partition("-")
        ciktilar = [c for c in ciktilar if int(a) <= c.tema <= int(b or a)]
    if arg.kapsam:
        onbellek_yolu = arg.pdf.with_name("mufredat_onbellek.json")
        onbellek = json.loads(onbellek_yolu.read_text(encoding="utf-8")) if onbellek_yolu.exists() else {}
        try:
            kayit, tespitler = analiz_et(bloklar, ciktilar, onbellek=onbellek, ilerleme=print)
        finally:
            json_kaydet(onbellek, onbellek_yolu)
        json_kaydet(kayit, f"{kok}_mufredat.json")
        for r in kayit:
            print(f"{r['kod']} [{r['karar']}] s.{r['basili'][:3]} {r['ad'][:70]}")
    else:
        tespitler = kavram_kontrolu(bloklar, ciktilar)
    tespitleri_kaydet(tespitler, f"{kok}_mufredat_tespitler.json")
    for t in tespitler:
        print("-", t.aciklama)
    print(f"{len(tespitler)} tespit")


if __name__ == "__main__":
    main()
