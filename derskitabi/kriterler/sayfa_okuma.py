"""Sayfa okuma (K48): yerel dil modeli her sayfayı baştan sona okuyup yazım ve noktalama hatası önerir.

K47 taramasında gemma4, ürünün temiz blok metniyle okuduğunda 44 gerçek hatanın 18'ini buldu; 11'ini
kurallar ve morfoloji bulmuyordu (kelimeyle ilgisi olmayan dizgi hataları, kendi başına geçerli ama yanlış
kullanılmış kelimeler, virgül). Bedeli: sayfa başına birkaç aday ve ~15 sn.

İstem, şema, sıcaklık (0) ve süzgeç eşikleri K43/K47 ile aynıdır; AYARLANMAZ (değişirse ISTEM_SURUMU artar,
önbellek yenilenir). Süzgeçler (yalnızca sayfa düzeninden ya da modelin tutarsızlığından gelen sahte adaylar):
  1. kitaptaki = önerilen (yalnız kıvrık/düz tırnak ve boşluk/satır sonu dizisi uzunluğu yok sayılır; boşluk
     ekleyen/silen ya da büyük/küçük harfi düzelten öneri gerçek öneridir);
  2. fark yalnız iki nokta üst üste ve/veya satır sonu eklemek (başlık ve form satırları: "Adı Difüzyon");
  3. satır sonu kalıntısı ("yapısı-" → "yapısı", "spektru-" → "spektrum-", "hazır\\nlanması" → "hazırlanması");
  4. aynı yer için mevcut sistemin (kural, morfoloji, kesme) zaten bir tespiti var: yeni tespit üretilmez,
     mevcut tespitin açıklamasına "sayfa okuma da işaretledi" notu eklenir (öncelik değişmez).
Ayrıca kitap metninde (sayfanın bloklarında) geçmeyen aday atılır (modelin uydurduğu metin).
Tespit: kriter "yazim", alt_tur "sayfa_okuma", güven 0,5 (alıntı ya da replik içindeyse 0,25). Yazım hakemi
bu tespitlere sorulmaz (model zaten kendisi önerdi).

K52 bağımsız ölçümü (testseti/bagimsiz7_sonuclari.md, Fen Bilimleri 7 ve Sosyal Bilgiler 7): önerilerin 18/58'i
(%31) gerçek hata; A sayfalarındaki 24 gerçek hatadan 3'ünü ek olarak buldurdu (3 → 6). Ön kayıttaki ölçüt (Y4) tuttuğu
için varsayılan AÇIK (yapay zekâ hazırsa). Ölçüt sınırda tuttu: yalnız ChatGPT ile Gemini'nin hemfikir olduğu
adaylarla hesaplanınca tutmuyor (%20). Önceki ölçüm K49: %23 (14/60), varsayılan kapalıydı.

K74 bağımsız ölçümü (testseti/bagimsiz8_sonuclari.md, Fen Bilimleri 6 ve Sosyal Bilgiler 5, K73 süzgeçleriyle):
önerilerin 23/60'ı (%38) gerçek hata; 33 gerçek hatadan 6'sını ek olarak buldurdu (5 → 11). Y4 yine tuttu, varsayılan
AÇIK kalır. İkili hesapta (ChatGPT + Gemini hemfikir) yine tutmuyor (%26).

K73 (K52'den sonra): şık harfi, şapka kaldırma, kurum adına kesme ve üslup gerekçesi süzgeçleri. K52 önerilerinden
yazıldı (isabet %30 → %41); K49 önerilerinde kör denendi (bugünkü süzgeçlerle %34 → %44, gerçek hata kaybı 0).
Bağımsız ölçümü K74 (yukarıda).
"""

import hashlib
import json
import re
import unicodedata
from collections import Counter, defaultdict
from collections.abc import Callable
from dataclasses import replace
from pathlib import Path

from .. import yerel_model
from ..donanim import Bekci
from ..model import Blok, Tespit
from . import alinti
from .yazim import tr_kucuk

