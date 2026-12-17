"""Yazım ve noktalama kriteri (Faz 1, adım 3).

Girdi : Blok listesi ("paragraf" ve "kisa" türleri; K8)
Çıktı : Tespit listesi (kriter="yazim")

İki parça:
  1. Kelime denetimi (K13, K44): her kelime iki morfolojik çözümleyiciye sorulur —
     Starlang (ana denetçi) ve Zemberek (ikinci görüş). İkisi de çözümleyemezse
     güven 0,75; yalnız biri çözümleyemezse 0,25.
  2. TDK kuralları (K14): R1 noktalamadan sonra boşluk, R3–R5 ayrı yazılan de/da ve
     mi, R6 yada, R7 bitişik/ayrı yazım listesi, R8 bağlaç tekrarı; kesme işareti (K34, kesme.py).

Kullanım:
    python -m derskitabi.kriterler.yazim veri/kitap_bloklar.json
"""

import argparse
import functools
import itertools
import logging
import re
import sys
from collections import Counter
from collections.abc import Callable
from pathlib import Path

from dataclasses import replace

from ..kayit import bloklari_yukle, tespitleri_kaydet
from ..model import Blok, Tespit
from ..satirlar import grup_metni, satir_gruplari

# Bir kelimenin geçerli olup olmadığını söyleyen fonksiyon (kelime -> bool)
Denetci = Callable[[str], bool]

_HARF = r"A-Za-zÇĞİÖŞÜçğıöşüÂÎÛâîû"
_KUCUK = r"a-zçğıöşüâîû"
_KELIME = re.compile(r"[^\W\d_]+(?:['’][^\W\d_]+)*")
_WEB = re.compile(r"\S*(?:www\.|https?://|@|\.(?:com|gov|edu|org|net|tr|int|info|io|eu|uk|de|fr)\b"
                  r"|\.[a-z]{2,6}/\S)\S*", re.I)  # K51: '.int', alan adı + '/' (satıra bölünmüş adres)
KISALTMALAR = {"s", "vb", "vs", "bk", "bkz", "örn", "yy", "sf", "no", "dr", "prof", "doç", "hz",
               "çev", "haz", "ed", "bs", "c", "m.ö", "m.s",
               "km", "cm", "mm", "m", "kg", "g", "ha", "lt", "sn", "dk"}
# Büyük harfle başlayan kelimeler denetlensin mi? Kitapta bunların neredeyse tamamı özel isim
# (harita etiketleri: Onega, Bakırçay, NAHÇIVAN…) çıktı; araçlar özel isimleri bilmediği için
# sahte hata üretiyorlar. Faz 1'de denetlenmez, sayıları raporlanır (bkz. F3: LLM hakemi).
BUYUK_HARF_DENETIMI = False
# Kitapta bu kadar ve daha fazla kez geçen "geçersiz" kelime, araçların bilmediği ama kitabın
# tutarlı kullandığı bir terim sayılır (Matematik 11: "trigonometrik" 141 kez). Gerçek yazım
# hataları kitapta genellikle 1–2 kez geçiyor. Atlanan terimler ayrıca raporlanır.
TERIM_TEKRAR_ESIGI = 3
# Bir blokta (en az BLOK_MIN_KELIME kelime) kelimelerin bu oranından fazlası iki araca göre de
# geçersizse, sorun kitapta değil PDF okumada olabilir (ör. İstiklal Marşı sayfasında "ı"
# harfleri hiç kaydedilmemiş: "altndaki"). Böyle bir blokta kelime tespiti üretilmez.
OKUMA_SORUNU_ORANI = 0.3
BLOK_MIN_KELIME = 6
# Fontun bir harfi hiç kaydetmediği bloklar (Matematik 11, İstiklal Marşı: "altndaki",
# "vuracakm"): geçersiz kelimeye tek bir "ı"/"i" eklenince geçerli oluyorsa harf düşmüş
# demektir. Bir blokta bu kadar kelimede görülürse blok "PDF okuma sorunu" sayılır.
DUSMUS_HARF_ESIGI = 3
_MATEMATIK = re.compile(r"(?:arc)?(?:sin|cos|tan|cot|sec|csc|log|ln|lim)[a-zθαβ]{0,2}", re.I)
# 1-3 küçük harf + en az 2 büyük harf (+ isteğe bağlı kesmeli ek): mRNA, tRNA'nın, siRNA, pH (K50)
_KUCUK_ONEKLI_KISALTMA = re.compile(r"[a-zçğıöşü]{1,3}[A-ZÇĞİÖŞÜ]{1,}(?:'[^\W\d_]*)?$")
KALIN_UNLULER = set("aıouâû")
UNLULER = set("aeıioöuüâîû")
_SORU_UYUMU = {"a": "ı", "ı": "ı", "â": "ı", "e": "i", "i": "i", "î": "i",
               "o": "u", "u": "u", "û": "u", "ö": "ü", "ü": "ü"}
_SORU_EKI = re.compile(r"m([ıiuü])(y?[ıiuü]m|s[ıiuü]n|y[ıiuü]z|s[ıiuü]n[ıiuü]z|d[ıiuü]r|"
                       r"yd[ıiuü]|ym[ıiuü]ş|yken|yd[ıiuü][mnk]|ys[ae])?")

# R7: (yanlış yazım, doğru yazım)
BITISIK_AYRI = [("hiç bir", "hiçbir"), ("bir çok", "birçok"), ("bir kaç", "birkaç"),
                ("her hangi", "herhangi"), ("hiç biri", "hiçbiri"), ("birden bire", "birdenbire"),
                ("birşey", "bir şey"), ("herşey", "her şey"), ("hiçkimse", "hiç kimse"),
                ("herbir", "her bir"), ("birgün", "bir gün"), ("hergün", "her gün"),
                # K75: TDK Güncel Türkçe Sözlük 'gök cismi' (ayrı); 'gökcismi' madde değil
                ("gökcisim", "gök cisim"), ("gökcism", "gök cism")]
TEKRAR_EDILMEYEN = {"ve", "ile", "veya", "ya", "ama", "fakat", "için", "da", "de"}
# Sondan ayrılınca geçerli kelime kalıyorsa "ayrı yazılmalı olabilir" notu eklenen ekler
_AYRILABILIR_EKLER = ["mısın", "misin", "musun", "müsün", "mıyım", "miyim", "muyum", "müyüm",
                      "mıdır", "midir", "mudur", "müdür", "mı", "mi", "mu", "mü", "ki", "de", "da"]


def tr_kucuk(k: str) -> str:
    """Türkçeye uygun küçük harf: I -> ı, İ -> i (Python'un lower() bunları yanlış çevirir)."""
    return k.replace("I", "ı").replace("İ", "i").lower()


def tr_buyuk(k: str) -> str:
    """Türkçeye uygun büyük harf: i -> İ, ı -> I (Python'un upper() bunları yanlış çevirir)."""
    return k.replace("i", "İ").replace("ı", "I").upper()


def son_unlu(k: str) -> str | None:
    return next((c for c in reversed(k.lower()) if c in UNLULER), None)


# --- 1. Kelime denetimi ---

class _TanimSirasiylaKume(set):
    """Kök özelliklerini (RootAttribute) tanım sırasıyla dolaşan küme."""

    def __iter__(self):
        return iter(sorted(set.__iter__(self), key=lambda a: a.value))


def zemberek_kok_sirasini_sabitle() -> None:
    """zemberek-python'daki bir sıra hatasını giderir (K26 eki).

    Kökün özellikleri bir kümeden okunup sırayla uygulanıyor; kümenin sırası Python'un her
    çalıştırmada değişen hash tohumuna bağlı. "tıp" kökünde yumuşama (p→b) ikizleşmeden (b→bb)
    önce gelirse "tıbb-" doğru üretiliyor, sonra gelirse "tıpb-" çıkıyor ve "tıbba", "tıbbın"
    bazı çalıştırmalarda geçersiz sayılıyordu (aynı kitap 77 ya da 78 tespit veriyordu).
    Java'daki asıl Zemberek özellikleri tanım sırasıyla uygular; burada da öyle yapılır.
    Paketin dosyasına dokunulmaz (yeniden kurulumda kaybolmasın)."""
    from zemberek.morphology.morphotactics.turkish_morphotactics import StemTransitionsBase
    if getattr(StemTransitionsBase, "_sira_sabit", False):
        return
    asil = StemTransitionsBase.generate_modified_root_nodes

    def tanim_sirasiyla(self, dic_item):
        eski = dic_item.attributes
        dic_item.attributes = _TanimSirasiylaKume(eski)
        try:
            return asil(self, dic_item)
        finally:
            dic_item.attributes = eski

    StemTransitionsBase.generate_modified_root_nodes = tanim_sirasiyla
    StemTransitionsBase._sira_sabit = True


@functools.cache
def starlang_cozumleyici():
    """Starlang biçimbilim çözümleyicisi (bir kez yüklenir; alıntı ayırma da özel adlar için kullanır)."""
    from MorphologicalAnalysis.FsmMorphologicalAnalyzer import FsmMorphologicalAnalyzer
    return FsmMorphologicalAnalyzer()


@functools.cache
def varsayilan_denetciler() -> tuple[Denetci, Denetci]:
    """(Starlang, Zemberek) denetçileri. Yüklemesi birkaç saniye sürdüğü için bir kez kurulur."""
    logging.getLogger("zemberek").setLevel(logging.ERROR)
    from zemberek import TurkishMorphology

    zemberek_kok_sirasini_sabitle()  # TurkishMorphology kurulmadan önce
    starlang = starlang_cozumleyici()
    zemberek = TurkishMorphology.create_with_defaults()
    return (functools.cache(lambda k: starlang.morphologicalAnalysis(k).size() > 0),
            functools.cache(lambda k: len(zemberek.analyze(k).analysis_results) > 0))


# K64: SI birim adları (araçlardan biri ya da ikisi tanımıyor; K52'de 'newton' yanlış alarmı) ve ekli biçimleri
_RE_BIRIM_ADI = re.compile(
    r"(?:newton|joule|jul|watt|pascal|kelvin|volt|amper|ohm|hertz|coulomb|kulon|tesla|weber|henry|siemens|"
    r"kandela|desibel)(?:['’]?(?:l[uü]k|d[ae]n?|t[ae]n?|[yn]?[aeıiuü]|[ıiuü]n|n[ıiuü]n|l[ae]r|l[ae]))?")
# K64: tırnak içinde tek başına verilmiş kelime: ağız, eski yazım ya da yanlış yazım örneği ('"ucak"', '“ardakaş”')
ORNEK_KELIME_NOTU = "Tırnak içinde verilmiş örnek kelime"
_ACILIS_TIRNAK, _KAPANIS_TIRNAK = "\"“‘'«", "\"”’'»"


