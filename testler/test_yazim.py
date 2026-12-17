"""Yazım kriteri testleri. Çalıştırma: python -m unittest -v

Kural testleri gerçek morfoloji araçlarını yüklemez: "geçerli kelimeler listesi"ne bakan
sahte denetçiler kullanılır (hızlı ve araçtan bağımsız). Gerçek araçlarla tek bir
entegrasyon testi en sonda.
"""

import unittest
from collections import Counter

from derskitabi.kriterler.yazim import analiz_et, kelime_denetimi, kural_denetimi, tr_kucuk
from derskitabi.model import Blok


def blok(metin, tur="paragraf"):
    return Blok(10, 1, (0.0, 0.0, 100.0, 20.0), metin, "10", tur)


def turler(tespitler):
    return [t.alt_tur for t in tespitler]


SOZLUK = {"ali", "okula", "gitti", "ve", "kitap", "okudu", "kişisel", "gelişim", "geliyor",
          "nesil", "nesle", "nesilden", "sen", "sınıfta", "bugün", "eski"}
ikisi_de_bilir = (lambda k: k in SOZLUK, lambda k: k in SOZLUK)
yalniz_zemberek_bilir = (lambda k: k in SOZLUK, lambda k: k in SOZLUK | {"nesile", "kitabı"})


class KelimeDenetimiTesti(unittest.TestCase):
    def test_iki_arac_da_bilmiyorsa_guven_075(self):
        t = kelime_denetimi(blok("Ali kisisel kitap okudu."), ikisi_de_bilir)
        self.assertEqual([(x.metin_parcasi, x.guven_skoru) for x in t], [("kisisel", 0.75)])

    def test_tek_arac_bilmiyorsa_dusuk_oncelik(self):
        t = kelime_denetimi(blok("Ali eski kitabı okudu."), yalniz_zemberek_bilir)
        self.assertEqual([(x.metin_parcasi, x.guven_skoru) for x in t], [("kitabı", 0.25)])
        self.assertIn("yalnız Starlang", t[0].aciklama)
        self.assertIn("yalnız bir araç tanımadı", t[0].aciklama)

    def test_unlu_dusmesi_tek_arac_bilse_de_kesin(self):
        # "nesile": Zemberek tanısa da ünlü düşmesi kuralı (doğrusu "nesle", iki araç da tanıyor)
        t = kelime_denetimi(blok("Ali nesilden nesile kitap okudu."), yalniz_zemberek_bilir)
        self.assertEqual([(x.alt_tur, x.metin_parcasi, x.guven_skoru) for x in t],
                         [("unlu_dusmesi", "nesile", 0.75)])
        self.assertIn("Önerilen yazım: 'nesle'", t[0].aciklama)

    def test_buyuk_harfle_baslayan_ozel_isim_denetlenmez(self):
        sayac = Counter()
        self.assertEqual(kelime_denetimi(blok("Ali Onega okula gitti."), ikisi_de_bilir, sayac), [])
        self.assertEqual(sayac["büyük harfle başlıyor (özel isim / başlık olabilir)"], 1)

    def test_kisaltma_kisa_parca_ve_web_adresi_atlanir(self):
        t = kelime_denetimi(blok("Ali okula gitti ve kitap okudu (vb.) zı www.ktb.gov.tr"), ikisi_de_bilir)
        self.assertEqual(t, [])

    def test_harfleri_aralikli_harita_etiketi_atlanir(self):
        self.assertEqual(kelime_denetimi(blok("YU N A N İ S TA N"), ikisi_de_bilir), [])

    def test_ek_ayrilinca_gecerliyse_aciklamada_not(self):
        t = kelime_denetimi(blok("Ali okula geliyormu sen kitap okudu."), ikisi_de_bilir)
        self.assertEqual(t[0].metin_parcasi, "geliyormu")
        self.assertIn("soru eki ayrı yazılmalı olabilir ('geliyor mu')", t[0].aciklama)


class IkinciKitapOnlemleriTesti(unittest.TestCase):
    """K15: Matematik 11 kitabında görülen sahte hata kaynakları."""

    def test_kitapta_3_kez_gecen_gecersiz_kelime_terim_sayilir(self):
        bloklar = [blok("Ali trigonometrik kitap okudu.") for _ in range(3)]
        sayac = Counter()
        self.assertEqual(analiz_et(bloklar, ikisi_de_bilir, sayac), [])
        self.assertEqual(sayac["terim: trigonometrik"], 3)

    def test_terim_sayimi_secili_sayfalarda_degil_kitabin_tamaminda(self):
        # Demo'da yalnız bazı sayfalar denetlenirken "trigonometrik" yine terim sayılmalı
        kitap = [blok("Ali trigonometrik kitap okudu.") for _ in range(3)]
        self.assertEqual(analiz_et(kitap[:1], ikisi_de_bilir, kitap_bloklari=kitap), [])
        self.assertEqual(len(analiz_et(kitap[:1], ikisi_de_bilir)), 1)

    def test_iki_kez_gecen_gecersiz_kelime_hala_hata(self):
        bloklar = [blok("Ali foksiyon kitap okudu.") for _ in range(2)]
        self.assertEqual(len(analiz_et(bloklar, ikisi_de_bilir)), 2)

    def test_terimin_ek_almis_halleri_terim_sayilir(self):
        # Biyoloji 10: "villus" tek başına sık geçiyor; "villusları" da terim
        kitap = [blok("Ali villus kitap okudu.") for _ in range(3)] + [blok("Ali villusları okudu.")]
        sayac = Counter()
        self.assertEqual(analiz_et(kitap[3:], ikisi_de_bilir, sayac, kitap_bloklari=kitap), [])
        self.assertEqual(sayac["terim: villus"], 3)

    def test_sik_tekrarlanmayan_yazim_hatasinin_ekli_hali_terim_olmaz(self):
        # Gerileme testi (Matematik 11): "foksiyon" 1 kez geçiyor; "foksiyonun" hata kalmalı
        kitap = [blok("Ali foksiyon okudu."), blok("Ali foksiyonun kitap okudu."),
                 blok("Ali foksiyonu okudu.")]
        bulunan = {t.metin_parcasi for t in analiz_et(kitap, ikisi_de_bilir)}
        self.assertEqual(bulunan, {"foksiyon", "foksiyonun", "foksiyonu"})

    def test_harf_dusmus_sayfa_duzeyinde_de_sayilir(self):
        # Biyoloji 10: İstiklal Marşı'nın her dizesi ayrı blok
        sozluk = SOZLUK | {"altındaki", "kanında", "kıymetli", "toprak"}
        denetciler = (lambda k: k in sozluk, lambda k: k in sozluk)
        dizeler = [blok(m) for m in ("toprak altndaki", "kannda toprak", "kymetli toprak")]
        self.assertEqual(analiz_et(dizeler, denetciler), [])

    def test_harf_dusmus_blok_okuma_sorunu_sayilir(self):
        # Gerçek kitaptan (İstiklal Marşı): font "ı" harfini kaydetmemiş
        sozluk = SOZLUK | {"altındaki", "kanında", "kıymetli", "toprak"}
        denetciler = (lambda k: k in sozluk, lambda k: k in sozluk)
        sayac = Counter()
        sonuc = kelime_denetimi(blok("toprak altndaki kannda kymetli"), denetciler, sayac)
        self.assertEqual(sonuc, [])
        self.assertEqual(sayac["PDF okuma sorunu: harf düşmüş (blok)"], 1)

    def test_matematik_gosterimi_atlanir(self):
        self.assertEqual(kelime_denetimi(blok("Ali okula sinx cotx gitti."), ikisi_de_bilir), [])

    def test_gecersiz_orani_yuksek_blok_atlanir(self):
        sayac = Counter()
        metin = "Ali okula gitti kitap okudu precalculus geometry trigonometry"
        self.assertEqual(kelime_denetimi(blok(metin), ikisi_de_bilir, sayac), [])
        self.assertEqual(sayac["PDF okuma sorunu şüphesi (blok)"], 1)


