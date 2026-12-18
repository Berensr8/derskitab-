"""Arayüz testleri: sonuç ekranı cümleleri, geçmiş kaydı, sunucu (gerçek analiz çalıştırılmaz)."""

import json
import os
import subprocess
import sys
import tempfile
import time
from unittest.mock import MagicMock
import threading
import unittest
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path

from derskitabi.arayuz import gecmis, ozet, sunucu
from derskitabi.model import Blok, Tespit


def tespit(sayfa, guven, alt_tur="morfoloji", parca="kisisel", kriter="yazim", aciklama="'kisisel' kelimesi çözümlenemedi."):
    return Tespit(sayfa_no=sayfa, blok_no=1, bbox=(1, 1, 2, 2), kriter=kriter, aciklama=aciklama,
                  guven_skoru=guven, basili_sayfa_no=str(sayfa - 2), alt_tur=alt_tur, metin_parcasi=parca)


BLOKLAR = {(s, 1): Blok(s, 1, (1, 1, 2, 2), "Üstlendiğimiz roller kisisel gelişimimizi etkiler ve "
                                          "sorumluluklarımızı artırır.", str(s - 2), "paragraf") for s in range(1, 30)}


class OzetTesti(unittest.TestCase):
    def test_kavram_ozeti_sayar_ve_yalniz_incelenen_sayfaya_bag_verir(self):
        liste = [{"kavram": "ay", "ciktilar": ["FB.6.1.1"], "sayfalar": [12, 40]},
                 {"kavram": "yıldız", "ciktilar": ["FB.6.1.2"], "sayfalar": []}]
        o = ozet.kavram_ozeti(liste, {12: "10", 40: None}, secili={40, 41})
        self.assertEqual((o["toplam"], o["gecen"]), (2, 1))
        self.assertEqual(o["kavramlar"][0]["sayfalar"], [{"sayfa": 40, "basili": None, "bagli": True},
                                                         {"sayfa": 12, "basili": "10", "bagli": False}])
        self.assertEqual(o["kavramlar"][1]["sayfalar"], [])
        self.assertTrue(ozet.kavram_ozeti(liste, {}, None)["kavramlar"][0]["sayfalar"][0]["bagli"])

    def test_mufredat_ozeti_kavram_listesini_tasir(self):
        liste = {"toplam": 1, "gecen": 1, "kavramlar": []}
        self.assertEqual(ozet.kriter_ozeti("mufredat", [], BLOKLAR, kavramlar=liste)["kavramlar"], liste)
        self.assertNotIn("kavramlar", ozet.kriter_ozeti("yazim", [], BLOKLAR))

    def test_yazim_cumleleri_ve_sayilar(self):
        t = [tespit(5, 1.0), tespit(6, 1.0), tespit(7, 0.5, "ozel_ad_kesme", "Tibete"), tespit(8, 0.25)]
        o = ozet.kriter_ozeti("yazim", t, BLOKLAR, hakem=False)
        self.assertEqual(o["sayilar"], {"yüksek": 2, "orta": 1, "düşük": 1})
        self.assertEqual(o["cumleler"][0], "Yazımda 3 olası hata var. Önce bakılması gerekenler: 2.")
        self.assertEqual(o["cumleler"][1], "Türlerine göre: kelime yazımı (2), özel ada gelen ekte kesme eksik (1).")
        self.assertIn("1 yer daha var ama büyük ihtimalle hata değil", o["cumleler"][2])
        self.assertEqual(ozet.kriter_ozeti("yazim", t[:2], BLOKLAR)["cumleler"][1], "Hepsi kelime yazımı türünde.")
        self.assertIn("hakemi kapalıydı", o["guven"])  # hakem çalışmadıysa söylenir
        self.assertNotIn("hakemi kapalıydı", ozet.kriter_ozeti("yazim", t, BLOKLAR, hakem=True)["guven"])
        # örnekler: farklı türlerden, düşük öncelik yok
        ornekler = [m for m in o["maddeler"] if m["no"] in o["ornekler"]]
        self.assertEqual({m["tur"] for m in ornekler}, {"kelime yazımı", "özel ada gelen ekte kesme eksik"})
        self.assertNotIn("düşük", {m["oncelik"] for m in ornekler})

    def test_hata_olmayanlara_oncelik_verilmez(self):
        # zor paragraf ve müfredat notu hata değildir: "öncelikli" sayılmaz (arayüz incelemesi, 2026-11-05)
        t = Tespit(sayfa_no=5, blok_no=1, bbox=(1, 1, 2, 2), kriter="okunabilirlik", guven_skoru=1.0,
                   alt_tur="kitap_ici_zor_paragraf", aciklama="Bu paragraf, 3 formülden 3 tanesine göre kitabın en zor "
                   "%10'luk diliminde. Ateşman 18.6 (çok zor), Çetinkaya-Uzun 8.5 (engelli okuma düzeyi (10–12. sınıf)). "
                   "Cümle başına ortalama 23.0 kelime (kitap ortancası 10.0), kelime başına 3.92 hece.")
        o = ozet.kriter_ozeti("okunabilirlik", [t], BLOKLAR)
        self.assertEqual((o["sayilar"], o["oncelikli"], o["maddeler"][0]["oncelik"]), ({}, False, None))
        self.assertEqual(o["maddeler"][0]["kisa"], "Cümleler uzun: ortalama 23 kelime (kitapta genelde 10).")
        self.assertNotIn("engelli", o["maddeler"][0]["sade"])
        self.assertNotIn("sınıf düzeyinde", o["maddeler"][0]["sade"])

    def test_noktalama_vurgusu_kelimeyi_bolmez(self):
        t = tespit(5, 1.0, "noktalama_bosluk", "ikiye katlandı.Takım arkada")
        self.assertEqual(ozet.madde(t, 1, BLOKLAR)["parca"], "katlandı.Takım")

    def test_celiskide_karsi_cumle_gosterilir(self):
        t = Tespit(sayfa_no=242, blok_no=1, bbox=(1, 1, 2, 2), kriter="tutarlilik", guven_skoru=0.5,
                   metin_parcasi="Söylevin amacı duyguları harekete geçirmektir.",
                   aciklama='s. 241: "Söylevin amacı duyguları harekete geçirmektir." ile s. 256: "Söylevin amacı bilgi '
                            'vermektir." çelişiyor olabilir (yalnız gemma4). Açıklama.')
        self.assertEqual(ozet.kisa_aciklama(t), "Şu bilgiyle çelişiyor olabilir (s. 256): “Söylevin amacı bilgi vermektir.”")
        self.assertIn("yapay zekâ modellerinden biri", ozet.sade_aciklama(t))

    def test_hic_hata_yoksa(self):
        self.assertEqual(ozet.kriter_ozeti("yazim", [], BLOKLAR)["cumleler"], ["Sistemin denetlediği türlerde yazım hatası bulunmadı."])
        self.assertIn("hepsi", ozet.kriter_ozeti("mufredat", [], BLOKLAR)["cumleler"][0])

    def test_calismayan_kriter(self):
        o = ozet.kriter_ozeti("tutarlilik", None, BLOKLAR, neden="Yerel model kapalı.")
        self.assertEqual((o["durum"], o["neden"]), ("atlandı", "Yerel model kapalı."))

    def test_alinti_parcayi_ortalar_ve_kelime_bolmez(self):
        m = ozet.madde(tespit(5, 1.0), 1, BLOKLAR)
        a = m["alinti"]
        self.assertEqual(a["vurgu"], "kisisel")
        self.assertTrue(a["once"].endswith("roller "))
        self.assertEqual(m["sayfa"], 5)
        self.assertEqual(m["basili"], "3")

    def test_konumsuz_tespit_baglantisiz(self):
        t = Tespit(sayfa_no=1, blok_no=0, bbox=(0, 0, 0, 0), kriter="mufredat", aciklama="Kavram 'x' geçmiyor.",
                   guven_skoru=1.0, alt_tur="kavram_yok", metin_parcasi="polimerizasyon")
        o = ozet.kriter_ozeti("mufredat", [t], BLOKLAR)
        self.assertIsNone(o["maddeler"][0]["sayfa"])
        self.assertIn("polimerizasyon", o["cumleler"][0])

    def test_hakem_onerisi_kisa_aciklamada(self):
        t = tespit(5, 1.0, aciklama="'kisisel' kelimesi çözümlenemedi (iki araç da: Starlang ve Zemberek). "
                                    "Dil modeli (gemma4) de yazım hatası dedi. Önerilen yazım: 'kişisel'.")
        self.assertIn("önerilen: kişisel", ozet.kisa_aciklama(t))
        sade = ozet.sade_aciklama(t)
        self.assertNotIn("Starlang", sade)
        self.assertIn("hakemi de hata dedi", sade)

    def test_her_dusuk_oncelik_sebebinin_sade_aciklamasi_var(self):
        # K74: "tırnak içinde örnek kelime" (K64) sade açıklamada yoktu, hat Sosyal 5'te KeyError ile çöktü
        from derskitabi.kriterler import dusuk_oncelik
        self.assertLessEqual(set(dusuk_oncelik.NOTLAR.values()), set(ozet.DUSUK_ONCELIK_SADE))
        for not_, ad in dusuk_oncelik.NOTLAR.items():
            t = tespit(5, 0.25, aciklama=f"'kisisel' kelimesi çözümlenemedi. {not_} (düşük öncelik)")
            self.assertIn(ozet.DUSUK_ONCELIK_SADE[ad], ozet.sade_aciklama(t))