def _ayrac_ici_okunus_mu(metin: str, m: re.Match, eslesmeler: list, sonuclar: list) -> bool:
    """K64: kelime, yabancı bir adın (araçların tanımadığı ya da büyük harfli) hemen ardından açılan kısa bir ayraç
    içindeyse okunuştur: 'newton [nivtın (N)]', 'Joule (Jul)'."""
    bas = m.start()
    ayrac = max(metin.rfind("(", 0, bas), metin.rfind("[", 0, bas))
    if ayrac < 0 or any(c in metin[ayrac:bas] for c in ")]"):
        return False
    kapanis = re.search(r"[)\]]", metin[bas:])
    if not kapanis or len(metin[ayrac + 1:bas + kapanis.start()].split()) > 3:
        return False
    for e, (st, zb) in zip(reversed(eslesmeler), reversed(sonuclar)):
        if e.end() <= ayrac:
            if metin[e.end():ayrac].strip():
                return False  # ayraç kelimenin hemen ardından açılmıyor
            return not (st and zb) or e.group(0)[:1].isupper() or bool(_RE_BIRIM_ADI.fullmatch(tr_kucuk(e.group(0))))
    return False


def _gecerli(denetci: Denetci, kelime: str) -> bool:
    """Kelime ya da Türkçe küçük harfli hâli geçerliyse True. Büyük harfli başlıklarda
    PDF'in "İ"yi "I" olarak kaydettiği görüldü (s.7), o yüzden I->İ biçimi de denenir."""
    adaylar = [kelime, tr_kucuk(kelime)]
    if "I" in kelime:
        adaylar.append(tr_kucuk(kelime.replace("I", "İ")))
    if tr_kucuk(kelime).endswith("î"):  # K64: araçlar nispet î'yi ('örfî') tanımıyor; yalnız kelime sonunda
        adaylar.append(tr_kucuk(kelime)[:-1] + "i")  # ('kabûl', 'berâber' gibi yanlış şapkalar yine yakalanır)
    try:
        return any(denetci(a) for a in dict.fromkeys(adaylar))
    except Exception:  # noqa: BLE001 — araç bu kelimede çökerse "bilinmiyor" say, hata üretme
        return True


def _harf_dusmus_mu(kelime: str, denetciler: tuple[Denetci, Denetci]) -> bool:
    """Kelimeye bir 'ı' ya da 'i' eklenince iki araca göre de geçerli oluyor mu?"""
    k = tr_kucuk(kelime)
    for i in range(1, len(k) + 1):
        for harf in "ıi":
            aday = k[:i] + harf + k[i:]
            if all(_gecerli(d, aday) for d in denetciler):
                return True
    return False


def _cumle_basi_mi(metin: str, bas: int) -> bool:
    onceki = metin[:bas].rstrip(" \"'“‘(«")
    return not onceki or onceki[-1] in ".!?:…"


def _aralikli_mi(metin: str) -> bool:
    """Harfleri aralıklı yazılmış harita etiketi ("YU N A N İ S TA N")."""
    kelimeler = metin.split()
    return len(kelimeler) >= 4 and sum(map(len, kelimeler)) / len(kelimeler) < 2.5


def _atlanma_sebebi(metin: str, m: re.Match, ilk: bool, son: bool) -> str | None:
    """Geçersiz bulunan kelime, sahte hata olma ihtimali yüksek bir türdense sebebi döner."""
    kelime = m.group(0)
    sade = kelime.replace("’", "'")
    if len(kelime) <= 3:
        return "çok kısa (bölünmüş kelime parçası olabilir)"
    if not sade.replace("'", "").isalpha():
        return "rakam / sembol içeriyor (km²'lik gibi)"
    if _MATEMATIK.fullmatch(kelime):
        return "matematik gösterimi (sinx, cotx)"
    if sade.lower() in KISALTMALAR or sade.split("'")[0].lower() in KISALTMALAR:
        return "kısaltma / ölçü birimi"
    if kelime.isupper() and len(kelime) <= 5:
        return "büyük harfli kısaltma"
    if _KUCUK_ONEKLI_KISALTMA.match(sade):  # K50: K45'te mRNA/tRNA/rRNA 33 yanlış alarm (33/33 hata değil)
        return "küçük harf önekli kısaltma (mRNA, tRNA, pH)"
    if "'" in sade and sade.split("'")[0][:1].isupper():
        return "özel isim + ek"
    if kelime[0].isupper() and not BUYUK_HARF_DENETIMI:
        return "büyük harfle başlıyor (özel isim / başlık olabilir)"
    if kelime[0].isupper() and not kelime.isupper() and not _cumle_basi_mi(metin, m.start()):
        return "cümle ortasında büyük harf (özel isim)"
    if ilk and kelime[0].islower():
        return "blok başında küçük harf (önceki bloktan bölünmüş kelime olabilir)"
    if metin[m.end():m.end() + 1] in "-‐":
        return "satır sonunda bölünmüş kelime"
    if son and not metin[m.end():].strip():
        return "blok sonunda noktalamasız (sonraki bloğa bölünmüş kelime olabilir)"
    return None


# Ünlü düşmesi (TDK): bu kökler ünlüyle başlayan bir ek alınca son hecedeki dar ünlü düşer
# (nesil → nesle, şekil → şekli, ağız → ağzı, kayıt → kaydı). Düşmemiş biçim ("nesile") yazım hatasıdır.
UNLU_DUSEN_KOKLER = (
    "ağız", "akıl", "alın", "asır", "azim", "bağır", "beniz", "beyin", "boyun", "böğür", "burun", "cisim",
    "cürüm", "devir", "emir", "fikir", "gönül", "göğüs", "hapis", "hüküm", "isim", "kabir", "kahır", "karın",
    "kayıp", "kayıt", "keşif", "kısım", "kibir", "metin", "nakil", "nefis", "nehir", "nesil", "oğul", "omuz",
    "ömür", "resim", "sabır", "seyir", "sihir", "şehir", "şekil", "şükür", "vakit", "zehir", "zihin", "zikir",
    "zulüm",
)
_YUMUSAMA = {"p": "b", "t": "d", "ç": "c", "k": "ğ"}


def unlu_dusmesi_onerisi(kelime: str, denetciler: tuple[Denetci, Denetci]) -> str | None:
    """'nesile' → 'nesle'. Yalnız önerilen biçimi iki araç da tanıyorsa döner (yanlış alarm olmasın);
    araçların ikisinin de geçerli saydığı kelimeye çağrılmaz ('boyuna', 'hükümete' doğru kelimeler)."""
    kucuk = tr_kucuk(kelime)
    if "'" in kucuk or "’" in kucuk:
        return None
    for kok in UNLU_DUSEN_KOKLER:
        yumusak = kok[:-1] + _YUMUSAMA.get(kok[-1], kok[-1])
        for tam in dict.fromkeys((kok, yumusak)):
            kalan = kucuk[len(tam):]
            if not kucuk.startswith(tam) or not kalan or kalan[0] not in UNLULER:
                continue
            for govde in dict.fromkeys((kok[:-2] + kok[-1], yumusak[:-2] + yumusak[-1])):
                aday = govde + kalan
                if all(_gecerli(d, aday) for d in denetciler):
                    if kelime.isupper():
                        return tr_buyuk(aday)
                    return aday[0].upper() + aday[1:] if kelime[:1].isupper() else aday
    return None


def _ek_notu(kelime: str, denetci: Denetci) -> str:
    k = tr_kucuk(kelime)
    for ek in _AYRILABILIR_EKLER:
        if k.endswith(ek) and len(k) > len(ek) + 2 and _gecerli(denetci, k[:-len(ek)]):
            tur = "soru eki" if ek.startswith("m") else ("bağlaç 'ki'" if ek == "ki" else "bağlaç 'de/da'")
            return f" Sondaki '{ek}' ayrılınca geçerli bir kelime kalıyor: {tur} ayrı yazılmalı olabilir ('{k[:-len(ek)]} {ek}')."
    return ""


def kelime_denetimi(blok: Blok, denetciler: tuple[Denetci, Denetci],
                    atlananlar: Counter | None = None, iz: dict | None = None) -> list[Tespit]:
    """iz verilirse, her kelime için araçların kararı ve atlanma sebebi buraya yazılır
    (inceleyici bunu "adım adım" gösterir; karar mantığı yalnız burada durur)."""
    starlang, zemberek = denetciler
    metin = _WEB.sub(lambda w: " " * len(w.group(0)), blok.metin)  # konumlar korunur
    if iz is None:
        iz = {}
    iz.update(blok_durumu="denetlendi", kelimeler=[])
    if _aralikli_mi(metin):
        iz["blok_durumu"] = "aralikli"
        return []
    tespitler = []
    eslesmeler = list(_KELIME.finditer(metin))
    sonuclar = [(_gecerli(starlang, m.group(0)), _gecerli(zemberek, m.group(0))) for m in eslesmeler]
    iz["kelimeler"] = [{"kelime": m.group(0), "starlang": st, "zemberek": zb, "sebep": None}
                       for m, (st, zb) in zip(eslesmeler, sonuclar)]
    # Oran yalnız 4+ harfli kelimelerle hesaplanır: formüllerdeki tek harfli değişkenler
    # ("x", "k", "R") okuma sorunu sayılmasın
    uzunlar = [(st, zb) for m, (st, zb) in zip(eslesmeler, sonuclar) if len(m.group(0)) >= 4]
    ikisi_gecersiz = sum(1 for st, zb in uzunlar if not st and not zb)
    iz.update(uzun_kelime=len(uzunlar), ikisi_gecersiz=ikisi_gecersiz)
    if len(uzunlar) >= BLOK_MIN_KELIME and ikisi_gecersiz / len(uzunlar) > OKUMA_SORUNU_ORANI:
        iz["blok_durumu"] = "okuma_orani"
        if atlananlar is not None:
            atlananlar["PDF okuma sorunu şüphesi (blok)"] += 1
        return []
    dusmus = sum(1 for m, (st, zb) in zip(eslesmeler, sonuclar)
                 if not st and not zb and len(m.group(0)) >= 4 and m.group(0).islower()
                 and _harf_dusmus_mu(m.group(0), denetciler))
    iz["dusmus_harf"] = dusmus
    if dusmus >= DUSMUS_HARF_ESIGI:
        iz["blok_durumu"] = "dusmus_harf"
        if atlananlar is not None:
            atlananlar["PDF okuma sorunu: harf düşmüş (blok)"] += 1
        return []
    for i, (m, (st_gecerli, zb_gecerli)) in enumerate(zip(eslesmeler, sonuclar)):
        kelime = m.group(0)
        if st_gecerli and zb_gecerli:
            continue
        sebep = _atlanma_sebebi(metin, m, ilk=(i == 0), son=(i == len(eslesmeler) - 1))
        if not sebep and _RE_BIRIM_ADI.fullmatch(tr_kucuk(kelime)):
            sebep = "ölçü birimi adı (newton, watt)"
        if not sebep and _ayrac_ici_okunus_mu(metin, m, eslesmeler[:i], sonuclar[:i]):
            sebep = "yabancı adın okunuşu (ayraç içinde)"
        iz["kelimeler"][i]["sebep"] = sebep
        if sebep:
            if atlananlar is not None:
                atlananlar[sebep] += 1
            continue
        dogrusu = unlu_dusmesi_onerisi(kelime, denetciler)
        if dogrusu:
            tespitler.append(_tespit(
                blok, "unlu_dusmesi", 0.75, kelime,
                f"'{kelime}' yanlış yazılmış: bu kelimenin kökü ünlüyle başlayan bir ek alınca ortasındaki ünlü "
                f"düşer (ünlü düşmesi, TDK). Önerilen yazım: '{dogrusu}'."))
            continue
        hemfikir = not st_gecerli and not zb_gecerli
        kim = "iki araç da: Starlang ve Zemberek" if hemfikir else (
            "yalnız Starlang" if not st_gecerli else "yalnız Zemberek")
        guven = 0.75 if hemfikir else 0.25
        ek_sebep = "" if hemfikir else " (yalnız bir araç tanımadı)"
        if metin[m.start() - 1:m.start()] in _ACILIS_TIRNAK and m.start() > 0 \
                and metin[m.end():m.end() + 1] in _KAPANIS_TIRNAK and metin[m.end():m.end() + 1]:
            guven = 0.25
            ek_sebep += (f". {ORNEK_KELIME_NOTU} (ağız, eski yazım ya da yanlış yazım örneği olabilir) — "
                         f"düşük öncelik")
        tespitler.append(_tespit(
            blok, "morfoloji", guven, kelime,
            f"'{kelime}' kelimesi Türkçe kök ve ek kurallarına göre çözümlenemedi ({kim}); "
            f"yazım hatası olabilir{ek_sebep}." + _ek_notu(kelime, starlang)))
    return tespitler