class KuralTesti(unittest.TestCase):
    def test_r1_noktalamadan_sonra_bosluk(self):
        # Gerçek kitaptan: s.15
        t = kural_denetimi(blok("Roller alabiliriz.Öğrenci rolüyle bilgi ediniriz."))
        self.assertEqual(turler(t), ["noktalama_bosluk"])
        self.assertEqual(t[0].guven_skoru, 1.0)

    def test_r1_alintidaki_ucnokta_dusuk_guven(self):
        t = kural_denetimi(blok("Sanat hâline gelmiştir.(…) En sık desen çiçektir."))
        self.assertEqual(t[0].guven_skoru, 0.5)

    def test_r1_istisnalar(self):
        for metin in ["Kaynak s.230 ve vb.Diğerleri burada.", "Değişkenler x,y ve z olsun.",
                      "Oran 3,5 ve 1.5 olarak ölçüldü.", "Adres www.meb.gov.tr sayfasıdır."]:
            self.assertEqual(kural_denetimi(blok(metin)), [], metin)

    def test_r3_bag_te_ta(self):
        self.assertEqual(turler(kural_denetimi(blok("Ali kitap te okudu bugün."))), ["bag_te_ta"])
        self.assertEqual(turler(kural_denetimi(blok("Ali kitap ta, defter de getirdi."))), ["bag_te_ta"])

    def test_r3_zarf_olan_ta_hata_degil(self):
        # Gerçek kitaptan (Türk Dili ve Edebiyatı 9, s.108 ve s.236)
        self.assertEqual(kural_denetimi(blok("Evet, ta Türklüğün göbeğinden, ta Uşak’tan geldik.")), [])
        self.assertEqual(kural_denetimi(blok("O hâlâ gözlerinde, ta eskiden yaptığı gibi eğlenir.")), [])

    def test_r5_tireyle_bolunmus_kelime_soru_eki_sayilmaz(self):
        # Gerçek kitaptan (TDE 9, s.119): "bunun mü-" + sonraki satır
        self.assertEqual(kural_denetimi(blok("Bir hak olduğunun inancı ve bunun mü- dafaası gerekir.")), [])

    def test_r4_de_da_unlu_uyumu(self):
        self.assertEqual(turler(kural_denetimi(blok("Ali kitap de okudu bugün."))), ["bag_de_da_uyum"])
        self.assertEqual(kural_denetimi(blok("Ali kitap da okudu, sen de geldin.")), [])

    def test_r5_soru_eki_unlu_uyumu(self):
        t = kural_denetimi(blok("Sen bugün okula geldin mı acaba?"))
        self.assertEqual(turler(t), ["soru_eki_uyum"])
        self.assertIn("geldin mi", t[0].aciklama)
        self.assertEqual(kural_denetimi(blok("Sen bugün okula geldin mi acaba?")), [])

    def test_r6_r7_r8(self):
        t = kural_denetimi(blok("Kalem yada kitap getir."))
        self.assertEqual(turler(t), ["ya_da"])
        self.assertEqual(t[0].guven_skoru, 0.5)  # türküde "yâda" (yabancıya) olabilir
        self.assertEqual(turler(kural_denetimi(blok("Hiç bir şey olmadı."))), ["bitisik_ayri"])
        self.assertEqual(turler(kural_denetimi(blok("Herşey yolunda gitti."))), ["bitisik_ayri"])
        self.assertEqual(turler(kural_denetimi(blok("Ali ve ve Ayşe geldi."))), ["kelime_tekrari"])

    def test_buyuk_harfli_harita_etiketinde_de_da_kurali_calismaz(self):
        # Gerçek kitaptan: s.64 "ALEX AND ER TA KIMA DALA RI"
        self.assertEqual(kural_denetimi(blok("ALEX AND ER TA KIMA DALA RI")), [])

    def test_r3_r5_kisa_bloklarda_calismaz(self):
        self.assertEqual(kural_denetimi(blok("kitap ta", tur="kisa")), [])

    def test_r13_parantez_cift_nokta(self):
        t = kural_denetimi(blok("Molekül asimetrik yapı kazanır. (Görsel 1.26). Bu yapı önemlidir."))
        self.assertEqual([x.alt_tur for x in t], ["noktalama_parantez_cift_nokta"])
        self.assertEqual(t[0].guven_skoru, 1.0)

    def test_r14_cift_tek_tirnak(self):
        t = kural_denetimi(blok("Analitik Dereceli ‘‘Puanlama Anahtarı’’ ile değerlendiriniz."))
        self.assertEqual([x.alt_tur for x in t], ["noktalama_cift_tek_tirnak", "noktalama_cift_tek_tirnak"])
        self.assertEqual(t[0].guven_skoru, 0.25)
        self.assertIn("basılı sayfada görünmez", t[0].aciklama)

    def test_r15_ters_acilis_tirnagi(self):
        t = kural_denetimi(blok("Bir atlı geldi. ”Yüce dağların başında” türküsünü söyledi."))
        self.assertIn("noktalama_ters_tirnak", [x.alt_tur for x in t])
        self.assertEqual(t[0].guven_skoru, 0.25)
        self.assertIn("basılı sayfada görünmeyebilir", t[0].aciklama)

    def test_r16_dizgi_rakam_harf(self):
        t1 = kural_denetimi(blok("NİN HAYATI (…) 0 civar karyelerinden birinde doğdu."))
        self.assertEqual([x.alt_tur for x in t1], ["dizgi_rakam_harf"])
        self.assertEqual(t1[0].metin_parcasi, "0 civar")
        self.assertEqual(t1[0].guven_skoru, 0.5)

        t2 = kural_denetimi(blok("Köylüler c0var tepelerini aştılar."))
        self.assertEqual([x.alt_tur for x in t2], ["dizgi_rakam_harf"])
        self.assertEqual(t2[0].metin_parcasi, "c0var")

        # Ölçü birimleri, formüller ve puan ifadeleri atlanır
        self.assertEqual(kural_denetimi(blok("I. Grup: 0 puan aldı.")), [])
        self.assertEqual(kural_denetimi(blok("Bugün hava 0 derece.")), [])
        self.assertEqual(kural_denetimi(blok("Formül H2O olup 30kg ve 10 km yol aldı.")), [])
        self.assertEqual(kural_denetimi(blok("Büyütme 40x olarak ayarlandı.")), [])


