"""K52 sayım: kurul oyları (ChatGPT, Gemini, Claude) → çoğunluk; müfredatta A okuyucularının oyları.
Ön kayıt testseti/k52_on_kayit.md §1, §3–6; kilit testseti/bagimsiz7_kilit.txt. Claude ve öğrenci etiket koymaz:
oylar ve eşleşmeler bu betikte mekanik sayılır.

Ortak kurallar:
- Karar çoğunlukla (en az 2/3); çoğunluk yoksa "belirsiz": paydan çıkar, ayrıca yazılır (ön kayıt §1).
- Oy okuma: kimlikten hemen sonra gelen karar (sütun ayracı ne olursa olsun); kimlik ikinci kez geçerse ilki sayılır.
- Sağlamlık (kilit, Claude sapması): her ölçü ayrıca yalnız ChatGPT ve Gemini'nin aynı kararı verdiği maddelerle
  hesaplanır (ikisi ayrışırsa ya da ikisi de "emin değilim" derse madde belirsiz). İki hesap farklı sonuca varırsa
  sonuç belgesinde yazılır.
- Wilson %95 aralığı; Fleiss κ (kurul uyumu).

Yazım (§3): B1 isabeti p1 (Y1), B2 isabeti p2, güven grupları (Y3), B3 kural isabeti (tanı).
  Bulma: kurulun HATA dediği A maddelerinden aynı A sayfasında gösterilen (güven ≥ 0,5) bir sistem tespitiyle
  eşleşenlerin oranı; kapalı = sayfa okuma hariç (Y2), açık = dahil (Y4). Eşleşme kuralı K45/K49'unki
  (k45_oyla._parca_eslesir): tespitin metin parçası A maddesinin sayfa metnindeki yazımını içeriyor ya da onun
  içinde, ya da parçadaki ≥ 3 harfli bütün sözcükler A yazımında var.
Tutarlılık (§4): T1a/T1b isabeti ve yanlış alarmı; bulma (A çelişkileri T1a ∪ T1b'de); kayıp aşaması; aday içi kayıp.
Okunabilirlik (§5): İ ve D'nin ZOR oranı, fark ve tek yönlü Fisher.
Müfredat (§6): bildirilen kavramlarda GEÇMİYOR oranı (M1), kontrol kavramlarında GEÇMİYOR oranı, tema notları.

Çıktı: veri/bagimsiz7/sonuc.json (+ ekrana özet).
"""
import math
import re
import unicodedata
from collections import Counter

from k52_ortak import CIKTI, KITAPLAR, PAKET, PROJE, json_oku, sistem
from k53_cumle import ayni_cift, ayni_cumle, norm, yerlestir
from k53_ortak import json_yaz, katman as k53_katman

KURUL = ("chatgpt", "gemini", "claude")
IKILI = ("chatgpt", "gemini")
MODEL_ADI = {"chatgpt": "gpt", "gemini": "gemini", "claude": "claude"}


def kucuk(s: str) -> str:
    return unicodedata.normalize("NFC", s).replace("İ", "i").replace("I", "ı").lower().replace("ı", "i")


def dosya(desen: str):
    """Paketteki tek dosya; ad küçük harfe ve i'ye indirgenerek `desen` (regex, tam eşleşme) ile bulunur."""
    adaylar = [p for p in PAKET.glob("*.txt") if re.fullmatch(desen, kucuk(p.stem))]
    if len(adaylar) != 1:
        raise SystemExit(f"DUR: '{desen}' için bir dosya bekleniyordu: {[p.name for p in adaylar]}")
    return adaylar[0]


def oku(yol, kalip: re.Pattern, cevir) -> dict:
    oy = {}
    for m in kalip.finditer(yol.read_text(encoding="utf-8")):
        oy.setdefault(m.group(1), cevir(m.group(2)))
    return oy


def wilson(k: int, n: int, z: float = 1.95996) -> list[float]:
    if n == 0:
        return [0.0, 0.0]
    p, d = k / n, 1 + z * z / n
    c, h = (p + z * z / (2 * n)) / d, z * math.sqrt((p * (1 - p) + z * z / (4 * n)) / n) / d
    return [round(max(0.0, c - h), 3), round(min(1.0, c + h), 3)]