MODEL = "gemma4:12b-it-qat"
ISTEM_SURUMU = "k43-k47-v1"
NUM_CTX = 4096
NUM_PREDICT = 1024
AZAMI_KARAKTER = 4000
GUVEN = 0.5
ALINTI_GUVENI = 0.25
ALT_TUR = "sayfa_okuma"
MEVCUT_NOTU = "Sayfa okuma da işaretledi"
SURE_UYARISI = "Kitap başına yaklaşık 1 saat ekler (300 sayfa)."
OLCUM_NOTU = "son bağımsız ölçümde (K74) bu önerilerin %38'i gerçek hata çıktı"
ONBELLEK_ADI = "sayfa_okuma_onbellek.json"

# K43/K47 ile birebir aynı sistem istemi, soru şablonu ve JSON şeması (testseti/k43_on_kayit.md)
SISTEM = (
    "Sen Türkçe ders kitapları için çalışan bir yazım editörüsün. Bu ders kitabı sayfasında "
    "yazım, noktalama, dizgi ve yanlış kullanılmış kelime hatalarını bul. Eski metin "
    "alıntılarını, şiirleri ve ağız özelliklerini hata sayma. Her hata için kitaptaki hâlini, "
    "önerini ve kısa gerekçeni ver. Emin değilsen yazma. Sayfada hata yoksa boş liste döndür."
)
SORU_SABLONU = """Kitap ve sayfa: {baslik}

Sayfa metni:
{metin}"""
OZELLIKLER = {
    "hatalar": {
        "type": "array",
        "items": {
            "type": "object",
            "properties": {
                "kitaptaki": {"type": "string"},
                "onerilen": {"type": "string"},
                "gerekce": {"type": "string"},
            },
            "required": ["kitaptaki", "onerilen", "gerekce"],
        },
    }
}

# (sayfa başlığı, sayfa metni) -> aday listesi; cevap alınamazsa None
Okuyucu = Callable[[str, str], list[dict] | None]
SURZGEC_ADLARI = {
    "kitapta_yok": "kitap metninde geçmiyor (modelin uydurduğu metin)",
    "ayni_metin": "kitaptaki = önerilen",
    "iki_nokta_satir_sonu": "yalnız iki nokta / satır sonu farkı (sayfa düzeni)",
    "satir_sonu_tiresi": "satır sonu tiresi kalıntısı",
    "mevcut_tespit": "mevcut sistem zaten işaretlemiş (nota eklendi)",
    "tekrar": "aynı sayfada aynı aday tekrarı",
    # K50 süzgeçleri (K49 bağımsız ölçümünün yanlış alarmlarından; etkisi yeni kitapta ölçülecek)
    "kucuk_harfe_cevirme": "yalnız büyük harfi küçültüyor (başlık ve ad yazımı tercihi)",
    "pdf_karakteri": "kitaptaki metinde PDF'e özgü bozuk karakter var",
    "yapay_bosluk": "kaldırılan boşluk basılı sayfada yok (satır sonu ya da harita yazısı)",
    "kelime_degisimi": "cümleyi yeniden yazıyor (kelime ekliyor ya da siliyor)",
    "tekrar_kaldirma": "yalnız tekrarlanan kelimeyi siliyor (PDF'te iki kez çizilmiş başlık)",
    # K73 süzgeçleri (K52 önerilerinden yazıldı; K49'da kör denendi: hiçbiri gerçek hata atmadı)
    "sik_harfi": "şık harfini değiştiriyor ('ç.' → 'c.'; alfabede ç var)",
    "sapka_kaldirma": "yalnız düzeltme işaretini kaldırıyor (tarihî, kâğıt TDK yazımı)",
    "kurum_kesmesi": "kurum adına kesme ekliyor (TDK: kurum adına gelen ek kesmeyle ayrılmaz)",
    "uslup_gerekcesi": "gerekçesi üslup ya da tutarlılık tercihi ('daha yaygın', 'tutarlılık için')",
}


def sayfa_okuma_varsayilani(kullanici_secimi: bool | None = None) -> bool:
    """Kullanıcı açıkça seçtiyse onun seçimi; seçmediyse yapay zekâ (Ollama ve gemma4) hazırsa AÇIK (K52 ön kayıt
    kararı: ölçüt Y4 tuttu). Hakemle aynı modeli kullandığı için hazır olma kontrolü hakeminkiyle aynıdır."""
    if kullanici_secimi is not None:
        return bool(kullanici_secimi)
    from .yazim_hakem import hakem_varsayilani
    return hakem_varsayilani()


