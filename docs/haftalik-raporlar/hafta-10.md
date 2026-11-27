# Hafta 10 İlerleme Raporu — Yapay Zekâ Bileşeni: Dağıtım Önceliği ve Rota Önerisi

**Öğrenci:** İhsan Katkat · 251161036
**Proje:** P16 · Afet Yardım Malzemesi Lojistik ve Dağıtım
**Geliştirilen modül:** Dağıtım Önceliği ve Rota Önerisi (Yapay Zekâ Önerisi)
**Sürüm:** `v0.8.0` (iki depoda da etiketli) · **Dal:** `hafta-10` (iki depoda da; main'e birleştirildi)

## Yapılan teknik çalışmalar

| Görev (yönergeden) | Durum | Kanıt |
|---|---|---|
| Öncelik verisi | ✅ | `OncelikServisi.girdi_hazirla`: her açık talep için öncelik seviyesi, nüfus, malzeme ve kalan, bekleme günü, eşleştirme önerisi (depo, karşılanabilir, eksik), rota (km, süre) ve kural tabanlı puan. Kişisel veri yok. |
| Öneri üretimi | ✅ | `ClaudeIstemcisi` (resmi `anthropic` SDK, `claude-opus-5-5`): sistem istemi (sürüm `v1`) + `<talepler>` JSON; yanıt JSON şemasıyla sınırlı (`output_config.format`). |
| Rota ile birleştirme | ✅ | Girdide her talebin öneri deposundan noktaya `yol_km`/`yol_sure_dk` (Hafta 9 `depo_nokta_rotasi`); sonuçta depo ve yol; **Dağıtımı Planla** onayla. |
| İstem tasarımı ve çıktı işleme (öğrenci) | ✅ | `SISTEM_ISTEMI`, `CIKTI_SEMASI`, `cikti_dogrula` (D1–D6 + uyarılar); belge: `docs/Yapay-Zeka-Bileseni.md`. |

**Çıktı doğrulama:**

| Kural | Denetim | İhlalde |
|---|---|---|
| D1 · D2 | Talep uydurma yok · her talep tam bir kez | Red → kural tabanlı + neden |
| D3 · D4 | Sıra 1..N ardışık · puan 0–100 tam sayı | Red |
| D5 · D6 | Gerekçe dolu, ≤ 300 karakter · üst sıranın puanı alttakinden düşük değil | Red |
| Uyarı | Kritik talep Düşük talebin altında · 1. sırada stok yok · kural sırasından çok farklı | Gösterilir, reddetmez |

**Hata yönetimi:** 11 hata türü (anahtar yok/geçersiz, paket yok, hız sınırı, zaman aşımı, bağlantı, istek hatası, servis hatası, reddedildi, kesildi, bozuk yanıt). Hepsinde kural tabanlı sıra ve nedeni; her istek `yapay_zeka_kaydi` tablosunda (girdi, ham çıktı, durum, neden, token).

**Testler:** Backend 161 test (27 yeni, `tests/test_oncelik.py`), frontend 7 arayüz testi; hepsi geçiyor ([test çıktısı](../ekran-goruntuleri/hafta-10-test-ciktisi.txt)). Testler gerçek modele gitmez: sahte SDK nesnesi, SDK'nın gerçek hata sınıfları. Gerçek API'ye karşı elle: geçersiz anahtar → 401 → `anahtar_gecersiz` → kural tabanlı (Şekil 2).

**Teslim edilen çıktılar:** çalışan yapay zekâ bileşeni · [modül belgesi](../Yapay-Zeka-Bileseni.md) · güncel [AI kullanım günlüğü](../ai-kullanim-gunlugu.md) (Kayıt 22–23; ürünün istemi Kayıt 23).

## Haftalık kontrol kriterleri

- [x] AI çıktısı doğrulanıyor: D1–D6 kodla; uyarılar; kural sırası yan yana (`DogrulamaTestleri`).
- [x] Hatalı/boş çıktı yönetiliyor: red ya da yanıtsızlıkta kural tabanlı sıra ve nedeni; hatalı ham çıktı da kayıtta (Şekil 1–3).
- [x] İstem ve çıktı belgeleniyor: istem kodda ve sürümlü (`v1`), modül belgesinde §4; AI günlüğü Kayıt 23; her istek ve yanıt `yapay_zeka_kaydi` tablosunda.
- [ ] Geçerli anahtarla canlı yapay zekâ önerisi: anahtar tanımlanınca yapılacak.

## Gösterilecek ilerleme (demo)

1. Anahtar yokken: `kurum1` → Yapay Zekâ Önerisi → **Öneri Üret** → kural tabanlı sıra: Karlıova çadır (85), kuru gıda (85), battaniye (82), bebek maması (77)…; turuncu "anahtarı tanımlı değil" (Şekil 1).
2. Bir satır seç → gerekçe (öncelik · kişi · bekleme · yol) ve depo/rota kaynağı.
3. Öneri Kayıtları sekmesi → her istek: sonuç, model, neden (Şekil 3).
4. Anahtar tanımlanınca (`setx LLM_API_ANAHTARI ...`, uygulama yeniden açılır): aynı düğme → yapay zekâ sırası, gerekçeler, genel değerlendirme, "Kural" sütununda ▲▼ farkı.
5. Seçili talep → **Dağıtımı Planla** → onay → Rota / Dağıtım Planı'nda yeni dağıtım.
6. Terminal: `python -m unittest` → 161 test OK; `tests/test_oncelik.py` doğrulama kuralları.

## Karşılaşılan sorunlar ve çözümler

| Sorun | Çözüm |
|---|---|
| Claude düşünerek yanıt verdiği için istek bir dakikaya kadar sürebilir; ana iş parçacığında pencere donar. | İstek ayrı iş parçacığında; sonuç `queue` ile ana iş parçacığına. Düğme kilitli, imleç "bekle". |
| SQLite bağlantısı iş parçacıkları arasında paylaşılamaz. | Servis üç adıma bölündü: `girdi_hazirla` ve `sonuclandir` ana iş parçacığında (veritabanı), `yapay_zekaya_sor` yalnızca ağ. |
| JSON şeması biçimi garanti eder ama uydurma talep_id'yi ya da atlanan talebi yakalamaz. | Kod doğrulaması D1–D6; ihlalde kural tabanlı sıra, nedeni ve ham çıktı kayıtta. |
| Testte sıra–puan tutarlılığı kuralı (D6) kendi test verimi reddetti (yer değiştirirken puanlar da taşınmıştı). | Kod doğruydu, test yanlıştı; test yalnızca talep numaralarını değiştirecek şekilde düzeltildi. |
| Öneri hazırlanırken her talep için harita servisi çağrılırsa hız sınırı dolar ve ekran bekler. | `depo_nokta_rotasi(servise_sor=False)`: önbellek ya da kuş uçuşu tahmin; hangisi olduğu modele ve ekrana yazılıyor. |
| Projenin ilk dış bağımlılığı (`anthropic`). | `pyproject.toml`'da sürüm aralığıyla (`>=2.14,<3`); paket yoksa `paket_yok` → kural tabanlı, uygulama çalışır. |

## Gelecek hafta (Hafta 11)

- Takip ve Şeffaflık modülü: bağıştan teslime izlenebilirlik (bağış → stok hareketi → dağıtım → teslim).
- Teslim onayı (teslim alan, tarih, eksik/hasarlı bildirimi) ve şeffaf görünüm.
- Öneri kayıtlarının da şeffaflık görünümüne bağlanması.

## Ekran görüntüleri

- Şekil 1 — `docs/ekran-goruntuleri/hafta-10-oneri-kural-tabanli.png`: anahtar yokken kural tabanlı öncelik ve nedeni
- Şekil 2 — `docs/ekran-goruntuleri/hafta-10-oneri-gecersiz-anahtar.png`: gerçek API'ye geçersiz anahtar → 401 → kural tabanlı
- Şekil 3 — `docs/ekran-goruntuleri/hafta-10-oneri-kayitlari.png`: öneri kayıtları (şeffaflık)
- Şekil 4 — `docs/ekran-goruntuleri/hafta-10-ana-panel.png`: panelde Yapay Zekâ Önerisi "Hazır"
- `docs/ekran-goruntuleri/hafta-10-test-ciktisi.txt`: iki deponun test çıktısı

## Yapay zekâ kullanımı özeti

Yapay zekâ bu hafta hem geliştirme aracı hem ürünün çekirdek işlevi. Geliştirmede Claude ile istem ve çıktı şeması tasarlandı, SDK hata türleri çıkarıldı, doğrulama kuralları ve testler yazıldı. Ölçütlerin önem sırasını, kural tabanlı yöntemin her zaman açık kalmasını, şemaya ek kod doğrulamasını ve planlamanın insan onayıyla olmasını gerekçesiyle ben belirledim. Ayrıntı: [AI kullanım günlüğü](../ai-kullanim-gunlugu.md) (Kayıt 22–23).

## Ekler — commit bağlantıları

**Backend** — dal: [hafta-10](https://github.com/katkat12ihsan/Afet-Yardim-Malzemesi-Lojistik-ve-Dagitim---backend/tree/hafta-10) · etiket: [v0.8.0](https://github.com/katkat12ihsan/Afet-Yardim-Malzemesi-Lojistik-ve-Dagitim---backend/tree/v0.8.0)

- [43ea02b](https://github.com/katkat12ihsan/Afet-Yardim-Malzemesi-Lojistik-ve-Dagitim---backend/commit/43ea02b) backend: yapay zekâ ayarları (LLM_API_ANAHTARI, model, efor, zaman aşımı) ve anthropic SDK bağımlılığı
- [cbb6325](https://github.com/katkat12ihsan/Afet-Yardim-Malzemesi-Lojistik-ve-Dagitim---backend/commit/cbb6325) backend: Claude istemcisi - yapılandırılmış JSON çıktı, reddetme yedeği, SDK hatalarının türlere çevrilmesi
- [317762f](https://github.com/katkat12ihsan/Afet-Yardim-Malzemesi-Lojistik-ve-Dagitim---backend/commit/317762f) backend: migration 008 yapay zekâ öneri kayıtları (şeffaflık), YapayZekaKaydiRepository
- [3d650c6](https://github.com/katkat12ihsan/Afet-Yardim-Malzemesi-Lojistik-ve-Dagitim---backend/commit/3d650c6) backend: RotaServisi.depo_nokta_rotasi - dağıtımsız depo -> nokta rotası (önbellek ya da tahmin)
- [d450f85](https://github.com/katkat12ihsan/Afet-Yardim-Malzemesi-Lojistik-ve-Dagitim---backend/commit/d450f85) backend: OncelikServisi - öncelik verisi, kural tabanlı puan, istem, çıktı doğrulama (D1-D6), rota ile birleştirme; Yapay Zekâ Önerisi Hazır
- [b91cffb](https://github.com/katkat12ihsan/Afet-Yardim-Malzemesi-Lojistik-ve-Dagitim---backend/commit/b91cffb) test: yapay zekâ bileşeni (27 test; sahte SDK ile geçerli/hatalı çıktı, SDK hataları, doğrulama kuralları, kayıt, yetki)
- [a3a5b24](https://github.com/katkat12ihsan/Afet-Yardim-Malzemesi-Lojistik-ve-Dagitim---backend/commit/a3a5b24) backend: sürüm 0.8.0
- [693232b](https://github.com/katkat12ihsan/Afet-Yardim-Malzemesi-Lojistik-ve-Dagitim---backend/commit/693232b) docs: Yapay-Zeka-Bileseni, CHANGELOG 0.8.0, mimari, güvenlik, ER 008, README, .env.example
- [b210441](https://github.com/katkat12ihsan/Afet-Yardim-Malzemesi-Lojistik-ve-Dagitim---backend/commit/b210441) docs: hafta 10 sözlü hazırlık, AI günlüğü (Kayıt 22-23, ürünün istemi), formlar, öz değerlendirme, ekran görüntüleri, test çıktısı

**Frontend** — dal: [hafta-10](https://github.com/katkat12ihsan/Afet-Yardim-Malzemesi-Lojistik-ve-Dagitim---frontend/tree/hafta-10) · etiket: [v0.8.0](https://github.com/katkat12ihsan/Afet-Yardim-Malzemesi-Lojistik-ve-Dagitim---frontend/tree/v0.8.0)

- [f2a6632](https://github.com/katkat12ihsan/Afet-Yardim-Malzemesi-Lojistik-ve-Dagitim---frontend/commit/f2a6632) frontend: Yapay Zekâ Önerisi sayfası - öncelik sırası, gerekçe, kural sırasıyla karşılaştırma, uyarılar, şeffaflık kayıtları
- [e8ba02d](https://github.com/katkat12ihsan/Afet-Yardim-Malzemesi-Lojistik-ve-Dagitim---frontend/commit/e8ba02d) frontend: Yapay Zekâ Önerisi menüsü kendi sayfasını açar; main.py OncelikServisi oluşturur
- [b32496d](https://github.com/katkat12ihsan/Afet-Yardim-Malzemesi-Lojistik-ve-Dagitim---frontend/commit/b32496d) test: arayüzde yapay zekâ önerisi (iş parçacığı, kural tabanlı geri dönüş, kayıtlar); panelde Öneri Hazır
- [13e085c](https://github.com/katkat12ihsan/Afet-Yardim-Malzemesi-Lojistik-ve-Dagitim---frontend/commit/13e085c) chore: backend v0.8.0'a sabitlendi (yapay zekâ önerisi; anthropic bağımlılığı)
- [254b013](https://github.com/katkat12ihsan/Afet-Yardim-Malzemesi-Lojistik-ve-Dagitim---frontend/commit/254b013) docs: CHANGELOG 0.8.0, README hafta 10 - yapay zekâ önerisi sayfası, anahtar