def fleiss(oylar: dict, kimlikler: list[str], kategoriler: tuple) -> float | None:
    n, toplam, P = len(KURUL), Counter(), 0.0
    for k in kimlikler:
        c = Counter(oylar[a][k] for a in KURUL)
        P += (sum(v * v for v in c.values()) - n) / (n * (n - 1))
        toplam.update(c)
    P /= len(kimlikler)
    Pe = sum((toplam[x] / (len(kimlikler) * n)) ** 2 for x in kategoriler)
    return round((P - Pe) / (1 - Pe), 3) if Pe < 1 else None


def cogunluk(oylar: dict, k: str, kararlar: tuple) -> str:
    c = Counter(oylar[a][k] for a in KURUL)
    return next((x for x in kararlar if c[x] >= 2), "BELIRSIZ")


def ikili(oylar: dict, k: str, kararlar: tuple) -> str:
    x, y = (oylar[a][k] for a in IKILI)
    return x if x == y and x in kararlar else "BELIRSIZ"


def oran(sonuc: dict, kimlikler: list[str], olumlu: str, olumsuz: tuple) -> dict:
    s = Counter(sonuc[k] for k in kimlikler)
    e, h = s[olumlu], sum(s[x] for x in olumsuz)
    return {"evet": e, "hayir": h, "belirsiz": len(kimlikler) - e - h,
            "oran": round(e / (e + h), 3) if e + h else None, "wilson": wilson(e, e + h)}


def yuzde(d: dict) -> str:
    if d["oran"] is None:
        return f"0/0 (belirsiz {d['belirsiz']})"
    w = d["wilson"]
    return (f"{d['evet']}/{d['evet'] + d['hayir']} = %{100 * d['oran']:.1f} (%{100 * w[0]:.1f}–%{100 * w[1]:.1f})"
            + (f", belirsiz {d['belirsiz']}" if d["belirsiz"] else ""))


def tut(kosul: bool | None) -> str:
    return "ölçülemedi" if kosul is None else "tuttu" if kosul else "tutmadı"


R = {"kurul": list(KURUL), "saglamlik_ikilisi": list(IKILI)}

# ==================================================================== YAZIM
Y_KARAR = re.compile(r"(K\d{3})[\s|*\t]*(HATA DEĞİL\s*\(alıntı\)|HATA DEĞİL\s*\(PDF\)|HATA DEĞİL|EMİN DEĞİLİM|HATA)")


def y_etiket(k: str) -> str:
    return "HATA" if k == "HATA" else "EMIN" if k.startswith("EM") else "DEGIL"


ya = {m["kimlik"]: m for m in json_oku(CIKTI / "yazim_kurul_anahtar.json")["maddeler"]}
y_ham = {a: oku(dosya(rf"kurul_?{MODEL_ADI[a]}"), Y_KARAR, str.strip) for a in KURUL}
# kilit: ChatGPT K045'i atladı; yalnız o satır aynı sohbette yeniden soruldu, K045 oyu yalnız oradan alınır
assert "K045" not in y_ham["chatgpt"]
ek = oku(dosya(r"kurul_gpt_k045"), Y_KARAR, str.strip)
assert set(ek) == {"K045"}
y_ham["chatgpt"].update(ek)
for a in KURUL:
    assert set(y_ham[a]) == set(ya), f"yazım/{a}: eksik {sorted(set(ya) - set(y_ham[a]))[:5]}"
y_oy = {a: {k: y_etiket(v) for k, v in y_ham[a].items()} for a in KURUL}
Y_KARARLAR = ("HATA", "DEGIL")

b_anahtar = {x["no"]: x for x in json_oku(CIKTI / "yazim_B_anahtar.json")}
a_birlesik = json_oku(CIKTI / "yazim_A_birlesik.json")
a_madde = {x["no"]: x for x in a_birlesik["maddeler"]}
nufus = json_oku(CIKTI / "yazim_B_nufus.json")
a_sistem = {x["sayfa"]: x["sistem"] for x in json_oku(CIKTI / "A_sistem_gizli.json")}