# --- 2. TDK kuralları ---

def _tespit(blok: Blok, alt_tur: str, guven: float, parca: str, aciklama: str) -> Tespit:
    return Tespit(sayfa_no=blok.sayfa_no, blok_no=blok.blok_no, bbox=blok.bbox, kriter="yazim",
                  aciklama=aciklama, guven_skoru=guven, basili_sayfa_no=blok.basili_sayfa_no,
                  alt_tur=alt_tur, metin_parcasi=parca)


def buyuk_harf_i_denetimi(blok: Blok, denetciler: tuple[Denetci, Denetci]) -> list[Tespit]:
    """Tümü büyük harfli kelimelerde I/İ karışması (K41). Tümü büyük harfli bir kelime
    tr_kucuk ile geçersizken, içindeki I harfleri İ yapıldığında iki araca göre de geçerliyse.

    K50: güven 0,5 (kontrol edilecek). K44'ün 1,0'ı K42'deki 3/3'e dayanıyordu; o üç kelime de basılı sayfada
    noktalı İ çıktı (yalnız PDF'in metin katmanı farkı). 13 kitapta bu kuralın doğrulanmış gerçek hatası yok.
    Basılı harfi noktalı İ olanları dusuk_oncelik/pdf_parcasi.basili_i_isaretle düşük önceliğe indirir.
    Kelime sınırı her harfe (É gibi yabancı harfler dahil), rakama ve alt çizgiye göre alınır ('ÉLISE',
    adres içindeki 'DIJITAL_')."""
    if _aralikli_mi(blok.metin):
        return []
    tespitler = []
    for m in re.finditer(r"(?<!\w)[A-ZÇĞİÖŞÜIİ]{4,}(?!\w)", blok.metin):
        kelime = m.group(0)
        sade = kelime.replace("’", "'")
        if len(kelime) <= 3 or sade.lower() in KISALTMALAR or "I" not in kelime:
            continue
        dogrudan = tr_kucuk(kelime)
        if _gecerli(denetciler[0], dogrudan) and _gecerli(denetciler[1], dogrudan):
            continue
        i_indisleri = [idx for idx, ch in enumerate(kelime) if ch == "I"]
        if len(i_indisleri) > 4:
            continue
        bulunan_aday = None
        for r in range(1, len(i_indisleri) + 1):
            for comb in itertools.combinations(i_indisleri, r):
                chars = list(dogrudan)
                for idx in comb:
                    chars[idx] = "i"
                aday = "".join(chars)
                if _gecerli(denetciler[0], aday) and _gecerli(denetciler[1], aday):
                    bulunan_aday = aday
                    break
            if bulunan_aday:
                break
        if bulunan_aday:
            tespitler.append(_tespit(
                blok, "buyuk_harf_i", 0.5, kelime,
                f"Büyük harfle yazılan '{kelime}' kelimesinde 'I'/'İ' karışması olabilir "
                f"(doğrusu '{bulunan_aday.upper()}' olabilir)."
            ))
    return tespitler


NISPET_SOZLUK = {
    "milli": "millî",
    "gayrimilli": "gayrimillî",
    "millilik": "millîlik",
    "millilesme": "millîleşme",
    "millilestirme": "millîleştirme",
}
_RE_NISPET = re.compile(r"\b(milli|gayrimilli|millilik|millilesme|millilestirme)\b")


def nispet_i_denetimi(bloklar: list[Blok], kitap_bloklari: list[Blok] | None = None) -> list[Tespit]:
    """Nispet î'si (düzeltme işareti) eksikliği denetimi (K41).

    TDK'ye göre nispet eki düzeltme işaretiyle yazılması gereken sınırlı listedeki
    kelimeleri denetler. Bir kitapta aynı yazım çok kez geçiyorsa her geçişi ayrı tespit
    yapmaz; kitap başına ilk geçişte tek bir tespit ve geçiş sayısı notu üretir.
    """
    sayac = Counter()
    ilk_blok = {}
    kaynak = kitap_bloklari or bloklar
    for b in kaynak:
        if b.tur not in ("paragraf", "kisa"):
            continue
        metin = tr_kucuk(b.metin)
        for m in _RE_NISPET.finditer(metin):
            kelime = m.group(1)
            sayac[kelime] += 1
            if kelime not in ilk_blok:
                orijinal_m = re.search(rf"\b{re.escape(kelime)}\b", b.metin, re.I)
                parca = orijinal_m.group(0) if orijinal_m else kelime
                ilk_blok[kelime] = (b, parca)
    tespitler = []
    hedef_idler = {id(b) for b in bloklar}
    for kelime, sayi in sayac.items():
        b, parca = ilk_blok[kelime]
        if id(b) not in hedef_idler:
            continue
        dogru = NISPET_SOZLUK[kelime]
        if parca.isupper():
            dogru_bicim = tr_buyuk(dogru)
        elif parca[:1].isupper():
            dogru_bicim = dogru.capitalize()
        else:
            dogru_bicim = dogru
        not_metin = f" (bu yazım kitapta {sayi} kez geçiyor)" if sayi > 1 else ""
        tespitler.append(_tespit(
            b, "duzeltme_isareti_nispet", 0.5, parca,
            f"'{parca}' yazımında düzeltme işareti eksik ('{dogru_bicim}' olmalı, TDK){not_metin}."
        ))
    return tespitler


_RAKAM_HARF_BIRIMLER = {
    "puan", "derece", "kelvin", "volt", "watt", "ohm", "amper", "joule", "kalori", "kcal",
    "km", "cm", "mm", "nm", "pm", "m", "kg", "g", "mg", "ton", "litre", "ml",
    "sn", "saniye", "dakika", "dk", "saat", "gün", "hafta", "ay", "yıl",
    "kişi", "adet", "tane", "net", "kat", "oranında", "cinsinden", "seviyesi",
    "ile", "veya", "ve", "ila", "hariç", "dışında",
}
_RE_TEK_0 = re.compile(r"(?:^|(?<=[\s(«“]))0\s+([a-zçğıöşü]{3,})")
_RE_KELIME_ICI_0 = re.compile(r"\b([a-zA-ZçğıöşüÇĞİÖŞÜ]+0[a-zA-ZçğıöşüÇĞİÖŞÜ]+)\b")
_RE_KELIME_BASI_0 = re.compile(r"(?<![a-zA-ZçğıöşüÇĞİÖŞÜ0-9])0([a-zçğıöşü]{3,})\b")

# K44: Dokuz küçük kural için sabitler ve desenler
YONERGE_EMIRLERI = {
    "yazınız", "veriniz", "açıklayınız", "belirtiniz", "söyleyiniz", "tartışınız",
    "bulunuz", "yapınız", "cevaplayınız", "gösteriniz", "anlatınız", "inceleyiniz",
    "karşılaştırınız", "değerlendiriniz", "hazırlayınız", "doldurunuz", "yorumlayınız",
    "sıralayınız", "tamamlayınız",
}
YANLIS_KELIME_SOZLUGU = {
    "coğrafik": "coğrafi",
}
_RE_BITISIK_RAKAM = re.compile(r"(?<![A-Za-zÇĞİÖŞÜçğıöşüÂÎÛâîû0-9_])([A-ZÇĞİÖŞÜ][a-zçğıöşüâîû]{2,})(\d+)\b")
_RE_YIL_VIRGUL = re.compile(r"(?<![0-9.,%])\b((?:1\d{3}|20\d{2}|2100)),((?:1\d{3}|20\d{2}|2100))\b(?![0-9.,])")
_RE_LISTE_VIRGUL = re.compile(r"(?<![0-9.,%])\b(\d+),(\d+),\s+(\d+)\b(?![0-9,])")
# K59: mekanik olarak denetlenebilen virgül kuralları
_H = "A-Za-zÇĞİÖŞÜçğıöşüÂÎÛâîû"
# Boşluk + virgül ('su , kaybedilen'). Art arda virgül (', ,' boşluk doldurma), tek harf ve virgüle bitişik
# rakam (',3 5': formüldeki kesirli sayının metin katmanında kaymış virgülü) hariç.
_RE_VIRGUL_ONCE_BOSLUK = re.compile(rf"(?<![{_H}])([{_H}][{_H}’']+)[ \t]+,(?![ \t]*,)(?=[ \t]*[{_H}(“\"]|[ \t]+[0-9])")
# Sıralamada son öğeyi bağlayan 've'den önce virgül ('fizik, kimya, ve biyoloji')
_RE_VE_ONCESI_VIRGUL = re.compile(rf"(?<![{_H}0-9.])[{_H}0-9]+, ([{_H}0-9]+), ve (?=[{_H}0-9])")
# Kesirli sayıda virgül yerine nokta: yüzde ('%1.06') ya da ölçü birimi ('2.5 kg')
_BIRIMLER = (r"(?:mg|g|kg|mm|cm|dm|m|km|mL|ml|cL|dL|L|°C|ºC|kJ|J|kcal|cal|kW|W|V|kPa|Pa|atm|mol|Hz|nm|"
             r"µm|μm|sn|dk|saat|ton|litre|metre)")
_RE_ONDALIK_YUZDE = re.compile(r"%\s?\d+\.\d{1,2}(?![\d.])")
_RE_ONDALIK_BIRIM = re.compile(rf"(?<![\d.])\d+\.\d{{1,2}}\s?{_BIRIMLER}(?![{_H}0-9.])")
_RE_NUMARA_ONCESI = re.compile(r"(?:Görsel|Tablo|Şekil|Grafik|Harita|Resim|Fotoğraf|Şema|Ünite|Bölüm|Etkinlik|Soru|"
                               r"Konu|Örnek|Madde|Ek|Sayfa|s\.)\s*$")
