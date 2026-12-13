"""K61: Zor paragraf kararlarının tekrarlanabilirliği; seed'li ve seed'siz, iç içe 3'er tur.

Kullanım: python -X utf8 testseti/araclar/k61_tekrar.py [çıktı.json]
Ollama açık olmalı. Paragraflar inceleme klasörlerindeki önbelleklerden alınır (metin + sınıf).
"""
import json
import random
import sys
import time
from pathlib import Path

PROJE = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJE))
from derskitabi import yerel_model  # noqa: E402
from derskitabi.kriterler import okunabilirlik  # noqa: E402

TOHUM = 20261213
TUR = 3


def paragraflar() -> list[tuple[int, str]]:
    def oku(klasor):
        return [json.loads(k) for k in json.loads((PROJE / "incelemeler" / klasor / "okunabilirlik_onbellek.json")
                                                    .read_text(encoding="utf-8"))]
    fen = oku("fen7 2026-12-12 16.32")
    sosyal = sorted(oku("Sosyal Bilgiler 7 2026-12-12 16.47"), key=json.dumps)
    secilen = random.Random(TOHUM).sample(sosyal, 50)
    return [(sinif, metin) for _, sinif, metin in fen + secilen]


def main() -> None:
    cikti = Path(sys.argv[1]) if len(sys.argv) > 1 else PROJE / "testseti" / "k61_tekrar_sonuclari.json"
    liste = paragraflar()
    cevaplar = {"A": [[] for _ in liste], "B": [[] for _ in liste]}
    bas = time.time()
    for tur in range(TUR):
        for kosul, tohum in (("A", None), ("B", TOHUM)):
            yerel_model.TOHUM = tohum
            for i, (sinif, metin) in enumerate(liste):
                cevaplar[kosul][i].append(okunabilirlik.ollama_zorluk_hakemi(metin, sinif))
            print(f"tur {tur + 1} {kosul} bitti ({time.time() - bas:.0f} sn)", flush=True)
    ozet = {}
    for kosul, c in cevaplar.items():
        n = len(c)
        sonuc = sum(len({x.get("karar") == "ZOR" for x in p}) == 1 for p in c)
        etiket = sum(len({x.get("karar") for x in p}) == 1 for p in c)
        tam = sum(len({json.dumps(x, sort_keys=True, ensure_ascii=False) for x in p}) == 1 for p in c)
        ozet[kosul] = {"paragraf": n, "sonuc_ayni": sonuc, "etiket_ayni": etiket, "tamami_ayni": tam,
                       "zor_sayilari": [sum(p[t].get("karar") == "ZOR" for p in c) for t in range(TUR)]}
        print(kosul, ozet[kosul])
    cikti.write_text(json.dumps({"ozet": ozet, "paragraflar": liste, "cevaplar": cevaplar}, ensure_ascii=False,
                                indent=1), encoding="utf-8")
    print("yazıldı", cikti)


if __name__ == "__main__":
    main()