B = [k for k, m in ya.items() if m["kaynak_no"].startswith("B")]
bx = {k: b_anahtar[ya[k]["kaynak_no"]] for k in B}
B1 = [k for k in B if "B1" in bx[k]["katman"]]
B2 = [k for k in B if "B2" in bx[k]["katman"]]
A = [k for k, m in ya.items() if m["kaynak_no"].startswith("A")]


def eslesir(t_parca: str, a_yazim: str) -> bool:  # k45_oyla._parca_eslesir / k49_oyla.eslesir ile aynı
    if not t_parca:
        return False
    tp, ak = t_parca.strip(), a_yazim.strip()
    if tp in ak or ak in tp:
        return True
    kt = [w for w in re.findall(r"\w+", tp.lower()) if len(w) >= 3]
    ka = [w for w in re.findall(r"\w+", ak.lower()) if len(w) >= 3]
    return bool(kt) and all(w in ka for w in kt)


def yazim_olc(sonuc: dict) -> dict:
    r = {"B1": oran(sonuc, B1, "HATA", ("DEGIL",)), "B2": oran(sonuc, B2, "HATA", ("DEGIL",))}
    r["guven_B1"] = {str(g): oran(sonuc, [k for k in B1 if bx[k]["gizli"]["guven"] == g], "HATA", ("DEGIL",))
                     for g in (1.0, 0.75, 0.5)}
    r["kural_B3"] = {}
    for alt in sorted({bx[k]["gizli"]["alt_tur"] for k in B}):
        b3 = [k for k in B if f"B3:{alt}" in bx[k]["katman"]]
        hepsi = [k for k in B if bx[k]["gizli"]["alt_tur"] == alt and k in B1 + b3]
        r["kural_B3"][alt] = {"B3": oran(sonuc, b3, "HATA", ("DEGIL",)),
                              "B1_B3": oran(sonuc, hepsi, "HATA", ("DEGIL",))}
    a_hata = [k for k in A if sonuc[k] == "HATA"]

    def bulunan(kosul) -> dict:
        d = {}
        for k in a_hata:
            m = a_madde[ya[k]["kaynak_no"]]
            d[k] = [(t["alt_tur"], t["guven_skoru"], t["metin_parcasi"]) for t in a_sistem[m["kod"]]
                    if kosul(t) and eslesir(t["metin_parcasi"], m["ara"])]
        return d
    kapali = bulunan(lambda t: t["guven_skoru"] >= 0.5 and t["alt_tur"] != "sayfa_okuma")
    acik = bulunan(lambda t: t["guven_skoru"] >= 0.5)
    gizli = bulunan(lambda t: True)
    na = len(a_hata)
    nk, nac, ng = (sum(bool(v) for v in d.values()) for d in (kapali, acik, gizli))
    r["A"] = {"madde": len(A), "gercek_hata": na, "belirsiz": sum(sonuc[k] == "BELIRSIZ" for k in A),
              "kitap": {kt: sum(ya[k]["kitap"] == kt for k in a_hata) for kt in KITAPLAR},
              "bulma_kapali": {"bulunan": nk, "oran": round(nk / na, 3) if na else None, "wilson": wilson(nk, na)},
              "bulma_acik": {"bulunan": nac, "oran": round(nac / na, 3) if na else None, "wilson": wilson(nac, na)},
              "bulma_gizliler_dahil": ng, "sayfa_okuma_katkisi": nac - nk,
              "eslesmeler": {k: {"acik": acik[k], "gizli": gizli[k]} for k in a_hata if gizli[k]}}
    g1, g075 = r["guven_B1"]["1.0"], r["guven_B1"]["0.75"]
    n1 = lambda d: d["evet"] + d["hayir"]
    katki = nac - nk
    r["olcut"] = {
        "Y1_isabet_35": tut(None if r["B1"]["oran"] is None else r["B1"]["oran"] >= 0.35),
        "Y2_bulma_30": tut(None if not na else nk / na >= 0.30),
        "Y3_oncelik_ters_degil": tut(None if n1(g1) < 5 or n1(g075) < 5 else g1["oran"] >= g075["oran"]),
        "Y4_sayfa_okuma": tut(None if r["B2"]["oran"] is None or not na else
                              r["B2"]["oran"] >= 0.30 and katki >= 3 and katki >= 0.10 * na),
    }
    return r