class YardimciTesti(unittest.TestCase):
    def test_turkce_kucuk_harf(self):
        self.assertEqual(tr_kucuk("IĞDIR İZMİR"), "ığdır izmir")


class GercekAraclarTesti(unittest.TestCase):
    """Starlang ve Zemberek ile; kitapta bulunan gerçek hatalar (yükleme ~6 sn)."""

    @classmethod
    def setUpClass(cls):
        try:
            from derskitabi.kriterler.yazim import varsayilan_denetciler
            cls.denetciler = varsayilan_denetciler()
        except ImportError as e:
            raise unittest.SkipTest(f"morfoloji araçları kurulu değil: {e}")

    def test_kitaptaki_gercek_hatalar(self):
        t = analiz_et([blok("Üstlendiğimiz roller; kisisel gelisimimiz etkiler. "
                            "Değerleri nesilden nesile aktarmış.")], self.denetciler)
        bulunan = {x.metin_parcasi: x.guven_skoru for x in t}
        # "nesile": yalnız Starlang tanımıyordu (0,25); ünlü düşmesi kuralıyla kesin hata (doğrusu "nesle")
        self.assertEqual(bulunan, {"kisisel": 0.75, "gelisimimiz": 0.75, "nesile": 0.75})

    def test_k64_yanlis_alarmlar(self):
        """K64: K52'de 'hata değil' çıkan sözlük dışı kelime türleri."""
        def bul(metin):
            return {x.metin_parcasi: (x.guven_skoru, x.aciklama) for x in analiz_et([blok(metin)], self.denetciler)
                    if x.alt_tur == "morfoloji"}
        # Şapkalı nispet î, SI birim adı ve yabancı adın ayraç içindeki okunuşu hata sayılmaz
        self.assertEqual(bul("Osmanlı hukuk sisteminde şer’î hukuk ile örfî hukuk arasındaki ilişki incelenir."
                             ).keys() - {"şer’î"}, set())
        self.assertEqual(bul("Cisme uygulanan kuvvet birimi newton [nivtın (N)], yer değiştirme birimi metredir. "
                             "Kuvvet 10 newtonluk bir cisme uygulanır."), {})
        # Tırnak içinde verilen örnek kelime düşük önceliğe iner ve hakeme gitmez
        t = bul("Libya'da günlük dilde kullanılan \"ardakaş\", \"ucak\" gibi kelimeler Türkçeden geçmiştir.")
        self.assertEqual({k: g for k, (g, _) in t.items()}, {"ardakaş": 0.25, "ucak": 0.25})
        from derskitabi.kriterler.dusuk_oncelik import sebep
        ornek = next(x for x in analiz_et([blok("Bölgede \"ucak\" kelimesi kullanılır.")], self.denetciler)
                     if x.metin_parcasi == "ucak")
        self.assertEqual(sebep(ornek), "tırnak içinde örnek kelime")
        # Gerçek hatalar yakalanmaya devam eder: tırnak dışı, ve tanınan küçük harfli kelimeden sonraki ayraç
        t = bul("Ülkemizin bu alandaki faliyetlerini anlatınız. Bitkiler besin üretir (fotosentz yaparak).")
        self.assertEqual({k: g for k, (g, _) in t.items()}, {"faliyetlerini": 0.75, "fotosentz": 0.75})
        # Şapkasız deneme yalnız sondaki nispet î için: kelime içindeki yanlış şapka yine yakalanır
        self.assertIn("kabûl", bul("Bu teklif herkesçe kabûl edildi."))

    def test_unlu_dusmesi(self):
        t = analiz_et([blok("Bilgiler nesilden nesile aktarılır. Hücrenin şekili değişir. "
                            "Kuşun ağızı açıktır. Bu kayıtı sakla. Köprüden nehiri geçtiler.")], self.denetciler)
        bulunan = {x.metin_parcasi: (x.alt_tur, x.guven_skoru) for x in t}
        self.assertEqual(bulunan, {k: ("unlu_dusmesi", 0.75) for k in ("nesile", "şekili", "ağızı", "kayıtı", "nehiri")})
        oneriler = {x.metin_parcasi: x.aciklama.split("Önerilen yazım: ")[1] for x in t}
        self.assertEqual(oneriler, {"nesile": "'nesle'.", "şekili": "'şekli'.", "ağızı": "'ağzı'.",
                                    "kayıtı": "'kaydı'.", "nehiri": "'nehri'."})
        # Doğru kelimeler (ünlü düşmüş biçim ya da kökle başlayan başka kelime) yakalanmaz
        dogru = analiz_et([blok("Bilgiler nesilden nesle aktarılır. Hükümete bildirildi. Yol boyuna yürüdü. "
                                "Alnına ter boncukları dizildi. Hücrenin şekli değişir.")], self.denetciler)
        self.assertEqual([x for x in dogru if x.alt_tur == "unlu_dusmesi"], [])

    def test_dogru_metinde_tespit_yok(self):
        t = analiz_et([blok("Hayatımızın önemli bir bölümünü oluşturan eğitim sürecinde "
                            "farklı gruplarda çeşitli roller üstleniriz.")], self.denetciler)
        self.assertEqual(t, [])

    def test_yumusama_ve_ikizlesme_sirasi_sabit(self):
        # "tıp" kökü: önce yumuşama (p→b), sonra ikizleşme (bb). Sıra hash tohumuna bağlıyken
        # bu kelimeler bazı çalıştırmalarda geçersiz sayılıyordu (zemberek_kok_sirasini_sabitle).
        zemberek = self.denetciler[1]
        for kelime in ("tıbba", "tıbbın", "hakka", "hakkın"):
            self.assertTrue(zemberek(kelime), kelime)

    def test_ozellikler_tanim_sirasiyla_dolasilir(self):
        from zemberek.core.turkish import RootAttribute
        from derskitabi.kriterler.yazim import _TanimSirasiylaKume
        kume = _TanimSirasiylaKume({RootAttribute.Doubling, RootAttribute.Voicing})
        self.assertEqual(list(kume), [RootAttribute.Voicing, RootAttribute.Doubling])


