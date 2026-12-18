"""K53: kitabın cümle havuzu ve yerleştirme/eşleşme kuralı (ön kayıt §2, "Yerleştirme").

A okuyucularının alıntıladığı cümleler ve sistemin aday çiftleri aynı havuzda, aynı kuralla bulunur; kurula
giden çevre metni de ikisi için aynı kuralla üretilir (kaynak belli olmasın).
"""
import re
from dataclasses import dataclass
from difflib import SequenceMatcher
from functools import lru_cache
from pathlib import Path

from k53_ortak import PROJE

from derskitabi.kayit import bloklari_yukle
from derskitabi.kriterler.okunabilirlik import cumlelere_bol
from derskitabi.satirlar import grup_metni, satir_gruplari

ESIK = 0.75
EN_AZ_ICERME = 30


@dataclass(frozen=True)
class HavuzCumlesi:
    sayfa: int
    metin: str
    grup: int  # havuzdaki paragraf numarası
    yer: int  # paragraf metnindeki başlangıç


def norm(s: str) -> str:
    s = s.replace("İ", "i").replace("I", "ı").lower()
    return re.sub(r"\W+", " ", s).strip()


BLOK_YOLU: dict[str, Path] = {}  # kitap → blok dosyası; yoksa veri/<kitap>_bloklar.json (K74 kitapları veri/bagimsiz8/'de)


@lru_cache(maxsize=None)
def havuz(kitap: str) -> tuple[list[str], dict[int, list[HavuzCumlesi]], list[int]]:
    """(paragraf metinleri, sayfa → cümleler, paragrafın ilk sayfası). Cümle, başladığı bloğun sayfasına bağlanır
    (tutarlilik.py gibi)."""
    bloklar = bloklari_yukle(BLOK_YOLU.get(kitap, PROJE / "veri" / f"{kitap}_bloklar.json"))
    paragraflar, sayfalar, p_sayfa = [], {}, []
    for grup in satir_gruplari(bloklar):
        metin, baslar = grup_metni(grup)
        if not metin.strip():
            continue
        g = len(paragraflar)
        paragraflar.append(metin)
        p_sayfa.append(grup[0].sayfa_no)
        ara = 0
        for c in cumlelere_bol(metin):
            yer = metin.find(c, ara)
            if yer < 0:
                yer = max(0, metin.find(c))
            ara = yer + len(c)
            b = grup[max(i for i, bas in enumerate(baslar) if bas <= yer)]
            sayfalar.setdefault(b.sayfa_no, []).append(HavuzCumlesi(b.sayfa_no, c, g, yer))
    return paragraflar, sayfalar, p_sayfa


def benzerlik(a: str, b: str) -> float:
    na, nb = norm(a), norm(b)
    if not na or not nb:
        return 0.0
    kisa, uzun = sorted((na, nb), key=len)
    if len(kisa) >= EN_AZ_ICERME and kisa in uzun:
        return 1.0
    return SequenceMatcher(None, na, nb, autojunk=False).ratio()


def yerlestir(kitap: str, sayfa: int, alinti: str, komsu: int = 1) -> tuple[HavuzCumlesi | None, float]:
    """Alıntıya en benzeyen kitap cümlesi (sayfa ± komsu). Eşik altındaysa (None, en iyi skor)."""
    _, sayfalar, _ = havuz(kitap)
    en, skor = None, 0.0
    for s in range(sayfa - komsu, sayfa + komsu + 1):
        for c in sayfalar.get(s, []):
            sk = benzerlik(alinti, c.metin)
            if sk > skor:
                en, skor = c, sk
    return (en, skor) if skor >= ESIK else (None, skor)


AYRAC = " / "  # ayrı satır ya da kutu (puanlama tablosu hücresi, şık, madde)


def cevre(kitap: str, c: HavuzCumlesi, once: int = 300, sonra: int = 200) -> str:
    """Cümlenin önünden ~once, ardından ~sonra karakter. Paragrafın yanına aynı sayfadaki komşu paragraflar " / " ile
    eklenir; böylece tablo hücresi, şık ya da madde gibi tek satırlık paragraflarda da çevre görünür (K53, kurul
    öncesi düzeltme). Uzun paragrafta sonuç eskisiyle aynıdır."""
    paragraflar, _, p_sayfa = havuz(kitap)
    ilk = son_g = c.grup
    while ilk > 0 and p_sayfa[ilk - 1] == c.sayfa:
        ilk -= 1
    while son_g + 1 < len(paragraflar) and p_sayfa[son_g + 1] == c.sayfa:
        son_g += 1
    parcalar = [paragraflar[g].replace("\n", " ") for g in range(ilk, son_g + 1)]
    akis = AYRAC.join(parcalar)
    yer = sum(len(p) + len(AYRAC) for p in parcalar[:c.grup - ilk]) + c.yer
    bas, son = max(0, yer - once), min(len(akis), yer + len(c.metin) + sonra)
    return ("…" if bas > 0 else "") + akis[bas:son] + ("…" if son < len(akis) else "")


def ayni_cumle(x: HavuzCumlesi, sayfa: int, metin: str) -> bool:
    """Eşleşme kuralı: aynı sayfa ve yerleştirme benzerliği ≥ eşik."""
    return x.sayfa == sayfa and benzerlik(x.metin, metin) >= ESIK


def ayni_cift(c1: HavuzCumlesi, c2: HavuzCumlesi, d1: tuple[int, str], d2: tuple[int, str]) -> bool:
    """İki tarafı da (sırası önemsiz) eşleşen çift."""
    return ((ayni_cumle(c1, *d1) and ayni_cumle(c2, *d2)) or (ayni_cumle(c1, *d2) and ayni_cumle(c2, *d1)))