y_sonuc = {k: cogunluk(y_oy, k, Y_KARARLAR) for k in ya}
y_ikili = {k: ikili(y_oy, k, Y_KARARLAR) for k in ya}
R["yazim"] = yazim_olc(y_sonuc)
R["yazim"]["ikili"] = yazim_olc(y_ikili)
R["yazim"]["nufus"] = nufus
R["yazim"]["katman_farki_haric"] = len(json_oku(CIKTI / "yazim_kurul_anahtar.json")["katman_haric"])
R["yazim"]["A_dayanaksiz"] = len(a_birlesik["dayanaksiz"])
R["yazim"]["fleiss"] = fleiss(y_oy, list(ya), ("HATA", "DEGIL", "EMIN"))
R["yazim"]["dagilim"] = {a: dict(Counter(y_oy[a].values())) for a in KURUL}
R["yazim"]["maddeler"] = [{"kimlik": k, "kaynak_no": m["kaynak_no"], "kitap": m["kitap"], "sayfa_no": m["sayfa_no"],
                           "yazim": m["yazim"], "sonuc": y_sonuc[k], "ikili": y_ikili[k],
                           "oylar": {a: y_ham[a][k] for a in KURUL},
                           **({"alt_tur": bx[k]["gizli"]["alt_tur"], "guven": bx[k]["gizli"]["guven"],
                               "katman": bx[k]["katman"]} if k in bx else
                              {"okuyucular": [s["okuyucu"] for s in a_madde[m["kaynak_no"]]["kaynaklar"]]})}
                          for k, m in sorted(ya.items(), key=lambda x: x[1]["kaynak_no"])]

# ==================================================================== TUTARLILIK
T_KARAR = re.compile(r"([ÇC]\d{3})[\s|*\t]*(ÇELİŞKİ DEĞİL\s*\(kitab[ıi]n bilgisi değil\)|ÇELİŞKİ DEĞİL|ÇELİŞKİ|EMİN DEĞİLİM)")


def t_etiket(k: str) -> str:
    u = norm(k)
    return "DEGIL" if u.startswith("çelişki değil") else "EMIN" if u.startswith("emin") else "CELISKI"


ta = {m["kimlik"]: m for m in json_oku(CIKTI / "tutarlilik_kurul_anahtar.json")}
t_ham = {}
for a in KURUL:
    t_ham[a] = {}
    for bolum in (1, 2):
        oy = oku(dosya(rf"kurultutarlilik{bolum}_{MODEL_ADI[a]}"), T_KARAR, str.strip)
        oy = {"Ç" + k[1:]: v for k, v in oy.items()}
        assert not set(oy) & set(t_ham[a]), f"tutarlılık/{a}: bölümler çakışıyor"
        t_ham[a].update(oy)
    assert set(t_ham[a]) == set(ta), f"tutarlılık/{a}: eksik {sorted(set(ta) - set(t_ham[a]))[:5]}"
t_oy = {a: {k: t_etiket(v) for k, v in t_ham[a].items()} for a in KURUL}
T_KARARLAR = ("CELISKI", "DEGIL")


def katman(x: dict) -> str:  # k52_tutarlilik.katman ile aynı
    k = k53_katman(x)
    return ("T1a" if x.get("guven") == 1.0 else "T1b") if k == "T1" else k


def sistem_katman(m: dict) -> str | None:
    return next((k["sistem"] for k in m["kaynaklar"] if "sistem" in k), None)


def okuyucular(m: dict) -> set:
    return {k["A"]["okuyucu"] for k in m["kaynaklar"] if "A" in k}


t_nufus = json_oku(CIKTI / "tutarlilik_orneklem.json")["nufus"]
from derskitabi.kayit import bloklari_yukle
from derskitabi.kriterler import tutarlilik

bilgi = {}
for kitap in KITAPLAR:
    bl = bloklari_yukle(PROJE / "veri" / f"{kitap}_bloklar.json")
    bilgi[kitap] = tutarlilik.bilgi_cumleleri(bl, tutarlilik.alinti_haric(bl, PROJE / "veri" / f"{kitap}.pdf"))