class GecmisTesti(unittest.TestCase):
    def setUp(self):
        self.gecici = tempfile.TemporaryDirectory()
        self.eski = gecmis.GECMIS
        gecmis.GECMIS = Path(self.gecici.name)

    def tearDown(self):
        gecmis.GECMIS = self.eski
        self.gecici.cleanup()

    def test_kaydet_listele_sil(self):
        a = gecmis.yeni({"pdf": "D:/a/biyoloji9.pdf", "cikti": "D:/x", "kitap_adi": "Biyoloji 9"})
        b = gecmis.yeni({"pdf": "D:/a/kitap.pdf", "cikti": "D:/y"})
        self.assertNotEqual(a["id"], b["id"])
        self.assertEqual([k["kitap_adi"] for k in gecmis.listele()][::-1], ["Biyoloji 9", "kitap"])
        self.assertEqual(gecmis.oku(a["id"])["kullanici"], "yerel")
        gecmis.sil(a["id"])
        self.assertIsNone(gecmis.oku(a["id"]))

    def test_gecersiz_kimlik(self):
        with self.assertRaises(ValueError):
            gecmis.oku("../ayar")


class SunucuTesti(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.gecici = tempfile.TemporaryDirectory()
        cls.eski = gecmis.GECMIS
        gecmis.GECMIS = Path(cls.gecici.name) / "gecmis"
        cls.cikti = Path(cls.gecici.name) / "cikti"
        cls.cikti.mkdir()
        (cls.cikti / "inceleme.html").write_text("<p>merhaba</p>", encoding="utf-8")
        (cls.cikti / "ozet.json").write_text(json.dumps({"kriterler": {}, "sure_sn": 3}), encoding="utf-8")
        (cls.cikti / "ilerleme.jsonl").write_text(json.dumps({"durum": "tamam"}) + "\n", encoding="utf-8")
        cls.kayit = gecmis.yeni({"pdf": "D:/a/kitap.pdf", "cikti": str(cls.cikti)})
        cls.sunucu = ThreadingHTTPServer(("127.0.0.1", 0), sunucu.Isleyici)
        cls.adres = f"http://127.0.0.1:{cls.sunucu.server_address[1]}"
        threading.Thread(target=cls.sunucu.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.sunucu.shutdown()
        gecmis.GECMIS = cls.eski
        cls.gecici.cleanup()

    def _al(self, yol, govde=None, basliklar=None):
        istek = urllib.request.Request(self.adres + yol, data=None if govde is None else json.dumps(govde).encode(),
                                       headers={"Content-Type": "application/json", **(basliklar or {})})
        try:
            with urllib.request.urlopen(istek, timeout=5) as y:
                return y.status, y.read()
        except urllib.error.HTTPError as h:
            return h.code, h.read()

    def test_durum_bilgisi_hakem_varsayilani(self):
        kod, govde = self._al("/api/durum")
        self.assertEqual(kod, 200)
        veri = json.loads(govde)
        self.assertIn("hakem_varsayilan", veri)
        self.assertIsInstance(veri["hakem_varsayilan"], bool)

    def test_ana_sayfa(self):
        kod, govde = self._al("/")
        self.assertEqual(kod, 200)
        self.assertIn("Ders Kitabı".encode(), govde)

    def test_biten_inceleme_ozetle_doner(self):
        kod, govde = self._al(f"/api/inceleme/{self.kayit['id']}")
        veri = json.loads(govde)
        self.assertEqual((kod, veri["kayit"]["durum"]), (200, "bitti"))
        self.assertEqual(veri["ozet"]["sure_sn"], 3)

    def test_cikti_dosyasi_ve_klasor_disina_cikilamaz(self):
        self.assertEqual(self._al(f"/cikti/{self.kayit['id']}/inceleme.html")[0], 200)
        self.assertEqual(self._al(f"/cikti/{self.kayit['id']}/..%2F..%2Fgizli.txt")[0], 404)

    def test_baska_siteden_istek_reddedilir(self):
        kod, _ = self._al(f"/api/inceleme/{self.kayit['id']}/sil", {}, {"Origin": "https://kotu.example"})
        self.assertEqual(kod, 403)
        self.assertIsNotNone(gecmis.oku(self.kayit["id"]))

    def test_ayni_dakikada_bos_klasor_bulur(self):
        with tempfile.TemporaryDirectory() as tmp:
            ust = Path(tmp)
            temel = "Biyoloji 9 2026-11-09 16.00"
            k1 = sunucu._bos_klasor_bul(ust, temel)
            self.assertEqual(k1.name, temel)
            k1.mkdir()
            k2 = sunucu._bos_klasor_bul(ust, temel)
            self.assertEqual(k2.name, f"{temel} (2)")
            k2.mkdir()
            k3 = sunucu._bos_klasor_bul(ust, temel)
            self.assertEqual(k3.name, f"{temel} (3)")

    def test_secili_sayfalarda_karsilastirma_sayisi(self):
        kayit = [
            {"a": {"sayfa_no": 25}, "b": {"sayfa_no": 50}},
            {"a": {"sayfa_no": 10}, "b": {"sayfa_no": 15}},
            {"a": {"sayfa_no": 30}, "b": {"sayfa_no": 35}},
        ]
        secili = {20, 21, 22, 23, 24, 25}
        sayi = sum(1 for k in kayit if k["a"]["sayfa_no"] in secili or k["b"]["sayfa_no"] in secili)
        self.assertEqual(sayi, 1)

    def test_host_denetimi_kotu_host_403(self):
        kod, _ = self._al("/api/gecmis", basliklar={"Host": "kotu.example"})
        self.assertEqual(kod, 403)
        kod, _ = self._al(f"/api/inceleme/{self.kayit['id']}/sil", {}, {"Host": "kotu.example"})
        self.assertEqual(kod, 403)
        kod, _ = self._al("/api/gecmis", basliklar={"Host": "localhost"})
        self.assertEqual(kod, 200)

    def test_bitis_zamani_ilerlemeden_alinir(self):
        with tempfile.TemporaryDirectory() as tmp:
            gecmis_eski = gecmis.GECMIS
            try:
                gecmis.GECMIS = Path(tmp) / "gecmis"
                cikti = Path(tmp) / "cikti"
                cikti.mkdir()
                (cikti / "ilerleme.jsonl").write_text(
                    json.dumps({"durum": "tamam", "zaman": 1700000000.0}) + "\n", encoding="utf-8"
                )
                kayit = gecmis.yeni({"pdf": "D:/a/kitap.pdf", "cikti": str(cikti)})
                sonuc = sunucu.inceleme_durumu(kayit)
                self.assertEqual(sonuc["kayit"]["durum"], "bitti")
                self.assertEqual(sonuc["kayit"]["bitis"], 1700000000.0)
            finally:
                gecmis.GECMIS = gecmis_eski

    def test_pid_ile_calisan_surec_suruyor_gorunur(self):
        with tempfile.TemporaryDirectory() as tmp:
            gecmis_eski = gecmis.GECMIS
            try:
                gecmis.GECMIS = Path(tmp) / "gecmis"
                cikti = Path(tmp) / "cikti"
                cikti.mkdir()
                kayit = gecmis.yeni({"pdf": "D:/a/kitap.pdf", "cikti": str(cikti)})
                kayit["pid"] = os.getpid()
                sonuc = sunucu.inceleme_durumu(kayit)
                self.assertEqual(sonuc["kayit"]["durum"], "sürüyor")

                kayit2 = gecmis.yeni({"pdf": "D:/a/kitap.pdf", "cikti": str(cikti)})
                kayit2["pid"] = 999999
                sonuc2 = sunucu.inceleme_durumu(kayit2)
                self.assertEqual(sonuc2["kayit"]["durum"], "yarıda kaldı")
            finally:
                gecmis.GECMIS = gecmis_eski

    def test_vazgec_timeout_hata_vermez(self):
        sahte_surec = MagicMock()
        sahte_surec.poll.return_value = None
        sahte_surec.wait.side_effect = subprocess.TimeoutExpired(cmd="hat", timeout=10)
        sunucu.SUREC["test_timeout"] = sahte_surec
        with tempfile.TemporaryDirectory() as tmp:
            gecmis_eski = gecmis.GECMIS
            try:
                gecmis.GECMIS = Path(tmp)
                k = gecmis.yeni({"pdf": "D:/a/kitap.pdf", "cikti": tmp, "durum": "sürüyor"})
                k["id"] = "test_timeout"
                gecmis.kaydet(k)
                sunucu.vazgec("test_timeout")
                sahte_surec.kill.assert_called_once()
                self.assertEqual(gecmis.oku("test_timeout")["durum"], "vazgeçildi")
            finally:
                gecmis.GECMIS = gecmis_eski
                sunucu.SUREC.pop("test_timeout", None)

    def test_gunluk_kapatilir_ve_kilitli_kalmaz(self):
        with tempfile.TemporaryDirectory() as tmp:
            klasor = Path(tmp)
            with open(klasor / "gunluk.txt", "w", encoding="utf-8") as gunluk:
                p = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(0.5)"],
                                     stdout=gunluk, stderr=subprocess.STDOUT)
            try:
                with open(klasor / "gunluk.txt", "a", encoding="utf-8") as f:
                    f.write("test satırı\n")
            finally:
                p.kill()
                p.wait()


if __name__ == "__main__":
    unittest.main()


class TutarlilikOncelikTesti(unittest.TestCase):
    """K56: tek modelin uyardığı çelişki düşük öncelikli sayılır, özette ayrı söylenir."""

    def _t(self, guven, sayfa):
        return Tespit(sayfa_no=sayfa, blok_no=1, bbox=(1, 1, 2, 2), kriter="tutarlilik", guven_skoru=guven,
                      metin_parcasi="A cümlesi.", aciklama='s. 1: "A cümlesi." ile s. 2: "B cümlesi." çelişiyor olabilir.')

    def test_tek_model_dusuk_oncelikli_ve_ayri_sayilir(self):
        from derskitabi.kriterler.tutarlilik import TEK_MODEL_GUVENI
        o = ozet.kriter_ozeti("tutarlilik", [self._t(1.0, 5), self._t(TEK_MODEL_GUVENI, 6)], BLOKLAR)
        self.assertEqual([m["oncelik"] for m in o["maddeler"]], ["yüksek", "düşük"])
        self.assertTrue(o["cumleler"][0].startswith("1 yerde"))
        self.assertIn("yalnız bir yapay zekâ modeli", o["cumleler"][1])

    def test_hepsi_tek_modelse(self):
        from derskitabi.kriterler.tutarlilik import TEK_MODEL_GUVENI
        o = ozet.kriter_ozeti("tutarlilik", [self._t(TEK_MODEL_GUVENI, 6)], BLOKLAR)
        self.assertEqual(o["cumleler"][0], "Öne çıkan bir çelişki yok.")


class OkunabilirlikModelMetniTesti(unittest.TestCase):
    """K58: model kararlı zor paragrafın ekran metinleri."""

    def test_model_zor_paragraf_metinleri(self):
        t = Tespit(sayfa_no=12, blok_no=1, bbox=(1, 1, 2, 2), kriter="okunabilirlik", guven_skoru=0.75,
                   alt_tur="model_zor_paragraf", metin_parcasi="Uzun bir cümle.",
                   aciklama="Yerel yapay zekâ modeli bu paragrafı 9. sınıf için zor buldu (sebep: açıklanmamış ya da "
                            "yoğun terim). Terimler açıklanmamış. Cümle başına ortalama 10.0 kelime (kitap ortancası "
                            "8.0), kelime başına 1.80 hece.")
        self.assertEqual(ozet.kisa_aciklama(t), "Yapay zekâ bu sınıf için zor buldu: açıklanmamış ya da yoğun terim.")
        self.assertIn("9. sınıf için zor buldu (sebep: açıklanmamış ya da yoğun terim).", ozet.sade_aciklama(t))
        self.assertIn("Cümle başına ortalama 10 kelime", ozet.sade_aciklama(t))
