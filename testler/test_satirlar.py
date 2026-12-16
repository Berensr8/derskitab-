"""Satır bloklarını birleştirme testleri. Çalıştırma: python -m unittest -v"""

import unittest

from derskitabi.model import Blok
from derskitabi.satirlar import birlesik_bloklar, grup_metni, satir_gruplari


def satir(no, y, metin, x0=43, x1=388, sayfa=101):
    return Blok(sayfa, no, (x0, y, x1, y + 12), metin, "100", "paragraf" if len(metin.split()) >= 5 else "kisa")


# TDE 12, s.101: biyografi kutusunda her satır ayrı blok
BIYOGRAFI = [satir(13, 528, "eğitimini yarıda bıraktı. 1936’da Ankara’da memurluk yapmaya başladı. 1 Ocak"),
             satir(14, 542, "1949’dan 15 Haziran 1950’ye kadar Yaprak dergisini çıkardı. Orhan Veli’nin Garip"),
             satir(15, 556, "tarzında yazdığı ilk şiirleri 1937’de Varlık dergisinde yayımlandı. Şiirlerinde beş", x1=386),
             satir(16, 570, "duyuyla algıladığı yaşamı birçok ayrıntıya yer vererek dile getirdi.", x1=300)]


class SatirTesti(unittest.TestCase):
    def test_biyografi_satirlari_tek_paragraf(self):
        gruplar = satir_gruplari(BIYOGRAFI)
        self.assertEqual([[b.blok_no for b in g] for g in gruplar], [[13, 14, 15, 16]])
        metin, baslar = grup_metni(gruplar[0])
        self.assertIn("Orhan Veli’nin Garip tarzında yazdığı ilk şiirleri 1937’de", metin)
        self.assertEqual(metin[baslar[2]:baslar[2] + 8], "tarzında")

    def test_kunye_ad_listesi_birlesmez(self):
        kunye = [satir(1, 100, "Dil Uzmanı", x1=120), satir(2, 114, "Emel ERKİN", x1=118)]
        self.assertEqual(len(satir_gruplari(kunye)), 2)

    def test_iki_satirlik_baslik_birlesmez(self):
        # Sosyal 6 s.41: kalın haber başlığı (iki satır) + haber metni
        baslik = Blok(41, 5, (57, 253, 330, 281), "Çevre kirliliği nedeniyle dünyada 13 milyon tür, yok olma tehlikesiyle karşı karşıya", "41", "paragraf")
        metin = Blok(41, 6, (57, 285, 330, 405), "\"... Sürdürülebilir Üretim ve Tüketim Derneği Başkanı, şu açıklamada bulundu.", "41", "paragraf")
        self.assertEqual(len(satir_gruplari([baslik, metin])), 2)

    def test_liste_maddesi_ve_uzak_blok_birlesmez(self):
        bloklar = [satir(1, 100, "Görseldeki materyaller yerine farklı materyaller de kullanılabilir ve"),
                   satir(2, 114, "a) hazırlayacağınız sokağa edebiyatçıların adlarını veriniz.")]
        self.assertEqual(len(satir_gruplari(bloklar)), 2)
        uzak = [satir(1, 100, "Görseldeki materyaller yerine farklı materyaller de kullanılabilir ve"),
                satir(2, 160, "ayrıca öğretmeninizin önerdiği başka materyaller de olabilir.")]
        self.assertEqual(len(satir_gruplari(uzak)), 2)

    def test_tiresi_kaybolmus_kelime(self):
        a, b = satir(1, 100, "başlayan Anday, 1937’den itibaren Ga"), satir(2, 114, "rip tarzında şiirler yazdı.")
        metin, _ = grup_metni([a, b], bilesik_mi=lambda k: k in {"garip", "Garip", "tarzında"})
        self.assertIn("itibaren Garip tarzında", metin)

    def test_satir_sonu_tiresi_silinir(self):
        a, b = satir(1, 100, "sürdürülebilir olmasına ve top-"), satir(2, 114, "lumsal fayda sağlayacak nitelikler taşımasına")
        self.assertIn("ve toplumsal fayda", grup_metni([a, b])[0])
        c = satir(2, 114, "Yunan ilişkileri gelişti ve yeni bir dönem başladı.")
        self.assertIn("Türk-Yunan", grup_metni([satir(1, 100, "bu dönemde Türk-"), c])[0])  # büyük harf: gerçek tire

    def test_tireyle_bolunmus_kelime_girintili_alt_satirda_birlesir(self):
        # K66, Sosyal 7 s.105: madde girintisi (alt satır 18 nk içeride), 17 nk satır, 4 nk bindirme.
        # K52'nin gerçek çelişkisi Ç091 (günün adı) kopan parçadaydı.
        a = Blok(105, 14, (55, 623, 480, 640), 'Zaferin kazanıldığı 27 Eylül günü, 1944 yılından itibaren "Preveze '
                 'Deniz Zaferi ve Deniz Kuv-', "105", "paragraf")
        b = Blok(105, 15, (73, 636, 256, 652), 'vetleri Günü" olarak kutlanmaya başlandı.', "105", "paragraf")
        gruplar = satir_gruplari([a, b])
        self.assertEqual([[x.blok_no for x in g] for g in gruplar], [[14, 15]])
        self.assertIn("Deniz Kuvvetleri Günü\" olarak kutlanmaya", grup_metni(gruplar[0])[0])
        # Tire yoksa aynı geometride birleşmez (girintili madde ayrı bir madde olabilir)
        a2 = Blok(105, 14, (55, 623, 480, 640), "Akdeniz’de Osmanlı hâkimiyeti pekişti ve bölge", "105", "paragraf")
        self.assertEqual(len(satir_gruplari([a2, b])), 2)
        # Tireden sonra büyük harf ya da liste maddesi: birleşmez
        b2 = Blok(105, 15, (73, 636, 256, 652), "a) olarak kutlanmaya başlandı.", "105", "paragraf")
        self.assertEqual(len(satir_gruplari([a, b2])), 2)

    def test_ara_soz_tiresi_silinmez(self):
        # K66, TDE 12 s.130: satır sonundaki tire ara sözü kapatıyor; kelime bölme tiresi değil
        a = Blok(130, 34, (59, 698, 513, 710), "dizeleri size şairlerle -genel olarak sanatçılarla-", "130", "paragraf")
        b = Blok(130, 35, (71, 712, 205, 724), "ilgili neler düşündürmektedir?", "130", "paragraf")
        gruplar = satir_gruplari([a, b])
        self.assertEqual(len(gruplar), 1)
        self.assertIn("-genel olarak sanatçılarla- ilgili neler", grup_metni(gruplar[0])[0])

    def test_birlesik_blok_ilk_numarayi_ve_kutuyu_alir(self):
        b = birlesik_bloklar(BIYOGRAFI)
        self.assertEqual(len(b), 1)
        self.assertEqual((b[0].blok_no, b[0].bbox[1], b[0].bbox[3], b[0].tur), (13, 528, 582, "paragraf"))


if __name__ == "__main__":
    unittest.main()
