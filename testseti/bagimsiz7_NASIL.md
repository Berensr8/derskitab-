# Bağımsız değerlendirme 7 (K52, son ölçüm): ne yapacaksın?

Amaç: Sistemin son hâlini hiç görmediği iki kitapta (Fen Bilimleri 7 ve Sosyal Bilgiler 7) dört kriterde birden
ölçmek. Sistem iki kitapta çalıştı ve çıktısı kilitlendi (`testseti/bagimsiz7_kilit.txt`); sonradan değişmez.
Doğru ya da yanlış kararını üç farklı firmanın yapay zekâsı verir, çoğunluk geçerli olur. **Senin karar vermene
gerek yok.** Yalnız dosyaları taşıyacaksın.

Kurallar:
- Her dosya için **yeni bir sohbet** aç (eski sohbette devam etme; iki işi aynı sohbette yapma).
- Talimat dosyasını Not Defteri'nde aç, **tamamını** kopyala, olduğu gibi yapıştır (değiştirme).
- Cevap yarıda kesilirse "devam et" yaz; cevabın **tamamını** kaydet.
- Model dosyayı yükleyemezse ya da tamamını okuyamadığını söylerse cevabı yine kaydet ve bana ne dediğini aynen
  söyle. Dosyayı kendin bölme.
- Üç model: **ChatGPT** (https://chatgpt.com), **Gemini** (https://gemini.google.com) ve **Claude**
  (https://claude.ai). DeepSeek'in hakkı çabuk bittiği için üçüncü model Claude (2026-12-08 kararı).
- Claude'da: model olarak **Sonnet**'i seç (Opus değil); **gizli sohbet (incognito)** aç; bir Proje'nin içinde açma.
  Böylece model bu projeyle ilgili geçmiş sohbetleri ve hafızayı görmez.

## 1. adım: A okuması (sistemden bağımsız okuma) — 18 sohbet

Üç iş var; her işi iki kitap için, üç modelde yapacaksın (3 iş × 2 kitap × 3 model = 18 cevap). Sıra önemli değil;
istersen her gün bir iş yap.

### İş 1 — Yazım (seçilmiş 15 sayfa)

| Kitap | Eklenecek dosya | Yapıştırılacak talimat |
|---|---|---|
| Fen 7 | `A_yazim_fen7.pdf` | `A_yazim_talimat_fen7.txt` |
| Sosyal 7 | `A_yazim_sosyal7.pdf` | `A_yazim_talimat_sosyal7.txt` |

PDF yüklenmezse (büyük gelirse) yerine aynı sayfaların düz metnini ekle: `A_yazim_fen7_metin.txt` /
`A_yazim_sosyal7_metin.txt`. Önce PDF'i dene; hangisini kullandığını bana söyle.

Kaydet: `A_yazim_fen7_chatgpt.txt`, `A_yazim_fen7_gemini.txt`, `A_yazim_fen7_claude.txt`, aynısı `sosyal7` için.

### İş 2 — Tutarlılık (kitabın bütün metni)

| Kitap | Eklenecek dosya | Yapıştırılacak talimat |
|---|---|---|
| Fen 7 | `A_metin_fen7.txt` | `A_tutarlilik_talimat_fen7.txt` |
| Sosyal 7 | `A_metin_sosyal7.txt` | `A_tutarlilik_talimat_sosyal7.txt` |

Kaydet: `A_tutarlilik_fen7_chatgpt.txt` … (`gemini`, `claude`; aynısı `sosyal7` için).

### İş 3 — Müfredat (kavram listesi; kitabın bütün metniyle)

| Kitap | Eklenecek dosya | Yapıştırılacak talimat |
|---|---|---|
| Fen 7 | `A_metin_fen7.txt` | `A_mufredat_talimat_fen7.txt` |
| Sosyal 7 | `A_metin_sosyal7.txt` | `A_mufredat_talimat_sosyal7.txt` |

Eklenecek metin dosyası İş 2'dekiyle aynı ama **sohbet ayrı** olmalı. Fen 7 talimatında iki tablo istenir
(kavramlar ve temalar); ikisi de gelmeli.

Kaydet: `A_mufredat_fen7_chatgpt.txt` … (`gemini`, `claude`; aynısı `sosyal7` için).

Hepsi bitince (ya da bir iş bitince) bana "A cevapları geldi" de.

## 2. adım: Kurul (oylama) — 12 sohbet

A cevapları birleştirildi ve kilitlendi. Kurul dosyalarında A'dan gelenler ve sistemin işaretledikleri karışık duruyor;
hangisinin nereden geldiği belli değil. Bu sefer **dosya eklemiyorsun**: talimat dosyasının **tamamını** kopyalayıp
sohbete yapıştırman yeterli (maddeler talimatın içinde).

| İş | Yapıştırılacak dosya | Madde |
|---|---|---|
| Yazım | `KURUL_yazim.txt` | 131 aday (K001–K131) |
| Tutarlılık, 1. bölüm | `KURUL_tutarlilik_bolum1.txt` | 48 çift |
| Tutarlılık, 2. bölüm | `KURUL_tutarlilik_bolum2.txt` | 48 çift |
| Okunabilirlik | `KURUL_okunabilirlik.txt` | 60 paragraf (O01–O60) |

Her dosyayı üç modelde (ChatGPT, Gemini, Claude Sonnet gizli sohbet), her biri **yeni sohbette** yap: 4 dosya × 3 model
= 12 sohbet. Tutarlılığın iki bölümü de ayrı sohbetler.

- Cevap yarıda kesilirse "devam et" yaz. **Talimatta yazan sayıda satırın hepsi gelmeli**; eksik gelirse bana söyle.
- Kaydet: `KURUL_<iş>_<model>.txt`, örneğin `KURUL_yazim_gpt.txt`, `KURUL_tutarlilik_bolum1_gemini.txt`,
  `KURUL_okunabilirlik_claude.txt`.
- Yapıştırırken metin çok uzun diye kesilirse ya da model "dosya olarak ekle" derse, dosyayı ekleyip "ekteki
  talimatı uygula" yazabilirsin; hangisinde böyle yaptığını bana söyle.

Hepsi bitince bana "kurul cevapları geldi" de.

## Sonra ne olacak?

- Her madde için üç oyun çoğunluğu alınır; çoğunluk çıkmazsa "belirsiz" sayılır.
- Sistemin uyarılarının kaçının doğru olduğu (isabet) ve gerçek hataların kaçını bulduğu (bulma) her kriter için
  hesaplanır. Ölçütler önceden yazıldı (`testseti/k52_on_kayit.md`).
- Sonuç ne çıkarsa çıksın olduğu gibi yazılır; final rapor ve sunumdaki sayılar bu ölçümden gelir.