class BuyukHarfITesti(unittest.TestCase):
    def test_buyuk_harfli_baslikta_i_noktali_karismasi(self):
        from derskitabi.kriterler.yazim import buyuk_harf_i_denetimi
        sozluk = {"zararlı", "veya", "tahriş", "edici", "madde", "ısıtıcı"}
        sahte_arac = (lambda k: k in sozluk, lambda k: k in sozluk)
        b = blok("ZARARLI VEYA TAHRIŞ EDICI MADDE")
        t = buyuk_harf_i_denetimi(b, sahte_arac)
        self.assertEqual([x.metin_parcasi for x in t], ["TAHRIŞ", "EDICI"])
        self.assertEqual(t[0].alt_tur, "buyuk_harf_i")
        self.assertEqual(t[0].guven_skoru, 0.5)  # K50: kontrol edilecek

    def test_yabanci_harf_ve_alt_cizgi_kelime_siniri(self):
        from derskitabi.kriterler.yazim import buyuk_harf_i_denetimi
        sozluk = {"lise", "dijital"}
        sahte_arac = (lambda k: k in sozluk, lambda k: k in sozluk)
        b = blok("ÉLISE: tez_DIJITAL_dunya DIJITAL")
        self.assertEqual([x.metin_parcasi for x in buyuk_harf_i_denetimi(b, sahte_arac)], ["DIJITAL"])

    def test_gecerli_ve_kisa_buyuk_harfli_kelimeler_atlanir(self):
        from derskitabi.kriterler.yazim import buyuk_harf_i_denetimi
        sozluk = {"ısıtıcı", "ve", "soğutucu"}
        sahte_arac = (lambda k: k in sozluk, lambda k: k in sozluk)
        b = blok("ISITICI VE SOĞUTUCU DNA ATP")
        t = buyuk_harf_i_denetimi(b, sahte_arac)
        self.assertEqual(t, [])


class NispetDuzeltmeIsaretiTesti(unittest.TestCase):
    def test_nispet_i_tek_tespit_ve_sayim(self):
        from derskitabi.kriterler.yazim import nispet_i_denetimi
        b1 = blok("MİLLİ EDEBİYAT DÖNEMİ", tur="kisa")
        b2 = blok("Milli Edebiyat akımı ve milli marşımız üzerine çalıştı.", tur="paragraf")
        t = nispet_i_denetimi([b1, b2])
        self.assertEqual(len(t), 1)
        self.assertEqual(t[0].alt_tur, "duzeltme_isareti_nispet")
        self.assertEqual(t[0].guven_skoru, 0.5)
        self.assertEqual(t[0].metin_parcasi, "MİLLİ")
        self.assertIn("MİLLÎ", t[0].aciklama)
        self.assertIn("3 kez geçiyor", t[0].aciklama)

    def test_kucuk_harfli_milli(self):
        from derskitabi.kriterler.yazim import nispet_i_denetimi
        b = blok("Bu bir milli meseledir.")
        t = nispet_i_denetimi([b])
        self.assertEqual(len(t), 1)
        self.assertEqual(t[0].metin_parcasi, "milli")
        self.assertIn("millî", t[0].aciklama)
        self.assertNotIn("kez geçiyor", t[0].aciklama)