t_adaylar = {k: sistem(k, "tutarlilik_adaylar") for k in KITAPLAR}


def kayip_asamasi(m: dict) -> str:  # k53_oyla.kayip_asamasi ile aynı (T1 → T1a/T1b)
    kat = sistem_katman(m)
    if kat:
        return kat
    ca, _ = yerlestir(m["kitap"], m["a"]["sayfa_no"], m["a"]["metin"], komsu=0)
    cb, _ = yerlestir(m["kitap"], m["b"]["sayfa_no"], m["b"]["metin"], komsu=0)
    for x in t_adaylar[m["kitap"]]:
        if ca and cb and ayni_cift(ca, cb, (x["a"]["sayfa_no"], x["a"]["metin"]), (x["b"]["sayfa_no"], x["b"]["metin"])):
            return katman(x)
    secildi = [any(ayni_cumle(c, b.sayfa_no, b.metin) for b in bilgi[m["kitap"]]) if c else False for c in (ca, cb)]
    return "aday değil: benzerlik eşiği altında" if all(secildi) else "aday değil: bilgi cümlesi seçilmedi"


def tutarlilik_olc(sonuc: dict, asama: bool) -> dict:
    r = {}
    t1 = {kat: [k for k, m in ta.items() if sistem_katman(m) == kat] for kat in ("T1a", "T1b")}
    for kat, L in t1.items():
        r[kat] = {kt: oran(sonuc, [k for k in L if ta[k]["kitap"] == kt], "CELISKI", ("DEGIL",)) for kt in KITAPLAR}
        r[kat]["toplam"] = oran(sonuc, L, "CELISKI", ("DEGIL",))
    yanlis = {kt: r["T1a"][kt]["hayir"] for kt in KITAPLAR}
    r["yanlis_alarm_T1a"] = yanlis
    r["aday_ici_kayip"] = {}
    for kt in KITAPLAR:
        for kat in ("T2", "T3", "T4"):
            orn = [k for k, m in ta.items() if m["kitap"] == kt and sistem_katman(m) == kat]
            c = sum(sonuc[k] == "CELISKI" for k in orn)
            N = t_nufus[kt][kat]
            r["aday_ici_kayip"][f"{kt}/{kat}"] = {"N": N, "n": len(orn), "celiski": c,
                                                   "belirsiz": sum(sonuc[k] == "BELIRSIZ" for k in orn),
                                                   "tahmin": round(N * c / len(orn), 1) if orn else 0.0}
    a_hepsi = [k for k, m in ta.items() if okuyucular(m)]
    a_gercek = [k for k in a_hepsi if sonuc[k] == "CELISKI"]
    bulunan = [k for k in a_gercek if sistem_katman(ta[k]) in ("T1a", "T1b")]
    ng = len(a_gercek)
    r["A"] = {"cift": len(a_hepsi), "gercek": ng, "belirsiz": sum(sonuc[k] == "BELIRSIZ" for k in a_hepsi),
              "bulunan": len(bulunan), "bulma": round(len(bulunan) / ng, 3) if ng else None,
              "bulma_wilson": wilson(len(bulunan), ng),
              "kitap": {kt: {"gercek": sum(ta[k]["kitap"] == kt for k in a_gercek),
                             "bulunan": sum(ta[k]["kitap"] == kt for k in bulunan)} for kt in KITAPLAR},
              "okuyucu": {o: {"cift": sum(o in okuyucular(ta[k]) for k in a_hepsi),
                              "gercek": sum(o in okuyucular(ta[k]) for k in a_gercek)} for o in KURUL}}
    if asama:
        r["A"]["kayip_asamasi"] = dict(Counter(kayip_asamasi(ta[k]) for k in a_gercek if k not in bulunan))
    karar_t1a = r["T1a"]["toplam"]["evet"] + r["T1a"]["toplam"]["hayir"]
    r["olcut"] = {
        "T1_yanlis_alarm": tut(all(v <= 1 for v in yanlis.values())),
        "T2_isabet_50": tut(None if karar_t1a < 5 else r["T1a"]["toplam"]["oran"] >= 0.5),
        "T3_bulma_30": tut(None if ng < 5 else len(bulunan) / ng >= 0.30),
    }
    return r


