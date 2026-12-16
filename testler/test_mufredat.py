"""Müfredat uyumu testleri (K31). Çalıştırma: python -m unittest -v"""

import unittest

import numpy as np

from derskitabi.kriterler import mufredat
from derskitabi.kriterler.mufredat import Cikti
from derskitabi.model import Blok

PARAGRAFLAR = [
    "Fotosentez, bitkilerin ışık enerjisini kullanarak karbondioksit ve sudan glikoz ürettiği süreçtir ve kloroplastta gerçekleşir.",
    "Ekosistemde enerji akışı üreticilerden tüketicilere doğru besin zinciri boyunca gerçekleşir ve her basamakta enerji azalır.",
    "Hücre zarı seçici geçirgen bir yapıdır; maddeler hücreye aktif taşıma ve pasif taşıma yollarıyla girip çıkar.",
]
BLOKLAR = [Blok(10 + i, 1, (50, 100, 500, 160), m, str(10 + i), "paragraf") for i, m in enumerate(PARAGRAFLAR)]


def sahte_gomucu(metinler):
    """Anahtar kelimelere göre üç boyutlu vektör: fotosentez, ekosistem, hücre zarı."""
    return np.array([[1.0 * ("fotosentez" in m.lower()) + 0.01, 1.0 * ("ekosistem" in m.lower()) + 0.01,
                      1.0 * ("zar" in m.lower() or "taşıma" in m.lower()) + 0.01] for m in metinler])