class K44DokuzKuralTesti(unittest.TestCase):
    def test_1_bitisik_rakam(self):
        t = kural_denetimi(blok("Ekler bölümündeki Form11 ve Tablo2 doldurulacaktır."))
        self.assertEqual([(x.alt_tur, x.metin_parcasi, x.guven_skoru) for x in t],
                         [("bitisik_rakam", "Form11", 0.75), ("bitisik_rakam", "Tablo2", 0.75)])
        # Kimyasal formül, vitamin/büyük harf kısaltma ve kısa harita etiketi yakalanmaz
        self.assertEqual(kural_denetimi(blok("B12 vitamini, CO2, H2O ve Fe2 iyonu incelendi.")), [])
        self.assertEqual(kural_denetimi(blok("Karacaören2", tur="kisa")), [])

    def test_2_yil_virgul_bosluk(self):
        t = kural_denetimi(blok("Merhaba Akdeniz (1947,1962) adlı eseri yayımlandı."))
        self.assertEqual([(x.alt_tur, x.metin_parcasi, x.guven_skoru) for x in t],
                         [("yil_virgul_bosluk", "1947,1962", 0.75)])
        # Ondalık sayılar ve boşluklu yıllar yakalanmaz
        self.assertEqual(kural_denetimi(blok("Oran 3,1415 ve 1947, 1962 yılları arasında değişti.")), [])

    def test_3_liste_tutarsiz_virgul(self):
        t = kural_denetimi(blok("Tablodan yararlanarak 11,12, 13 ve 14. soruları cevaplayınız."))
        self.assertEqual([(x.alt_tur, x.metin_parcasi, x.guven_skoru) for x in t],
                         [("liste_tutarsiz_virgul", "11,12, 13", 0.75)])
        # Yüzde içeren ondalık ifadeler yakalanmaz
        self.assertEqual(kural_denetimi(blok("Oran %14,8, 2040 yılında ise %18,2 oldu.")), [])

    def test_4_iki_nokta_bosluk(self):
        from derskitabi.kriterler.yazim import iki_nokta_bosluk_denetimi
        kitap = [
            blok("Yönerge: Soruları cevaplayınız."),
            blok("Yönerge: Tabloyu inceleyiniz."),
            blok("Yönerge: Metni okuyunuz."),
            blok("Yönerge : Boşlukları doldurunuz."),
            blok("metabolizma : Canlı hücrelerdeki tepkimeler."),
            blok("Kurum : Kimlik No : Hasta Adı : Cinsiyeti :"),
            blok("Adı Soyadı : ................"),
        ]
        t = iki_nokta_bosluk_denetimi(kitap)
        self.assertEqual([(x.alt_tur, x.metin_parcasi, x.guven_skoru) for x in t],
                         [("iki_nokta_bosluk", "Yönerge :", 0.75)])
        # Kitapta en az 3 kez boşluksuz geçmiyorsa yakalanmaz
        az_kitap = [blok("Yönerge: Soruları cevaplayınız."), blok("Yönerge : Okuyunuz.")]
        self.assertEqual(iki_nokta_bosluk_denetimi(az_kitap), [])

    def test_5_yonerge_cift_nokta(self):
        t = kural_denetimi(blok("Tahmininizi yazınız.. Sonra Açıklayınız.."))
        self.assertEqual([(x.alt_tur, x.metin_parcasi, x.guven_skoru) for x in t],
                         [("yonerge_cift_nokta", "yazınız..", 0.75),
                          ("yonerge_cift_nokta", "Açıklayınız..", 0.75)])
        # Şiir/konuşmadaki '..' veya üç nokta '...' yakalanmaz
        self.assertEqual(kural_denetimi(blok("Bir garip yolcuyum.. Gidiyorum... Tahmininizi yazınız...")), [])

    def test_k46_kesme_bosluk(self):
        t = kural_denetimi(blok("Çalışma 1953’ te yayımlandı. Ürünler H2S’ dir. Sonuç Tablo 3.6 ‘da verilmiştir."))
        self.assertEqual([(x.alt_tur, x.metin_parcasi, x.guven_skoru) for x in t],
                         [("kesme_bosluk", "1953’ te", 0.75), ("kesme_bosluk", "H2S’ dir", 0.75),
                          ("kesme_bosluk", "3.6 ‘da", 0.75)])
        # Tırnak içindeki kelimeden sonra gelen bağlaç ve doğru kesme yakalanmaz
        self.assertEqual([x for x in kural_denetimi(blok("Ona ‘canım’ de dedi. Bu 1953’te oldu."))
                          if x.alt_tur == "kesme_bosluk"], [])

    def test_k51_kisaltma_zinciri_ve_adres(self):
        t = [x for x in kural_denetimi(blok("Ç. Çay Brj.G. Baraj Gölü ve publi- cations.iom.int/books/world "
                                             "adresi. Yağmur durdu.Sonra güneş çıktı. Kaynak: Ünlü,M. (2022)."))
             if x.alt_tur == "noktalama_bosluk"]
        self.assertEqual([x.metin_parcasi for x in t if "Brj" in x.metin_parcasi or "iom" in x.metin_parcasi], [])
        self.assertTrue(any("durdu.Sonra" in x.metin_parcasi for x in t))  # gerçek hata yakalanmaya devam eder
        self.assertTrue(any("Ünlü,M." in x.metin_parcasi for x in t))  # virgülden sonra baş harf: hata

    def test_k50_ay_yil_cizgi(self):
        t = kural_denetimi(blok("Kasım-2013 Taş ocağı. Afet sonrası Aralık - 2015 görüntüsü."))
        self.assertEqual([(x.alt_tur, x.metin_parcasi, x.guven_skoru) for x in t if x.alt_tur == "ay_yil_cizgi"],
                         [("ay_yil_cizgi", "Kasım-2013", 0.75), ("ay_yil_cizgi", "Aralık - 2015", 0.75)])
        # Ay aralığı, yıl aralığı ve doğru yazım yakalanmaz
        self.assertEqual([x for x in kural_denetimi(blok("Kasım-Aralık aylarında, 2013-2014 yıllarında, Kasım 2013'te."))
                          if x.alt_tur == "ay_yil_cizgi"], [])

    def test_6_yonerge_soru_isareti(self):
        t = kural_denetimi(blok("Bu duruma örnek veriniz? Sebebini açıklayınız?"))
        self.assertEqual([(x.alt_tur, x.metin_parcasi, x.guven_skoru) for x in t],
                         [("yonerge_soru_isareti", "veriniz?", 0.75),
                          ("yonerge_soru_isareti", "açıklayınız?", 0.75)])
        # Gerçek soru kipleri (-misiniz, -musunuz, geçmiş zaman -diniz) yakalanmaz
        self.assertEqual(kural_denetimi(blok("Bunu yapabilir misiniz? Okumak ister misiniz? Ne istediniz?")), [])

    def test_7_bir_takim(self):
        t = kural_denetimi(blok("Masallar bir takım vasıflar ve bir takım üstün değerler kazandırır."))
        self.assertEqual([(x.alt_tur, x.metin_parcasi, x.guven_skoru) for x in t],
                         [("bir_takim", "bir takım", 0.75), ("bir_takim", "bir takım", 0.75)])
        # 'Takım' (grup/ekip) anlamındakiler yakalanmaz
        self.assertEqual(kural_denetimi(blok("Arkadaşlarınızla bir takım oluşturunuz ve bir takım sözcüsü seçiniz.")), [])

    def test_8_birim_gr(self):
        t = kural_denetimi(blok("Karışıma 500 gr un ve 1283 gr su eklendi."))
        self.assertEqual([(x.alt_tur, x.metin_parcasi, x.guven_skoru) for x in t],
                         [("birim_gr", "500 gr", 0.75), ("birim_gr", "1283 gr", 0.75)])
        # 'gram', 'g' veya 'grup' yakalanmaz
        self.assertEqual(kural_denetimi(blok("Karışıma 500 gram un, 200 g şeker ve 3 grup öğrenci eklendi.")), [])

    def test_9_yanlis_kelime_cografik(self):
        t = kural_denetimi(blok("Uygun coğrafik koşullarda Coğrafik konum önemlidir."))
        self.assertEqual([(x.alt_tur, x.metin_parcasi, x.guven_skoru) for x in t],
                         [("yanlis_kelime", "coğrafik", 0.75), ("yanlis_kelime", "Coğrafik", 0.75)])
        self.assertEqual(kural_denetimi(blok("Uygun coğrafi koşullarda coğrafya önemlidir.")), [])


