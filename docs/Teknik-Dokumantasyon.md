# Teknik Dokümantasyon

**P16 · Afet Yardım Malzemesi Lojistik ve Dağıtım** · **final sürüm `v1.0.0`** (Hafta 15) · İhsan Katkat (251161036)

Bu belge projenin **giriş noktasıdır**: sistemi tanımayan biri buradan başlayıp kurulumu, mimariyi, modülleri, ayarları ve dağıtımı bulabilmeli. Ayrıntılar bağlantılı belgelerdedir.

| Okuyucu | Önce şunu okuyun |
|---|---|
| Uygulamayı **kullanacak** | Frontend [README](https://github.com/katkat12ihsan/Afet-Yardim-Malzemesi-Lojistik-ve-Dagitim---frontend#h%C4%B1zl%C4%B1-ba%C5%9Flang%C4%B1%C3%A7) (hızlı başlangıç), [Demo senaryosu](Demo-Senaryosu.md) |
| Projeyi **kuracak / değerlendirecek** | [README › Kurulum](../README.md#kurulum), bu belgenin §3 (ayarlar) ve §7 (dağıtım) |
| Kodu **geliştirecek** | §2 mimari, §4 modüller, [Servis API](Servis-API.md), [Test raporu](Test-Raporu.md) |
| Projeyi **savunacak / dinleyecek** | [Savunma demo senaryosu](Savunma-Demo-Senaryosu.md), §10–11 (ölçeklendirme, değerlendirme) |

## 1. Problem ve çözüm (bir paragraf)

Afet sonrası bağışlar farklı depolara gelir, ihtiyaç noktaları (çadır kent, okul, mahalle) farklı öncelikte ve farklı malzeme ister. Sorun **neyin nerede olduğunu, neyin nereye gideceğini ve gidenin ulaşıp ulaşmadığını** izlemektir. Uygulama bağışı stoğa alır, ihtiyacı kaydeder, stoğu ihtiyaçla eşleştirip dağıtımı planlar (rota ve yapay zekâ önceliği yardımıyla), teslimi onaylatır ve bağışçıya "bağışım nereye ulaştı?" sorusunun cevabını verir. Tek bilgisayarda, internetsiz de çalışan bir masaüstü uygulamasıdır; internet yalnızca isteğe bağlı rota ve yapay zekâ servisleri için gerekir.

## 2. Mimari

![Mimari şema](mimari-sema.svg)

| Katman | Klasör (depo) | Görev | Yapmaz |
|---|---|---|---|
| Sunum | `frontend/` (frontend deposu) | Pencereler, formlar, tablolar, grafikler; kullanıcı girdisini servise iletir | SQL, iş kuralı, yetki kararı |
| İş | `backend/services/` | Doğrulama, iş kuralları (K, B, E, T, D kodlu), yetki, hesaplar | Tkinter'a bağımlılık |
| Entegrasyon | `backend/entegrasyon/` | Dış servisler (OpenRouteService, Claude): istek, yanıt ayrıştırma, hataları tek türe çevirme | İş kararı |
| Veri erişim | `backend/data/` | SQLite bağlantısı, migration'lar, repository (CRUD) | İş kararı |
| Varlık | `backend/models/` | Tabloların dataclass karşılıkları, enum'lar | Başka katmana bağımlılık |

**Temel kararlar ve neden:**
- **İki depo:** backend `pip` paketi (`pyproject.toml`), frontend onu `requirements.txt`'de **etiketli sürüme sabitleyerek** kurar. Arayüz değişse de iş kuralları ve testler aynı kalır.
- **Yetki backend'de:** her servis metodu önce oturum token'ını ve rolü denetler; menüdeki kilit yalnızca kolaylık. Arayüz atlatılsa bile kural çiğnenemez.
- **Tek transaction:** stok değiştiren her işlem (bağış, çıkış, dağıtımın yola çıkışı, sayım) stok satırını ve hareket kaydını birlikte yazar ya da hiçbirini yazmaz (K8). Stok = hareketlerin toplamı.
- **Hesaplanan, saklanmayan veri:** talep durumu, bildirimler ve rapor metrikleri her seferinde veriden hesaplanır; saklanmış bir kopya veriyle çelişemez.
- **Dış servis isteğe bağlı:** harita servisi yoksa kuş uçuşu tahmin, yapay zekâ yoksa kural tabanlı öncelik. Uygulama hiçbir dış servise mecbur değil.

Ayrıntı: [Mimari.md](Mimari.md) (katmanlar, veri akışı, harici servis, yapay zekâ, takip zinciri).

## 3. Ayarlar ve ortam değişkenleri

Okuma sırası: **ortam değişkeni → `C:\Users\<kullanıcı>\AfetLojistik\.env` → varsayılan** (`backend/config.py`, `ayar()`). `.env` dosyası **veri klasöründe** durur, hiçbir depo klasöründe değil; yanlışlıkla commit'lenemez (`.gitignore` ikinci güvence). Şablon: [`.env.example`](../.env.example). Geçersiz değer (ör. `HARITA_ZAMAN_ASIMI_SN=altı`) uygulamayı düşürmez: varsayılan kullanılır, uyarı giriş ekranında ve `AfetLojistik.exe --kontrol` raporunda görünür (H14-2).

| Ayar | Varsayılan | Ne işe yarar | Yoksa / geçersizse |
|---|---|---|---|
| `AFET_VERI_KLASORU` | `~\AfetLojistik` | Veri klasörü (veritabanı, `.env`, `hata.log`, `exe_kontrol.txt`). **Yalnızca ortam değişkeni** (`.env` bu klasörün içinde) | Varsayılan |
| `AFET_DB_YOLU` | `<veri klasörü>\afet_lojistik.db` | Veritabanı dosyası (demo: `demo.db`) | Varsayılan |
| `HARITA_API_ANAHTARI` | — | OpenRouteService anahtarı (ücretsiz) | Kuş uçuşu × 1,3 tahmin |
| `HARITA_ZAMAN_ASIMI_SN` | 6 | Rota yanıtı için en fazla bekleme | Varsayılan + uyarı |
| `HARITA_DAKIKALIK_ISTEK` | 30 | İstemci tarafı hız sınırı (servis: 40/dk) | Varsayılan + uyarı |
| `LLM_API_ANAHTARI` / `ANTHROPIC_API_KEY` | — | Claude anahtarı (ücretli) | Kural tabanlı öncelik |
| `LLM_MODEL` | `claude-opus-5-5` | Model adı | Varsayılan |
| `LLM_EFOR` | `medium` | Düşünme derinliği: `low` / `medium` / `high` | Varsayılan + uyarı |
| `LLM_ZAMAN_ASIMI_SN` | 90 | Yapay zekâ yanıtı için en fazla bekleme | Varsayılan + uyarı |

**Neden ortam değişkeni?** Anahtar kodla birlikte dolaşmaz: aynı kod farklı bilgisayarda farklı anahtarla (ya da anahtarsız) çalışır, depo herkese açık olsa da anahtar sızmaz. `tests/test_belgeler.py` depodaki her dosyayı anahtar desenlerine karşı tarar ve `.env.example`'daki her ayarın gerçekten okunduğunu denetler.

## 4. Modüller

| Modül (hafta) | Servis | İş kuralları | Belge |
|---|---|---|---|
| Veritabanı (4) | `backend/data` | 22 tablo (Hafta 4'te 11, sonraki haftalarda 10, `sema_surumu`), CHECK/FK kısıtları, migration 001–010 | [Veritabani.md](Veritabani.md), [ER](ER-Diyagrami.md) |
| Kimlik ve yetki (5) | `KimlikServisi`, `yetki.py` | PBKDF2 parola, oturum, kilit, 3 rol, rol düzenleme, parola sıfırlama | [Guvenlik-Notu.md](Guvenlik-Notu.md) |
| Envanter (6) | `EnvanterServisi` | K1–K9: eksi stok yok, birime göre tam sayı, rezerve korunur, kullanımdaki malzemenin birimi değişmez | [Envanter.md](Envanter.md) |
| Bağış ve eşleştirme (7) | `BagisServisi`, `EslestirmeServisi` | B1–B8, E1–E9: SKT, tek transaction, en yakın depo, fazla gönderim yok, durum geçişleri | [Bagis-ve-Eslestirme.md](Bagis-ve-Eslestirme.md) |
| Rota (9) | `RotaServisi`, `OrsIstemcisi` | 9 hata türü, önbellek 7 gün, hız sınırı, tahmine geri dönüş | [Rota-API.md](Rota-API.md) |
| Yapay zekâ önceliği (10) | `OncelikServisi`, `ClaudeIstemcisi` | JSON şeması, D1–D6 doğrulama, kural tabanlı yedek, her istek kayıtlı, karar insanda | [Yapay-Zeka-Bileseni.md](Yapay-Zeka-Bileseni.md) |
| Takip ve şeffaflık (11) | `TakipServisi` | T1–T6 teslim onayı, bağış izi (FIFO), şeffaflık özeti | [Takip-ve-Seffaflik.md](Takip-ve-Seffaflik.md) |
| Rapor ve bildirim (12) | `RaporServisi`, `BildirimServisi` | Talep bazında karşılanma, teslim süresi, israf; 5 bildirim kuralı | [Rapor-ve-Bildirim.md](Rapor-ve-Bildirim.md) |
| Test ve hata ayıklama (13) | `tests/` | ≈ 250 backend + 15 arayüz testi, dal kapsamı %96 | [Test-Raporu.md](Test-Raporu.md), [Hata-Kaydi.md](Hata-Kaydi.md) |
| Dokümantasyon ve dağıtım (14) | `api_belgesi.py`, frontend `dagitim/` | Belge kodla güncel (test), exe derleme betiği | bu belge, [Servis-API.md](Servis-API.md) |
| Final (15) | `tests/test_final_senaryo.py` | Savunma demosu test olarak; `v1.0.0` | [Savunma-Demo-Senaryosu.md](Savunma-Demo-Senaryosu.md) |

**Bir işlemin yolu (örnek: dağıtımın yola çıkması):** Rota sayfası "Yola Çıkar" → `EslestirmeServisi.dagitim_durumu_degistir(token, id, YOLDA)` → oturum + rol (`modul_erisimi`) → geçiş kuralı (E7: Planlandı → Yolda) → **tek transaction:** her kalem için `EnvanterServisi.stok_hareketi_uygula` (stok eksiye düşmez, hareket `dagitim_id` ile yazılır) + dağıtım durumu → commit. Bir kalemde stok yetmezse hiçbir şey yazılmaz, sayfa hatayı gösterir.

> **Öğrenci notu:** Bu bölümdeki modül açıklamalarını sözlü sınavdan önce kendi cümlelerimle yeniden yazacağım; her modül için "ne yapıyor, hangi kural neden var" sorusuna kodu göstererek cevap verebilmeliyim (bkz. `sozlu-hazirlik/`).

## 5. Veri modeli

SQLite, tek dosya. Şema yalnızca **migration** dosyalarıyla değişir (`backend/data/migrations/001…010`); uygulama açılışta eksik migration'ları sırayla ve her birini tek transaction'da uygular, mevcut veri korunur.

| Migration | Hafta | Ne ekledi |
|---|---|---|
| 001 ilk şema | 4 | 11 tablo: depo, kategori, malzeme, stok, bağışçı, bağış, bağış kalemi, ihtiyaç noktası, ihtiyaç talebi, dağıtım, dağıtım kalemi |
| 002 kullanıcı | 5 | kullanıcı, oturum |
| 003 stok hareketi | 6 | stok hareketi (her değişikliğin kaydı) |
| 004 rol değişikliği | 5+ | rol değişikliği geçmişi |
| 005 eşleştirme | 7 | dağıtım kalemi → talep bağı |
| 006 parola sıfırlama | 8+ | geçici parola bayrağı, sıfırlama geçmişi |
| 007 rota önbelleği | 9 | rota önbelleği |
| 008 yapay zekâ kaydı | 10 | her yapay zekâ isteğinin kaydı |
| 009 takip | 11 | hareketin kaynağı (bağış/dağıtım), teslim onayı, teslim kalemi |
| 010 bildirim | 12 | bildirim okundu bilgisi |

## 6. Servis API

Arayüzün çağırdığı tüm metotlar, imzaları ve fırlatabildiği hatalar: **[Servis-API.md](Servis-API.md)**. Bu dosya koddan üretilir (`python -m backend.api_belgesi`) ve güncelliğini bir test denetler; elle yazılmış bir liste gibi eskiyemez.

## 7. Kurulum ve dağıtım

| Yol | Kimin için | Nasıl |
|---|---|---|
| Kaynaktan | Değerlendirici, geliştirici | Frontend deposunu klonla → `baslat.bat` (sanal ortam, backend'i GitHub'daki etiketten kurar, örnek veri) |
| Exe | Kullanıcı, sunum | `AfetLojistik.exe` (Python gerekmez); `--demo` temiz demo veritabanı, `--kontrol` tanılama |
| Exe derleme | Sürüm yayınlayan | Frontend `dagitim\exe_derle.ps1` (ayrı sanal ortam, sabit PyInstaller, sürüm bilgisi backend'den, `--kontrol` doğrulaması) |

Ayrıntı ve olası sorunlar (SmartScreen, antivirüs, ilk açılış süresi, veritabanı taşıma): frontend [dagitim/README.md](https://github.com/katkat12ihsan/Afet-Yardim-Malzemesi-Lojistik-ve-Dagitim---frontend/blob/main/dagitim/README.md).

**Temiz ortamda doğrulama (Hafta 14):** iki depo yeni bir klasöre GitHub'dan klonlandı, yeni sanal ortamda README'deki komutlar sırayla çalıştırıldı, testler geçti; sonuç [haftalık rapor](haftalik-raporlar/hafta-14.md)'da.

## 8. Geliştirme akışı

- Her hafta `hafta-NN` dalında küçük commit'ler → `main`'e `--no-ff` birleştirme → açıklamalı etiket `vX.Y.Z` → iki depo da push. Frontend `requirements.txt` yeni etikete güncellenir.
- Sürüm numarası: anlamsal sürümleme; `MINOR` her yeni modülde, `PATCH` yalnız düzeltmede; `1.0.0` final (Hafta 15). [CHANGELOG.md](../CHANGELOG.md).
- Kod değişince: `python -m unittest` (backend), `.venv\Scripts\python.exe -m unittest` (frontend), servis imzası değiştiyse `python -m backend.api_belgesi`.
- Yeni ayar eklenirse: `config.py`'de `ayar()`/`sayi_ayari()` ile oku **ve** `.env.example`'a açıklamasıyla ekle (test denetler).

## 9. Bilinen kısıtlar

[Hata-Kaydi.md › Bilinen](Hata-Kaydi.md#bilinen-hatalar-ve-kısıtlar): tek bilgisayar (SQLite), canlı harita/yapay zekâ servisleri geçerli anahtarla denenmedi, exe imzasız, sayım rezervenin altına inebilir (bilinçli), arayüz yazı boyutu sabit.

## 10. Ölçeklendirme: daha büyük bir afette ne değişir?

| Darboğaz | Bugün | Ölçeklendirme yolu |
|---|---|---|
| Aynı anda çok kullanıcı / çok bilgisayar | SQLite, tek bilgisayar (B-4) | Servis katmanı aynı kalır; veri katmanı PostgreSQL'e taşınır (repository'ler SQL'i tek yerde tutuyor), servisler bir web API'nin (ör. FastAPI) arkasına konur, Tkinter yerine web/mobil arayüz. Yetki zaten backend'de olduğu için güvenlik modeli değişmez. |
| Çok sayıda talep ve depo | Eşleştirme her talep için tüm depoları dolaşır (Haversine) | Bölge/il bazında bölmek, depo–nokta mesafelerini önbelleğe almak; rota önbelleği zaten var (7 gün). |
| Harita servisi sınırı | İstemci tarafı 30 istek/dk, önbellek | Matris API ile toplu mesafe, kendi OSRM sunucusu. |
| Yapay zekâ maliyeti ve süresi | Her öneri bir istek, 90 sn zaman aşımı | Yalnızca değişen talepler için istek, toplu (batch) işleme, sonucu önbelleğe almak; kural tabanlı yedek her ölçekte çalışır. |
| Rapor ve bildirim hesabı | Her açılışta sorgu (hesaplanan, saklanmayan) | Büyük veride özet tabloları/materyalize görünümler; yine "kaynak tablodan yeniden üretilebilir" ilkesiyle. |
| Denetim ve geri izlenebilirlik | Her stok değişikliği hareket kaydı, her yapay zekâ isteği kayıtlı | Aynı ilke; kayıtların ayrı arşive aktarılması. |

## 11. Değerlendirme: kararların artıları/eksileri ve yeniden yapsam

| Karar | Artı | Eksi |
|---|---|---|
| Masaüstü (Tkinter) + SQLite | İnternetsiz çalışır, kurulumu tek tık, ek sunucu yok; afet bölgesinde bağlantı yokken de kullanılabilir | Tek bilgisayar; arayüz modern web kadar esnek değil; çok kullanıcı yok |
| İki depo, backend paket | Arayüz ve iş kuralları ayrık; frontend etiketli sürüme sabit | İki depoda sürüm uyumu disiplin ister (v0.12.0'da paket sürümü unutuldu → test eklendi, H15-1) |
| Yetki backend'de, her metotta token | Arayüz atlatılsa da kural çiğnenemez | Her çağrıda oturum sorgusu (bu ölçekte önemsiz) |
| Stok = hareketlerin toplamı, tek transaction | Stok hiç tutarsızlaşmadı; her değişikliğin hikâyesi var | Her işlem iki tabloya yazıyor; geçmiş büyüyor |
| Hesaplanan durum/bildirim/rapor | Veriyle çelişmez, "eski bildirim" olmaz | Her açılışta sorgu |
| Dış servis isteğe bağlı (tahmin / kural yedeği) | Servis düşse de uygulama çalışır; demo internetsiz | Yedek değerler gerçekten daha kaba (kuş uçuşu × 1,3) |
| Yapay zekâ yalnızca öneri, çıktı kodla doğrulanır | Uydurma talep/sıra kabul edilmez; karar insanda; şeffaflık kaydı | Doğrulama kuralları da kod; yeni alan eklenince güncellenmeli |

**Yeniden yapsam:**
1. **Testleri ilk günden sınır durumlarıyla yazardım.** `nan` girişi (H13-1) ve sorunlu teslim zinciri (H13-3) ancak Hafta 13'te bulundu; mutlu yol testleri bunları göstermedi.
2. **Belgeyi baştan koddan üretirdim** (Servis API, ayar tablosu). Elle yazılan iki belge kodla çelişmişti (H14-1, H15-1).
3. **Arayüzü baştan daha geniş pencere ve satır kıran etiketlerle tasarlardım**; birkaç hafta boyunca kesilen sütun ve başlıklar ekran görüntüsünde tek tek bulundu.
4. **Sürüm numarasını tek yerde tutardım** (pyproject'ten okumak): üç yerde (config, pyproject, modül planı) olunca biri unutuldu.
5. **Çok kullanıcılı olacaksa** baştan web API + PostgreSQL seçerdim; ders kapsamında masaüstü doğru tercihti çünkü afet bölgesinde bağlantısız çalışabilmek bir gereksinim.