t_sonuc = {k: cogunluk(t_oy, k, T_KARARLAR) for k in ta}
t_ikili = {k: ikili(t_oy, k, T_KARARLAR) for k in ta}
R["tutarlilik"] = tutarlilik_olc(t_sonuc, asama=True)
R["tutarlilik"]["ikili"] = tutarlilik_olc(t_ikili, asama=False)
R["tutarlilik"]["nufus"] = t_nufus
R["tutarlilik"]["A_dayanaksiz"] = len(json_oku(CIKTI / "tutarlilik_A_birlesik.json")["dayanaksiz"])
R["tutarlilik"]["fleiss"] = fleiss(t_oy, list(ta), ("CELISKI", "DEGIL", "EMIN"))
R["tutarlilik"]["dagilim"] = {a: dict(Counter(t_ham[a].values())) for a in KURUL}
R["tutarlilik"]["ciftler"] = [{"kimlik": k, "kitap": m["kitap"], "sistem": sistem_katman(m),
                               "okuyucular": sorted(okuyucular(m)), "sonuc": t_sonuc[k], "ikili": t_ikili[k],
                               "oylar": {a: t_ham[a][k] for a in KURUL},
                               "a": {x: m["a"][x] for x in ("sayfa_no", "metin")},
                               "b": {x: m["b"][x] for x in ("sayfa_no", "metin")}} for k, m in sorted(ta.items())]

# ==================================================================== OKUNABİLİRLİK
O_KARAR = re.compile(r"(O\d{2})[\s|*\t]*(KOLAY|UYGUN|ZOR)")
oa = {m["kimlik"]: m for m in json_oku(CIKTI / "okunabilirlik_kurul_anahtar.json")["maddeler"]}
o_ham = {a: oku(dosya(rf"kurulokunabilirlik_{MODEL_ADI[a]}"), O_KARAR, str.strip) for a in KURUL}
for a in KURUL:
    assert set(o_ham[a]) == set(oa), f"okunabilirlik/{a}: eksik {sorted(set(oa) - set(o_ham[a]))[:5]}"
o_oy = {a: {k: ("ZOR" if v == "ZOR" else "DEGIL") for k, v in o_ham[a].items()} for a in KURUL}


def fisher_tek_yonlu(a: int, b: int, c: int, d: int) -> float:  # k57_oyla ile aynı
    n, r1, k = a + b + c + d, a + b, a + c

    def olas(x):
        return math.comb(r1, x) * math.comb(n - r1, k - x) / math.comb(n, k)
    return round(sum(olas(x) for x in range(a, min(r1, k) + 1)), 5)


def okunabilirlik_olc(sonuc: dict) -> dict:
    I = [k for k, m in oa.items() if m["kaynak"] == "I"]
    D = [k for k, m in oa.items() if m["kaynak"] == "D"]
    r = {"I": oran(sonuc, I, "ZOR", ("DEGIL",)), "D": oran(sonuc, D, "ZOR", ("DEGIL",))}
    r["kitap"] = {kt: {"I": oran(sonuc, [k for k in I if oa[k]["kitap"] == kt], "ZOR", ("DEGIL",)),
                       "D": oran(sonuc, [k for k in D if oa[k]["kitap"] == kt], "ZOR", ("DEGIL",))} for kt in KITAPLAR}
    r["fark_puan"] = round(100 * ((r["I"]["oran"] or 0) - (r["D"]["oran"] or 0)), 1)
    r["fisher_p"] = fisher_tek_yonlu(r["I"]["evet"], r["I"]["hayir"], r["D"]["evet"], r["D"]["hayir"])
    karar_i = r["I"]["evet"] + r["I"]["hayir"]
    r["olcut"] = {"O1_isaretli_zor_60": tut(None if karar_i < 20 else r["I"]["oran"] >= 0.6),
                  "O2_fark_20_fisher": tut(r["fark_puan"] >= 20 and r["fisher_p"] < 0.05)}
    return r