class DevletAdiKesmeTesti(unittest.TestCase):
    def test_kitap_kesmeli_yaziyorsa_kesmesiz_isaretlenir(self):
        from derskitabi.kriterler.yazim import devlet_adi_kesme_denetimi
        kesmeli = [blok("Osmanlı Devleti’nin, Roma İmparatorluğu’na, Hun Devleti’yle, Uygur Kağanlığı’nda, "
                        "Türkiye Cumhuriyeti’nin")]
        hedef = blok("Avrupa Hun Devletiyle ilgili metni ve Osmanlı Devleti kuruldu cümlesini okuyunuz.")
        t = devlet_adi_kesme_denetimi([hedef], kesmeli + [hedef])
        self.assertEqual([(x.alt_tur, x.metin_parcasi) for x in t], [("devlet_adi_kesme", "Avrupa Hun Devletiyle")])
        # Kitap kesmeyi tutarlı kullanmıyorsa işaretlenmez
        self.assertEqual(devlet_adi_kesme_denetimi([hedef], [hedef]), [])


class K59VirgulTesti(unittest.TestCase):
    """K59: mekanik olarak denetlenebilen dört virgül kuralı."""

    def bul(self, metin, tur="paragraf"):
        return [(x.alt_tur, x.metin_parcasi, x.guven_skoru) for x in kural_denetimi(blok(metin, tur))]

    def test_virgulden_once_bosluk(self):
        self.assertEqual(self.bul("Ksilemdeki su , kaybedilen su ile yer değiştirir."),
                         [("virgul_once_bosluk", "su ,", 0.75)])
        self.assertEqual(self.bul("Yûsuf Has Hâcib , Kutadgu Bilig", tur="kisa"),
                         [("virgul_once_bosluk", "Hâcib ,", 0.75)])
        # Art arda virgül (boşluk doldurma), formül artığı ve tek harfli değişken yakalanmaz
        self.assertEqual(self.bul("Yazar; bir metin olan hikâyede , , gibi unsurları kurgular."), [])
        self.assertEqual(self.bul("Bu sebeple fonksiyon , [ ] 0 30 nda artandır."), [])
        self.assertEqual(self.bul("Tanım kümesi (x , y) olarak verilir."), [])
        self.assertEqual(self.bul("Buna göre ipin üzerindeki ,3 5 -sayısının yeri bulunur."), [])
        self.assertEqual(self.bul("Sosyal Araştırmalar Dergisi. 23(2) , 477-500."), [])  # parantez: kaynakça

    def test_siralamada_ve_oncesi_virgul(self):
        self.assertEqual(self.bul("Fizik, kimya, ve biyoloji alanlarına ilişkin örnekler verildi."),
                         [("ve_oncesi_virgul", "kimya, ve", 0.75)])
        self.assertEqual(self.bul("Bu şekilde 1, 2, ve 3 numaralarıyla gösterilen yapılar."),
                         [("ve_oncesi_virgul", "2, ve", 0.75)])
        # Kaynakçadaki yazar adları ve sıralama olmayan bağlama yakalanmaz
        self.assertEqual(self.bul("Çiçek, İ., ve Doğan, U. (2005). Ankara."), [])
        self.assertEqual(self.bul("Wasserman, S. A., Minorsky, P. V., ve Orr, R. B. (2022)."), [])
        self.assertEqual(self.bul("Mektup aklımdaydı, ve şuna şu cevap verilmeliydi."), [])

    def test_ondalik_sayida_nokta(self):
        self.assertEqual(self.bul("Nüfus artış hızı 1945’te %1.06 iken yükseldi."),
                         [("ondalik_nokta", "%1.06", 0.75)])
        self.assertEqual(self.bul("Kütlesi 2.5 kg olan cisim bırakıldı."),
                         [("ondalik_nokta", "2.5 kg", 0.75)])
        # Görsel numarası, binlik ayırıcı, doğru yazılmış ondalık ve tarih yakalanmaz
        self.assertEqual(self.bul("Görsel 1.61 A vitamini ışığın gözde algılanmasını sağlar."), [])
        self.assertEqual(self.bul("Depoda 1.500 kg un ve %14,8 oranında nem var."), [])
        self.assertEqual(self.bul("Toplantı 12.05.2026 tarihinde yapıldı."), [])

    def test_sirali_cumlede_baglactan_once_virgul(self):
        self.assertEqual(self.bul("Kloroplast içermez bu yüzden fotosentez yapmazlar."),
                         [("sirali_cumle_virgul", "içermez bu yüzden", 0.75)])
        self.assertEqual(self.bul("Vücut sıcaklığı düşüktür dolayısıyla vücut ısısını korur."),
                         [("sirali_cumle_virgul", "düşüktür dolayısıyla", 0.75)])
        # 'X dolayısıyla' (X yüzünden), araya bağlaç girmesi, isim ve geçmiş zaman/iyelik belirsizliği yakalanmaz
        self.assertEqual(self.bul("Tanzimat’ın 100. yıl dönümü dolayısıyla kurulan enstitü."), [])
        self.assertEqual(self.bul("Çok kar yağmış ve bu yüzden hayvanlar ölmüş."), [])
        self.assertEqual(self.bul("Cemiyet bu nedenle uluslararası sorunları çözemedi."), [])
        self.assertEqual(self.bul("Ortak kültür dolayısıyla diller etkileşir."), [])
        self.assertEqual(self.bul("Babasının sanatı dolayısıyla İtalya’ya gitti."), [])