def _norm(metin: str) -> str:
    """Boşluk, büyük/küçük harf ve kıvrık/düz kesme farkı yok sayılır (K43/K47 eşleşme kuralıyla aynı)."""
    m = tr_kucuk(metin or "").replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"')
    return re.sub(r"\s+", "", m)


def parcalara_bol(metin: str, sinir: int = AZAMI_KARAKTER) -> list[str]:
    if len(metin) <= sinir:
        return [metin]
    parcalar, mevcut, uzunluk = [], [], 0
    for paragraf in metin.split("\n\n"):
        ek = len(paragraf) + (2 if mevcut else 0)
        if mevcut and uzunluk + ek > sinir:
            parcalar.append("\n\n".join(mevcut))
            mevcut, uzunluk = [paragraf], len(paragraf)
        else:
            mevcut.append(paragraf)
            uzunluk += ek
    if mevcut:
        parcalar.append("\n\n".join(mevcut))
    return parcalar


def sayfa_metni(sayfa_bloklari: list[Blok]) -> str:
    """Sayfanın blokları okuma sırasıyla (K47 Araç 3 ile aynı birleştirme)."""
    return "\n\n".join(b.metin for b in sayfa_bloklari if b.metin.strip())


def ollama_okuyucu(baslik: str, metin: str) -> list[dict] | None:
    """Sayfayı modele okutur. Cevap bozuksa None; Ollama hatası RuntimeError olarak yükselir."""
    adaylar = []
    for parca in parcalara_bol(metin):
        cevap = yerel_model.sohbet(MODEL, SISTEM, SORU_SABLONU.format(baslik=baslik, metin=parca), OZELLIKLER,
                                   num_predict=NUM_PREDICT, num_ctx=NUM_CTX)
        if cevap is None or not isinstance(cevap.get("hatalar"), list):
            return None
        for h in cevap["hatalar"]:
            if isinstance(h, dict):
                adaylar.append({a: str(h.get(a, "")).strip() for a in ("kitaptaki", "onerilen", "gerekce")})
    return adaylar


# --- süzgeçler -----------------------------------------------------------------------------------

def _tek_bosluk(metin: str) -> str:
    """Kıvrık/düz tırnak birleşir, boşluk ve satır sonu dizileri tek boşluğa iner (boşluk SİLİNMEZ, harf boyu korunur)."""
    m = (metin or "").replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"')
    return re.sub(r"\s+", " ", m).strip()


def ayni_mi(kitaptaki: str, onerilen: str) -> bool:
    """Model değişiklik önermiyor. Boşluk ekleme/silme ve büyük/küçük harf düzeltmesi gerçek öneridir
    ('Ksilem de' → 'Ksilemde', '1953’ te' → '1953’te', 'suv' → 'SUV'); bunlar aynı sayılmaz (Claude düzeltmesi, K48)."""
    return _tek_bosluk(kitaptaki) == _tek_bosluk(onerilen)


def iki_nokta_satir_sonu_farki_mi(kitaptaki: str, onerilen: str) -> bool:
    """Fark yalnız ':' ve/veya satır sonu EKLEMEKTEN ibaret ('Adı Difüzyon' → 'Adı: Difüzyon').
    'Yönerge :' → 'Yönerge:' gibi iki nokta öncesindeki boşluğu düzelten öneri atılmaz."""
    return (onerilen.count(":") > kitaptaki.count(":")
            and _tek_bosluk(kitaptaki.replace(":", "")) == _tek_bosluk(onerilen.replace(":", "")))


def satir_sonu_tiresi_mi(kitaptaki: str, onerilen: str) -> bool:
    """'yapısı-' → 'yapısı' (tire kalkıyor) ya da 'spektru-' → 'spektrum-' (kelime tamamlanıyor); ayrıca satır
    sonunda bölünmüş kelimenin birleştirilmesi ('hazır\\nlanması' → 'hazırlanması', sayfa düzeni)."""
    k = kitaptaki.strip()
    if "\n" in k and _tek_bosluk(re.sub(r"\s*\n\s*", "", k)) == _tek_bosluk(onerilen):
        return True
    if not k.endswith(("-", "‐")):
        return False
    kok = _norm(k[:-1])
    return bool(kok) and _norm(onerilen).rstrip("-‐").startswith(kok)