# Sıralı cümle: çekimli fiil + 'bu yüzden / bu nedenle / dolayısıyla' arasında virgül yok. Geçmiş zaman
# (-dı/-tı) iyelikli isimle ('sanatı dolayısıyla'), geniş zaman çoğul isimle karıştığı için alınmaz.
_RE_SIRALI_CUMLE = re.compile(
    rf"(?<![{_H}])([a-zçğıöşüâîû]{{3,}}(?:d[ıiuü]r|t[ıiuü]r|m[ıiuü]ş|m[ae]z|m[ae]kt[ae]|[ıiuü]yor|yor))"
    rf" (bu yüzden|bu nedenle|bu sebeple|bu sebepten|dolayısıyla)(?![{_H}])")
_SIRALI_CUMLE_DISI = {"kültür", "tür", "satır", "hatır", "yatır", "batır", "namaz", "geçmiş", "yemiş", "ermiş",
                      "kemer", "devir", "zamir"}
# K63: son bağımsız ölçümde (K52) kaçan hata türlerinden kesin karar verilebilenler.
# Tarihî dönem adları büyük harfle başlar (TDK, büyük harflerin kullanıldığı yerler, madde 24: "Lale Devri",
# "Tanzimat Dönemi'nde", "Cilalı Taş Devri"). Yalnız bu listedeki adlar; "Osmanlı dönemi" gibi tanımlayıcı
# kullanımlar ve çoğul ("buzul dönemleri") alınmaz.
_DONEM_ADLARI = ("Tanzimat", "Lale", "Lâle", "Cahiliye", "Buzul", "Millî Edebiyat", "Milli Edebiyat", "Servetifünun",
                 "Cilalı Taş", "Yontma Taş", "Fetret", "Meşrutiyet", "Tunç", "Demir", "Bakır", "Maden",
                 # K75: sıfat olan çağ adları ('Neolitik Dönem', 'Paleolitik Çağ'; TDK: Cilalı Taş Devri)
                 "Neolitik", "Paleolitik", "Mezolitik", "Kalkolitik")
_SIFAT_DONEM = {"Neolitik", "Paleolitik", "Mezolitik", "Kalkolitik"}
_RE_DONEM_ADI = re.compile(
    rf"(?<![{_H}])({'|'.join(_DONEM_ADLARI)}) (dönem|devr|devir|çağ)([a-zçğıöşü]*)(?![{_H}])")
# Noktalı virgül sıfat-fiilden ('kullanılan; yakıt, motor') sonra gelmez: TDK'nin saydığı üç kullanımın
# (virgüllü takımları, virgüllü sıralı cümleleri, virgüllü cümlede özneyi ayırmak) hiçbiri değildir.
# Alınmayanlar: noktalı virgülden önceki grupta virgül varsa (TDK: virgüllü takımları ayırır), sonrası kısa bir
# tanım listesiyse (sözlükçe: 'ait olan; öze, has, mahsus.') ve 'anlaşılan' (görünüşe göre) gibi zarflar.
_RE_SIFAT_FIIL_NV = re.compile(rf"(?<![{_H}])([a-zçğıöşü]{{2,}}(?:[ıiuü]l[ae]n|[ıiuü]n[ae]n|y[ae]n)|olan); (?=[a-zçğıöşü])")
_SIFAT_FIIL_NV_DISI = {"anlaşılan"}
# K71: TDK Kesme İşareti: "Kurum, kuruluş, kurul, birleşim, oturum ve iş yeri adlarına gelen ekler kesmeyle
# ayrılmaz" (Türk Dil Kurumundan, Bakanlar Kurulunun, Türkiye Büyük Millet Meclisine). Yalnız adın son kelimesi
# kurum bildiriyorsa. Alınmayanlar (yapı ya da devlet de olabilir): Müzesi, Kütüphanesi, Birliği (Sovyetler
# Birliği), Hükûmeti, Ordusu, Cephesi; 'Kilisesi' yalnız mezhep adıyla (Katolik Kilisesi kurum, Akdamar
# Kilisesi yapı).
_KURUM_SON = ("Kurumu", "Kurulu", "Kuruluşu", "Meclisi", "Bakanlığı", "Başkanlığı", "Müdürlüğü", "Bölümü",
              "Ortaklığı", "Birleşimi", "Oturumu", "Bankası", "Üniversitesi", "Fakültesi", "Derneği", "Vakfı",
              "Partisi", "Fırkası", "Cemiyeti", "Teşkilatı", "Teşkilâtı", "Örgütü", "Konseyi", "Komisyonu",
              "Komitesi", "Mahkemesi", "Lisesi", "Enstitüsü", "Akademisi", "Ajansı", "Şirketi", "Okulu")
_MEZHEP = ("Katolik", "Ortodoks", "Protestan", "Anglikan", "Ermeni", "Süryani")
_RE_KURUM_KESME = re.compile(
    rf"(?<![{_H}’'])(?:[A-ZÇĞİÖŞÜÂÎÛ][{_H}.-]*\s+){{1,6}}(?<=\s)({'|'.join(_KURUM_SON)})([’'])([a-zçğıöşü]+)"
    rf"(?![{_H}])|(?<![{_H}])(?:{'|'.join(_MEZHEP)})\s+(Kilisesi)([’'])([a-zçğıöşü]+)(?![{_H}])")
SOZLUK_TANIMI_EN_COK = 6  # noktalı virgülden sonra cümle sonuna kadar en çok bu kadar kelime: sözlük tanımı
# Tırnak uyumsuzluğu: “ ile açılıp " ile kapanan (ya da " ile açılıp ” ile kapanan) alıntı. Düz tırnağın kapanış
# olması için ardından harf gelmemeli (iç içe alıntıdaki açılış: “… de "Söğütlük" …”).
_RE_TIRNAK_UYUMSUZ = re.compile(rf"“[^“”\"\n]{{0,200}}[^\s“”\"]\"(?![{_H}])|(?<![\w])\"(?=[{_H}])[^“”\"\n]{{1,200}}”")
# Kaynakça satırı ('Demir, Ş. (2011). Tanzimat döneminde …'): yayın adları özgün yazımıyla kalır.
_RE_KAYNAKCA = re.compile(r"\((?:19|20)\d{2}[a-z]?\)\.")
# Düzeltme işareti: TDK Güncel Türkçe Sözlük'te tek yazımı şapkalı olan (ya da şapkasız olan) kelimeler
# (sozluk.gov.tr, 2026-12-15'te tek tek bakıldı). İki yazımı da madde olanlar (kar/kâr, hala/hâlâ,
# hakim/hâkim, alem/âlem) alınmaz.
SAPKA = {"kağıt": "kâğıt", "kağıd": "kâğıd", "hikaye": "hikâye", "rüzgar": "rüzgâr", "dükkan": "dükkân",
         "mekan": "mekân", "imkan": "imkân", "şikayet": "şikâyet", "hükumet": "hükûmet", "mahkum": "mahkûm",
         "katip": "kâtip", "kainat": "kâinat", "kafi": "kâfi", "tezgah": "tezgâh", "kabus": "kâbus",
         "kahya": "kâhya", "yegane": "yegâne", "dergah": "dergâh", "kase": "kâse", "nikah": "nikâh",
         "sükunet": "sükûnet", "lâle": "lale"}
_SAPKA_DISI = ("mekani", "mekano", "kafile", "kafiye", "kaset", "kased", "kasei")  # mekanizma, mekanoreseptör, kaset
_RE_SAPKA = re.compile(rf"(?<![{_H}])({'|'.join(SAPKA)})([a-zçğıöşüâîû]*)(?![{_H}])", re.I)
# K75: 'hal' sözlükte üç ayrı maddedir (çözme; sebze meyve satılan yer; tahttan indirme), 'durum' anlamı 'hâl'dir
# (sozluk.gov.tr, 2026-12-17). Yalnız durum anlamından başka okunamayan kalıplar: 'haline gelmek/getirmek',
# 'halinde', 'halini', 'haliyle', 'halleri', 'o halde' / 'olduğu halde'. Geliştirme kitaplarının hepsinde
# 'hâl' yazımı çoğunlukta.
_RE_HAL = re.compile(rf"(?<![{_H}])([Hh])al(inde|ine|ini|iyle|ler[a-zçğıöşü]*|de)(?![{_H}])")
_RE_HALDE_ONCESI = re.compile(r"(?:(?<![^\s])(?:[Oo]|[Bb]u|[Şş]u|[Hh]er|[Aa]ksi|hiçbir)|"
                              r"[a-zçğıöşü]+(?:d|t)[ıiuü]ğ[ıiuü]|[a-zçğıöşü]+[ae]n|[a-zçğıöşü]+m[ae]z)\s+$")
# K75: TDK Güncel Türkçe Sözlük'te madde olmayan, sık görülen yanlış yazımlar
SIK_YANLIS = {"itibariyle": "itibarıyla"}
_RE_SIK_YANLIS = re.compile(rf"(?<![{_H}])({'|'.join(SIK_YANLIS)})(?![{_H}])", re.I)
# 'tabii' (elbette) ile 'tabi' (bağımlı: 'kurala tabi') ayrı kelimelerdir. 'tabi ki' ve cümle başında ya da
# bağlaçtan sonra gelen 'tabi' zarftır.
_RE_TABI = re.compile(rf"(?:(?<![^\s])(?:ve|ama|fakat|ancak|yani)\s+|(?:^|[.!?…]\s+))([Tt]abi)(?=\s*,|\s+(?!ol|tut|kıl|idi|değil|ki(?![{_H}]))[a-zçğıöşü])"
                      rf"|(?<![{_H}])([Tt]abi)(?=\s+ki(?![{_H}]))")
_RE_IKI_NOKTA_BOSLUKLU = re.compile(r"\b([A-ZÇĞİÖŞÜ][a-zçğıöşüâîû]{2,})\s+:")
_RE_IKI_NOKTA_BOSLUKSUZ = re.compile(r"\b([A-ZÇĞİÖŞÜ][a-zçğıöşüâîû]{2,}):")
_RE_CIFT_NOKTA = re.compile(r"\b([A-Za-zÇĞİÖŞÜçğıöşüÂÎÛâîû]+)\.\.(?!\.)")
_KESME_EKI = (r"(?:d[ae]|t[ae]|d[ae]n|t[ae]n|nd[ae]n?|[yn]?[ae]|[yn]?[ıiuü]|[ıiuü]n|n[ıiuü]n|l[ae]|yl[ae]|"
               r"d[ıiuü]r|t[ıiuü]r|k[ıi]|[ıiuü]nd[ae]n?|[ıiuü]n[ae]|l[ae]r[ıi]?n?)")
