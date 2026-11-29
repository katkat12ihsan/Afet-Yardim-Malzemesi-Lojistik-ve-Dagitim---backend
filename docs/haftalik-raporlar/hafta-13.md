# Hafta 13 İlerleme Raporu — Test ve Hata Ayıklama

**Öğrenci:** İhsan Katkat · 251161036
**Proje:** P16 · Afet Yardım Malzemesi Lojistik ve Dağıtım
**Geliştirilen modül:** Test ve hata ayıklama (etiket `v0.11.0`)
**Sürüm:** `v0.11.0` (iki depoda da etiketli) · **Dal:** `hafta-13` (iki depoda da; main'e birleştirildi)

## Yapılan teknik çalışmalar

| Görev (yönergeden) | Durum | Kanıt |
|---|---|---|
| Kritik iş kuralları için birim testleri | ✅ | 188 birim testi (K1–K9, B1–B8, E1–E9, T1–T6, D1–D6, metrikler); kapsamı düşük kollar için 33 yeni sınır/hata testi (`tests/test_sinir_durumlari.py`). |
| Temel entegrasyon / uçtan uca test | ✅ | Mutlu yola (Hafta 8) ek olarak sorunlu yol: kg bağış → talep → eşleştirme → yola çıkış → eksik/hasarlı teslim → rapor (%87,5), bildirim, bağış izi (FIFO). |
| Sınır ve hata senaryoları | ✅ | `nan`/`1e3`/31 Şubat, üst sınırın kendisi ve bir fazlası, olmayan kayıt, çift iptal, süresi dolmuş/pasif oturum, SQL enjeksiyonu denemesi, her rol × her bildirim. |
| Hata ayıklama ve düzeltme | ✅ | 5 hata bulundu ve düzeltildi (H13-1 … H13-5), her birine regresyon testi; H13-1 adım adım `docs/Hata-Kaydi.md`'de. |
| Kapsam ölçümü | ✅ | Dal kapsamı %91 → %93 (tüm paket), %96 (alt süreçte çalışan demo betikleri hariç); arayüz %71. |
| Birkaç anlamlı testi kendim yazmak (öğrenci) | Planlandı | Üç test önerisi ve beklenen sonuçları `docs/Test-Raporu.md` §6'da; kendi elimle yazıp ekleyeceğim. |

- **Backend deposu:** `tests/test_sinir_durumlari.py` (33 test), `.coveragerc`, `pyproject.toml` `[gelistirme]` (coverage); düzeltmeler `envanter_servisi._sayi`, `bagis_servisi.tarih_cevir`, `takip_servisi` (bağış izinde sağlam miktar), `bildirim_servisi._sayfa`; sürüm 0.11.0; `docs/Test-Raporu.md`, `docs/Hata-Kaydi.md`.
- **Frontend deposu:** `frontend/hata_yakalayici.py` (beklenmeyen hata → mesaj + `hata.log`), bağış izinde "sağlam ulaşan"; 2 yeni arayüz testi; `requirements.txt` → `@v0.11.0`.
- **Testler:** backend 227 test, frontend 13 arayüz testi; hepsi geçiyor (`docs/ekran-goruntuleri/hafta-13-test-ciktisi.txt`, `hafta-13-arayuz-test-ciktisi.txt`, kapsam: `hafta-13-kapsam-son.txt`).
- **Teslim edilen çıktılar:** test dosyaları · test sonuç raporu · düzeltilen hata listesi (11) ve bilinen hatalar (6) · AI kullanım günlüğü (Kayıt 28–29).

**Bu hafta bulunan ve düzeltilen hatalar:**

| No | Hata | Düzeltme / test |
| --- | --- | --- |
| H13-1 | Miktar kutusuna `nan` → çökme (adet `ValueError`, kg `IntegrityError`); `1e3`, `1_000` sessizce 1000 | Metin biçimi + `math.isfinite`; 11 metin × 2 birim testi |
| H13-2 | Son kullanma `datetime` olarak gelince `TypeError` | Önce `datetime` → `.date()` |
| H13-3 | Bağış izinde eksik/hasarlı teslimde "ulaşan" = gönderilen (40, olması gereken 35) | Teslim kalemindeki sağlam oranı; uçtan uca test |
| H13-4 | Beklenmeyen hata exe'de hiçbir iz bırakmıyordu | `report_callback_exception` → mesaj + `hata.log` |
| H13-5 | Kritik stok bildirimi Kurum'u giremediği Envanter'e götürüyordu | Sayfa role göre; her rol × her bildirim testi |

## Haftalık kontrol kriterleri

- [x] Kritik akışlar test ediliyor: stok, bağış, eşleştirme, teslim, rapor, bildirim, kimlik; mutlu yol ve sorunlu yol uçtan uca.
- [x] Testler geçiyor: 227 backend + 13 arayüz, 0 hata, 0 atlanan; kapsam %96 / %93 (iki sayı da raporda, neden ayrı oldukları açıklandı).
- [x] Bilinen hatalar kayıtlı: `docs/Hata-Kaydi.md` — 11 düzeltilen (Hafta 6'dan beri), 6 bilinen/kısıt (sayım rezervenin altına inebilir, arama aksan duyarlı, canlı API denenmedi, tek kullanıcı, arayüz kapsamı, imzasız exe).
- [ ] Öğrencinin kendi yazacağı üç test (Test-Raporu §6) henüz eklenmedi.

## Gösterilecek ilerleme (demo)

1. Terminal: `python -m unittest` → 227 test OK; `python -m coverage report` → %96.
2. `depo1` → Envanter → Battaniye → Stok Girişi → miktar `nan` → "Miktar sayı olmalı (ör. 25 ya da 12,5)" (Şekil 2; önce çöküyordu).
3. `kurum1` → Takip → Bağış İzi → BG-00007: 40 paket gönderildi, Hasarlı · sağlam 35; "sağlam ulaşan: 35" (Şekil 1).
4. `kurum1` → Bildirimler → kritik stok → İlgili Sayfaya Git → İhtiyaç (önce: erişim engellendi).
5. `docs/Hata-Kaydi.md` → H13-1'in 7 adımlık ayıklaması; bilinen hatalar tablosu.

## Karşılaşılan sorunlar ve çözümler

| Sorun | Çözüm |
|---|---|
| İlk çalıştırmalarda 8 test kırmızıydı. | Hepsi testteki yanlış varsayımdı (olmayan nokta adı, sütun adı, veritabanı kısıtı, bildirim anahtarı biçimi); beklenen değerler elle yeniden hesaplanıp test düzeltildi, kod değil. |
| H13-1 için ilk tahmin ("kg'da stoğa NaN yazılıyor") commit mesajına girmişti. | `v0.10.0` ayrı çalışma kopyasında (`git worktree`) çalıştırılınca SQLite'ın NaN'ı NULL saklayıp NOT NULL ile reddettiği görüldü; açıklama ayrı commit'le düzeltildi. |
| Demo betikleri alt süreçte çalıştığı için kapsam aracı onları %0 gösteriyordu. | `.coveragerc` ile dışarıda tutuldu, ama tüm paket sayısı da raporda (yalnızca yüksek sayıyı yazmak yanıltırdı). |
| H12-1 düzeltilirken yalnızca bildirilen örnek düzeltilmiş, aynı türden hata kalmıştı. | Tek örnek yerine genel kural test edildi: "her rol, gördüğü her bildirimin sayfasına girebilir"; test H13-5'i buldu. |
| Bağış izinde durum sütunu "Teslim edildi · Hasarlı (sağlam 35)" metnini kesiyordu. | Teslim sonucu varsa yalnızca o yazılır ("Hasarlı · sağlam 35"), sütun genişlikleri ayarlandı (Şekil 1). |

## Gelecek hafta (Hafta 14)

- README ve kurulum yönergesinin temiz bir ortamda (yeni klon, yeni sanal ortam) denenmesi.
- Envanter aramasının iyileştirilmesi (B-2: aksansız ve kategoriyle arama) ve diğer kullanılabilirlik düzeltmeleri.
- Teknik dokümantasyonun tamamlanması; exe derleme betiğinin depoya alınması; `v0.12.0`.

## Ekran görüntüleri

- Şekil 1 — `docs/ekran-goruntuleri/hafta-13-bagis-izi-saglam.png`: Bağış izi: hasarlı teslimde sağlam ulaşan miktar (H13-3)
- Şekil 2 — `docs/ekran-goruntuleri/hafta-13-envanter-nan.png`: Envanter: "nan" girişi çökme yerine doğrulama mesajı (H13-1)
- `docs/ekran-goruntuleri/hafta-13-test-ciktisi.txt`: iki deponun test çıktısı

## Yapay zekâ kullanımı özeti

Sınır durumu önerileri, test iskeletleri ve hata ayıklama adımları için Claude kullanıldı. Hangi senaryonun önemli olduğunu, beklenen değerleri (35/40 = %87,5; FIFO dağılımı) ve her hatanın eski sürümde yeniden üretilmesini ben istedim ve doğruladım; yapay zekânın bir tahmini (H13-1'de NaN'ın stoğa yazılması) yanlış çıktı ve düzeltildi. Sayımın rezervenin altına inebilmesini bilerek düzeltmedim (Hafta 8 kararı) ve kaydettim. Ayrıntı: AI kullanım günlüğü, Kayıt 28–29.

## Ekler — commit bağlantıları

**Backend** — dal: [hafta-13](https://github.com/katkat12ihsan/Afet-Yardim-Malzemesi-Lojistik-ve-Dagitim---backend/tree/hafta-13) · etiket: [v0.11.0](https://github.com/katkat12ihsan/Afet-Yardim-Malzemesi-Lojistik-ve-Dagitim---backend/tree/v0.11.0)

- [082d6f9](https://github.com/katkat12ihsan/Afet-Yardim-Malzemesi-Lojistik-ve-Dagitim---backend/commit/082d6f9) Hafta 13: başlangıç test kapsamı ölçümü (%91, dal kapsamı dahil)
- [37c3e2e](https://github.com/katkat12ihsan/Afet-Yardim-Malzemesi-Lojistik-ve-Dagitim---backend/commit/37c3e2e) Düzeltme H13-1: miktar girişinde nan/inf/1e3/1_000 reddedilir
- [613f7f7](https://github.com/katkat12ihsan/Afet-Yardim-Malzemesi-Lojistik-ve-Dagitim---backend/commit/613f7f7) Düzeltme H13-2: son kullanma tarihi datetime olarak verilince TypeError
- [0cad819](https://github.com/katkat12ihsan/Afet-Yardim-Malzemesi-Lojistik-ve-Dagitim---backend/commit/0cad819) Düzeltme H13-3: bağış izinde 'ulaşan' yalnızca sağlam teslimi sayar
- [d2404d4](https://github.com/katkat12ihsan/Afet-Yardim-Malzemesi-Lojistik-ve-Dagitim---backend/commit/d2404d4) Hafta 13: sınır durumu ve hata senaryosu testleri (28 test)
- [0118c24](https://github.com/katkat12ihsan/Afet-Yardim-Malzemesi-Lojistik-ve-Dagitim---backend/commit/0118c24) Hafta 13: kapsam ayarı (.coveragerc), tanım sınır testleri, sürüm 0.11.0
- [2bd1feb](https://github.com/katkat12ihsan/Afet-Yardim-Malzemesi-Lojistik-ve-Dagitim---backend/commit/2bd1feb) H13-1 açıklaması doğrulamaya göre düzeltildi
- [79eb7e7](https://github.com/katkat12ihsan/Afet-Yardim-Malzemesi-Lojistik-ve-Dagitim---backend/commit/79eb7e7) Düzeltme H13-5: bildirim rolün giremediği sayfaya götürmez
- [5924662](https://github.com/katkat12ihsan/Afet-Yardim-Malzemesi-Lojistik-ve-Dagitim---backend/commit/5924662) Hafta 13 belgeleri: test raporu, hata kaydı, sözlü hazırlık, formlar, AI günlüğü (Kayıt 28-29)
- [f7a7360](https://github.com/katkat12ihsan/Afet-Yardim-Malzemesi-Lojistik-ve-Dagitim---backend/commit/f7a7360) Hafta 13: ekran görüntüleri ve arayüz test çıktısı

**Frontend** — dal: [hafta-13](https://github.com/katkat12ihsan/Afet-Yardim-Malzemesi-Lojistik-ve-Dagitim---frontend/tree/hafta-13) · etiket: [v0.11.0](https://github.com/katkat12ihsan/Afet-Yardim-Malzemesi-Lojistik-ve-Dagitim---frontend/tree/v0.11.0)

- [3f12810](https://github.com/katkat12ihsan/Afet-Yardim-Malzemesi-Lojistik-ve-Dagitim---frontend/commit/3f12810) Düzeltme H13-4: beklenmeyen hata exe'de sessizce kaybolmaz
- [366ab43](https://github.com/katkat12ihsan/Afet-Yardim-Malzemesi-Lojistik-ve-Dagitim---frontend/commit/366ab43) Bağış izinde sağlam ulaşan miktar gösterilir (H13-3)
- [288925a](https://github.com/katkat12ihsan/Afet-Yardim-Malzemesi-Lojistik-ve-Dagitim---frontend/commit/288925a) Hafta 13: hata yakalayıcı ve geçersiz sayı arayüz testleri (13 test)
- [9052b78](https://github.com/katkat12ihsan/Afet-Yardim-Malzemesi-Lojistik-ve-Dagitim---frontend/commit/9052b78) Hafta 13: sürüm v0.11.0 (backend @v0.11.0), CHANGELOG ve README
- [5ad1fcc](https://github.com/katkat12ihsan/Afet-Yardim-Malzemesi-Lojistik-ve-Dagitim---frontend/commit/5ad1fcc) Bağış izi sütun genişlikleri; hata mesajı metni netleştirildi
