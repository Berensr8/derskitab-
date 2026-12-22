"""Bir incelemede yerel yapay zekâ modelinin verdiği kararları terminalde gösterir (salt okunur).

Model yeniden çalıştırılmaz: her soru ve cevabı inceleme sırasında önbelleğe kaydedildiği için
burada kayıttan okunur (aynı soru sorulsaydı, sıcaklık 0 olduğundan aynı cevap gelirdi).
Ürünün davranışını değiştirmez; sunum ve açıklama içindir.

Kullanım:
    python -m derskitabi.karar_goster "incelemeler/uctan_uca fen7 2026-12-19"
    python -m derskitabi.karar_goster "<klasör>" --kriter yazim --adet 5 --yavas
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import time
from collections import defaultdict
from pathlib import Path

from .model import Blok
from .kriterler import okunabilirlik, sayfa_okuma, tutarlilik, yazim_hakem

PROJE = Path(__file__).resolve().parents[1]
VERI = PROJE / "veri"

R = {"baslik": "\033[1;36m", "soru": "\033[33m", "cevap": "\033[32m", "sonuc": "\033[1;35m",
     "soluk": "\033[2m", "kalin": "\033[1m", "son": "\033[0m"}
BEKLE = 0.0


def renk(ad: str, metin: str) -> str:
    return f"{R[ad]}{metin}{R['son']}" if R else metin


def yaz(metin: str = "", bekle: float | None = None) -> None:
    print(metin, flush=True)
    if BEKLE:
        time.sleep(BEKLE if bekle is None else bekle)


def kisalt(metin: str, n: int) -> str:
    metin = " ".join(metin.split())
    return metin if len(metin) <= n else metin[: n - 1] + "…"


def girintili(metin: str, girinti: str = "     ", genislik: int = 100) -> None:
    satir = ""
    for kelime in metin.split():
        if len(satir) + len(kelime) + 1 > genislik:
            yaz(girinti + satir, 0)
            satir = kelime
        else:
            satir = f"{satir} {kelime}".strip()
    if satir:
        yaz(girinti + satir, 0)


def talimat(sistem: str) -> None:
    yaz(renk("soluk", "  Modele verilen talimat (her soruda aynı):"), 0)
    for s in sistem.strip().splitlines():
        girintili(s, "  │ ", 110)
    yaz()


def yukle(yol: Path):
    return json.loads(yol.read_text(encoding="utf-8")) if yol.exists() else None


def sayfa_adi(t: dict) -> str:
    b = t.get("basili_sayfa_no")
    return f"kitap s. {b} · PDF {t['sayfa_no']}" if b else f"PDF s. {t['sayfa_no']}"


def oncelik(g: float) -> str:
    return "ÖNCELİKLİ" if g >= 0.75 else "kontrol edilecek" if g >= 0.5 else "düşük öncelik (PDF'te gösterilmez)"


# ---------------------------------------------------------------- yazım hakemi
def yazim_goster(klasor: Path, bloklar: list[Blok], adet: int) -> None:
    tespitler = yukle(klasor / "yazim_tespitler.json") or []
    onbellek = yukle(VERI / "yazim_hakem_onbellek.json") or {}
    metin = {(b.sayfa_no, b.blok_no): b.metin for b in bloklar}
    kayitlar = []
    for t in tespitler:
        if t.get("alt_tur") != "morfoloji" or not t.get("metin_parcasi"):
            continue
        cumle, onceki = yazim_hakem.baglam(metin.get((t["sayfa_no"], t["blok_no"]), ""), t["metin_parcasi"])
        anahtar = json.dumps([yazim_hakem.HAKEM_MODELI, t["metin_parcasi"], cumle, onceki], ensure_ascii=False)
        if anahtar in onbellek:
            kayitlar.append((t, cumle, onceki, onbellek[anahtar]))
    # Önce "hata" kararları, sonra öbürleri: iki tür kararı da göstermek için
    kayitlar.sort(key=lambda k: (k[3].get("karar") != "hata", k[0]["sayfa_no"]))
    if adet:
        hata = [k for k in kayitlar if k[3].get("karar") == "hata"][: (adet + 1) // 2]
        diger = [k for k in kayitlar if k[3].get("karar") != "hata"][: adet - len(hata)]
        kayitlar = hata + diger

    yaz(renk("baslik", f"━━━ YAZIM HAKEMİ · model: {yazim_hakem.HAKEM_MODELI} ━━━"), 0)
    yaz(renk("soluk", "  Sözlükte bulunamayan kelimeler modele soruluyor: doğru mu yazılmış, hata mı?"), 0)
    talimat(yazim_hakem.SISTEM)
    if not kayitlar:
        yaz("  (Bu incelemede hakeme sorulan kelime yok ya da kayıt bulunamadı.)\n")
        return
    for t, cumle, onceki, c in kayitlar:
        yaz(renk("kalin", f"[{sayfa_adi(t)}]  kelime: «{t['metin_parcasi']}»"))
        yaz(renk("soru", "  ► Modele giden soru:"), 0)
        girintili(f"Kelime: {t['metin_parcasi']}")
        girintili(f"Cümle: {cumle}")
        if onceki:
            girintili(f"Önceki cümle: {kisalt(onceki, 200)}")
        yaz(renk("soluk", "  … model düşünüyor …"), BEKLE * 2)
        yaz(renk("cevap", f"  ◄ Modelin cevabı: karar = {c.get('karar')}"
                          + (f"   öneri = {c['oneri']}" if c.get("oneri") else "")), 0)
        girintili(f"Açıklama: {c.get('aciklama', '')}")
        yaz(renk("sonuc", f"  ⇒ Sistemin sonucu: güven {t['guven_skoru']:.2f} → {oncelik(t['guven_skoru'])}"))
        yaz()


# ---------------------------------------------------------------- dilsel karmaşıklık
def okunabilirlik_goster(klasor: Path, bloklar: list[Blok], sinif: int | None, adet: int) -> None:
    onbellek = yukle(VERI / "okunabilirlik_onbellek.json") or {}
    tespit_yerleri = {(t["sayfa_no"], t["blok_no"]) for t in yukle(klasor / "okunabilirlik_tespitler.json") or []}
    zor, diger = [], []
    for b in bloklar:
        if sinif is None:
            break
        c = onbellek.get(okunabilirlik.onbellek_anahtari(sinif, b.metin))
        if c:
            if (b.sayfa_no, b.blok_no) in tespit_yerleri or c.get("karar") == "ZOR":
                zor.append((b, c))
            elif b.tur == "paragraf" and len(b.metin) > 250 and c.get("karar") == "UYGUN":
                diger.append((b, c))
    yaz(renk("baslik", f"━━━ DİLSEL KARMAŞIKLIK · model: {okunabilirlik.ZORLUK_MODELI} ━━━"), 0)
    yaz(renk("soluk", f"  Her paragraf modele soruluyor: {sinif}. sınıf öğrencisi için kolay mı, uygun mu, zor mu?"), 0)
    talimat(okunabilirlik.ZORLUK_SISTEMI)
    if not zor and not diger:
        yaz("  (Kayıtlı cevap bulunamadı.)\n")
        return
    yaz(renk("soluk", f"  Bu incelemede {len(zor) + len(diger)} paragraf soruldu; "
                      f"{len(zor)} tanesine 'ZOR' dendi. Örnekler:"), 0)
    yaz()
    secim = zor[: max(1, adet // 2 + 1)] + diger[:: max(1, len(diger) // max(1, adet // 2))][: max(1, adet // 2)] \
        if adet else zor + diger
    for b, c in secim:
        etiket = f"kitap s. {b.basili_sayfa_no} · PDF {b.sayfa_no}" if b.basili_sayfa_no else f"PDF s. {b.sayfa_no}"
        yaz(renk("kalin", f"[{etiket}]  paragraf"))
        yaz(renk("soru", "  ► Modele giden soru:"), 0)
        girintili(f"Kitap: {sinif}. sınıf")
        girintili(f"Paragraf: {kisalt(b.metin, 420)}")
        yaz(renk("soluk", "  … model düşünüyor …"), BEKLE * 2)
        yaz(renk("cevap", f"  ◄ Modelin cevabı: karar = {c.get('karar')}   sebep = {c.get('sebep')}"), 0)
        girintili(f"Gerekçe: {c.get('gerekce', '')}")
        sonuc = ("zor paragraf olarak listelenir (hata değil, sadeleştirmeye aday)" if c.get("karar") == "ZOR"
                 else "listelenmez")
        yaz(renk("sonuc", f"  ⇒ Sistemin sonucu: {sonuc}"))
        yaz()


# ---------------------------------------------------------------- bilgi tutarsızlığı
def tutarlilik_goster(klasor: Path, adet: int) -> None:
    tespitler = yukle(klasor / "tutarlilik_tespitler.json")
    yaz(renk("baslik", f"━━━ BİLGİ TUTARSIZLIĞI · hakem: {tutarlilik.HAKEM_MODELI} · "
                       f"ikinci görüş: Turkish-Gemma ━━━"), 0)
    yaz(renk("soluk", "  Anlamca birbirine yakın cümle çiftleri modele soruluyor: çelişiyor mu?"), 0)
    talimat(tutarlilik.SISTEM)
    if tespitler is None:
        yaz("  (Bu inceleme klasöründe bilgi tutarsızlığı kaydı yok.)\n")
        return
    onbellek = yukle(VERI / "tutarlilik_onbellek.json") or {}
    adaylar = yukle(klasor / "tutarlilik_adaylar.json")
    cift_sayisi = len(adaylar) if isinstance(adaylar, list) else None
    if cift_sayisi:
        yaz(renk("soluk", f"  Bu incelemede {cift_sayisi} cümle çifti karşılaştırıldı; "
                          f"{len(tespitler)} tanesi uyarı oldu."), 0)
        yaz()
    # Uyarı olan çiftler + birkaç 'uyumlu' örnek
    gosterilecek = []
    for t in tespitler:
        tirnak = re.findall(r'"(.+?)"(?= ile | çelişiyor)', t["aciklama"])
        if len(tirnak) >= 2:
            gosterilecek.append((t, tirnak[0], tirnak[1]))
    for t, a, b in gosterilecek[: adet or None]:
        yaz(renk("kalin", f"[{sayfa_adi(t)}]  cümle çifti"))
        yaz(renk("soru", "  ► Modele giden soru:"), 0)
        girintili(f"Cümle 1: {a}")
        girintili(f"Cümle 2: {b}")
        cevaplar = model_cevaplari(onbellek, a, b)
        yaz(renk("soluk", "  … modeller düşünüyor …"), BEKLE * 2)
        for ad, c in cevaplar:
            yaz(renk("cevap", f"  ◄ {ad}: karar = {c.get('karar')}"), 0)
            if c.get("aciklama"):
                girintili(f"Açıklama: {c['aciklama']}")
        yaz(renk("sonuc", f"  ⇒ Sistemin sonucu: güven {t['guven_skoru']:.2f} → {oncelik(t['guven_skoru'])}"))
        yaz()
    if isinstance(adaylar, list):
        ciftler = [(x["a"]["metin"], x["b"]["metin"]) for x in adaylar if "a" in x and "b" in x]
        ornek = 0
        for a, b in ciftler:
            cevaplar = model_cevaplari(onbellek, a, b)
            if ornek >= 2 or not cevaplar or any(c.get("karar") != "uyumlu" or not c.get("aciklama")
                                                 for _m, c in cevaplar):
                continue
            yaz(renk("kalin", "[örnek]  çelişki bulunmayan bir çift"))
            yaz(renk("soru", "  ► Modele giden soru:"), 0)
            girintili(f"Cümle 1: {kisalt(a, 300)}")
            girintili(f"Cümle 2: {kisalt(b, 300)}")
            for model, c in cevaplar:
                yaz(renk("cevap", f"  ◄ {model}: karar = {c['karar']}"), 0)
                girintili(f"Açıklama: {c['aciklama']}")
            yaz(renk("sonuc", "  ⇒ Sistemin sonucu: uyarı yok"))
            yaz()
            ornek += 1


_DIZIN = None


def model_cevaplari(onbellek: dict, a: str, b: str) -> list[tuple[str, dict]]:
    """Çift için her modelin kayıtlı cevabı; birden çok istem sürümü varsa açıklamalı ve bağlamlı olanı."""
    global _DIZIN
    if _DIZIN is None:
        _DIZIN = defaultdict(list)
        for k, c in onbellek.items():
            anahtar = json.loads(k)
            if len(anahtar) >= 4:
                _DIZIN[frozenset(anahtar[2:4])].append((anahtar, c))
    secili: dict[str, tuple[int, dict]] = {}
    for anahtar, c in _DIZIN.get(frozenset((a, b)), []):
        ad = "gemma4" if "gemma4" in anahtar[0] else "Turkish-Gemma" if "Turkish" in anahtar[0] else anahtar[0]
        puan = (2 if anahtar[1] else 0) + (1 if len(anahtar) > 4 else 0)
        if ad not in secili or puan > secili[ad][0]:
            secili[ad] = (puan, c)
    return [(ad, secili[ad][1]) for ad in sorted(secili, key=lambda m: m != "gemma4")]


# ---------------------------------------------------------------- sayfa okuma
def sayfa_okuma_goster(klasor: Path, bloklar: list[Blok], adet: int) -> None:
    tespitler = [t for t in yukle(klasor / "yazim_tespitler.json") or [] if t.get("alt_tur") == sayfa_okuma.ALT_TUR]
    onbellek = yukle(VERI / sayfa_okuma.ONBELLEK_ADI) or {}
    sayfa_bloklari = defaultdict(list)
    for b in bloklar:
        sayfa_bloklari[b.sayfa_no].append(b)
    yaz(renk("baslik", f"━━━ SAYFA OKUMA · model: {sayfa_okuma.MODEL} ━━━"), 0)
    yaz(renk("soluk", "  Sayfanın metni bütün olarak modele veriliyor; model bulduğu hataları listeliyor."), 0)
    talimat(sayfa_okuma.SISTEM)
    sayfalar = sorted({t["sayfa_no"] for t in tespitler})[: adet or None]
    if not sayfalar:
        yaz("  (Bu incelemede sayfa okuma önerisi yok.)\n")
        return
    for sno in sayfalar:
        metin = sayfa_okuma.sayfa_metni(sayfa_bloklari[sno])
        anahtar = json.dumps([sayfa_okuma.MODEL, sayfa_okuma.ISTEM_SURUMU, hashlib.sha1(metin.encode("utf-8")).hexdigest()])
        cevap = onbellek.get(anahtar)
        yaz(renk("kalin", f"[PDF s. {sno}]  sayfa ({len(metin)} karakter)"))
        yaz(renk("soru", "  ► Modele giden sayfa metni (başı):"), 0)
        girintili(kisalt(metin, 300))
        yaz(renk("soluk", "  … model sayfayı okuyor …"), BEKLE * 3)
        if cevap is None:
            yaz("  (kayıt bulunamadı)\n")
            continue
        yaz(renk("cevap", f"  ◄ Modelin cevabı: {len(cevap)} öneri"), 0)
        for h in cevap:
            girintili(f"• «{h.get('kitaptaki', h.get('hata', ''))}» → «{h.get('onerilen', '')}»  ({h.get('gerekce', '')})")
        kalan = [t for t in tespitler if t["sayfa_no"] == sno]
        yaz(renk("sonuc", f"  ⇒ Sistemin sonucu: süzgeçlerden geçen {len(kalan)} öneri listelendi "
                          f"(güven 0,5 → kontrol edilecek)"))
        yaz()


def main() -> None:
    global BEKLE, R
    sys.stdout.reconfigure(encoding="utf-8")
    if sys.platform == "win32":
        import os
        os.system("")  # Windows konsolunda renk kodlarını açar
    ap = argparse.ArgumentParser(description="İncelemede modelin verdiği kararları kayıttan gösterir")
    ap.add_argument("klasor", type=Path, help="İnceleme çıktı klasörü (incelemeler/...)")
    ap.add_argument("--kriter", choices=["yazim", "sayfa_okuma", "okunabilirlik", "tutarlilik", "hepsi"],
                    default="hepsi")
    ap.add_argument("--adet", type=int, default=4, help="Her bölümde kaç örnek (0 = hepsi)")
    ap.add_argument("--yavas", action="store_true", help="Satırları yavaş yaz (canlı görünüm)")
    ap.add_argument("--renksiz", action="store_true")
    a = ap.parse_args()
    BEKLE = 0.25 if a.yavas else 0.0
    if a.renksiz:
        R = {}
    klasor = a.klasor if a.klasor.is_absolute() else PROJE / a.klasor
    ayar = yukle(klasor / "ayar.json") or {}
    bloklar = [Blok(**{k: v for k, v in d.items() if k in Blok.__dataclass_fields__})
               for d in yukle(klasor / "bloklar.json") or []]
    sayfalar = set(ayar.get("sayfalar") or [])
    if sayfalar:
        bloklar = [b for b in bloklar if b.sayfa_no in sayfalar]

    yaz(renk("kalin", f"Kitap: {ayar.get('kitap_adi', klasor.name)} · {ayar.get('sayfa_metni', '')} · "
                      f"{ayar.get('sinif', '?')}. sınıf"), 0)
    yaz(renk("soluk", "Not: Model şu an çalıştırılmıyor. İncelemede sorulan sorular ve modelin cevapları kayıttan "
                      "(önbellek) okunuyor; sıcaklık 0 olduğu için aynı soru yine aynı cevabı alır."), 0)
    yaz()
    k = a.kriter
    if k in ("yazim", "hepsi"):
        yazim_goster(klasor, bloklar, a.adet)
    if k in ("sayfa_okuma", "hepsi"):
        sayfa_okuma_goster(klasor, bloklar, min(a.adet, 2) if a.adet else 0)
    if k in ("okunabilirlik", "hepsi"):
        okunabilirlik_goster(klasor, bloklar, ayar.get("sinif"), a.adet)
    if k in ("tutarlilik", "hepsi"):
        tutarlilik_goster(klasor, a.adet)


if __name__ == "__main__":
    main()