# K46: kesme işaretinden sonra boşluk ('1953’ te', 'H2S’ dir'). Kesmeden önceki öğe rakam, yüzde, büyük harfle
# başlayan ad ya da kısaltma olmalı (tırnak içindeki kelimeden sonra gelen "de" bağlacı yakalanmasın).
_RE_KESME_BOSLUK = re.compile(
    rf"(?<![‘'])\b([0-9][0-9.,]*|%[0-9][0-9.,]*|[A-ZÇĞİÖŞÜ][\wçğıöşüâîû.]*)[’'] ({_KESME_EKI})(?![\wçğıöşüâîû’'])")
# K46: rakamdan sonra boşluk ve açılış tırnağıyla yazılmış ek ('Görsel 2.2 ‘de')
_RE_TERS_KESME = re.compile(rf"([0-9][0-9.]*) ‘({_KESME_EKI})(?![\wçğıöşüâîû’'])")
_RE_EMIR_SORU = re.compile(r"\b([A-Za-zÇĞİÖŞÜçğıöşüÂÎÛâîû]+)\?")
_RE_BIR_TAKIM = re.compile(
    r"\b(bir\s+takım)\s+([A-Za-zÇĞİÖŞÜçğıöşüÂÎÛâîû]+)(?:\s+([A-Za-zÇĞİÖŞÜçğıöşüÂÎÛâîû]+))?",
    re.I,
)
_RE_BIRIM_GR = re.compile(r"\b(\d+(?:[.,]\d+)?)\s+(gr)\b(?![a-zA-ZçğıöşüÇĞİÖŞÜ.])", re.I)
_RE_YANLIS_KELIME = re.compile(r"\b(coğrafik)\b", re.I)
_AYLAR = "Ocak|Şubat|Mart|Nisan|Mayıs|Haziran|Temmuz|Ağustos|Eylül|Ekim|Kasım|Aralık"
_RE_AY_YIL = re.compile(rf"(?<![\w-])({_AYLAR})\s?[-–]\s?((?:1[5-9]|20)\d{{2}})(?![\d-])")


_DEVLET_BAS = ("Devleti", "İmparatorluğu", "Hanlığı", "Beyliği", "Krallığı", "Kağanlığı", "Sultanlığı",
               "Cumhuriyeti")
_RE_DEVLET = re.compile(
    rf"(?<![\w])((?:[A-ZÇĞİÖŞÜ][\wçğıöşüâîû]+ )+(?:{'|'.join(_DEVLET_BAS)}))"
    r"(?:([’'])(?:[a-zçğıöşü]+)|(n[ıiuü]n|n[ae]|n[ıiuü]|nd[ae](?:n|ki)?|yl[ae]))(?![\wçğıöşü’'])")
DEVLET_EN_AZ_KESMELI = 5


def devlet_adi_kesme_denetimi(bloklar: list[Blok], kitap_bloklari: list[Blok] | None = None) -> list[Tespit]:
    """K50: Çok kelimeli devlet adına gelen ekin kesmeyle ayrılmaması ('Avrupa Hun Devletiyle' → 'Devleti'yle').
    Kesme modülü 'devlet' cins ad olduğu için (TDK kurum istisnası) bunları atlıyor. Yalnız kitap bu adları
    tutarlı biçimde kesmeyle yazıyorsa (en az 5 kesmeli ve kesmesizlerin en az 3 katı) kesmesizler işaretlenir:
    tespit hem TDK'ya hem kitabın kendi yazımına aykırıdır. Alıntıdakiler (Gençliğe Hitabe: 'Türk Cumhuriyetini')
    alıntı ayırmasıyla düşük önceliğe iner."""
    kesmeli = kesmesiz = 0
    for b in kitap_bloklari or bloklar:
        for m in _RE_DEVLET.finditer(b.metin):
            if m.group(2):
                kesmeli += 1
            else:
                kesmesiz += 1
    if kesmeli < DEVLET_EN_AZ_KESMELI or kesmeli < 3 * kesmesiz:
        return []
    tespitler = []
    for b in bloklar:
        for m in _RE_DEVLET.finditer(b.metin):
            if m.group(3):
                parca = m.group(0)
                tespitler.append(_tespit(
                    b, "devlet_adi_kesme", 0.75, parca,
                    f"Devlet adına gelen ek kesmeyle ayrılır ('{m.group(1)}’{m.group(3)}' olmalı, TDK); kitap bu "
                    f"adları {kesmeli} kez kesmeyle yazıyor."))
    return tespitler


# K72: Çok kelimeli özel ada gelen durum ekinin kesmesiz yazılması ('James Webb Uzay Teleskobundan', 'Orta Çağda').
# Kesme modülü son kelime cins ad olduğu için (teleskop, çağ) bunları atlıyor. TDK: özel adlara getirilen durum ekleri
# kesmeyle ayrılır. Yalnız kitap aynı adı başka yerde kesmeyle yazmışsa ve kesmeli yazım kesmesizden az değilse
# işaretlenir (ozel_ad_kesme gibi: hem TDK'ye hem kitabın kendi yazımına aykırı). Alınmayanlar: kurum adları (K71: kesme
# almaz), devlet adları (K50 ayrı kural), yapı/kuruluş olabilen adlar, unvanlar (Mümtaz Bey, Bilge Kağan), çoğul adlar
# (Müttefik Devletler) ve iyelik ya da yapım eki olabilen ekler ('Medeni Kanunu', 'İstiklâl Marşımız').
_AD_KELIMESI = rf"[A-ZÇĞİÖŞÜÂÎÛ][{_H}]+"
_RE_COK_KELIMELI_KESMELI = re.compile(rf"(?<![{_H}])((?:{_AD_KELIMESI} )+{_AD_KELIMESI})[’']([a-zçğıöşü]+)(?![{_H}])")
_DURUM_EKI = r"(?:n?d[ae]n?|n?t[ae]n?|[yn]?[ae]|n?[ıiuü]n|y?l[ae]|[ny][ıiuü])"
_COK_KELIMELI_DISI = (set(_KURUM_SON) | set(_DEVLET_BAS)
                      | {"Kilisesi", "Hükûmeti", "Hükümeti", "Müzesi", "Kütüphanesi", "Birliği", "Topluluğu", "Grubu",
                         "Kızılayı", "Bey", "Beğ", "Efendi", "Paşa", "Hanım", "Kağan", "Han", "Ağa", "Hoca", "Sultan",
                         "Hazretleri"})


def cok_kelimeli_ad_kesme_denetimi(bloklar: list[Blok], kitap_bloklari: list[Blok] | None = None) -> list[Tespit]:
    kaynak = kitap_bloklari or bloklar
    kesmeli = Counter()
    for b in kaynak:
        for m in _RE_COK_KELIMELI_KESMELI.finditer(b.metin):
            son = m.group(1).split()[-1]
            if son not in _COK_KELIMELI_DISI and not re.search(r"l[ae]r[ıi]?$", son):
                kesmeli[m.group(1)] += 1
    if not kesmeli:
        return []
    desenler = {ad: re.compile(rf"(?<![{_H}]){re.escape(ad)}({_DURUM_EKI})(?![{_H}’'])") for ad in kesmeli}
    kesmesiz = Counter()
    for b in kaynak:
        for ad, d in desenler.items():
            kesmesiz[ad] += len(d.findall(b.metin))
    tespitler = []
    for b in bloklar:
        if _RE_KAYNAKCA.search(b.metin):
            continue
        bulunan = []
        for ad, d in desenler.items():
            if kesmeli[ad] < kesmesiz[ad]:
                continue  # kitap adı çoğunlukla kesmesiz yazıyor: ad olarak kullanıldığı belirsiz ('Türk Edebiyatında')
            bulunan += [(ad, m) for m in d.finditer(b.metin)]
        alinan = []  # 'İkinci Dünya Savaşında' ile 'Dünya Savaşında' aynı yer: uzun olan kalır
        for ad, m in sorted(bulunan, key=lambda x: x[1].start() - x[1].end()):
            if all(m.end() <= a.start() or m.start() >= a.end() for _, a in alinan):
                alinan.append((ad, m))
        for ad, m in sorted(alinan, key=lambda x: x[1].start()):
            tespitler.append(_tespit(
                b, "cok_kelimeli_ad_kesme", 0.5, m.group(0),
                f"Özel ada gelen ek kesmeyle ayrılır ('{ad}’{m.group(1)}' olmalı, TDK); kitap bu adı başka "
                f"yerde {kesmeli[ad]} kez kesmeyle yazmış."))
    return tespitler


def iki_nokta_bosluk_denetimi(bloklar: list[Blok], kitap_bloklari: list[Blok] | None = None) -> list[Tespit]:
    """İki noktadan önce boşluk denetimi (K44).

    Yalnız kitap aynı büyük harfle başlayan kelimeyi en az 3 kez ve boşluklu yazımın en az
    3 katı sıklıkla boşluksuz ('Yönerge:') yazıyorsa boşluklu geçişleri ('Yönerge :') işaretler.
    Sözlük maddeleri ('metabolizma : …') ve çok alanlı form satırları ('Adı : … Soyadı : …') hariçtir.
    """
    bosluklu_sayac = Counter()
    bosluksuz_sayac = Counter()
    kaynak = kitap_bloklari or bloklar
    for b in kaynak:
        if b.tur not in ("paragraf", "kisa"):
            continue
        for m in _RE_IKI_NOKTA_BOSLUKSUZ.finditer(b.metin):
            bosluksuz_sayac[tr_kucuk(m.group(1))] += 1
        if len(_RE_IKI_NOKTA_BOSLUKLU.findall(b.metin)) >= 2:
            continue  # aynı blokta birden çok 'Alan :' varsa form satırıdır
        for m in _RE_IKI_NOKTA_BOSLUKLU.finditer(b.metin):
            bosluklu_sayac[tr_kucuk(m.group(1))] += 1

    uygun_kelimeler = {
        kel for kel, nb in bosluklu_sayac.items()
        if bosluksuz_sayac[kel] >= 3 and bosluksuz_sayac[kel] >= 3 * nb
    }
    if not uygun_kelimeler:
        return []

    tespitler = []
    for b in bloklar:
        if b.tur not in ("paragraf", "kisa"):
            continue
        if len(_RE_IKI_NOKTA_BOSLUKLU.findall(b.metin)) >= 2:
            continue
        for m in _RE_IKI_NOKTA_BOSLUKLU.finditer(b.metin):
            kel = tr_kucuk(m.group(1))
            if kel in uygun_kelimeler:
                parca = m.group(0)
                dogru = f"{m.group(1)}:"
                tespitler.append(_tespit(
                    b, "iki_nokta_bosluk", 0.75, parca,
                    f"'{parca}' ifadesinde iki noktadan önce boşluk bırakılmış ('{dogru}' olmalı; "
                    f"kitapta {bosluksuz_sayac[kel]} kez boşluksuz yazılmış)."
                ))
    return tespitler


