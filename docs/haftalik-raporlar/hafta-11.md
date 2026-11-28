# Hafta 11 İlerleme Raporu — İleri Modül: Takip ve Şeffaflık

**Öğrenci:** İhsan Katkat · 251161036
**Proje:** P16 · Afet Yardım Malzemesi Lojistik ve Dağıtım
**Geliştirilen modül:** Takip ve Şeffaflık Modülü (etiket `v0.9.0`)
**Sürüm:** `v0.9.0` (iki depoda da etiketli) · **Dal:** `hafta-11` (iki depoda da; main'e birleştirildi)

## Yapılan teknik çalışmalar

| Görev (yönergeden) | Durum | Kanıt |
|---|---|---|
| Takip kaydı | ✅ | `009_takip.sql`: stok hareketinde `bagis_id` / `dagitim_id` (eski kayıtlar açıklamadan dolduruldu); bağış ve dağıtım hareketleri kaynağını yazar; örnek veri gerçek hareket zinciriyle. |
| Teslim onayı | ✅ | `TakipServisi.teslim_onayla` (T1–T6): yalnızca yoldaki dağıtım, teslim alan, kalem kalem sağlam/hasarlı, eksikse açıklama, zaman kontrolü, yetki; dağıtım başına tek onay. Eksik teslim talebi yeniden açar. |
| Şeffaf görünüm | ✅ | Bağış izi (takip kodu `BG-00012`, FIFO tahmini, "ne kadarı nereye ulaştı"), şeffaflık özeti (giren → çıkan → sağlam teslim → hasarlı/kayıp → depoda, ulaşma oranı). |
| Çekirdek mantık ve doğrulama (öğrenci) | ✅ | İş kuralları serviste + veritabanında (UNIQUE, CHECK, RESTRICT); depo sahipliği; `docs/Takip-ve-Seffaflik.md`. |

- **Backend deposu:** migration 009; `services/takip_servisi.py`; `EslestirmeServisi.teslimi_isle`; talebin karşılanan miktarı sağlam teslimle; teslim yalnızca onayla (T1); stoğa girmiş bağış silinemez; örnek veri hareket zinciri; Yapay Zekâ Önerisi ön izlemesi (düzeltme); sürüm 0.9.0.
- **Frontend deposu:** **Takip ve Şeffaflık** sayfası (Teslim Onayı, Bağış İzi, Şeffaflık Özeti) ve **Teslim Onayı** penceresi; Rota sayfasının Teslim Edildi düğmesi onay penceresini açar; öneri sayfası boş açılmaz; `requirements.txt` → `@v0.9.0`.
- **Testler:** backend 181 test (17 yeni `tests/test_takip.py`, 2 öneri ön izleme), frontend 9 arayüz testi; hepsi geçiyor (`docs/ekran-goruntuleri/hafta-11-test-ciktisi.txt`).
- **Teslim edilen çıktılar:** çalışan Takip ve Şeffaflık modülü · kod ve kısa açıklama (`docs/Takip-ve-Seffaflik.md`) · AI kullanım günlüğü (Kayıt 24–25).

**Teslim onayı kuralları:**

| Kod | Kural | Neden |
| --- | --- | --- |
| T1 | Yalnızca "Yolda" dağıtım onaylanır; "Teslim edildi"ye başka yoldan geçilmez | Teslim kanıtsız kaydedilmesin |
| T2 | Teslim alan görev/birim adı (3–80 karakter) | Sorumluluk belli; kişisel veri gerekmez |
| T3 | 0 ≤ sağlam, 0 ≤ hasarlı, sağlam + hasarlı ≤ gönderilen; tam sayı birimler; bütün kalemler | Gönderilenden fazlası teslim alınamaz |
| T4 | Eksik/hasarlı teslimde açıklama zorunlu | "Ne oldu?" kayıtta cevaplı |
| T5 | Teslim zamanı gelecekte ve yola çıkıştan önce olamaz | Zaman çizelgesi tutarlı |
| T6 | Yetki: Yönetici/Kurum; dağıtım başına tek, değiştirilemez onay | Denetim izi |

## Haftalık kontrol kriterleri

- [x] Takip ve Şeffaflık Modülü çalışıyor: teslim onayı, bağış izi, şeffaflık özeti (Şekil 2–5).
- [x] Doğrulama/iş kuralları uygulanıyor: T1–T6 serviste, UNIQUE/CHECK/RESTRICT veritabanında; her kural testli.
- [x] Önceki modüllerle tutarlı: talep durumu sağlam teslimle; eksik teslim talebi yeniden açar; stok = hareketlerin toplamı; eski veri migration'la taşındı.

## Gösterilecek ilerleme (demo)

1. `kurum1` → Yapay Zekâ Önerisi: sayfa artık dolu açılır (kural tabanlı ön izleme) (Şekil 1).
2. Takip → Teslim Onayı: yoldaki #3 → Teslim Onayı Ver → kuru gıda 110/120 yaz → açıklama istenir (Şekil 2) → "10 koli araçta kaldı" → onay.
3. Teslim edilenler: #3 "Eksik", kayıp 10 (Şekil 3); İhtiyaç sayfasında Karlıova kuru gıda talebi kalan 10 ile yeniden açık.
4. Bağış İzi: `BG-00001` → kuru gıda 120 Karlıova (Teslim edildi · Eksik), 280 depoda (Şekil 4).
5. Şeffaflık Özeti: malzeme bazında ulaşma oranı (Şekil 5); `depo1` ile girişte yalnızca kendi deposu.
6. Terminal: `python -m unittest` → 181 test OK.

## Karşılaşılan sorunlar ve çözümler

| Sorun | Çözüm |
|---|---|
| Örnek veri stoğu tek "açılış devri"yle kuruyordu; bağışın izi sürülemiyordu. | Örnek veri gerçek hareket zinciriyle (bağış girişi, dağıtım çıkışı, teslim onayı) yeniden kuruldu. |
| Hareketin kaynağı yalnızca açıklama metnindeydi ("Bağış #12"). | Kaynak kolonlara taşındı; eski kayıtlar migration'da metinden dolduruldu, olmayan bağışa bağlanmadı (testli). |
| Yeni RESTRICT kuralı eski "bağış silinince kalemleri silinir" testini kırdı. | Test, hareketi olmayan bağışla CASCADE'i, stoğa girmiş bağışla RESTRICT'i gösterecek şekilde yeniden yazıldı. |
| Stok karıştığı için bir bağışın tam olarak hangi dağıtıma gittiği bilinemez. | FIFO kabulü; ekranda "tahmini" notu; her kalemin eksiksiz paylaştırıldığı testle doğrulandı. |
| Yapay Zekâ Önerisi sayfası açılışta boş görünüyordu (kullanıcı geri bildirimi). | Açılışta oturumdaki son öneri ya da kural tabanlı ön izleme; ön izleme yapay zekâya sormaz, kayıt yazmaz. |

## Gelecek hafta (Hafta 12)

- Dağıtım istatistikleri: karşılanan ihtiyaç oranı, ortalama teslim süresi, ulaşma oranı, israf göstergeleri (son kullanma tarihi, fazla stok).
- Grafikler (Tkinter Canvas; ek paket yok) ve CSV dışa aktarma.
- Bildirimler: kritik stok, son kullanma tarihi yaklaşan bağış, uzun bekleyen kritik talep, uzun süredir yolda olan dağıtım.

## Ekran görüntüleri

- Şekil 1 — `docs/ekran-goruntuleri/hafta-11-oneri-acilis.png`: Yapay Zekâ Önerisi açılışta kural tabanlı ön izlemeyle dolu (düzeltme)
- Şekil 2 — `docs/ekran-goruntuleri/hafta-11-teslim-onayi-hata.png`: Teslim Onayı: eksik teslimde açıklama zorunlu (T4)
- Şekil 3 — `docs/ekran-goruntuleri/hafta-11-teslim-edilenler.png`: Teslim edilenler: sonuç, sağlam/hasarlı/kayıp, açıklama
- Şekil 4 — `docs/ekran-goruntuleri/hafta-11-bagis-izi.png`: Bağış izi: BG-00001'in kalemleri hangi noktaya ulaştı (FIFO tahmini)
- Şekil 5 — `docs/ekran-goruntuleri/hafta-11-seffaflik-ozeti.png`: Şeffaflık özeti: bağıştan teslime malzeme bazında
- `docs/ekran-goruntuleri/hafta-11-test-ciktisi.txt`: iki deponun test çıktısı

## Yapay zekâ kullanımı özeti

Veri modeli ve doğrulama örnekleri, eski veriyi taşıyan SQL, FIFO algoritması ve refaktör önerileri için Claude kullanıldı. Teslimin yalnızca onayla olmasını, karşılanan miktarın sağlam teslimle hesaplanmasını, teslim alan olarak görev/birim istenmesini ve FIFO'nun "tahmini" diye gösterilmesini ben belirledim. Doğrulama: 181 + 9 test geçti. Ayrıntı: AI kullanım günlüğü, Kayıt 24–25.

## Ekler — commit bağlantıları

**Backend** — dal: [hafta-11](https://github.com/katkat12ihsan/Afet-Yardim-Malzemesi-Lojistik-ve-Dagitim---backend/tree/hafta-11) · etiket: [v0.9.0](https://github.com/katkat12ihsan/Afet-Yardim-Malzemesi-Lojistik-ve-Dagitim---backend/tree/v0.9.0)

- [d65bc5a](https://github.com/katkat12ihsan/Afet-Yardim-Malzemesi-Lojistik-ve-Dagitim---backend/commit/d65bc5a) backend: migration 009 takip kaydı (stok hareketinde bagis_id/dagitim_id) ve teslim onayı tabloları; teslim yalnızca onayla (T1)
- [48c2671](https://github.com/katkat12ihsan/Afet-Yardim-Malzemesi-Lojistik-ve-Dagitim---backend/commit/48c2671) backend: örnek veri gerçek hareket zinciriyle (bağış girişi, dağıtım çıkışı, teslim onayı); veritabanı demosu stoğa girmiş bağışın silinemediğini gösterir
- [b55a7ee](https://github.com/katkat12ihsan/Afet-Yardim-Malzemesi-Lojistik-ve-Dagitim---backend/commit/b55a7ee) backend: TakipServisi - teslim onayı (T1-T6), bağış izi (takip kodu, FIFO), şeffaflık özeti, depo sahipliği; Takip Hazır
- [b6f94d4](https://github.com/katkat12ihsan/Afet-Yardim-Malzemesi-Lojistik-ve-Dagitim---backend/commit/b6f94d4) fix: öneri sayfası boş açılıyordu - kural tabanlı ön izleme (yapay zekâya sormadan, kayıt yazmadan) ve oturumdaki son öneri
- [c5dab68](https://github.com/katkat12ihsan/Afet-Yardim-Malzemesi-Lojistik-ve-Dagitim---backend/commit/c5dab68) test: takip ve şeffaflık (17 test; migration 009, T1-T6, FIFO, sahiplik, uçtan uca eksik teslim); eski teslim testleri onaya geçirildi; ön izleme
- [8f9a423](https://github.com/katkat12ihsan/Afet-Yardim-Malzemesi-Lojistik-ve-Dagitim---backend/commit/8f9a423) backend: sürüm 0.9.0
- [113e403](https://github.com/katkat12ihsan/Afet-Yardim-Malzemesi-Lojistik-ve-Dagitim---backend/commit/113e403) docs: Takip-ve-Seffaflik (veri modeli, T1-T6, FIFO, sahiplik), CHANGELOG 0.9.0, mimari takip zinciri, ER 009, güvenlik, README
- [d51128d](https://github.com/katkat12ihsan/Afet-Yardim-Malzemesi-Lojistik-ve-Dagitim---backend/commit/d51128d) docs: hafta 11 sözlü hazırlık, AI günlüğü (Kayıt 24-25), formlar, öz değerlendirme, ekran görüntüleri, test çıktısı

**Frontend** — dal: [hafta-11](https://github.com/katkat12ihsan/Afet-Yardim-Malzemesi-Lojistik-ve-Dagitim---frontend/tree/hafta-11) · etiket: [v0.9.0](https://github.com/katkat12ihsan/Afet-Yardim-Malzemesi-Lojistik-ve-Dagitim---frontend/tree/v0.9.0)

- [98e5d30](https://github.com/katkat12ihsan/Afet-Yardim-Malzemesi-Lojistik-ve-Dagitim---frontend/commit/98e5d30) frontend: Takip ve Şeffaflık sayfası (teslim onayı, bağış izi, şeffaflık özeti) ve Teslim Onayı penceresi
- [09957cd](https://github.com/katkat12ihsan/Afet-Yardim-Malzemesi-Lojistik-ve-Dagitim---frontend/commit/09957cd) frontend: Takip menüsü kendi sayfasını açar; Rota sayfasındaki Teslim Edildi teslim onayı penceresini açar; İhtiyaç sayfasında onaysız teslim düğmesi kaldırıldı
- [19f1add](https://github.com/katkat12ihsan/Afet-Yardim-Malzemesi-Lojistik-ve-Dagitim---frontend/commit/19f1add) fix: öneri sayfası boş açılmaz - son öneri ya da kural tabanlı ön izleme; dağıtım planlanınca sıra yenilenir
- [a1cd99c](https://github.com/katkat12ihsan/Afet-Yardim-Malzemesi-Lojistik-ve-Dagitim---frontend/commit/a1cd99c) test: arayüzde takip (teslim onayı penceresi, bağış izi, özet), depo rolünde teslim sekmesi yok, öneri sayfası dolu açılır
- [c6c4a81](https://github.com/katkat12ihsan/Afet-Yardim-Malzemesi-Lojistik-ve-Dagitim---frontend/commit/c6c4a81) frontend: takip sayfasında bağış izi sütun genişlikleri ve not satırı
- [c79f27c](https://github.com/katkat12ihsan/Afet-Yardim-Malzemesi-Lojistik-ve-Dagitim---frontend/commit/c79f27c) chore: backend v0.9.0'a sabitlendi (takip ve şeffaflık)
- [b9ce681](https://github.com/katkat12ihsan/Afet-Yardim-Malzemesi-Lojistik-ve-Dagitim---frontend/commit/b9ce681) docs: CHANGELOG 0.9.0, README hafta 11 - takip ve şeffaflık, teslim onayı