def kucuk_harfe_cevirme_mi(kitaptaki: str, onerilen: str) -> bool:
    """Fark yalnız harf boyu ve öneri büyük harfleri azaltıyor ('Bu Ünitede Öğrenilecek…' → 'bu ünitede…',
    'Hakana' → 'hakana'). K49'da bu türün 8'i de hata değildi; büyütmeler ('suv' → 'SUV') gerçek olabildiği için
    atılmaz."""
    if kitaptaki == onerilen or tr_kucuk(kitaptaki) != tr_kucuk(onerilen):
        return False
    return sum(c.isupper() for c in onerilen) < sum(c.isupper() for c in kitaptaki)


def pdf_karakteri_var_mi(kitaptaki: str) -> bool:
    """Kitaptaki metinde yazı tipine özgü (özel kullanım alanı), tanımsız ya da birleşen işaret karakteri var:
    'olacakt\\uf0f5r', 'Sur\\ufffdye', 'inanç̧'. Basılı sayfada sorun yok, PDF okuma sorunu."""
    return any(unicodedata.category(c) in ("Co", "Cn", "Mn") or c == "�" for c in kitaptaki)


def _uzaklik(a: str, b: str) -> int:
    onceki = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        simdi = [i]
        for j, y in enumerate(b, 1):
            simdi.append(min(onceki[j] + 1, simdi[j - 1] + 1, onceki[j - 1] + (x != y)))
        onceki = simdi
    return onceki[-1]


_ROMA = re.compile(r"^[IVXLCDM]+$")


def _harf_kelimeleri(metin: str) -> list[str]:
    return [tr_kucuk(w) for w in re.findall(r"[^\W\d_]+", metin) if not _ROMA.match(w)]


def kelime_degisimi_mi(kitaptaki: str, onerilen: str) -> bool:
    """Öneri cümleyi yeniden yazıyor: önerideki bir kelimenin kitapta 2 harften yakın karşılığı yok ya da kitaptaki
    bir kelime öneride yok ('iş birlikli' → 'iş birliğine dayalı', 'COVID-19' → 'Koronavirüs (COVID-19)').
    Yazım düzeltmesi bir kelimeyi birkaç harf değiştirir; birleştirme/ayırma ('Ksilem de' → 'Ksilemde') boşluk
    yok sayılarak karşılaştırılır. Roma rakamları ('XIII.' → '13.') sayılmaz."""
    k, o = _harf_kelimeleri(kitaptaki), _harf_kelimeleri(onerilen)
    if "".join(k) == "".join(o):
        return False
    yeni = any(min((_uzaklik(w, x) for x in k), default=99) > 2 for w in o)
    silinen = any(len(w) >= 3 and min((_uzaklik(w, x) for x in o), default=99) > 2 for w in k)
    return yeni or silinen


def tekrar_kaldirma_mi(kitaptaki: str, onerilen: str) -> bool:
    """Öneri yalnız tekrarlanan kelimeleri siliyor ('EKONOMİK EKONOMİK FAALİYETLER VE FAALİYETLER VE' →
    'EKONOMİK FAALİYETLER VE'; 'ÜNİTE ÜNİTE' → 'ÜNİTE'): PDF'te gölgeli/iki kez çizilmiş başlık."""
    k, o = kitaptaki.split(), onerilen.split()
    return len(o) < len(k) and set(o) == set(k) and len(set(k)) < len(k)


def yapay_bosluk_mu(rawdict: dict | None, kitaptaki: str, onerilen: str) -> bool:
    """Öneri yalnız boşluk siliyor ve silinen boşluk basılı sayfada yok: kitaptaki metin tek satırda bulunmuyorsa
    boşluk satır sonudur ('metre/' + 'saniye', 'https://doi.' + 'org/…'); tek satırdaysa harfler arası açıklık
    punto boyunun %5'inden azdır (eğri harita yazısı: 'Haz ar Deniz i'). Gerçek boşluk hatası ('Ksilem de',
    '1953’ te') basılı sayfada da görünür (~%13–28 punto)."""
    k = " ".join(kitaptaki.split())
    if rawdict is None or re.sub(r"\s", "", k) != re.sub(r"\s", "", onerilen) or len(k.split()) <= len(onerilen.split()):
        return False
    silinen = len(k.split()) - len(onerilen.split())
    for blok in rawdict["blocks"]:
        for satir in blok.get("lines", []):
            harfler = [(c, sp["size"]) for sp in satir["spans"] for c in sp["chars"]]
            j = "".join(c["c"] for c, _ in harfler).find(k)
            if j < 0:
                continue
            dar = 0
            for i in range(max(j, 1), min(j + len(k), len(harfler) - 1)):
                if harfler[i][0]["c"] == " " and harfler[i][1] > 0:
                    acik = (harfler[i + 1][0]["bbox"][0] - harfler[i - 1][0]["bbox"][2]) / harfler[i][1]
                    dar += acik < 0.05
            return dar >= silinen
    return True  # tek satırda yok: silinen boşluk satır sonu


