"""K53 adım 0: A okuması paketi (sistemden bağımsız çelişki okuması; ön kayıt testseti/k53_on_kayit.md §2).

Her kitabın bütün metni, sayfa işaretleriyle tek bir düz metin dosyasına yazılır (satır satır bloklara bölünmüş
paragraflar ürünün kendi birleştirmesiyle birleştirilir; satır sonu tireleri kaldırılır, K43 dersi). Metin
sistemin çıktısından değil, yalnız PDF'ten çıkarılmış bloklardan gelir. Claude bu metinleri okumaz.

Çıktı: bagimsiz_degerlendirme5/ (git dışı): A_<kitap>.txt (üç dosya), A_talimat.txt, NASIL.md
"""
from k53_ortak import KITAP_AD, KITAPLAR, PAKET, PROJE, ortam_kontrol

ortam_kontrol(sert=False)

from derskitabi.kayit import bloklari_yukle
from derskitabi.satirlar import grup_metni, satir_gruplari

A_TALIMAT = """Ekteki dosya, bir MEB ders kitabının ({ad}) bütün metnidir. Her sayfa "=== SAYFA n ===" satırıyla başlar; n sayfanın numarasıdır.

Görevin: Kitabın kendi içinde BİLGİ ÇELİŞKİSİ olan yerleri bul. Çelişki: kitap, iki farklı yerde aynı şey hakkında birbiriyle bağdaşmayan bilgi veriyor; ikisi birden doğru olamaz. Örnekler: aynı olay için iki farklı tarih, aynı nicelik için iki farklı sayı, aynı kavram için birbirine aykırı tanım ya da özellik, aynı kişiye iki farklı eser veya görev, "ilk/en büyük/en uzun" gibi ifadelerin başka bir yerle uyuşmaması, sıralama ya da sebep-sonuç ilişkisinin başka bir yerde tersinin söylenmesi.

Bütün kitabı baştan sona oku; iki yer birbirinden çok uzak sayfalarda olabilir. Ana metin, kutular, tablolar, görsel altı yazıları ve etkinlik metinleri de dahil.

Neler sayılmaz (listeye yazma):
- Tek bir yerdeki bilgi hatası (kitabın başka bir yeriyle çelişmiyorsa). Bu çalışma yalnız kitabın kendi içindeki çelişkiyle ilgileniyor.
- Farklı yıla, kaynağa ya da koşula ait olduğu açıkça belirtilen farklı değerler (ör. "2020'de 83 milyon", "2023'te 85 milyon").
- Biri diğerinin yaklaşık ya da ayrıntılı hâli olan ifadeler ("yaklaşık 1 milyon" / "1.020.000").
- Yazım, noktalama ve anlatım sorunları.

Cümlelerden biri alıntı (imzalı metin, tarihî belge, şiir), bir karakterin sözü ya da bilerek yanlış verilmiş bir etkinlik maddesi (doğru/yanlış sorusu gibi) ise yine yaz ama "Kitabın kendi bilgisi mi?" sütununa HAYIR yaz.

Emin olmadığın çelişkileri de yaz, "Emin misin?" sütununa HAYIR yaz. Çelişki yoksa uydurma; bir kitapta hiç çelişki olmayabilir. Cümleleri kitaptaki gibi AYNEN kopyala (kendi cümlenle özetleme); bu cümleler kitapta aranacak.

Cevabını yalnız şu tabloyla ver, başka açıklama ekleme. Hiç çelişki bulamazsan yalnız "ÇELİŞKİ YOK" yaz:
No | 1. yerin sayfası | 1. yerdeki cümle (aynen) | 2. yerin sayfası | 2. yerdeki cümle (aynen) | Neden çelişiyor (tek kısa cümle) | Kitabın kendi bilgisi mi? (EVET/HAYIR) | Emin misin? (EVET/HAYIR)
"""