# Okunabilirlikte "değil" KOLAY ve UYGUN'un birleşimidir (K57): çoğunluk ZOR ≥ 2 ya da (KOLAY+UYGUN) ≥ 2
o_sonuc = {k: cogunluk(o_oy, k, ("ZOR", "DEGIL")) for k in oa}
o_ikili = {k: ikili(o_oy, k, ("ZOR", "DEGIL")) for k in oa}
R["okunabilirlik"] = okunabilirlik_olc(o_sonuc)
R["okunabilirlik"]["ikili"] = okunabilirlik_olc(o_ikili)
R["okunabilirlik"]["fleiss_3_kategori"] = fleiss(o_ham, list(oa), ("KOLAY", "UYGUN", "ZOR"))
R["okunabilirlik"]["dagilim"] = {a: dict(Counter(o_ham[a].values())) for a in KURUL}
R["okunabilirlik"]["paragraflar"] = [{"kimlik": k, "kitap": m["kitap"], "kaynak": m["kaynak"], "sayfa_no": m["sayfa_no"],
                                      "sonuc": o_sonuc[k], "ikili": o_ikili[k],
                                      "oylar": {a: o_ham[a][k] for a in KURUL}} for k, m in sorted(oa.items())]

# ==================================================================== MÜFREDAT (A okuyucuları doğrular, kurul yok)
M_KARAR = re.compile(r"\b(TM\d|M\d{2})\b[\s|*\t]*(İŞLENİYOR|YALNIZ GEÇİYOR|GEÇMİYOR|EVET|HAYIR)")
M_DOSYA = {"fen7": "fen", "sosyal7": "e?sosyal"}  # öğrencinin verdiği adlar: müfredatfen_*, müfredatesosyal_*
ma = json_oku(CIKTI / "mufredat_anahtar.json")
R["mufredat"] = {}
for kitap in KITAPLAR:
    kimlikler = {m["kimlik"]: m for m in ma[kitap]["maddeler"]} | {t["kimlik"]: t for t in ma[kitap]["temalar"]}
    m_oy = {}
    for a in KURUL:
        m_oy[a] = oku(dosya(rf"müfredat{M_DOSYA[kitap]}_{MODEL_ADI[a]}"), M_KARAR, str.strip)
        assert set(m_oy[a]) == set(kimlikler), f"müfredat/{kitap}/{a}: {sorted(set(kimlikler) ^ set(m_oy[a]))}"
    KARAR_M = ("İŞLENİYOR", "YALNIZ GEÇİYOR", "GEÇMİYOR", "EVET", "HAYIR")
    s3 = {k: cogunluk(m_oy, k, KARAR_M) for k in kimlikler}
    s2 = {k: ikili(m_oy, k, KARAR_M) for k in kimlikler}

    def mufredat_olc(sonuc: dict) -> dict:
        r = {}
        for rol in ("bildirilen", "kontrol"):
            L = [k for k, m in kimlikler.items() if m.get("rol") == rol]
            r[rol] = {"sayi": len(L), "dagilim": dict(Counter(sonuc[k] for k in L)),
                      "gecmiyor": oran(sonuc, L, "GEÇMİYOR", ("İŞLENİYOR", "YALNIZ GEÇİYOR"))}
        T = [t["kimlik"] for t in ma[kitap]["temalar"]]
        r["tema_notlari"] = {"sayi": len(T), "dogru_HAYIR": oran(sonuc, T, "HAYIR", ("EVET",))}
        return r
    R["mufredat"][kitap] = mufredat_olc(s3)
    R["mufredat"][kitap]["ikili"] = mufredat_olc(s2)
    R["mufredat"][kitap]["maddeler"] = [{"kimlik": k, "ad": m.get("kavram") or f"tema {m.get('tema')}",
                                         "rol": m.get("rol", "tema"), "sonuc": s3[k], "ikili": s2[k],
                                         "oylar": {a: m_oy[a][k] for a in KURUL}} for k, m in sorted(kimlikler.items())]


def m1(anahtar: str | None) -> dict:
    e = h = 0
    for kitap in KITAPLAR:
        d = R["mufredat"][kitap] if anahtar is None else R["mufredat"][kitap][anahtar]
        e += d["bildirilen"]["gecmiyor"]["evet"]
        h += d["bildirilen"]["gecmiyor"]["hayir"]
    return {"evet": e, "karar_verilen": e + h, "oran": round(e / (e + h), 3) if e + h else None,
            "wilson": wilson(e, e + h), "olcut": tut(None if e + h < 5 else e / (e + h) >= 0.60)}