_SIK = re.compile(r"^\s*([A-ZÇa-zç])\s*[.)]")


def sik_harfi_mi(kitaptaki: str, onerilen: str) -> bool:
    """'ç.' → 'c.' ya da 'd.', 'Ç. Aşağıda' → 'C. Aşağıda': model Türk alfabesindeki ç'yi şık sırasında atlıyor
    (a, b, c, ç, d). K52'de 3 öneri, üçü de hata değildi."""
    m1, m2 = _SIK.match(kitaptaki), _SIK.match(onerilen)
    return bool(m1 and m2 and m1.group(1) in "çÇ" and m2.group(1) != m1.group(1)
                and kitaptaki[m1.end():].strip() == onerilen[m2.end():].strip())


_SAPKASIZ = str.maketrans("âîûÂÎÛ", "aiuAİU")


def sapka_kaldirma_mi(kitaptaki: str, onerilen: str) -> bool:
    """Öneri yalnız düzeltme işaretini kaldırıyor ('Tarihî' → 'Tarihi', 'Nizâm-ı Cedîd' → 'Nizam-ı Cedid'). Nispet î ve
    sözlükteki şapkalı yazım TDK yazımıdır (K63, K64); K52 ve K49'da bu türün 4 önerisinin 4'ü de hata değildi."""
    sayi = lambda m: sum(c in "âîûÂÎÛ" for c in m)
    return (kitaptaki != onerilen and kitaptaki.translate(_SAPKASIZ) == onerilen.translate(_SAPKASIZ)
            and sayi(onerilen) < sayi(kitaptaki))


def kurum_kesmesi_mi(kitaptaki: str, onerilen: str) -> bool:
    """Öneri kurum adına gelen eki kesmeyle ayırıyor ('Millî Eğitim Bakanlığına' → 'Bakanlığı'na'). TDK: kurum,
    kuruluş, kurul adlarına gelen ekler kesmeyle ayrılmaz (K71). K52 ve K49'da 2 öneri, ikisi de hata değildi."""
    from .yazim import _RE_KURUM_KESME
    return bool(_RE_KURUM_KESME.search(onerilen)) and not _RE_KURUM_KESME.search(kitaptaki)


# Gerekçesi hata değil tercih bildiren öneriler ('daha yaygındır', 'tutarlılık açısından', 'daha doğal'). K52'de 8,
# K49'da 5 öneri; hiçbiri gerçek hata değildi.
_USLUP = re.compile(r"yaygın|tutarlılı|daha uygun|daha doğal|genellikle|okunabilirliğ|tercih edil|akıcı|anlatım",
                    re.IGNORECASE)


def uslup_gerekcesi_mi(gerekce: str) -> bool:
    return bool(_USLUP.search(gerekce or ""))


def harf_degisiyor_mu(kitaptaki: str, onerilen: str) -> bool:
    """Öneri harf ya da rakam değiştiriyor mu (yalnız noktalama/boşluk değil)?"""
    return re.sub(r"[\W_]", "", kitaptaki) != re.sub(r"[\W_]", "", onerilen)


def _eslesir(a: str, b: str) -> bool:
    x, y = _norm(a), _norm(b)
    return len(x) >= 2 and len(y) >= 2 and (x in y or y in x)


def _bulundugu_blok(kitaptaki: str, sayfa_bloklari: list[Blok]) -> Blok | None:
    aranan = _norm(kitaptaki)
    if not aranan:
        return None
    return next((b for b in sayfa_bloklari if aranan in _norm(b.metin)), None)


# --- ana akış ------------------------------------------------------------------------------------