NASIL = """# Bağımsız değerlendirme 5 (tutarlılık): ne yapacaksın?

Amaç: Sistemin bilgi tutarsızlığı (kitap içi çelişki) denetimini, bu denetimin hiç çalıştırılmadığı üç kitapta
(Tarih 9, Coğrafya 9, Biyoloji 12) ölçmek. Çelişki olup olmadığına üç farklı firmanın yapay zekâsı karar verir;
çoğunluk geçerli olur. **Senin karar vermene gerek yok.** Yalnız dosyaları taşıyacaksın.

Her adımda **yeni bir sohbet** aç (eski sohbette devam etme).

## 1. adım: A okuması (kitabı baştan sona okuma) — ChatGPT ve Gemini

Bu klasördeki dosyalar:
- `A_tarih9.txt`, `A_cografya9.txt`, `A_biyoloji12.txt` — kitapların bütün metni (sayfa işaretli)
- `A_talimat_tarih9.txt`, `A_talimat_cografya9.txt`, `A_talimat_biyoloji12.txt` — yapay zekâya verilecek yazı

Her kitap için, önce **Gemini** (https://gemini.google.com), sonra **ChatGPT** (https://chatgpt.com):

1. Yeni sohbet aç.
2. Kitabın metin dosyasını (`A_<kitap>.txt`) sohbete ekle.
3. O kitabın talimat dosyasını Not Defteri'nde aç, **tamamını** kopyala, sohbete yapıştır ve gönder.
4. Cevap tablo olarak gelecek. Yarıda kesilirse "devam et" yaz.
5. Cevabın tamamını bu klasöre kaydet: `A_<kitap>_gemini.txt` ve `A_<kitap>_chatgpt.txt`
   (ör. `A_tarih9_gemini.txt`).
6. Model dosyanın tamamını okuyamadığını söylerse (çok uzun derse) cevabı yine kaydet ve bana söyle; ne
   dediğini aynen yaz. Dosyayı kendin bölme.

Toplam 6 cevap. Bitince bana "A cevapları geldi" de. Bunu sistem çalışırken yapabilirsin.

## 2. adım: Kurul (oylama) — ChatGPT, Gemini ve DeepSeek

Bunu **ben A cevaplarını birleştirip sistemin sonucunu kilitledikten sonra** hazırlayacağım; o zaman bu klasörde
`KURUL_talimat.txt` oluşacak. İçinde A'dan gelen çiftler ve sistemin incelediği çiftler karışık duruyor; hangisinin
nereden geldiği belli değil.

1. **ChatGPT**, **Gemini** ve **DeepSeek**'te (https://chat.deepseek.com) ayrı ayrı yeni sohbet aç;
   `KURUL_talimat.txt` dosyasının **tamamını** yapıştır, gönder.
2. Cevap yarıda kesilirse "devam et" yaz. Talimatta yazan sayıda satırın hepsi gelmeli.
3. Üç cevabı bu klasöre **`KURUL_chatgpt.txt`**, **`KURUL_gemini.txt`** ve **`KURUL_deepseek.txt`** adıyla kaydet.
4. Bana "kurul cevapları geldi" de.

## Sonra ne olacak?

- Her çift için üç oyun çoğunluğu alınacak; çoğunluk çıkmazsa çift "belirsiz" sayılır.
- Sistemin gösterdiği çelişkilerin kaçının gerçek olduğu (isabet, kitap başına yanlış alarm) ve gerçek çelişkilerin
  kaçını bulduğu (bulma) hesaplanacak. Sistemin çıktısı oylamadan önce kilitlenir (`testseti/bagimsiz5_kilit.txt`).
- Sonuç ne çıkarsa çıksın olduğu gibi yazılacak.
"""


def kitap_metni(kitap: str) -> str:
    bloklar = bloklari_yukle(PROJE / "veri" / f"{kitap}_bloklar.json")
    sayfa_parcalari: dict[int, list[str]] = {}
    for grup in satir_gruplari(bloklar):
        metin, _ = grup_metni(grup)
        if metin.strip():
            sayfa_parcalari.setdefault(grup[0].sayfa_no, []).append(metin.strip())
    return "\n\n".join(f"=== SAYFA {s} ===\n" + "\n".join(p) for s, p in sorted(sayfa_parcalari.items())) + "\n"


PAKET.mkdir(exist_ok=True)
for kitap in KITAPLAR:
    yol = PAKET / f"A_{kitap}.txt"
    yol.write_text(kitap_metni(kitap), encoding="utf-8", newline="\n")
    (PAKET / f"A_talimat_{kitap}.txt").write_text(A_TALIMAT.format(ad=KITAP_AD[kitap]), encoding="utf-8",
                                                 newline="\n")
    print(f"{yol.name}: {yol.stat().st_size // 1024} KB")
(PAKET / "NASIL.md").write_text(NASIL, encoding="utf-8", newline="\n")