def kural_denetimi(blok: Blok) -> list[Tespit]:
    metin = _WEB.sub(lambda w: " " * len(w.group(0)), blok.metin)
    tespitler = []

    # R1: noktalamadan sonra boşluk yok
    for m in re.finditer(rf"(\S*?[{_KUCUK}])([.,;:!?])(?=[{_HARF}]|\(…\)|\(\.\.\.\)|['‘’\"“”][A-ZÇĞİÖŞÜ])", metin):
        onceki_kelime = re.split(r"[^\w]", m.group(1))[-1].lower()
        sonraki = metin[m.end():m.end() + 15].split()[0] if metin[m.end():].strip() else ""
        if (onceki_kelime in KISALTMALAR or len(onceki_kelime) <= 1
                or any(c.isdigit() for c in m.group(1) + sonraki)
                or (m.group(2) == "." and re.match(r"[^\W\d_]\.", sonraki))):  # K51: kısaltma zinciri ('Brj.G.')
            continue  # kısaltma, "x,y" gibi değişken, formül/birim
        ucnokta = metin[m.end():].startswith(("(…", "(..."))
        parca = metin[max(0, m.start(2) - 12):m.end(2) + 12].strip()
        tespitler.append(_tespit(
            blok, "noktalama_bosluk", 0.5 if ucnokta else 1.0, parca,
            f"'{m.group(2)}' işaretinden sonra boşluk bırakılmamış." +
            (" Alıntıdaki (…) işaretinden önce de boşluk bırakılır; tasarım tercihi de olabilir."
             if ucnokta else "")))

    # R6: "ya da" bitişik yazılmış
    for m in re.finditer(rf"(?<![{_HARF}])[Yy]ada(?![{_HARF}])", metin):
        # Güven 0,5: "yada" nadiren "yâd" (yabancı) kelimesinin yönelme hâli olabilir
        # ("söyleme yada" — bir türküde görüldü)
        tespitler.append(_tespit(blok, "ya_da", 0.5, m.group(0),
                                 "'ya da' bağlacı ayrı yazılır ('yada' değil). Edebî metinde "
                                 "'yâda' (yabancıya) anlamında olabilir."))

    # R7: bitişik / ayrı yazım listesi
    # Bitişik yazılmış olanlar ekli de aranır ('herşeyi', 'gökcisimlerini'; K75). Boşluklu olanlar aranmaz:
    # 'bir çok' ekli aranırsa 'bir çokgen' de tutulur.
    for yanlis, dogru in BITISIK_AYRI:
        ek = "" if " " in yanlis else "[a-zçğıöşü]*"
        for m in re.finditer(rf"(?<![{_HARF}]){yanlis}({ek})(?![{_HARF}])", metin, re.I):
            if ek and m.group(0)[:1].isupper() and re.match(r"\s+[A-ZÇĞİÖŞÜ]", metin[m.end():]):
                continue  # ad ya da okunuşu ('Herbırt Vayn Boyır')
            tespitler.append(_tespit(blok, "bitisik_ayri", 1.0, m.group(0),
                                     f"'{m.group(0)}' değil, '{dogru}{m.group(1)}' yazılır (TDK)."))

    # R13: Cümle sonu noktasından sonra parantezli gönderme ve tekrar nokta (K41)
    for m in re.finditer(r"(\w+\.)(\s*\((?:Görsel|Tablo|Şekil|Grafik|Harita|Resim|Fotoğraf|Şema|Bkz\.|bkz\.)\s*[^)]+\))(\.)", metin):
        parca = m.group(0).strip()
        tespitler.append(_tespit(
            blok, "noktalama_parantez_cift_nokta", 1.0, parca,
            "Cümle sonu noktasından sonra parantezli gönderme ve tekrar nokta konulmuş "
            "(noktalardan biri fazla: parantez içi cümle değilse gönderme cümlenin içine alınmalı)."
        ))

    # R14: Çift tırnak yerine art arda iki tek tırnak (’’ veya ‘‘) (K41)
    # Basılı sayfada 2 pt arayla çift tırnak gibi göründüğünden okuyucu fark görmez (K41-ek);
    # bu nedenle düşük öncelikli (0,25) olarak işaretlenir.
    if len(metin.strip()) > 3:
        for m in re.finditer(r"(’’|‘‘)", metin):
            parca = metin[max(0, m.start() - 15):min(len(metin), m.end() + 15)].strip()
            tespitler.append(_tespit(
                blok, "noktalama_cift_tek_tirnak", 0.25, parca,
                f"Çift tırnak işareti yerine art arda iki tek tırnak ('{m.group(1)}') kullanılmış "
                f"(dizgi tercihi, basılı sayfada görünmez)."
            ))

    # R15: Ters açılış tırnağı (” yerine “) (K41)
    # Basılı sayfada fonta bağlı olarak düzgün görünebilir (K41-ek); düşük öncelik (0,25).
    for m in re.finditer(r"(?:^|[\s(\[{])(”)(?=[a-zA-ZçğıöşüÇĞİÖŞÜ])", metin):
        parca = metin[max(0, m.start() - 5):min(len(metin), m.end() + 20)].strip()
        tespitler.append(_tespit(
            blok, "noktalama_ters_tirnak", 0.25, parca,
            "Açılış tırnağı olarak kapanış tırnak karakteri ('”') kullanılmış "
            "(dizgi tercihi, basılı sayfada görünmeyebilir)."
        ))

    # R16: Rakamın harf yerine dizilmesi (0 civar / c0var vb.) (K41)
    for m in _RE_TEK_0.finditer(metin):
        sonraki = m.group(1).lower()
        if sonraki in _RAKAM_HARF_BIRIMLER:
            continue
        civardaki_sayilar = re.findall(r"\b\d+\b", metin[max(0, m.start() - 30):min(len(metin), m.end() + 30)])
        if len(civardaki_sayilar) >= 3:
            continue
        parca = m.group(0).strip()
        tespitler.append(_tespit(
            blok, "dizgi_rakam_harf", 0.5, parca,
            f"Tek başına '0' rakamı büyük 'O' harfi yerine dizilmiş olabilir ('O {m.group(1)}'?)."
        ))
    for m in _RE_KELIME_ICI_0.finditer(metin):
        parca = m.group(1)
        tespitler.append(_tespit(
            blok, "dizgi_rakam_harf", 0.5, parca,
            f"'{parca}' kelimesinde '0' rakamı harf yerine dizilmiş olabilir."
        ))
    for m in _RE_KELIME_BASI_0.finditer(metin):
        sonraki = m.group(1).lower()
        if sonraki in _RAKAM_HARF_BIRIMLER:
            continue
        parca = m.group(0)
        tespitler.append(_tespit(
            blok, "dizgi_rakam_harf", 0.5, parca,
            f"Kelime başında '0' rakamı büyük 'O' harfi yerine dizilmiş olabilir ('O{m.group(1)}'?)."
        ))

    if not _aralikli_mi(metin):
        # K44-1: Büyük harfle başlayan kelime + bitişik rakam (Form11, Tablo2; yalnız paragrafta)
        if blok.tur == "paragraf":
            for m in _RE_BITISIK_RAKAM.finditer(metin):
                tespitler.append(_tespit(
                    blok, "bitisik_rakam", 0.75, m.group(0),
                    f"'{m.group(0)}' ifadesinde kelime ile sayı arasında boşluk bırakılmamış "
                    f"('{m.group(1)} {m.group(2)}' olmalı)."
                ))

        # K44-2: İki yıl arasında boşluksuz virgül (1947,1962)
        for m in _RE_YIL_VIRGUL.finditer(metin):
            tespitler.append(_tespit(
                blok, "yil_virgul_bosluk", 0.75, m.group(0),
                f"'{m.group(0)}' ifadesinde iki yıl arasındaki virgülden sonra boşluk bırakılmamış "
                f"('{m.group(1)}, {m.group(2)}' olmalı)."
            ))

        # K44-3: Listede tutarsız virgül (11,12, 13; önünde % olan ondalıklar hariç)
        for m in _RE_LISTE_VIRGUL.finditer(metin):
            if metin[:m.start()].rstrip().endswith("%"):
                continue
            tespitler.append(_tespit(
                blok, "liste_tutarsiz_virgul", 0.75, m.group(0),
                f"'{m.group(0)}' sayı listesinde ilk virgülden sonra boşluk bırakılmamış "
                f"('{m.group(1)}, {m.group(2)}, {m.group(3)}' olmalı)."
            ))

        # K44-5: Yönerge emir kipinden sonra çift nokta (yazınız..)
        for m in _RE_CIFT_NOKTA.finditer(metin):
            if tr_kucuk(m.group(1)) in YONERGE_EMIRLERI:
                parca = m.group(0)
                tespitler.append(_tespit(
                    blok, "yonerge_cift_nokta", 0.75, parca,
                    f"'{parca}' yönerge ifadesinin sonunda yan yana iki nokta konulmuş ('{m.group(1)}.' olmalı)."
                ))

        # K44-6: Yönerge emir kipinden sonra soru işareti (örnek veriniz?)
        for m in _RE_EMIR_SORU.finditer(metin):
            if tr_kucuk(m.group(1)) in YONERGE_EMIRLERI:
                parca = m.group(0)
                tespitler.append(_tespit(
                    blok, "yonerge_soru_isareti", 0.75, parca,
                    f"Emir kipindeki '{m.group(1)}' yönergesinin sonuna soru işareti konulmuş "
                    f"('{m.group(1)}.' olmalı, TDK)."
                ))

        # K44-7: "bir takım" + sonraki iki kelimeden biri çoğul (-lar/-ler) -> "birtakım"
        for m in _RE_BIR_TAKIM.finditer(metin):
            w1 = tr_kucuk(m.group(2) or "")
            w2 = tr_kucuk(m.group(3) or "")
            if re.search(r"l[ae]r", w1) or re.search(r"l[ae]r", w2):
                parca = m.group(1)
                dogru = "Birtakım" if parca[:1].isupper() else "birtakım"
                tespitler.append(_tespit(
                    blok, "bir_takim", 0.75, parca,
                    f"'Bazı' anlamındaki '{parca}' belgisiz sıfatı bitişik yazılır ('{dogru}' olmalı, TDK)."
                ))

        # K44-8: Sayıdan sonra "gr" kısaltması (doğrusu "g")
        for m in _RE_BIRIM_GR.finditer(metin):
            parca = m.group(0)
            tespitler.append(_tespit(
                blok, "birim_gr", 0.75, parca,
                f"'{parca}' ifadesinde gram biriminin uluslararası kısaltması 'g' olarak yazılır "
                f"('{m.group(1)} g' olmalı, TDK)."
            ))

        # K44-9: Küçük TDK yanlış kelime listesi (coğrafik -> coğrafi)
        for m in _RE_YANLIS_KELIME.finditer(metin):
            parca = m.group(0)
            dogru = YANLIS_KELIME_SOZLUGU[tr_kucuk(parca)]
            if parca.isupper():
                dogru_bicim = tr_buyuk(dogru)
            elif parca[:1].isupper():
                dogru_bicim = dogru.capitalize()
            else:
                dogru_bicim = dogru
            tespitler.append(_tespit(
                blok, "yanlis_kelime", 0.75, parca,
                f"'{parca}' yerine '{dogru_bicim}' kullanılmalıdır (TDK)."
            ))

        # K46: Kesme işaretinden sonra boşluk ('1953’ te') ve rakamdan sonra ters kesme ('2.2 ‘de')
        for m in _RE_KESME_BOSLUK.finditer(metin):
            tespitler.append(_tespit(
                blok, "kesme_bosluk", 0.75, m.group(0),
                f"Kesme işaretinden sonra boşluk bırakılmış ('{m.group(1)}’{m.group(2)}' olmalı)."
            ))
        for m in _RE_TERS_KESME.finditer(metin):
            tespitler.append(_tespit(
                blok, "kesme_bosluk", 0.75, m.group(0),
                f"Ek, boşluk ve açılış tırnağıyla yazılmış ('{m.group(1)}’{m.group(2)}' olmalı)."
            ))

        # K50: ay adı ile yıl arasına kısa çizgi konmaz ('Kasım-2013' → 'Kasım 2013'); ay aralığı
        # ('Kasım-Aralık') ve yıl aralığı ('2013-2014') etkilenmez.
        for m in _RE_AY_YIL.finditer(metin):
            tespitler.append(_tespit(
                blok, "ay_yil_cizgi", 0.75, m.group(0),
                f"Ay adı ile yıl arasına kısa çizgi konmaz ('{m.group(1)} {m.group(2)}' olmalı, TDK)."
            ))

        # K59: virgül kuralları (TDK: noktalamadan önce boşluk bırakılmaz; sıralamada son öğeyi bağlayan
        # 've'den önce virgül konmaz; kesirli sayılarda virgül kullanılır; sıralı cümleler virgülle ayrılır)
        for m in _RE_VIRGUL_ONCE_BOSLUK.finditer(metin):
            parca = f"{m.group(1)} ,"
            tespitler.append(_tespit(
                blok, "virgul_once_bosluk", 0.75, parca,
                f"Virgülden önce boşluk bırakılmış ('{m.group(1)},' olmalı)."))
        for m in _RE_VE_ONCESI_VIRGUL.finditer(metin):
            parca = f"{m.group(1)}, ve"
            tespitler.append(_tespit(
                blok, "ve_oncesi_virgul", 0.75, parca,
                f"Sıralamanın son öğesini bağlayan 've'den önce virgül konmaz ('{m.group(1)} ve' olmalı)."))
        for m in [*_RE_ONDALIK_YUZDE.finditer(metin), *_RE_ONDALIK_BIRIM.finditer(metin)]:
            if _RE_NUMARA_ONCESI.search(metin[max(0, m.start() - 12):m.start()]):
                continue  # 'Görsel 1.61 A vitamini': numara, kesirli sayı değil
            parca = m.group(0)
            tespitler.append(_tespit(
                blok, "ondalik_nokta", 0.75, parca,
                f"Kesirli sayılarda nokta değil virgül kullanılır ('{parca.replace('.', ',')}' olmalı, TDK)."))
        for m in _RE_SIRALI_CUMLE.finditer(metin):
            if tr_kucuk(m.group(1)) in _SIRALI_CUMLE_DISI:
                continue
            parca = m.group(0)
            tespitler.append(_tespit(
                blok, "sirali_cumle_virgul", 0.75, parca,
                f"İki cümle '{m.group(2)}' ile bağlanırken araya virgül konur ('{m.group(1)}, {m.group(2)}' "
                f"olmalı; sıralı cümleler virgülle ayrılır, TDK)."))

        # K63: tarihî dönem adı, sıfat-fiilden sonra noktalı virgül, tırnak uyumsuzluğu, düzeltme işareti
        kaynakca = bool(_RE_KAYNAKCA.search(metin))
        for m in _RE_DONEM_ADI.finditer(metin):
            if m.group(3).startswith(("ler", "lar")) or kaynakca:
                continue  # 'buzul dönemleri': genel ad; kaynakçada yayın adı
            ad = m.group(1).replace("Lâle", "Lale")
            ikinci = {"dönem": "Dönemi", "devr": "Devri", "devir": "Devri"}.get(m.group(2), "Çağı")
            if ad in _SIFAT_DONEM:
                ikinci = {"dönem": "Dönem", "devr": "Devir", "devir": "Devir"}.get(m.group(2), "Çağ")
            tespitler.append(_tespit(
                blok, "donem_adi_buyuk", 0.75, m.group(0),
                f"Tarihî dönem adlarının her kelimesi büyük harfle başlar ('{ad} {ikinci}' olmalı; TDK örneği: "
                f"Tanzimat Dönemi'nde, Lale Devri)."))
        for m in _RE_SIFAT_FIIL_NV.finditer(metin):
            onceki_grup = re.split(r"[.;:!?]", metin[:m.start()])[-1]
            sonrasi = re.split(r"[.!?]", metin[m.end():])[0]
            if ("," in onceki_grup or m.group(1) in _SIFAT_FIIL_NV_DISI
                    or len(sonrasi.split()) <= SOZLUK_TANIMI_EN_COK):
                continue
            parca = m.group(0).strip()
            tespitler.append(_tespit(
                blok, "sifat_fiil_noktali_virgul", 0.75, parca,
                f"'{m.group(1)}' sıfat-fiilinden sonra noktalı virgül konmaz; noktalı virgül virgüllü takımları "
                f"ya da sıralı cümleleri ayırır (TDK). Gerekirse iki nokta ya da hiçbir işaret."))
        for m in _RE_TIRNAK_UYUMSUZ.finditer(metin):
            parca = m.group(0) if len(m.group(0)) <= 40 else f"{m.group(0)[:15]}…{m.group(0)[-15:]}"
            tespitler.append(_tespit(
                blok, "tirnak_uyumsuz", 0.75, parca,
                "Alıntı bir tırnak türüyle açılıp başka bir türle kapatılmış (“…” ya da \"…\" olmalı)."))
        for m in _RE_SAPKA.finditer(metin):
            kelime = m.group(0)
            kucuk = tr_kucuk(kelime)
            sonrasi = metin[m.end():m.end() + 25]
            if (kucuk.startswith(_SAPKA_DISI) or kaynakca or sonrasi.startswith(("-i", "-ı"))
                    or (kelime[:1].isupper() and re.match(r"(?:, [A-ZÇĞİÖŞÜ]\.| [A-ZÇĞİÖŞÜ]{2,})", sonrasi))):
                continue  # kaynakça, Osmanlıca tamlama ('kase-i fağfur'), kişi adı ('Kahya, E.', 'Rüzgar ÇİÇEK')
            dogru = SAPKA[tr_kucuk(m.group(1))] + m.group(2)
            if kelime[:1].isupper():
                dogru = tr_buyuk(dogru[:1]) + dogru[1:]
            tespitler.append(_tespit(
                blok, "sapka", 0.5, kelime,
                f"TDK Güncel Türkçe Sözlük'te '{dogru}' biçiminde yazılır."))
        for m in _RE_HAL.finditer(metin):
            if kaynakca or metin[m.end():m.end() + 2] in ("-i", "-ı"):
                continue
            if m.group(2) == "de" and not _RE_HALDE_ONCESI.search(metin[max(0, m.start() - 30):m.start()]):
                continue  # 'halde' yalnız 'o halde', 'olduğu halde' gibi kalıpta durum anlamındadır
            dogru = f"{m.group(1)}âl{m.group(2)}"
            tespitler.append(_tespit(
                blok, "sapka", 0.5, m.group(0),
                f"Durum anlamındaki 'hâl' düzeltme işaretiyle yazılır ('{dogru}' olmalı; TDK Güncel Türkçe Sözlük: "
                f"'hal' çözme ya da sebze meyve satılan yer, 'hâl' durum)."))
        for m in _RE_SIK_YANLIS.finditer(metin):
            if kaynakca:
                continue
            dogru = SIK_YANLIS[tr_kucuk(m.group(1))]
            tespitler.append(_tespit(
                blok, "sik_yanlis", 0.75, m.group(0),
                f"TDK Güncel Türkçe Sözlük'te '{dogru}' biçiminde yazılır; '{m.group(0)}' sözlükte yok."))
        for m in _RE_TABI.finditer(metin):
            kelime = m.group(1) or m.group(2)
            tespitler.append(_tespit(
                blok, "tabi_tabii", 0.75, kelime,
                f"'Elbette' anlamında '{kelime[0]}abii' yazılır; 'tabi' bağımlı demektir ('kurala tabi') (TDK)."))

        for m in _RE_KURUM_KESME.finditer(metin):
            if kaynakca:
                continue
            son, kesme_, ek = (m.group(1), m.group(2), m.group(3)) if m.group(1) else m.group(4, 5, 6)
            tespitler.append(_tespit(
                blok, "kurum_adi_kesme", 0.75, f"{son}{kesme_}{ek}",
                f"Kurum adına gelen ek kesmeyle ayrılmaz ('{son}{ek}' olmalı; TDK örneği: Türk Dil "
                f"Kurumundan, Bakanlar Kurulunun)."))

    if blok.tur != "paragraf" or _aralikli_mi(metin):
        return tespitler

    kelimeler = list(re.finditer(rf"[{_HARF}0-9’'.]+", metin))
    for once_m, simdi_m in zip(kelimeler, kelimeler[1:]):
        once, simdi = once_m.group(0), simdi_m.group(0).lower().rstrip(".,;:!?")
        if (any(c.isdigit() for c in once) or once.lower().rstrip(".") in KISALTMALAR
                or once.isupper() or simdi_m.group(0).isupper()):
            continue  # büyük harfli metin: harita etiketi/başlık ("KIY DA", "ER TA")
        ou = son_unlu(once)
        parca = f"{once} {simdi_m.group(0)}"
        sonraki_karakter = metin[simdi_m.end():simdi_m.end() + 1]
        # R3: bağlaç de/da "te/ta" yazılmış. "ta" aynı zamanda zarftır ("ta Uşak'tan geldik",
        # "ta eskiden" — Türk Dili ve Edebiyatı 9'da görüldü); bu yüzden "ta" yalnız
        # noktalamadan hemen önceyse ("kitap ta,") bağlaç sayılır.
        if simdi == "te" or (simdi == "ta" and sonraki_karakter in ",.;:!?"):
            tespitler.append(_tespit(blok, "bag_te_ta", 1.0, parca,
                                     "Bağlaç olan 'de/da' her zaman 'd' ile yazılır; 'te/ta' yazılmaz."))
        # R4: ayrı yazılan de/da'da ünlü uyumu
        elif simdi in ("de", "da") and ou:
            beklenen = "da" if ou in KALIN_UNLULER else "de"
            if simdi != beklenen:
                tespitler.append(_tespit(blok, "bag_de_da_uyum", 1.0, parca,
                                         f"Bağlaç ünlü uyumuna uyar: '{once} {beklenen}' olmalı."))
        # R5: ayrı yazılan soru eki mi'de ünlü uyumu
        elif ((sm := _SORU_EKI.fullmatch(simdi)) and ou and sm.group(1) != _SORU_UYUMU[ou]
              and sonraki_karakter not in "-‐"):  # "mü-" satır sonunda bölünmüş kelime
            dogru = "m" + _SORU_UYUMU[ou] + simdi[2:]
            tespitler.append(_tespit(blok, "soru_eki_uyum", 1.0, parca,
                                     f"Soru eki ünlü uyumuna uyar: '{once} {dogru}' olmalı."))
        # R8: bağlaç tekrarı
        if simdi == once.lower() and simdi in TEKRAR_EDILMEYEN:
            tespitler.append(_tespit(blok, "kelime_tekrari", 1.0, parca,
                                     f"'{simdi}' art arda iki kez yazılmış."))
    return tespitler