def alintilari_bul(pdf_yolu, bloklar: list[Blok], sayfalar: set[int] | None = None) -> dict:
    """{(sayfa_no, blok_no): sebep}: alıntı ve replik blokları (ürünün alıntı ayırması; yazı biçimleri PDF'ten)."""
    if not pdf_yolu:
        return {}
    kume = {s + i for s in (sayfalar or {b.sayfa_no for b in bloklar}) for i in range(alinti.ALINTI_EN_FAZLA_SAYFA)}
    ilgili = [b for b in bloklar if b.sayfa_no in kume]
    return alinti.alinti_bloklari(ilgili, alinti.blok_bicimleri(pdf_yolu, ilgili))


def _aciklama(kitaptaki: str, onerilen: str, gerekce: str, alintida: bool) -> str:
    metin = f"Yerel dil modeli (gemma4) sayfayı okurken işaretledi: '{kitaptaki}' → '{onerilen}'."
    if gerekce:
        metin += f" Gerekçe: {gerekce}"
        if not metin.endswith((".", "!", "?")):
            metin += "."
    metin += f" Bu öneri bir dil modelinden gelir; {OLCUM_NOTU}."
    if alintida:
        metin += (f" {alinti.ALINTI_NOTU}: yazarın kendi yazımı ya da eski yazım olabilir — düşük öncelik.")
    return metin