R["mufredat"]["M1"] = m1(None)
R["mufredat"]["M1_ikili"] = m1("ikili")

json_yaz(R, CIKTI / "sonuc.json")

# ==================================================================== ekrana özet
Y, T, O = R["yazim"], R["tutarlilik"], R["okunabilirlik"]
print("=== YAZIM === Fleiss κ", Y["fleiss"], Y["dagilim"])
print(f"B1 isabet (Y1): {yuzde(Y['B1'])} | ikili {yuzde(Y['ikili']['B1'])}")
print(f"B2 sayfa okuma isabeti: {yuzde(Y['B2'])} | ikili {yuzde(Y['ikili']['B2'])}")
print("Güven (B1):", {g: yuzde(v) for g, v in Y["guven_B1"].items()})
print("Kural B3:", {a: yuzde(v["B3"]) for a, v in Y["kural_B3"].items() if v["B3"]["evet"] + v["B3"]["hayir"] + v["B3"]["belirsiz"]})
for ad in ("", "ikili"):
    A_ = Y["A"] if not ad else Y["ikili"]["A"]
    print(f"A{' (ikili)' if ad else ''}: gerçek hata {A_['gercek_hata']}/{A_['madde']} (belirsiz {A_['belirsiz']}) "
          f"{A_['kitap']}; bulma kapalı {A_['bulma_kapali']}, açık {A_['bulma_acik']}, gizliler dahil "
          f"{A_['bulma_gizliler_dahil']}, sayfa okuma katkısı {A_['sayfa_okuma_katkisi']}")
print("Eşleşmeler:", Y["A"]["eslesmeler"])
print("ÖLÇÜTLER:", Y["olcut"], "| ikili:", Y["ikili"]["olcut"])

print("\n=== TUTARLILIK === Fleiss κ", T["fleiss"], T["dagilim"])
print("T1a:", T["T1a"]["toplam"], "T1b:", T["T1b"]["toplam"], "yanlış alarm:", T["yanlis_alarm_T1a"])
print("Aday içi kayıp:", {k: (v["n"], v["celiski"], v["tahmin"]) for k, v in T["aday_ici_kayip"].items()})
print("A:", {k: v for k, v in T["A"].items()})
print("A (ikili):", {k: T["ikili"]["A"][k] for k in ("cift", "gercek", "belirsiz", "bulunan", "kitap")})
print("ÖLÇÜTLER:", T["olcut"], "| ikili:", T["ikili"]["olcut"])

print("\n=== OKUNABİLİRLİK === Fleiss κ (3 kategori)", O["fleiss_3_kategori"], O["dagilim"])
print(f"İ: {yuzde(O['I'])} | D: {yuzde(O['D'])} | fark {O['fark_puan']} puan, Fisher p {O['fisher_p']}")
for k, v in O["kitap"].items():
    print(f"  {k}: İ {yuzde(v['I'])} D {yuzde(v['D'])}")
print(f"ikili: İ {yuzde(O['ikili']['I'])} D {yuzde(O['ikili']['D'])} fark {O['ikili']['fark_puan']} p {O['ikili']['fisher_p']}")
print("ÖLÇÜTLER:", O["olcut"], "| ikili:", O["ikili"]["olcut"])

print("\n=== MÜFREDAT ===")
for kitap in KITAPLAR:
    M = R["mufredat"][kitap]
    print(kitap, {rol: (M[rol]["sayi"], M[rol]["dagilim"]) for rol in ("bildirilen", "kontrol")},
          "tema:", M["tema_notlari"]["sayi"], yuzde(M["tema_notlari"]["dogru_HAYIR"]))
    for x in M["maddeler"]:
        print(f"   {x['kimlik']} {x['rol']:10} {x['ad'][:32]:32} {x['sonuc']:15} {x['oylar']}")
print("M1:", R["mufredat"]["M1"], "| ikili:", R["mufredat"]["M1_ikili"])