class KurumAdiKesmeTesti(unittest.TestCase):
    """K71: TDK: kurum, kuruluş, kurul adlarına gelen ekler kesmeyle ayrılmaz (Türk Dil Kurumundan)."""

    def bul(self, metin):
        return [(x.metin_parcasi, x.guven_skoru) for x in kural_denetimi(blok(metin)) if x.alt_tur == "kurum_adi_kesme"]

    def test_kurum_adina_gelen_ek(self):
        self.assertEqual(self.bul("Luther, Katolik Kilisesi’nin uygulamalarına karşı çıktı."),
                         [("Kilisesi’nin", 0.75)])
        self.assertEqual(self.bul("Milletvekili olarak Türkiye Büyük Millet Meclisi'ne girdi."),
                         [("Meclisi'ne", 0.75)])
        self.assertEqual(self.bul("Bu arada Diyanet İşleri Başkanlığı’nca görevlendirildi."),
                         [("Başkanlığı’nca", 0.75)])
        self.assertIn("'Meclisine' olmalı", kural_denetimi(blok("Türkiye Büyük Millet Meclisi'ne"))[0].aciklama)

    def test_kesmesiz_yapi_devlet_ve_kaynakca_yakalanmaz(self):
        self.assertEqual(self.bul("Bilgiler Türk Dil Kurumundan alındı."), [])
        self.assertEqual(self.bul("Van'daki Akdamar Kilisesi’ni gezdik."), [])  # yapı adı
        self.assertEqual(self.bul("Hırvatistan Avrupa Birliği’ne katıldı; Sovyetler Birliği’nin dağılması."), [])
        self.assertEqual(self.bul("Anadolu Medeniyetleri Müzesi’ndeki eserler."), [])
        self.assertEqual(self.bul("Mustafa Kemal Kafkas Cephesi’ne atandı."), [])
        self.assertEqual(self.bul("Kaya, A. (2010). Türk Dil Kurumu'nun tarihi. Ankara: TDK."), [])
        self.assertEqual(self.bul("Okulumuzun müdürü Kurulu'nun kararını okudu."), [])  # ad değil


class CokKelimeliAdKesmeTesti(unittest.TestCase):
    """K72: çok kelimeli özel ada gelen durum eki; kitap aynı adı başka yerde kesmeyle yazmışsa."""

    def bul(self, *metinler):
        from derskitabi.kriterler.yazim import cok_kelimeli_ad_kesme_denetimi
        bloklar = [Blok(10 + i, 1, (0.0, 0.0, 100.0, 20.0), m, "10", "paragraf") for i, m in enumerate(metinler)]
        return [t.metin_parcasi for t in cok_kelimeli_ad_kesme_denetimi(bloklar)]

    def test_kitap_kesmeyle_yazdigi_adi_kesmesiz_yazmis(self):
        self.assertEqual(self.bul("James Webb Uzay Teleskobu’nun aynası büyüktür.",
                                  "James Webb Uzay Teleskobundan gelen görüntüler."), ["James Webb Uzay Teleskobundan"])
        # Aynı yerde iki ad ('Dünya Savaşı', 'İkinci Dünya Savaşı'): uzun olan bir kez
        self.assertEqual(self.bul("İkinci Dünya Savaşı’nda Türkiye tarafsız kaldı. Dünya Savaşı’ndan sonra.",
                                  "İkinci Dünya Savaşından sonra yeni bir düzen kuruldu."), ["İkinci Dünya Savaşından"])

    def test_belirsiz_durumlar_yakalanmaz(self):
        self.assertEqual(self.bul("Uzay Teleskobundan gelen görüntüler."), [])  # kitap kesmeyle yazmamış
        self.assertEqual(self.bul("Türk Edebiyatı’nda", "Türk Edebiyatında", "Türk Edebiyatının"), [])  # çoğunluk kesmesiz
        self.assertEqual(self.bul("Mümtaz Bey’in evi.", "Mümtaz Beyin evi."), [])  # unvan
        self.assertEqual(self.bul("Türk Dil Kurumu’nun", "Türk Dil Kurumunun"), [])  # kurum adı kesme almaz (K71)
        self.assertEqual(self.bul("Türk Medeni Kanunu’na göre", "Türk Medeni Kanunu kabul edildi."), [])  # ad parçası
        self.assertEqual(self.bul("Orta Çağ’da", "Kaya, A. (2010). Orta Çağda Avrupa. Ankara."), [])  # kaynakça