def uygula(tespitler: list[Tespit], bloklar: list[Blok], sayfalar: set[int] | None = None,
           alintilar: dict | None = None, okuyucu: Okuyucu | None = None, onbellek: dict | None = None,
           ilerleme: Callable[[str], None] | None = None, kitap_adi: str = "Kitap",
           bekci: Bekci | None = None, pdf_yolu=None) -> tuple[list[Tespit], Counter]:
    """Sayfaları okutur; (mevcut tespitler [bazılarına not eklenmiş] + sayfa okuma tespitleri, sayaçlar) döner.
    pdf_yolu verilirse boşluk silen önerilerde basılı sayfadaki açıklığa bakılır (K50 yapay boşluk süzgeci).

    sayfalar: yalnız bu sayfalar okunur (None = hepsi). Girdi liste değişmez. Model cevap veremeyen sayfa
    atlanır (uyarı yazılır, önbelleğe alınmaz); çalışma durmaz."""
    yaz = ilerleme or (lambda _m: None)
    if okuyucu is None:
        okuyucu = ollama_okuyucu
        bekci = bekci or Bekci(yaz)
    onbellek = {} if onbellek is None else onbellek
    alintilar = alintilar or {}
    sayac = Counter()
    sonuc = list(tespitler)
    yeni = []

    sayfa_bloklari = defaultdict(list)
    for b in bloklar:
        if sayfalar is None or b.sayfa_no in sayfalar:
            sayfa_bloklari[b.sayfa_no].append(b)
    sirali = sorted(s for s, bl in sayfa_bloklari.items() if sayfa_metni(bl))
    belge, rawdictler = None, {}

    def _rawdict(sno: int) -> dict | None:
        nonlocal belge
        if sno not in rawdictler:
            import pymupdf
            belge = belge or pymupdf.open(pdf_yolu)
            rawdictler[sno] = belge[sno - 1].get_text("rawdict", flags=pymupdf.TEXTFLAGS_RAWDICT)
        return rawdictler[sno]

    for i, sno in enumerate(sirali, start=1):
        bl = sayfa_bloklari[sno]
        metin = sayfa_metni(bl)
        anahtar = json.dumps([MODEL, ISTEM_SURUMU, hashlib.sha1(metin.encode("utf-8")).hexdigest()])
        if anahtar in onbellek:
            adaylar = onbellek[anahtar]
            sayac["onbellekten"] += 1
        else:
            if bekci:
                bekci.adim()
            try:
                adaylar = okuyucu(f"{kitap_adi}, PDF s.{sno}", metin)
            except RuntimeError as e:  # model cevap veremedi: sayfa atlanır
                adaylar = None
                yaz(f"  ⚠ Sayfa {sno} okunamadı: {str(e)[:80]}")
            if adaylar is None:
                sayac["atlanan_sayfa"] += 1
                yaz(f"  ⚠ Sayfa {sno}: model geçerli cevap vermedi, sayfa atlandı")
                continue
            onbellek[anahtar] = adaylar
            sayac["model_cagrisi"] += 1
        sayac["okunan_sayfa"] += 1
        sayac["model_adayi"] += len(adaylar)

        mevcut_idx = [j for j, t in enumerate(sonuc[:len(tespitler)]) if t.sayfa_no == sno and t.metin_parcasi]
        gorulen = set()
        for a in adaylar:
            k, o, g = a.get("kitaptaki", "").strip(), a.get("onerilen", "").strip(), a.get("gerekce", "").strip()
            blok = _bulundugu_blok(k, bl)
            if blok is None:
                sayac["kitapta_yok"] += 1
            elif ayni_mi(k, o):
                sayac["ayni_metin"] += 1
            elif iki_nokta_satir_sonu_farki_mi(k, o):
                sayac["iki_nokta_satir_sonu"] += 1
            elif satir_sonu_tiresi_mi(k, o):
                sayac["satir_sonu_tiresi"] += 1
            elif kucuk_harfe_cevirme_mi(k, o):
                sayac["kucuk_harfe_cevirme"] += 1
            elif pdf_karakteri_var_mi(k):
                sayac["pdf_karakteri"] += 1
            elif tekrar_kaldirma_mi(k, o):
                sayac["tekrar_kaldirma"] += 1
            elif kelime_degisimi_mi(k, o):
                sayac["kelime_degisimi"] += 1
            elif sik_harfi_mi(k, o):
                sayac["sik_harfi"] += 1
            elif sapka_kaldirma_mi(k, o):
                sayac["sapka_kaldirma"] += 1
            elif kurum_kesmesi_mi(k, o):
                sayac["kurum_kesmesi"] += 1
            elif uslup_gerekcesi_mi(g):
                sayac["uslup_gerekcesi"] += 1
            elif pdf_yolu and yapay_bosluk_mu(_rawdict(sno), k, o):
                sayac["yapay_bosluk"] += 1
            elif (cakisan := [j for j in mevcut_idx if _eslesir(k, sonuc[j].metin_parcasi)]):
                for j in cakisan:
                    if MEVCUT_NOTU not in sonuc[j].aciklama:
                        sonuc[j] = replace(sonuc[j], aciklama=f"{sonuc[j].aciklama} {MEVCUT_NOTU}: '{k}' → '{o}'.")
                sayac["mevcut_tespit"] += 1
            elif (blok.blok_no, _norm(k)) in gorulen:
                sayac["tekrar"] += 1
            else:
                gorulen.add((blok.blok_no, _norm(k)))
                # alıntıda yalnız harf değiştiren öneri düşük önceliğe iner; noktalama/boşluk dizgi hatası alıntıda da
                # kitabın hatasıdır (K50)
                alintida = (blok.sayfa_no, blok.blok_no) in alintilar and harf_degisiyor_mu(k, o)
                sayac["alinti_dusuk"] += alintida
                yeni.append(Tespit(sayfa_no=blok.sayfa_no, blok_no=blok.blok_no, bbox=blok.bbox, kriter="yazim",
                                   aciklama=_aciklama(k, o, g, alintida),
                                   guven_skoru=ALINTI_GUVENI if alintida else GUVEN,
                                   basili_sayfa_no=blok.basili_sayfa_no, alt_tur=ALT_TUR, metin_parcasi=k))
                sayac["tespit"] += 1
        if i % 10 == 0:
            yaz(f"  sayfa okuma {i}/{len(sirali)} sayfa, {sayac['tespit']} tespit")

    atilan = ", ".join(f"{SURZGEC_ADLARI[k]} {sayac[k]}" for k in SURZGEC_ADLARI if sayac[k])
    yaz(f"Sayfa okuma: {sayac['okunan_sayfa']} sayfa okundu ({sayac['onbellekten']} önbellekten), "
        f"{sayac['model_adayi']} aday → {sayac['tespit']} tespit"
        + (f"; atılan: {atilan}" if atilan else "")
        + (f"; {sayac['atlanan_sayfa']} sayfa atlandı" if sayac["atlanan_sayfa"] else ""))
    if belge is not None:
        belge.close()
    return sonuc + yeni, sayac


def onbellek_yukle(yol: Path) -> dict:
    return json.loads(yol.read_text(encoding="utf-8")) if yol.exists() else {}


def onbellek_kaydet(onbellek: dict, yol: Path) -> None:
    yol.write_text(json.dumps(onbellek, ensure_ascii=False), encoding="utf-8")
