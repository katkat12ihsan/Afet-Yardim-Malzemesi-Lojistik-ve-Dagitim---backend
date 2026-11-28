# Hafta 12 İlerleme Raporu — Raporlama/Bildirim: Dağıtım Raporu ve Bildirimler

**Öğrenci:** İhsan Katkat · 251161036
**Proje:** P16 · Afet Yardım Malzemesi Lojistik ve Dağıtım
**Geliştirilen modül:** Dağıtım Raporu ve Bildirimler (etiket `v0.10.0`)
**Sürüm:** `v0.10.0` (iki depoda da etiketli) · **Dal:** `hafta-12` (iki depoda da; main'e birleştirildi)

## Yapılan teknik çalışmalar

| Görev (yönergeden) | Durum | Kanıt |
|---|---|---|
| Dağıtım istatistikleri | ✅ | `RaporServisi`: talep bazında ortalama karşılanma (%21,9), tam/kısmen/ulaşmadı, malzeme ve nokta dökümü, teslim süresi (ortalama/medyan), tam teslim oranı; israf: SKT riski (depoda kalan, FIFO), atıl stok, hasarlı/kayıp; CSV. |
| Grafikler | ✅ | Canvas yatay çubuk (`grafik.py`): talep durumu (durum adı yazılı) ve malzeme bazında karşılanma (0–100 sabit ölçek, mutlak sayı etiketi, hover); aynı veri tablo olarak. |
| Bildirimler | ✅ | `BildirimServisi`: kritik stok, son kullanma, bekleyen öncelikli talep, uzun yolda, sorunlu teslim; role/depoya göre; okundu (migration 010); üst bantta sayı, dakikada bir güncellenir. |
| Metrik/hesap mantığı ve görselleştirme (öğrenci) | ✅ | Toplulaştırma kararları ve örnek veriyle elle hesap `docs/Rapor-ve-Bildirim.md`'de; beklenen değerler testlerde. |

- **Backend deposu:** `services/rapor_servisi.py`, `services/bildirim_servisi.py`, `010_bildirim.sql`, `takip_servisi.depoda_kalan_bagis_kalemleri`; Şeffaflık Raporu Hazır; sürüm 0.10.0; `docs/Rapor-ve-Bildirim.md`.
- **Frontend deposu:** Şeffaflık Raporu sayfası (Özet, Malzeme / Nokta, İsraf, CSV), `grafik.py`, bildirim düğmesi ve penceresi; `requirements.txt` → `@v0.10.0`.
- **Testler:** backend 194 test (13 yeni `tests/test_rapor.py`; beklenen değerler elle hesaplandı), frontend 11 arayüz testi; hepsi geçiyor (`docs/ekran-goruntuleri/hafta-12-test-ciktisi.txt`).
- **Teslim edilen çıktılar:** çalışan rapor/pano · bildirimler · CSV dışa aktarma · AI kullanım günlüğü (Kayıt 26–27).

**Toplulaştırma kararları:**

| Konu | Karar | Neden |
| --- | --- | --- |
| Genel karşılanma | Talep bazında oran, sonra ortalama | Adet, koli, paket toplanamaz |
| Malzeme karşılanma | Σ sağlam teslim / Σ talep | Aynı malzeme = aynı birim |
| Yolda/planlı | Karşılanmış sayılmaz, ayrı sütun | Ulaşmayan ihtiyacı karşılamaz |
| SKT riski | Yalnızca depoda kalan parti (FIFO) | Dağıtılmış parti israf değil |
| Eksik veri | "-" ve "SKT girilmemiş kalem" sayısı | Sessizce 0 saymak yanıltır |

## Haftalık kontrol kriterleri

- [x] Hesaplar doğru: örnek veriden elle hesaplanan %21,9, Battaniye %30 (150/500), teslim süresi ≈ 4 sa testlerde birebir.
- [x] Görseller okunaklı: 0'dan başlayan ölçek, yüzde ekseni sabit 0–100, mutlak sayı etiketi, durum adı yazılı çubuklar, aynı veri tablo olarak (Şekil 1–2).
- [x] Bildirim/dışa aktarma çalışıyor: 5 bildirim kuralı, rol/depo filtresi, okundu; CSV Türkçe Excel uyumlu (Şekil 4).

## Gösterilecek ilerleme (demo)

1. `yonetici` → üst bantta "Bildirimler (6)" → pencerede Kritik: Tükendi (Solhan battaniye), bekleyen Karlıova talebi, son kullanma (Şekil 4).
2. Şeffaflık Raporu → Özet: %21,9 ortalama karşılanma, 1/9 tam, ≈ 4 sa teslim süresi; grafikler (Şekil 1).
3. Malzeme / Nokta: aynı verinin tablosu; "CSV olarak kaydet" → Excel'de aç (Şekil 2).
4. İsraf: son kullanma riski (depoda kalan, açık talep), atıl stok, kayıp (Şekil 3).
5. Takip'te eksik teslim onayla → raporda tam teslim oranı düşer, bildirimlerde "Eksik teslim" bilgisi.
6. Terminal: `python -m unittest` → 194 test OK.

## Karşılaşılan sorunlar ve çözümler

| Sorun | Çözüm |
|---|---|
| Talepler farklı birimlerde; tek bir "toplam karşılanma" anlamsızdı. | Talep bazında oran ve ortalama; dağılım (tam/kısmen/ulaşmadı) yanında; malzeme bazında toplam. |
| İlk grafikte değer yazısı kesiliyor, sayım ekseninde "4,5" çıkıyordu. | Değer yazısına yer ayrıldı; sayım ekseninde ara çizgi tam sayıya yuvarlandı. |
| Son kullanma bildirimi, depo görevlisinin giremediği Rapor sayfasına gidiyordu. | Envanter sayfasına yönlendirildi. |
| Süresi geçmiş tarihli bağış servis tarafından reddedildiği için test kurulamadı. | Test, bildirim servisinin saatini ileri alarak yapıldı (gerçek kural korundu). |
| Bildirimler saklanırsa durum düzeldiğinde eski uyarı kalır. | Bildirimler hesaplanıyor; yalnızca okundu bilgisi saklanıyor; anahtar seviyeyi içeriyor. |

## Gelecek hafta (Hafta 13)

- Test kapsamının ölçülmesi (coverage) ve düşük kapsamlı modüllere test.
- Sınır ve hata senaryoları; bir hatanın adım adım ayıklanıp raporlanması.
- Test sonuç raporu ve düzeltilen/bilinen hata listesi.

## Ekran görüntüleri

- Şekil 1 — `docs/ekran-goruntuleri/hafta-12-rapor-ozet.png`: Şeffaflık Raporu: özet kartları ve iki grafik
- Şekil 2 — `docs/ekran-goruntuleri/hafta-12-rapor-dokum.png`: Malzeme ve ihtiyaç noktası dökümleri (grafiklerin tablo görünümü), CSV
- Şekil 3 — `docs/ekran-goruntuleri/hafta-12-rapor-israf.png`: İsraf: son kullanma riski, atıl stok, hasarlı/kayıp
- Şekil 4 — `docs/ekran-goruntuleri/hafta-12-bildirimler.png`: Bildirimler: seviye yazıyla, okundu, ilgili sayfaya git
- `docs/ekran-goruntuleri/hafta-12-test-ciktisi.txt`: iki deponun test çıktısı

## Yapay zekâ kullanımı özeti

Özet metinleri, metrik seçenekleri ve görselleştirme kuralları için Claude kullanıldı. Hangi metriğin hangi karar sorusuna cevap verdiğini, birimlerin toplanmamasını, yolda miktarın karşılanmış sayılmamasını ve bildirimlerin hesaplanmasını ben belirledim; beklenen değerleri elle hesapladım. Doğrulama: 194 + 11 test geçti; ekran görüntüleri incelenip iki görsel kusur düzeltildi. Ayrıntı: AI kullanım günlüğü, Kayıt 26–27.

## Ekler — commit bağlantıları

**Backend** — dal: [hafta-12](https://github.com/katkat12ihsan/Afet-Yardim-Malzemesi-Lojistik-ve-Dagitim---backend/tree/hafta-12) · etiket: [v0.10.0](https://github.com/katkat12ihsan/Afet-Yardim-Malzemesi-Lojistik-ve-Dagitim---backend/tree/v0.10.0)

- [4ed1f93](https://github.com/katkat12ihsan/Afet-Yardim-Malzemesi-Lojistik-ve-Dagitim---backend/commit/4ed1f93) backend: depoda_kalan_bagis_kalemleri - FIFO ile bağış partisinin depoda kalan kısmı (rapor ve bildirim için)
- [d1dc907](https://github.com/katkat12ihsan/Afet-Yardim-Malzemesi-Lojistik-ve-Dagitim---backend/commit/d1dc907) backend: RaporServisi - karşılanan ihtiyaç oranı, teslim süresi, malzeme/nokta dökümü, israf (SKT, atıl stok, kayıp), CSV; Şeffaflık Raporu Hazır
- [6608664](https://github.com/katkat12ihsan/Afet-Yardim-Malzemesi-Lojistik-ve-Dagitim---backend/commit/6608664) backend: bildirimler - kritik stok, son kullanma, bekleyen öncelikli talep, uzun yolda, sorunlu teslim; okundu bilgisi (migration 010)
- [6ec81c2](https://github.com/katkat12ihsan/Afet-Yardim-Malzemesi-Lojistik-ve-Dagitim---backend/commit/6ec81c2) test: rapor metrikleri (elle hesaplanan değerler), israf, CSV, bildirim kuralları, rol filtresi, okundu (13 test)
- [5470a50](https://github.com/katkat12ihsan/Afet-Yardim-Malzemesi-Lojistik-ve-Dagitim---backend/commit/5470a50) fix: son kullanma bildirimi depo görevlisinin erişebildiği Envanter sayfasına gider
- [fe52948](https://github.com/katkat12ihsan/Afet-Yardim-Malzemesi-Lojistik-ve-Dagitim---backend/commit/fe52948) backend: sürüm 0.10.0
- [732c3b5](https://github.com/katkat12ihsan/Afet-Yardim-Malzemesi-Lojistik-ve-Dagitim---backend/commit/732c3b5) backend: uzun yolda bildirimi 48 saatten sonra gün olarak yazar
- [21f895e](https://github.com/katkat12ihsan/Afet-Yardim-Malzemesi-Lojistik-ve-Dagitim---backend/commit/21f895e) docs: Rapor-ve-Bildirim (metrikler, toplulaştırma kararları, grafik ilkeleri, bildirim kuralları), CHANGELOG 0.10.0, mimari, ER 010, güvenlik, README
- [39a7f73](https://github.com/katkat12ihsan/Afet-Yardim-Malzemesi-Lojistik-ve-Dagitim---backend/commit/39a7f73) docs: hafta 12 sözlü hazırlık, AI günlüğü (Kayıt 26-27), formlar, öz değerlendirme, ekran görüntüleri, test çıktısı

**Frontend** — dal: [hafta-12](https://github.com/katkat12ihsan/Afet-Yardim-Malzemesi-Lojistik-ve-Dagitim---frontend/tree/hafta-12) · etiket: [v0.10.0](https://github.com/katkat12ihsan/Afet-Yardim-Malzemesi-Lojistik-ve-Dagitim---frontend/tree/v0.10.0)

- [a5be5cc](https://github.com/katkat12ihsan/Afet-Yardim-Malzemesi-Lojistik-ve-Dagitim---frontend/commit/a5be5cc) frontend: Şeffaflık Raporu sayfası - özet kartları, grafikler (Canvas; 0'dan başlayan ölçek, durum adlı çubuklar, hover), dökümler, israf, CSV
- [0f48562](https://github.com/katkat12ihsan/Afet-Yardim-Malzemesi-Lojistik-ve-Dagitim---frontend/commit/0f48562) frontend: bildirimler - üst bantta okunmamış sayısı (dakikada bir güncellenir), bildirim penceresi (okundu, ilgili sayfaya git); Rapor menüsü
- [8e29ddf](https://github.com/katkat12ihsan/Afet-Yardim-Malzemesi-Lojistik-ve-Dagitim---frontend/commit/8e29ddf) test: arayüzde şeffaflık raporu (kartlar, grafik, tablo, CSV) ve bildirim düğmesi/okundu
- [307e8db](https://github.com/katkat12ihsan/Afet-Yardim-Malzemesi-Lojistik-ve-Dagitim---frontend/commit/307e8db) frontend: grafikte değer yazısına yer ve sayım ekseninde tam sayı ara çizgi; bildirim penceresinde seçilen bildirimin tam metni
- [f12490b](https://github.com/katkat12ihsan/Afet-Yardim-Malzemesi-Lojistik-ve-Dagitim---frontend/commit/f12490b) chore: backend v0.10.0'a sabitlendi (rapor ve bildirimler)
- [c113ae6](https://github.com/katkat12ihsan/Afet-Yardim-Malzemesi-Lojistik-ve-Dagitim---frontend/commit/c113ae6) docs: CHANGELOG 0.10.0, README hafta 12 - şeffaflık raporu ve bildirimler
