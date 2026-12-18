# Bağımsız değerlendirme 8 (K74): ne yapacaksın?

Amaç: Sistemin son hâlini hiç görmediği iki kitapta (Fen Bilimleri 6 ve Sosyal Bilgiler 5, ikisi de 1. kitap) yazım,
tutarlılık ve okunabilirlikte ölçmek. Sistem iki kitapta çalıştı ve çıktısı kilitlendi (`testseti/bagimsiz8_kilit.txt`);
sonradan değişmez. Doğru ya da yanlış kararını üç farklı firmanın yapay zekâsı verir, çoğunluk geçerli olur. **Senin
karar vermene gerek yok.** Yalnız dosyaları taşıyacaksın. Düzen K52'deki (bağımsız değerlendirme 7) ile aynı; müfredat
işi bu sefer yok.

Kurallar:
- Her dosya için **yeni bir sohbet** aç (eski sohbette devam etme; iki işi aynı sohbette yapma).
- Talimat dosyasını Not Defteri'nde aç, **tamamını** kopyala, olduğu gibi yapıştır (değiştirme).
- Cevap yarıda kesilirse "devam et" yaz; cevabın **tamamını** kaydet.
- Model dosyayı yükleyemezse ya da tamamını okuyamadığını söylerse cevabı yine kaydet ve bana ne dediğini aynen
  söyle. Dosyayı kendin bölme.
- Cevapları `bagimsiz_degerlendirme8/cevaplar/` klasöründeki hazır boş dosyalara yapıştırıp kaydet (Not Defteri). `eski_k62_mufredat` klasörü 14 Aralık'taki müfredat ölçümünün; ona dokunma.
- Üç model: **ChatGPT** (https://chatgpt.com), **Gemini** (https://gemini.google.com) ve **Claude**
  (https://claude.ai).
- Claude'da: model olarak **Sonnet**'i seç (Opus değil); **gizli sohbet (incognito)** aç; bir Proje'nin içinde açma.
  Böylece model bu projeyle ilgili geçmiş sohbetleri ve hafızayı görmez.

## 1. adım: A okuması (sistemden bağımsız okuma), 12 sohbet

İki iş var; her işi iki kitap için, üç modelde yapacaksın (2 iş × 2 kitap × 3 model = 12 cevap). Sıra önemli değil.

### İş 1: Yazım (seçilmiş 15 sayfa)

| Kitap | Eklenecek dosya | Yapıştırılacak talimat |
|---|---|---|
| Fen 6 | `A_yazim_fen6c1.pdf` | `A_yazim_talimat_fen6c1.txt` |
| Sosyal 5 | `A_yazim_sosyal5c1.pdf` | `A_yazim_talimat_sosyal5c1.txt` |

**Dikkat:** bu işte kitabın bütün metni (`A_metin_...txt`) değil, yalnız 15 sayfalık PDF eklenir. K52'de Sosyal 7'de
yanlış dosya eklendiği için iş tekrarlanmıştı.

PDF yüklenmezse (büyük gelirse) yerine aynı sayfaların düz metnini ekle: `A_yazim_fen6c1_metin.txt` /
`A_yazim_sosyal5c1_metin.txt`. Önce PDF'i dene; hangisini kullandığını bana söyle.

Kaydet: `A_yazim_fen6c1_gpt.txt`, `A_yazim_fen6c1_gemini.txt`, `A_yazim_fen6c1_claude.txt`, aynısı `sosyal5c1` için.

### İş 2: Tutarlılık (kitabın bütün metni)

| Kitap | Eklenecek dosya | Yapıştırılacak talimat |
|---|---|---|
| Fen 6 | `A_metin_fen6c1.txt` | `A_tutarlilik_talimat_fen6c1.txt` |
| Sosyal 5 | `A_metin_sosyal5c1.txt` | `A_tutarlilik_talimat_sosyal5c1.txt` |

Kaydet: `A_tutarlilik_fen6c1_gpt.txt` … (`gemini`, `claude`; aynısı `sosyal5c1` için).

Hepsi bitince (ya da bir iş bitince) bana "A cevapları geldi" de.

## 2. adım: Kurul (oylama), yaklaşık 9 sohbet

A cevapları birleştirilip kilitlendikten sonra kurul dosyalarını hazırlayacağım. Kurul dosyalarında A'dan gelenler ve
sistemin işaretledikleri karışık duruyor; hangisinin nereden geldiği belli değil. Bu sefer **dosya eklemiyorsun**:
talimat dosyasının **tamamını** kopyalayıp sohbete yapıştırman yeterli (maddeler talimatın içinde).

| İş | Yapıştırılacak dosya |
|---|---|
| Yazım | `KURUL_yazim.txt` |
| Tutarlılık | `KURUL_tutarlilik.txt` (80 KB'ı aşarsa `_bolum1`, `_bolum2` …) |
| Okunabilirlik | `KURUL_okunabilirlik.txt` (60 paragraf, O01–O60) |

Her dosyayı üç modelde (ChatGPT, Gemini, Claude Sonnet gizli sohbet), her biri **yeni sohbette** yap. Bölümlü
dosyalarda her bölüm ayrı sohbettir.

- Cevap yarıda kesilirse "devam et" yaz. **Talimatta yazan sayıda satırın hepsi gelmeli**; eksik gelirse bana söyle.
- Kaydet: `KURUL_<iş>_<model>.txt`, örneğin `KURUL_yazim_gpt.txt`, `KURUL_tutarlilik_gemini.txt`,
  `KURUL_okunabilirlik_claude.txt`.
- Yapıştırırken metin çok uzun diye kesilirse ya da model "dosya olarak ekle" derse, dosyayı ekleyip "ekteki
  talimatı uygula" yazabilirsin; hangisinde böyle yaptığını bana söyle.

Hepsi bitince bana "kurul cevapları geldi" de.

## Sonra ne olacak?

- Her madde için üç oyun çoğunluğu alınır; çoğunluk çıkmazsa "belirsiz" sayılır.
- Sistemin uyarılarının kaçının doğru olduğu (isabet) ve gerçek hataların kaçını bulduğu (bulma) her kriter için
  hesaplanır. Ölçütler önceden yazıldı (`testseti/k74_on_kayit.md`).
- Sonuç ne çıkarsa çıksın olduğu gibi yazılır; sunumdaki sayılar bu ölçümden gelir, K52 bir önceki ölçüm olarak yanında
  durur.
