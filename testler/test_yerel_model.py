import unittest
from unittest import mock

from derskitabi import yerel_model


class SohbetTohumTesti(unittest.TestCase):
    """K61: TOHUM ayarlıysa Ollama'ya seed gider; değilse gönderilmez."""

    def _gonderilen(self, tohum):
        govdeler = []

        def sahte_istek(yol, govde):
            govdeler.append(govde)
            return {"message": {"content": '{"karar": "UYGUN"}'}}

        with mock.patch.object(yerel_model, "TOHUM", tohum), \
                mock.patch.object(yerel_model, "istek", sahte_istek), \
                mock.patch.object(yerel_model, "yalniz_bu_model", lambda m: None):
            cevap = yerel_model.sohbet("m", "s", "soru", {"karar": {"type": "string"}}, num_predict=10)
        self.assertEqual(cevap, {"karar": "UYGUN"})
        return govdeler[0]["options"]

    def test_tohum_yoksa_gonderilmez(self):
        self.assertNotIn("seed", self._gonderilen(None))

    def test_tohum_varsa_gonderilir(self):
        secenek = self._gonderilen(7)
        self.assertEqual(secenek["seed"], 7)
        self.assertEqual(secenek["temperature"], 0)


if __name__ == "__main__":
    unittest.main()