class K63KacanHataTesti(unittest.TestCase):
    """K63: K52'de kaçan hata türlerinden dört kesin kural (örnekler K52 ve geliştirme kümesinden)."""

    YENI = {"donem_adi_buyuk", "sifat_fiil_noktali_virgul", "tirnak_uyumsuz", "sapka"}

    def bul(self, metin, tur="paragraf"):
        return [(x.alt_tur, x.metin_parcasi, x.guven_skoru) for x in kural_denetimi(blok(metin, tur))
                if x.alt_tur in self.YENI]

    def test_tarihi_donem_adi(self):
        self.assertEqual(self.bul("Bu yüzden ferman, bütün Tanzimat dönemi boyunca uygulandı."),
                         [("donem_adi_buyuk", "Tanzimat dönemi", 0.75)])
        self.assertEqual(self.bul("Şiirleri II. Meşrutiyet döneminde yayımlandı."),
                         [("donem_adi_buyuk", "Meşrutiyet döneminde", 0.75)])
        # Doğru yazım, genel ad (çoğul), listede olmayan tanımlayıcı kullanım ve kaynakça yakalanmaz
        self.assertEqual(self.bul("Tanzimat Dönemi'nde gazeteye önem verildi; Lale Devri sona erdi."), [])
        self.assertEqual(self.bul("Dünya tarihinde birçok buzul dönemleri yaşanmıştır. Buzul dönemleri uzundur."), [])
        self.assertEqual(self.bul("Osmanlı döneminde yapılan eserler incelendi."), [])
        self.assertEqual(self.bul("Demir, Ş. (2011). Tanzimat döneminde bir devlet politikası. Türkiyat Dergisi."), [])

    def test_sifat_fiilden_sonra_noktali_virgul(self):
        self.assertEqual(self.bul("Roket: Uyduları uzaya taşımak için kullanılan; yakıt, motor, egzoz gibi bölümlerden "
                                  "oluşan sivri burunlu araçtır."),
                         [("sifat_fiil_noktali_virgul", "kullanılan;", 0.75)])
        self.assertEqual(self.bul("Uzay Mekiği Yeniden kullanılabilme özelliği olan; büyük uyduları, astronotları ve "
                                  "malzemeleri taşıyan araçtır."),
                         [("sifat_fiil_noktali_virgul", "olan;", 0.75)])
        # Önceki grupta virgül (TDK: virgüllü takımları ayırır), sözlük tanımı ve 'anlaşılan' zarfı yakalanmaz
        self.assertEqual(self.bul("Teşbihin temel ögeleri, benzeyen ve benzetilen; yardımcı ögeleri ise benzetme "
                                  "yönü ve benzetme edatıdır."), [])
        self.assertEqual(self.bul("özgü: 1. Birine, bir şeye ait olan; öze, has, mahsus."), [])
        self.assertEqual(self.bul("Ozan çok dertliydi anlaşılan; bu söz onun yüreğinden kopup gelen bir ağıttı."), [])

    def test_tirnak_uyumsuzlugu(self):
        self.assertEqual(self.bul("Bu, yapay zekâ destekli “Orman Yangın Sistemi\" ile izlenir."),
                         [("tirnak_uyumsuz", "“Orman Yangın Sistemi\"", 0.75)])
        self.assertEqual(self.bul("Bana: \"Siz\", \"Kâmran Bey” derken eğleniyorsun gibi geliyor."),
                         [("tirnak_uyumsuz", "\"Kâmran Bey”", 0.75)])
        # Uyumlu tırnaklar ve iç içe alıntıdaki açılış tırnağı yakalanmaz
        self.assertEqual(self.bul("Atatürk “Muhtaç olduğun kudret mevcuttur!” diyor. \"Bu da\" doğru."), [])
        self.assertEqual(self.bul("“Burada en sevdiğim bir yer de \"Söğütlük\" dedikleri dere kenarı.”"), [])

    def test_duzeltme_isareti(self):
        self.assertEqual(self.bul("Fermanın özelliği kağıt üzerinde kalmamasıydı. Lâle Devri’nde ilişkiler gelişti."),
                         [("sapka", "kağıt", 0.5), ("sapka", "Lâle", 0.5)])
        self.assertEqual(self.bul("Çalışma Kağıdı’na karekoddan ulaşabilirsiniz."),
                         [("sapka", "Kağıdı", 0.5)])
        # TDK'de iki yazımı olanlar, benzer başlayan başka kelimeler, Osmanlıca tamlama, kişi adı ve kaynakça yakalanmaz
        self.assertEqual(self.bul("Kar yağdı, hala gelmedi; hakim karar verdi."), [])
        self.assertEqual(self.bul("Mekanoreseptörler ve mekanizma; kafile kasedi dinledi."), [])
        self.assertEqual(self.bul("kase-i fağfur: Çin porseleninden yapılmış kâse."), [])
        self.assertEqual(self.bul("Görsel: Rüzgar ÇİÇEK. Kaynak: Kahya, E. (2022). Prehistorik izler."), [])
        # Doğru yazım
        self.assertEqual(self.bul("Kâğıt, hikâye, rüzgâr ve dükkân doğru yazılmıştır; lale açtı."), [])


class K75KuralTesti(unittest.TestCase):
    """K75: eski ölçümlerin A sayfalarında kaçan, TDK'ye dayanan türler."""

    def _turler(self, metin):
        return [(t.alt_tur, t.metin_parcasi) for t in kural_denetimi(blok(metin))]

    def test_bitisik_ekli(self):
        self.assertIn(("bitisik_ayri", "gökcisimlerini"), self._turler("Teleskoplarla gökcisimlerini incelemek."))
        self.assertIn(("bitisik_ayri", "herşeyi"), self._turler("O herşeyi bilir."))
        self.assertEqual(self._turler("Bir çokgenin alanını bulunuz."), [])
        self.assertEqual(self._turler("Herbırt Vayn Boyır geldi."), [])  # adın okunuşu

    def test_hal_durum_anlami(self):
        self.assertIn(("sapka", "haline"), self._turler("Yıldız haline gelir."))
        self.assertIn(("sapka", "halde"), self._turler("Geldiği halde konuşmadı."))
        self.assertEqual(self._turler("Sebzeler halde satılır."), [])  # sebze meyve hali
        self.assertEqual(self._turler("Yıldız hâline gelir."), [])

    def test_itibariyle_ve_tabi(self):
        self.assertIn(("sik_yanlis", "itibariyle"), self._turler("Genel itibariyle yalın."))
        self.assertIn(("tabi_tabii", "tabi"), self._turler("Sözleri ve tabi bu arada görüşleri."))
        self.assertIn(("tabi_tabii", "Tabi"), self._turler("Tabi ki gelecek."))
        self.assertEqual(self._turler("Halk göçe tabi tutuldu. Kurala tabi olan herkes."), [])

    def test_neolitik_ve_tirnak_boslugu(self):
        tur = self._turler("Bu alanlar Neolitik döneme ait.")
        self.assertIn(("donem_adi_buyuk", "Neolitik döneme"), tur)
        self.assertIn("'Neolitik Dönem'", kural_denetimi(blok("Bu alanlar Neolitik döneme ait."))[0].aciklama)
        self.assertTrue(any(a == "noktalama_bosluk" for a, _ in self._turler("Bunlar var.’Dedeoğlu da yazdı.")))


if __name__ == "__main__":
    unittest.main()