def kitap_kelime_sayilari(bloklar: list[Blok]) -> Counter:
    """Her kelimenin (Türkçe küçük harfle) kitapta kaç kez geçtiği."""
    return Counter(map(tr_kucuk, (k for b in bloklar for k in _KELIME.findall(b.metin))))


def kitaba_ozel_terimler(adaylar: set[str], kitap_kelimeleri: Counter,
                         starlang: Denetci) -> dict[str, str]:
    """Araçların tanımadığı ama kitapta sık tekrar eden kelimeler (K15): {kelime: terim kökü}.

    Terimin ek almış hâlleri (Biyoloji 10: villus ×9 → villusları, villuslardaki…): kelime,
    kitapta kendisi terim olan (tek başına ≥ eşik kez geçen, araçların tanımadığı) bir
    kökle başlıyorsa terim sayılır. Kökün *tek başına* sık geçmesi şartı, sık tekrarlanmayan
    bir yazım hatasının ("foksiyon" → "foksiyonun") ek almış hâllerinin terime
    dönüşmesini engeller.
    """
    terimler = {}
    for aday in adaylar:
        kok = next((aday[:i] for i in range(len(aday), 4, -1)
                    if kitap_kelimeleri[aday[:i]] >= TERIM_TEKRAR_ESIGI
                    and (i == len(aday) or not _gecerli(starlang, aday[:i]))), None)
        if kok:
            terimler[aday] = kok
    return terimler