def _turkce_font():
    """Türkçe harfleri çizebilen bir sistem yazı tipi (Windows: Arial)."""
    from pathlib import Path
    for yol in (Path("C:/Windows/Fonts/arial.ttf"), Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf")):
        if yol.exists():
            return str(yol)
    raise unittest.SkipTest("Türkçe yazı tipi bulunamadı")


class ProgramTesti(unittest.TestCase):
    def test_kavram_ek_alabilir_ve_cok_kelimeli(self):
        sayfalar = mufredat.kavram_sayfalari(["aktif taşıma", "ökaryot", "besin zinciri"], BLOKLAR)
        self.assertEqual(sayfalar, {"aktif taşıma": [12], "ökaryot": [], "besin zinciri": [11]})
        self.assertTrue(mufredat._kavram_deseni("prokaryot").search("prokaryotlar ve ökaryotlar"))
        self.assertFalse(mufredat._kavram_deseni("dil").search("dilim ekmek"[:0] + "bildiri"))  # kelime içinde değil

    def test_tema_kapagi_kapsam_sayilmaz(self):
        # Biyoloji 10 s.15: kapak programın içerik çerçevesini ve anahtar kavramlarını aynen aktarıyor
        kapak = [Blok(5, 1, (50, 50, 500, 60), "İÇERİK ÇERÇEVESİ", "5", "kisa"),
                 Blok(5, 2, (50, 70, 500, 130), "Güneşten besinlere: fotosentez, kemosentez, hücresel solunum, "
                      "aktif taşıma ve ökaryot hücrelerde enerji aktarımında ATP'nin rolü işlenir.", "5", "paragraf")]
        self.assertEqual(mufredat.tanitim_sayfalari(kapak + BLOKLAR), {5})
        self.assertEqual([b.sayfa_no for b in mufredat.paragraflar(kapak + BLOKLAR)], [10, 11, 12])
        self.assertEqual(mufredat.kavram_sayfalari(["ökaryot", "aktif taşıma"], kapak + BLOKLAR),
                         {"ökaryot": [], "aktif taşıma": [12]})
        self.assertFalse(mufredat.tanitim_sayfalari([Blok(9, 1, (0, 0, 1, 1), "1. Tema / ENERJİ", "9", "kisa")]))


    def test_kunye_ve_kaynakca_kavram_aramasindan_haric_tutulur(self):
        # K38: Künye ve kaynakça sayfaları kavram ve çıktı aramasından hariç tutulur
        kunye = [Blok(2, 1, (0, 0, 1, 1), "Görsel Tasarımcı: Ahmet Yılmaz\nISBN 978-975-11-8776-5", "2", "paragraf")]
        kaynakca = [
            Blok(50, 1, (0, 0, 1, 1), "KAYNAKÇA", "50", "kisa"),
            Blok(50, 2, (0, 0, 1, 1), "Demir, T. (2021). Biyolojik Araştırmalar. Ankara: Nobel.", "50", "paragraf"),
            Blok(51, 1, (0, 0, 1, 1), "Yılmaz, M. (2020). Ekoloji Temelleri. https://dergi.org/makale", "51", "paragraf"),
        ]
        icerik = [Blok(20, 1, (0, 0, 1, 1), "Hücre zarı seçici geçirgendir ve madde iletimini sağlar. Biyolojik sistemlerde enerji üretimi hayati önem taşır.", "20", "paragraf")]
        tum_bloklar = kunye + icerik + kaynakca
        haric = mufredat.kunye_kaynakca_sayfalari(tum_bloklar)
        self.assertEqual(haric, {2, 50, 51})
        # Künyedeki veya kaynakçadaki terimler kavram olarak sayılmaz
        ks = mufredat.kavram_sayfalari(["tasarım", "ekoloji", "hücre zarı"], tum_bloklar)
        self.assertEqual(ks, {"tasarım": [], "ekoloji": [], "hücre zarı": [20]})
        self.assertEqual([b.sayfa_no for b in mufredat.paragraflar(tum_bloklar)], [20])

    def test_cok_kelimeli_kavram_ekli_ve_yan_yana(self):
        # Biyoloji 11 s.210: "kan basıncı dengesi" kitapta "kan basıncının dengelenmesi" olarak işleniyor
        b = [Blok(30, 1, (0, 0, 1, 1), "Hormonlar kan basıncının dengelenmesinde rol oynar.", "30", "paragraf"),
             Blok(31, 1, (0, 0, 1, 1), "Yasama ve yürütme kuvvetlerin birliği ilkesiyle tek elde toplanmıştı.", "31",
                  "paragraf")]
        self.assertEqual(mufredat.kavram_sayfalari(["kan basıncı dengesi", "kuvvetler birliği",
                                                    "sivil toplum kuruluşu (STK)"], b),
                         {"kan basıncı dengesi": [30], "kuvvetler birliği": [31], "sivil toplum kuruluşu (STK)": []})

    def test_kelimeler_ayni_sayfada_ayri_yerlerde_gecerse_sayilmaz(self):
        # K65: K52 Sosyal 7'de bu kavramlar böyle "geçiyor" sayılıyordu; kurul "geçmiyor" dedi
        b = [Blok(40, 1, (0, 0, 1, 1), "Osmanlı Devleti'nde hukuk alanında yenilikler yapıldı. Halk genel "
                  "olarak oy kullanamıyordu; bu ilke sonra değişti.", "40", "paragraf"),
             Blok(41, 1, (0, 0, 1, 1), "Böbrekler kan basıncını düzenleyen hormonlarla vücudun su dengesini korur. "
                  "Besinlerin ağızdan yemek borusuna iletilmesi.", "41", "paragraf")]
        self.assertEqual(mufredat.kavram_sayfalari(["hukuk devleti", "genel oy ilkesi", "kan basıncı dengesi",
                                                    "besin ağı"], b),
                         {"hukuk devleti": [], "genel oy ilkesi": [], "kan basıncı dengesi": [], "besin ağı": []})
        self.assertEqual(mufredat.kavram_sayfalari(["besin ağı"], [Blok(42, 1, (0, 0, 1, 1),
                         "Ormandaki besin ağının bozulması türleri etkiler.", "42", "paragraf")]), {"besin ağı": [42]})
        self.assertEqual(mufredat._bicimler("üretim-dağıtım-tüketim"), ["üretim dağıtım tüketim"])
        self.assertEqual(mufredat._bicimler("sivil toplum kuruluşu (STK)"), ["sivil toplum kuruluşu", "STK"])

    def test_edilgen_bicim_de_aranir(self):
        # K62: Fen 6'da 'soğurma' kitapta "soğurulma" olarak işleniyordu; üç okuyucu da "işleniyor" dedi
        b = [Blok(50, 1, (0, 0, 1, 1), "Işığın siyah yüzeylerde soğurulması daha fazladır.", "50", "paragraf")]
        self.assertEqual(mufredat.kavram_sayfalari(["soğurma", "yansıma", "yanma"], b),
                         {"soğurma": [50], "yansıma": [], "yanma": []})
        # Sosyal 7: 'yürütme' (yürütme gücü) adıyla geçiyorsa "yürütülen çalışmalar" sayfası eklenmez (anlamı başka)
        b2 = [Blok(82, 1, (0, 0, 1, 1), "Yasama, yürütme ve yargı yetkileri ayrıdır.", "82", "paragraf"),
              Blok(64, 1, (0, 0, 1, 1), "Çevre için önemli faaliyetler yürütülmektedir.", "64", "paragraf")]
        self.assertEqual(mufredat.kavram_sayfalari(["yürütme"], b2), {"yürütme": [82]})
        self.assertEqual(mufredat._edilgen("soğurma"), "soğurulma")
        self.assertEqual(mufredat._edilgen("ölçme"), None)  # kök 4 harften kısa: 'yanma' ↔ 'yanılma' karışmasın
        self.assertEqual(mufredat._edilgen("boşaltma"), "boşaltılma")
        self.assertEqual(mufredat._edilgen("ayrıştırma"), "ayrıştırılma")
        self.assertEqual(mufredat._edilgen("dönüştürme"), "dönüştürülme")
        self.assertEqual(mufredat._edilgen("ekoloji"), None)

    def test_fen_programi_bicimi(self):
        # K52: Fen Bilimleri programı "FB." kodu ve "Genellemeler/ İlkeler/ Anahtar Kavramlar/ Semboller vb." başlığı
        import tempfile
        from pathlib import Path
        import pymupdf
        satirlar = ["ÖĞRENME ÇIKTILARI", "VE SÜREÇ BİLEŞENLERİ",
                    "FB.7.1.1. Uzay araştırmaları için geliştirilen teknolojileri karşılaştırabilme",
                    "a) Teknolojilerin özelliklerini belirler.",
                    "İÇERİK ÇERÇEVESİ Uzayda Neler Var?", "Genellemeler/", "İlkeler/", "Anahtar Kavramlar/",
                    "Semboller vb.", "uzay, yıldız, galaksi", "ÖĞRENME", "KANITLARI", "Testler kullanılabilir."]
        with tempfile.TemporaryDirectory() as d:
            yol = Path(d) / "fen.pdf"
            belge = pymupdf.open()
            sayfa = belge.new_page()
            for i, s in enumerate(satirlar):
                sayfa.insert_text((40, 40 + 18 * i), s, fontname="helv", fontsize=10,
                                  fontfile=None) if s.isascii() else sayfa.insert_text(
                    (40, 40 + 18 * i), s, fontsize=10, fontname="tr", fontfile=_turkce_font())
            belge.save(yol)
            belge.close()
            c = mufredat.program_ciktilari(yol)
        self.assertEqual([(x.kod, x.sinif, x.tema) for x in c], [("FB.7.1.1", 7, 1)])
        self.assertEqual(c[0].kavramlar, ["uzay", "yıldız", "galaksi"])
        self.assertEqual(c[0].icerik, "Uzayda Neler Var?")

    def test_ogrenci_profili_basligi_kavrama_karismaz(self):
        # K52 gözlemi: Fen programında kavram listesinin ardından "ÖĞRENCİ PROFİLİ" başlığı geliyor
        ham = " pozitif yüklü cisim, temaslı ve temassız elektriklenme, \nelektroskop\nÖĞRENCİ PROFİLİ\n"
        self.assertEqual(mufredat._kavramlari_ayikla(ham),
                         ["pozitif yüklü cisim", "temaslı ve temassız elektriklenme", "elektroskop"])
        self.assertEqual(mufredat._kavramlari_ayikla(" yoğunlaşma (yoğuşma), de-\nğişken\nÖĞRENCİ PROFİLİ\n")[-1],
                         "değişken")

    def test_ilkeler_yasalar_ara_basligi_kavrama_karismaz(self):
        # Fen programında başlık bölünmüş: "İlkeler/ Anahtar Kavramlar", sonra "İlkeler ... Anahtar Kavramlar ..."
        ham = "\nYasalar\nOhm Yasası\nAnahtar Kavramlar\nseri bağlama, paralel bağlama, elektrik \nenerjisi santrali\n"
        self.assertEqual(mufredat._kavramlari_ayikla(ham), ["seri bağlama", "paralel bağlama", "elektrik enerjisi santrali"])
        self.assertEqual(mufredat._kavramlari_ayikla("/ Semboller vb. uzay, yıldız"), ["uzay", "yıldız"])
        self.assertEqual(mufredat._icerigi_temizle("Elektrik Enerjisinin Dönüşmesi\nYasalar/"),
                         "Elektrik Enerjisinin Dönüşmesi")
        self.assertEqual(mufredat._icerigi_temizle("Uzayda Neler Var? Genellemeler/ İlkeler/"), "Uzayda Neler Var?")

    def test_parantez_icindeki_virgul_kavrami_bolmez(self):
        # Fen 6 (K62 sistem koşusu): "eşeysiz üreme (vejetatif, tomurcuklanma ...)" ikiye bölünüyordu
        ham = ("eşeysiz üreme (vejetatif, tomurcuklanma ve rejenerasyonla üreme), bölünme, taş küre (iç çekirdek, "
               "dış çekirdek ve manto) canlı küre, kinetik ve potansiyel enerji (esneklik ve çekim)")
        self.assertEqual(mufredat._kavramlari_ayikla(ham),
                         ["eşeysiz üreme", "bölünme", "taş küre", "canlı küre", "kinetik ve potansiyel enerji"])

    def test_programin_sayfa_numarasi_kavrama_yapismaz(self):
        self.assertEqual(mufredat._kavramlari_ayikla("soğurma, beyaz ve renkli görünmesi 128"),
                         ["soğurma", "beyaz ve renkli görünmesi"])

    def test_program_altligi_kavrama_karismaz(self):
        self.assertEqual(mufredat._sade("töre 77 SOSYAL BİLGİLER DERSİ ÖĞRETİM PROGRAMI"), "töre")


class KavramKontroluTesti(unittest.TestCase):
    def test_eksik_kavram_ve_eksik_tema(self):
        ciktilar = [Cikti("BİY.10.1.1", 10, 1, "Fotosentez", "", ["fotosentez", "kloroplast", "ökaryot"]),
                    Cikti("BİY.10.2.1", 10, 2, "Ekosistem", "", ["besin zinciri", "biyom", "süksesyon", "biyolojik birikim"])]
        tespitler = mufredat.kavram_kontrolu(BLOKLAR, ciktilar)
        self.assertEqual(sorted((t.alt_tur, t.metin_parcasi) for t in tespitler),
                         [("kavram_yok", "ökaryot"), ("tema_yok", "BİY.10.2")])  # 3/4 kavram yok: tek tema notu
        self.assertIn("başka bir ciltte", next(t for t in tespitler if t.alt_tur == "tema_yok").aciklama)

    def test_adiyla_gecmeyen_ama_kelimeleri_gecen_kavram_kontrol_notu_alir(self):
        # K65: 'ısı dengesi' Biyoloji 11'de "vücut sıcaklığı dengelenir… ısı kaybı" diye işleniyor; sistem bunu
        # 'hukuk devleti' ↔ "Osmanlı Devleti'nde hukuk" durumundan ayıramaz: kesin "yok" yerine kontrol notu
        b = [Blok(20, 1, (0, 0, 1, 1), "Kuşlar tüylerini kabartarak ısı kaybını azaltır. Böylece vücut sıcaklığı "
                  "dengelenir.", "20", "paragraf")]
        ciktilar = [Cikti("BİY.11.2.1", 11, 2, "Homeostazi", "", ["ısı dengesi", "ökaryot", "kuş", "tüy", "vücut sıcaklığı"])]
        t = {x.metin_parcasi: x for x in mufredat.kavram_kontrolu(b, ciktilar)}
        self.assertEqual({k: (x.alt_tur, x.guven_skoru) for k, x in t.items()},
                         {"ısı dengesi": ("kavram_adi_yok", 0.5), "ökaryot": ("kavram_yok", 1.0)})
        self.assertIn("başka adla işlenmiş olabilir", t["ısı dengesi"].aciklama)
        self.assertIn("PDF s. 20", t["ısı dengesi"].aciklama)


class KavramListesiTesti(unittest.TestCase):
    def test_program_sirasi_ciktilar_ve_sayfalar(self):
        ciktilar = [Cikti("FB.6.1.1", 6, 1, "a", kavramlar=["güneş tutulması", "ay"]),
                    Cikti("FB.6.1.2", 6, 1, "b", kavramlar=["ay", "yıldız"])]
        liste = mufredat.kavram_listesi(ciktilar, {"güneş tutulması": [12, 14], "ay": [13], "yıldız": []})
        self.assertEqual(liste, [
            {"kavram": "güneş tutulması", "ciktilar": ["FB.6.1.1"], "sayfalar": [12, 14]},
            {"kavram": "ay", "ciktilar": ["FB.6.1.1", "FB.6.1.2"], "sayfalar": [13]},
            {"kavram": "yıldız", "ciktilar": ["FB.6.1.2"], "sayfalar": []}])


class AnalizTesti(unittest.TestCase):
    def test_en_benzer_paragraflar_hakeme_gider_ve_karsilanmayan_tespit_olur(self):
        ciktilar = [Cikti("BİY.10.1.5", 10, 1, "Fotosentezin evrelerini açıklayabilme", "Fotosentez", ["ışık enerjisi"]),
                    Cikti("BİY.12.1.1", 12, 1, "Sinir sisteminin yapısını açıklayabilme", "Sinir sistemi", ["nöron"])]
        gorulen = {}

        def hakem(c, adaylar):
            gorulen[c.kod] = adaylar[0].sayfa_no
            return {"karar": "karsilaniyor" if c.kod.startswith("BİY.10") else "karsilanmiyor", "gerekce": "test"}

        kayit, tespitler = mufredat.analiz_et(BLOKLAR, ciktilar, gomucu=sahte_gomucu, hakem=hakem)
        self.assertEqual(gorulen["BİY.10.1.5"], 10)  # fotosentez paragrafı en benzer
        self.assertEqual([r["karar"] for r in kayit], ["karsilaniyor", "karsilanmiyor"])
        turler = sorted((t.alt_tur, t.metin_parcasi) for t in tespitler)
        self.assertEqual(turler, [("cikti_karsilanmiyor", "BİY.12.1.1"), ("kavram_yok", "nöron")])
        self.assertEqual(kayit[1]["eksik_kavramlar"], ["nöron"])


if __name__ == "__main__":
    unittest.main()
