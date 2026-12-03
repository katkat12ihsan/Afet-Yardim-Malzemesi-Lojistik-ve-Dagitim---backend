# Değişiklik Günlüğü — Backend

Sürüm numaraları [anlamsal sürümleme](https://semver.org/lang/tr/) (MAJOR.MINOR.PATCH) kuralına uyar:

- **MINOR** (0.**6**.0): yeni modül ya da geriye uyumlu yeni özellik (her hafta bir artar).
- **PATCH** (0.4.**1**): yalnızca hata düzeltmesi.
- **MAJOR** 0: proje henüz geliştirme aşamasında; 1.0.0 final sürümü (Hafta 15) olacak.

Etiketli sürümler GitHub'da *Tags* altında görünür: `git checkout v0.6.0` o sürümün kodunu açar.
Frontend deposunun kendi değişiklik günlüğü vardır; frontend `requirements.txt` hangi backend sürümünü kullandığını belirtir.

## [1.0.2] — 03.12.2026 · Bağış izi düzeltmesi (etiket: `v1.0.2`)

Kullanıcı bildirdi: gerçek veritabanında Bağış İzi'nde kod yazınca "hiçbir şey çıkmıyor", kutu boşken "'' takip koduyla bağış bulunamadı" uyarısı çıkıyor.

### Düzeltilenler
- **H15-3** Giriş hareketi olmayan eski bağışlar (Hafta 6 döneminde stok "Açılış" devriyle girilmiş) izlenemiyordu ama ekran nedenini söylemiyordu: kalemler "sağlam ulaşan: 0" ile boş görünüyordu. `BagisIzi.uyari` ve `izlenebilir`: neden açıkça yazılır.
- **H15-4** Takip kodu yalnızca `BG-00012`, `12` biçimlerinde tanınıyordu; `BG00012`, `BG 00012`, `BG_00012`, uzun tire (`BG–00012`) ve `#12` de tanınır. Boş kodda "bulunamadı" yerine "Takip kodu yazın (ör. BG-00001) ya da listeden seçin".
- `tests/test_sinir_durumlari.py` → `TakipKoduTestleri` (4 test). Toplam 252.

## [1.0.1] — 30.11.2026 · Final sonrası yama: testler ve belge (etiket: `v1.0.1`)

Uygulama kodu değişmedi; frontend `v1.0.0` ve masaüstü exe aynı kalır.

### Eklenenler
- `tests/test_sinir_durumlari.py` → `OnerilenTestler`: Test-Raporu §6'da önerilen üç test (sayım rezervenin altına, kısmi teslimde kalan talebe döner, son kullanma geçince bildirim yeniden okunmamış). Toplam 248 test.
- `docs/Teknik-Dokumantasyon.md` §4.1 "Modüller sade dille": her modül için ne yapar, en önemli kuralı neden var, koda nereden bakılır.

## [1.0.0] — 29.11.2026 · Hafta 15 · FİNAL SÜRÜM (etiket: `v1.0.0`)

Tüm modüller entegre ve uçtan uca doğrulandı. Başlangıç noktası: [docs/Teknik-Dokumantasyon.md](docs/Teknik-Dokumantasyon.md) · savunma: [docs/Savunma-Demo-Senaryosu.md](docs/Savunma-Demo-Senaryosu.md), [docs/sunum/](docs/sunum/Konusma-Notlari.md).

### Eklenenler
- `tests/test_final_senaryo.py`: final savunma demosu otomatik test olarak; ekranda söylenecek her sayı denetlenir.
- `docs/Savunma-Demo-Senaryosu.md` (≈ 10 dk, 11 adım, yedek planı), `docs/sunum/Savunma-Sunumu.pdf` (14 slayt; kaynak HTML) ve konuşma notları, `docs/sozlu-hazirlik/hafta-15.md` (jüri soruları).
- Teknik dokümantasyon: ölçeklendirme (§10) ve değerlendirme / yeniden yapsam (§11).
- Final GUI provasının ekran görüntüleri (`docs/ekran-goruntuleri/final-01 … final-11`).

### Düzeltilenler
- **H15-1** Paket sürümü ve modül planı haftası uygulama sürümüyle aynı (test).

### Değişenler
- Sürüm `1.0.0`; `GUNCEL_HAFTA = 15`. Toplam 245 backend testi.

## [0.12.0] — 29.11.2026 · Hafta 14 · Dokümantasyon, Arayüz İyileştirme ve Dağıtım Hazırlığı (etiket: `v0.12.0`)

Ayrıntı: [docs/Teknik-Dokumantasyon.md](docs/Teknik-Dokumantasyon.md) · [docs/Servis-API.md](docs/Servis-API.md).

### Eklenenler
- `docs/Teknik-Dokumantasyon.md`: projenin giriş noktası (okuyucuya göre yol, mimari, ayarlar tablosu, modüller, veri modeli, dağıtım, geliştirme akışı, kısıtlar).
- `backend/api_belgesi.py` → `docs/Servis-API.md`: servis API başvurusu **koddan üretilir** (imza, açıklama, fırlatılan hatalar). Belge dizesi olmayan 43 açık metot açıklandı.
- `tests/test_belgeler.py` (10 test): Servis API kodla güncel, her açık metot belgelenmiş, `.env.example`'daki her ayar okunuyor, belgelerdeki göreli bağlantılar var, sürüm CHANGELOG'da, **depoda gizli anahtar yok**; ayar doğrulaması.
- `envanter_servisi.tr_aksansiz`, `arama_eslesir`: envanter araması Türkçe karakter ve büyük/küçük harf gözetmez, kategori adıyla da arar (B-2); `tests/test_arama.py` (7 test).
- `config.sayi_ayari`, `secenek_ayari`, `AYAR_UYARILARI`. Toplam 243 test.

### Düzeltilenler
- **H14-1** `.env`'deki `AFET_DB_YOLU` okunmuyordu (yalnızca ortam değişkeni).
- **H14-2** Sayısal ayarda yanlış değer uygulamayı açılışta düşürüyordu; artık varsayılan + uyarı.

### Değişenler
- `.env.example`: veri klasörü (`AFET_VERI_KLASORU`) ve veritabanı yolu açıklamaları.
- Sürüm `0.12.0`.

## [0.11.0] — 29.11.2026 · Hafta 13 · Test ve Hata Ayıklama (etiket: `v0.11.0`)

Ayrıntı: [docs/Test-Raporu.md](docs/Test-Raporu.md) · [docs/Hata-Kaydi.md](docs/Hata-Kaydi.md).

### Düzeltilenler
- **H13-1** Miktar girişinde `nan` uygulamayı çökertiyordu (adet: `ValueError`, kg: `IntegrityError`); `1e3`, `1_000` sessizce 1000 kabul ediliyordu. Metin biçimi denetimi + `math.isfinite` (`envanter_servisi._sayi`; bağış, talep, eşleştirme de bunu kullanır).
- **H13-2** Son kullanma tarihi `datetime` olarak verilince `TypeError` (`bagis_servisi.tarih_cevir`).
- **H13-3** Bağış izinde eksik/hasarlı teslimde "ulaşan" gönderilenin tamamıydı; artık yalnızca sağlam teslim (`IzSatiri.saglam`).
- **H13-5** Kritik stok bildirimi Kurum'u giremediği Envanter sayfasına götürüyordu; bildirim sayfası role göre uyarlanır (`bildirim_servisi._sayfa`).

### Eklenenler
- `tests/test_sinir_durumlari.py`: 33 sınır/hata senaryosu testi (sayı ve tarih girişi, üst sınırlar, bağışçı doğrulaması, olmayan kayıtlar, çift iptal, atama hataları, süresi dolan/pasif oturum, SQL enjeksiyonu denemesi, her rol × her bildirim, kısmi/hasarlı teslimin uçtan uca zinciri). Toplam 227 test.
- `.coveragerc` ve `pyproject.toml` geliştirici bağımlılığı (`pip install -e .[gelistirme]` → coverage). Dal kapsamı %91 → %93 (tüm paket), %96 (komut satırı demo betikleri hariç).
- `docs/Test-Raporu.md`, `docs/Hata-Kaydi.md` (düzeltilen ve bilinen hatalar, H13-1'in adım adım ayıklanması).

### Değişenler
- `GUNCEL_HAFTA = 13`, sürüm `0.11.0`.

## [0.10.0] — 28.11.2026 · Hafta 12 · Dağıtım Raporu ve Bildirimler (etiket: `v0.10.0`)

Ayrıntı: [docs/Rapor-ve-Bildirim.md](docs/Rapor-ve-Bildirim.md).

### Eklenenler
- `backend/services/rapor_servisi.py`: `ozet` (talep bazında ortalama karşılanma, tam/kısmen/ulaşmadı, teslim süresi ortalama/medyan, tam teslim oranı, SKT riski), `malzeme_bazinda`, `nokta_bazinda`, `skt_riski`, `atil_stok`, `kayip_hasar`, `csv_disari_aktar` (UTF-8 BOM, `;`).
- `backend/services/bildirim_servisi.py` ve `010_bildirim.sql`: kritik stok, son kullanma, bekleyen öncelikli talep, uzun yolda, sorunlu teslim; rol/depo filtresi; kullanıcıya özel okundu bilgisi. Bildirimler saklanmaz, hesaplanır.
- `takip_servisi.depoda_kalan_bagis_kalemleri`: FIFO ile partinin depoda kalan kısmı.
- `tests/test_rapor.py`: 13 test (elle hesaplanmış değerler). Toplam 194.

### Değişenler
- Şeffaflık Raporu modülü **Hazır** (`GUNCEL_HAFTA = 12`).

## [0.9.0] — 28.11.2026 · Hafta 11 · Takip ve Şeffaflık (etiket: `v0.9.0`)

"Bağışım nereye ulaştı?": takip kaydı, teslim onayı ve şeffaf görünüm. Ayrıntı: [docs/Takip-ve-Seffaflik.md](docs/Takip-ve-Seffaflik.md).

### Eklenenler
- `009_takip.sql`: `stok_hareketi.bagis_id` / `dagitim_id` (takip kaydı; eski kayıtlar açıklamadan doldurulur), `teslim_onayi` (dağıtım başına tek, değiştirilemez), `teslim_kalemi` (gönderilen / sağlam / hasarlı; CHECK). Eski teslimlere "Tam" aktarım onayı.
- `backend/services/takip_servisi.py`: `teslim_onayla` (T1–T6), `teslim_bekleyenler`, `teslim_formu`, `teslim_onayi`, `teslim_edilenler`, `bagislar`, `bagis_izi` (takip kodu `BG-00012`, FIFO tahmini), `seffaflik_ozeti`; depo sahipliği.
- `EslestirmeServisi.teslimi_isle`; `OncelikServisi.onizleme` ve `son_oneri`.
- `tests/test_takip.py`: 17 test. Toplam 181.

### Değişenler
- **Teslim yalnızca onayla (T1):** `dagitim_durumu_degistir(..., TESLIM_EDILDI)` hata verir.
- Talebin karşılanan miktarı teslim onayı olan kalemde **sağlam teslim edilen** miktardır: eksik teslim talebi yeniden açar.
- Örnek veri gerçek hareket zinciriyle (bağış girişi, dağıtım çıkışı, teslim onayı) kurulur; açılış devri yok.
- Stoğa girmiş bağış silinemez (`stok_hareketi.bagis_id` RESTRICT); veritabanı demosu bunu gösterir.
- Takip modülü **Hazır** (`GUNCEL_HAFTA = 11`).

### Düzeltilenler
- Yapay Zekâ Önerisi sayfası boş açılıyordu: açılışta oturumdaki son öneri ya da kural tabanlı ön izleme (yapay zekâya sorulmaz, kayıt yazılmaz).

## [0.8.0] — 27.11.2026 · Hafta 10 · Yapay Zekâ Bileşeni: Dağıtım Önceliği ve Rota Önerisi (etiket: `v0.8.0`)

Açık talepleri dağıtım önceliğine göre sıralayan, her sıraya gerekçe yazan ve öneri deposundan noktaya rotayı gösteren bileşen. Claude çıktısı doğrulanır; doğrulanamazsa ya da alınamazsa kural tabanlı sıra. Ayrıntı: [docs/Yapay-Zeka-Bileseni.md](docs/Yapay-Zeka-Bileseni.md).

### Eklenenler
- `backend/entegrasyon/yapay_zeka.py`: `ClaudeIstemcisi` (resmi `anthropic` SDK; `output_config.format` JSON şeması + `effort`; `fallbacks: "default"` reddetme yedeği; zaman aşımı 90 sn, 1 yeniden deneme). `YapayZekaHatasi` ve 11 hata türü (anahtar yok/geçersiz, paket yok, hız sınırı, zaman aşımı, bağlantı, istek hatası, servis hatası, reddedildi, kesildi, bozuk yanıt). Tanınmayan istisna yutulmaz.
- `backend/services/oncelik_servisi.py`: `OncelikServisi` — `girdi_hazirla` (açık talepler + eşleştirme önerisi + rota), kural tabanlı puan, `SISTEM_ISTEMI` (sürüm `v1`) ve `CIKTI_SEMASI`, `yapay_zekaya_sor` (veritabanına dokunmaz), `cikti_dogrula` (D1–D6 + uyarılar), `sonuclandir`, `kayitlar`, `dagitimi_planla` (insan onayıyla).
- `RotaServisi.depo_nokta_rotasi` (dağıtımsız depo → nokta rotası; önbellek ya da tahmin).
- `008_yapay_zeka_kaydi.sql`, `YapayZekaKaydiRepository`: her öneri isteğinin silinmeyen kaydı (girdi, ham çıktı, durum, neden, süre, token).
- Ayarlar: `LLM_API_ANAHTARI` (boşsa `ANTHROPIC_API_KEY`), `LLM_MODEL` (`claude-opus-5-5`), `LLM_EFOR` (`medium`), `LLM_ZAMAN_ASIMI_SN` (90).
- `tests/test_oncelik.py`: 27 test (sahte SDK; SDK'nın gerçek hata sınıfları). Toplam 161.

### Değişenler
- Bağımlılık: `anthropic>=2.14,<3` (ilk dış paket). SDK kurulu değilse uygulama kural tabanlı öneriyle çalışır.
- Yapay Zekâ Önerisi modülü **Hazır** (`modul_servisi.GUNCEL_HAFTA = 10`).
- `RotaBilgisi.dagitim_id` artık isteğe bağlı (depo → nokta rotasında boş).

## [0.7.0] — 18.11.2026 · Hafta 9 · Harici API: Harita / Rota (etiket: `v0.7.0`)

Dağıtımın deposundan ihtiyaç noktasına karayolu mesafesi, süresi ve rotası OpenRouteService'ten. Ayrıntı: [docs/Rota-API.md](docs/Rota-API.md).

### Eklenenler
- `backend/entegrasyon/harita_api.py`: `OrsIstemcisi` (REST POST, anahtar `Authorization` başlığında, 6 sn zaman aşımı), `yaniti_ayristir` (GeoJSON → km, dakika, rota noktaları; doğrulama), `HaritaApiHatasi` ve 9 hata türü (anahtar yok/geçersiz, hız sınırı, zaman aşımı, bağlantı, rota yok, servis hatası, bozuk yanıt). İstemci tarafı hız sınırı (dakikada 30) ve 429 sonrası 60 sn bekleme; geçersiz anahtar oturumda bir kez denenir.
- `backend/services/rota_servisi.py`: `RotaServisi.dagitim_rotasi` (yetki, önbellek, servis hatasında kuş uçuşu × 1,3 tahmine geri dönüş ve nedeni), `rota_listesi` (servise gitmez), `servis_durumu`, `sure_yaz`.
- `007_rota_onbellek.sql`, `RotaOnbellekRepository`: servisten gelen rota 7 gün ve aynı koordinatlarla geçerli; tahmin saklanmaz.
- `config.ayar` ve `env_dosyasi_oku`: ayar önce ortam değişkeninden, sonra depo dışındaki `~/AfetLojistik/.env` dosyasından (ek paket yok). `HARITA_ZAMAN_ASIMI_SN`, `HARITA_DAKIKALIK_ISTEK`, `ROTA_ONBELLEK_GUN`.
- `tests/test_rota.py`: 22 test (sahte gönderici ve sahte saatle her hata türü; yerel HTTP sunucusuyla gerçek zaman aşımı ve 403; önbellek; geri dönüş; yetki; anahtarın depoda ve mesajlarda olmaması). Toplam 134.

### Değişenler
- Rota / Dağıtım Planı modülü **Hazır** (`modul_servisi.GUNCEL_HAFTA = 9`).
- `DagitimRepository.liste` ihtiyaç noktası kimliğini de döndürür.
- `.env.example` açıklamaları; `.env` dosyasının otomatik okunması (Hafta 8'de "python-dotenv ile" planlanmıştı; ek bağımlılık yerine 20 satırlık kendi okuyucumuz yazıldı).

## [0.6.1] — 17.11.2026 · Parola sıfırlama (etiket: `v0.6.1`)

"Şifremi unuttum" yerine **Yönetici parola sıfırlaması**. Uygulama internetsiz çalıştığı için e-posta/SMS ile kimlik doğrulanamaz; doğrulamasız bir "yeni parola belirle" ekranı hesabı kullanıcı adını bilen herkese açardı. Kimliği Yönetici doğrular, sistem geçici parola üretir. (Vize sürümü `v0.6.0` değişmedi; 0.4.3'teki rol düzenlemesi gibi iki hafta arası eklenti.)

### Eklenenler
- `006_parola_sifirlama.sql`: `kullanici.parola_degistirmeli` kolonu (varsayılan 0, mevcut hesaplar etkilenmez) ve `parola_sifirlama` denetim tablosu (kim, kimin parolasını, ne zaman; parolanın kendisi tutulmaz; kişi kendi kendini sıfırlayamaz — CHECK).
- `KimlikServisi.parola_sifirla(token, kullanici_id)`: yalnızca Yönetici, kendi parolası hariç. 10 karakterlik rastgele geçici parola (`guvenlik.gecici_parola_uret`, karıştırılan 0/O/1/l/I yok) döner; yalnızca hash'i saklanır. Kullanıcının açık oturumları kapanır, hesap kilidi ve hatalı deneme sayacı sıfırlanır. Tek transaction.
- `KimlikServisi.parola_yenile(kullanici_adi, gecici, yeni, tekrar)`: geçici parolayla **oturum açılmaz** (`giris_yap` → `ParolaDegistirilmeli`); kullanıcı önce kendi parolasını belirler. Geçici parola doğrulaması girişteki kilit/sayaç kurallarına tabidir; yeni parola politikaya uymalı ve geçici paroladan farklı olmalı.
- `KimlikServisi.parola_sifirlama_gecmisi`, `ParolaSifirlamaRepository`, `ParolaDegistirilmeli` hatası.
- 11 test (10 parola sıfırlama + migration 006'nın mevcut veritabanına uygulanması). Toplam 112.

### Değişenler
- `giris_yap` iki adıma ayrıldı: `_kimlik_dogrula` (kilit, sayaç, parola) ve `_oturum_ac`. Parola kuralları kayıt ve yenilemede ortak (`_parola_hatalari`).

## [0.6.0] — 04.11.2026 · Hafta 8 · VİZE ara sürümü (etiket: `v0.6.0`)

Kullanıcı + veritabanı + çekirdek modüller uçtan uca entegre.

### Düzeltilen hatalar (entegrasyon testinde bulundu)
- **Rezerve stok Envanter'den çıkarılabiliyordu.** Planlanmış bir dağıtımın malzemesi depo görevlisi tarafından Stok Çıkışı ile çıkarılabiliyor, dağıtım sonra "Yolda" adımında *yetersiz stok* hatası alıyordu. Yeni kural **K9**: çıkış en fazla *serbest = stok − rezerve* kadar.
- **K7 eksikti.** Malzemenin birimi değişmez/silinemez kuralı yalnızca stok ve hareket kayıtlarına bakıyordu; yalnızca bağışta, talepte ya da dağıtımda geçen bir malzemenin birimi (adet → paket) değiştirilebiliyordu.

### Eklenenler
- Envanter stok listesinde `rezerve` ve `serbest` bilgisi (`StokSatiri.rezerve`, `StokSatiri.serbest`).
- Modül planında durum: *Hazır / Kısmen / Planlandı* (`ModulBilgisi.durum`).
- `tests/test_entegrasyon.py`: uçtan uca senaryo (bağış → talep → eşleştirme → yola çıkış → teslim), rol değişikliğinin tüm modüllere yansıması, transaction geri alma, iki regresyon testi, kurulum ve veritabanı demosunun ayrı süreç olarak çalıştırılması.
- `CHANGELOG.md`, `docs/Demo-Senaryosu.md`, mimari belgesine veri akışı bölümü.

Testler: 101 (94 → 101).

## [0.5.0] — 29.10.2026 · Hafta 7 · Bağış Girişi ve İhtiyaç Eşleştirme
- `005_eslestirme.sql`: dağıtım kalemi → ihtiyaç talebi bağı; talep durumu dağıtımlardan hesaplanır.
- `BagisServisi` (B1–B8): bağış stoğa Envanter'in yolundan, tek transaction'da girer.
- `EslestirmeServisi` (E1–E9): en yakın depo önerisi (Haversine), rezerve stok, fazla gönderim engeli, eksik uyarısı, dağıtım durumları.
- Envanter'e başka modüllerin kullandığı transaction açmayan stok yolu (`stok_hareketi_uygula`).

## [0.4.3] — 23.10.2026 · Rol düzenleme
- `004_rol_degisikligi.sql`, `KimlikServisi.rol_degistir / rol_gecmisi`: yalnızca Yönetici; kişi kendi rolünü değiştiremez; rolü değişenin oturumu kapanır.

## [0.4.2] — 21.10.2026 · Hata düzeltmesi
- Veritabanı AppData yerine ev klasöründe (`C:\Users\<kullanıcı>\AfetLojistik`). Windows paket sanallaştırması aynı bilgisayarda iki ayrı veritabanı oluşturuyor, kullanıcılar giriş yapamıyordu.

## [0.4.1] — 21.10.2026 · Hata düzeltmesi
- Türkçe klavyeyle yazılan kullanıcı adıyla (`İ/ı`) giriş yapılamıyordu.

## [0.4.0] — 21.10.2026 · Hafta 6 · Envanter Yönetimi
- `003_stok_hareketi.sql` (açılış devri ile), `EnvanterServisi` (K1–K8): giriş, çıkış, sayım, kritik seviye, depo sahipliği.

## [0.3.0] — 09.10.2026 · Hafta 5 · Kimlik doğrulama
- `002_kullanici.sql`; PBKDF2 parola hash, oturum token'ı, RBAC (Yönetici/Kurum/Depo), hesap kilitleme.
- 16.10.2026: backend ayrı depoya taşındı, `pyproject.toml` ile kurulabilir paket oldu.

## [0.2.0] — 09.10.2026 · Hafta 4 · Veritabanı
- `001_ilk_sema.sql` (11 tablo, kısıtlar, indeksler), migration çalıştırıcısı, repository'ler, sentetik veri.

## [0.1.0] — 09.10.2026 · Hafta 3 · İskelet
- Katmanlı mimari (models / services / data), ER diyagramı, ayarlar.