def birlesik_paragraf(grup: list[Blok], denetciler) -> Blok:
    """Satır satır bloklara bölünmüş paragraf tek blok olarak denetlenir (satirlar.py). Tek blok
    denetlenince her satırın ilk ve son kelimesi "bölünmüş parça olabilir" diye atlanıyordu (TDE 12'de
    metnin çoğu satır blokları). Tiresi kaybolmuş kelimeler ("Ga" + "rip") birleştirilir."""
    from ..pdf_cikarma import blok_turu
    metin, _ = grup_metni(grup, bilesik_mi=lambda k: any(_gecerli(d, k) for d in denetciler),
                          parca_mi=lambda k: all(_gecerli(d, k) for d in denetciler))
    kutu = (min(x.bbox[0] for x in grup), min(x.bbox[1] for x in grup),
            max(x.bbox[2] for x in grup), max(x.bbox[3] for x in grup))
    return Blok(grup[0].sayfa_no, grup[0].blok_no, kutu, metin, grup[0].basili_sayfa_no, blok_turu(metin))


def satira_bagla(tespitler: list[Tespit], grup: list[Blok], metin: str) -> list[Tespit]:
    """Birleşik paragraftaki tespiti kelimenin bulunduğu satır bloğuna geri bağlar (blok numaraları
    değişmesin: test setleri ve notlar bloğa göre)."""
    if len(grup) == 1:
        return tespitler
    baslar = [metin.find(x.metin.strip()[:20]) for x in grup]
    sonuc = []
    for t in tespitler:
        yer = metin.find(t.metin_parcasi or "")
        i = max((j for j, bas in enumerate(baslar) if 0 <= bas <= yer), default=0)
        sonuc.append(replace(t, blok_no=grup[i].blok_no, bbox=grup[i].bbox))
    return sonuc


def analiz_et(bloklar: list[Blok], denetciler: tuple[Denetci, Denetci] | None = None,
              atlananlar: Counter | None = None,
              kitap_bloklari: list[Blok] | None = None,
              kesme_cozumleyici: "kesme.Cozumleyici | None" = None) -> list[Tespit]:
    """Paragraf ve kısa metin bloklarında yazım tespitleri (bozuk ve simge bloklar atlanır, K8).

    kitap_bloklari: yalnız bazı sayfalar denetlenirken kitabın tamamı; "kitaba özel terim"
    sayımı (K15) ve kesmeyle yazılmış adlar (K34) her zaman tüm kitaba göre yapılır.
    kesme_cozumleyici: kesme işareti denetimi (K34) için Zemberek çözümlemesi. Gerçek araçlarla
    (denetciler verilmediğinde) kendiliğinden kullanılır; testlerde sahte denetçilerle kapalıdır.
    """
    from . import kesme
    if denetciler is None:
        denetciler = varsayilan_denetciler()
        kesme_cozumleyici = kesme_cozumleyici or kesme.zemberek_analizleri
    kesmeli = kesme.kesmeli_adlar(kitap_bloklari or bloklar) if kesme_cozumleyici else None
    kelime_tespitleri, kural_tespitleri = [], []
    for grup in satir_gruplari(bloklar):
        b = grup[0] if len(grup) == 1 else birlesik_paragraf(grup, denetciler)
        if b.tur in ("paragraf", "kisa"):
            kelime_tespitleri += satira_bagla(kelime_denetimi(b, denetciler, atlananlar), grup, b.metin)
            kural_tespitleri += satira_bagla(kural_denetimi(b), grup, b.metin)
            kural_tespitleri += satira_bagla(buyuk_harf_i_denetimi(b, denetciler), grup, b.metin)
            if kesme_cozumleyici:
                kural_tespitleri += satira_bagla(kesme.kesme_denetimi(b, kesmeli, kesme_cozumleyici), grup, b.metin)

    kural_tespitleri += [t for t in kelime_tespitleri if t.alt_tur == "unlu_dusmesi"]
    kelime_tespitleri = [t for t in kelime_tespitleri if t.alt_tur != "unlu_dusmesi"]
    kural_tespitleri += nispet_i_denetimi(bloklar, kitap_bloklari)
    kural_tespitleri += iki_nokta_bosluk_denetimi(bloklar, kitap_bloklari)
    kural_tespitleri += devlet_adi_kesme_denetimi(bloklar, kitap_bloklari)
    ozel = {(t.sayfa_no, t.blok_no, t.metin_parcasi) for t in kural_tespitleri if t.alt_tur == "ozel_ad_kesme"}
    kural_tespitleri += [t for t in cok_kelimeli_ad_kesme_denetimi(bloklar, kitap_bloklari)
                         if (t.sayfa_no, t.blok_no, t.metin_parcasi.split()[-1]) not in ozel]  # 'Kül Tiginin' bir kez

    kitap_kelimeleri = kitap_kelime_sayilari(kitap_bloklari or bloklar)
    terimler = kitaba_ozel_terimler({tr_kucuk(t.metin_parcasi) for t in kelime_tespitleri},
                                    kitap_kelimeleri, denetciler[0])
    if atlananlar is not None:
        for kok in terimler.values():
            atlananlar[f"kitaba özel terim (≥{TERIM_TEKRAR_ESIGI} kez)"] += 1
            atlananlar[f"terim: {kok}"] = kitap_kelimeleri[kok]

    # Düşmüş harf (K15) sayfa düzeyinde de sayılır: İstiklal Marşı'nda her dize ayrı bir
    # blok olabildiği için blok düzeyindeki eşik tek başına yetmiyor (Biyoloji 10).
    kalan = [t for t in kelime_tespitleri if tr_kucuk(t.metin_parcasi) not in terimler]
    dusmus = [t for t in kalan if t.metin_parcasi.islower() and _harf_dusmus_mu(t.metin_parcasi, denetciler)]
    sayfa_dusmus = Counter(t.sayfa_no for t in dusmus)
    okuma_sorunlu = {id(t) for t in dusmus if sayfa_dusmus[t.sayfa_no] >= DUSMUS_HARF_ESIGI}
    if atlananlar is not None and okuma_sorunlu:
        atlananlar["PDF okuma sorunu: harf düşmüş (sayfa)"] += len(okuma_sorunlu)
    return [t for t in kalan if id(t) not in okuma_sorunlu] + kural_tespitleri


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description="Yazım ve noktalama kriteri")
    ap.add_argument("bloklar_json", type=Path)
    ap.add_argument("--hakem", action="store_true",
                    help="Kelime tespitlerini yerel dil modeline danış (K25; Ollama gerekir)")
    arg = ap.parse_args()

    atlananlar = Counter()
    bloklar = bloklari_yukle(arg.bloklar_json)
    tespitler = analiz_et(bloklar, atlananlar=atlananlar)
    kok = arg.bloklar_json.with_name(arg.bloklar_json.stem.removesuffix("_bloklar"))
    pdf = Path(f"{kok}.pdf")
    if pdf.exists():  # kitap ipuçları (K28 alıntı, K29 PDF parçası ve terim): yazı biçimleri PDF'ten okunur
        from . import dusuk_oncelik
        tespitler = dusuk_oncelik.isaretle(pdf, bloklar, tespitler)
        ipucu = Counter(filter(None, map(dusuk_oncelik.sebep, tespitler)))
        print("Düşük önceliğe inen kelime tespitleri: " + (", ".join(f"{a} {n}" for a, n in ipucu.most_common()) or "yok"))
    if arg.hakem:
        import json
        from .yazim_hakem import hakemle
        onbellek_yolu = arg.bloklar_json.with_name("yazim_hakem_onbellek.json")
        onbellek = json.loads(onbellek_yolu.read_text(encoding="utf-8")) if onbellek_yolu.exists() else {}
        try:
            tespitler = hakemle(tespitler, bloklar, onbellek=onbellek, ilerleme=print)
        finally:
            onbellek_yolu.write_text(json.dumps(onbellek, ensure_ascii=False), encoding="utf-8")
    tespitleri_kaydet(tespitler, f"{kok}_yazim_tespitler.json")

    print(f"{len(tespitler)} yazım tespiti (güven 1,0: {sum(t.guven_skoru == 1.0 for t in tespitler)})")
    for tur, n in Counter(t.alt_tur for t in tespitler).most_common():
        print(f"  {tur}: {n}")
    terimler = {s[7:]: n for s, n in atlananlar.items() if s.startswith("terim: ")}
    print("Atlanan (sahte hata önlemi): " + ", ".join(
        f"{s} {n}" for s, n in atlananlar.most_common() if not s.startswith("terim: ")))
    if terimler:
        print("Kitaba özel terimler (araçlar tanımıyor, kitapta tekrar ediyor): " + ", ".join(
            f"{k}×{n}" for k, n in sorted(terimler.items(), key=lambda x: -x[1])))


if __name__ == "__main__":
    main()
