# Yapay Zekâ Kullanım Günlüğü (AI Usage Log)

Her kayıt: tarih · araç · istem (prompt) · alınan çıktı · benim yaptığım değişiklik/doğrulama · açıklayabilir miyim (E/H).

> İlke: 'Açıklayabilir mi?' sorusunun cevabı **E** olmayan hiçbir kod parçası teslim edilemez.

---

## Hafta 3 — Kurulum, Mimari ve Veri Modeli

### Kayıt 1 — Mimari ve klasör yapısı
- **Tarih:** 09.10.2026
- **Araç:** Claude (Claude Code)
- **İstem:** "P16 Afet Yardım Malzemesi Lojistik projesi için Python masaüstü uygulamasında katmanlı mimari ve klasör yapısı öner."
- **Çıktı:** Sunum (frontend) / İş (services) / Veri erişim (data) + ortak varlık (models) katmanları; Tkinter + SQLite önerisi.
- **Benim kararım / doğrulamam:** Teknoloji olarak Python masaüstü uygulamasını ben seçtim; AI ilk olarak C#/Node/PHP seçenekleri sundu. Sonra depoyu frontend ve backend diye ikiye ayırmasını istedim. `.gitignore`daki `data/` kuralının `backend/data` paketini de dışarıda bıraktığı fark edildi, `/data/` olarak düzeltildi.
- **Bu kodu açıklayabiliyor muyum? (E/H):** E

### Kayıt 2 — ER diyagramı varlık/ilişki önerisi
- **Tarih:** 09.10.2026
- **Araç:** Claude
- **İstem:** "Malzeme, bağış, ihtiyaç noktası ve dağıtım kaydı varlıkları için ilişkileri ve N-N ara tablolarını öner."
- **Çıktı:** 11 varlık; Bağış–Malzeme, Depo–Malzeme, Dağıtım–Malzeme için ara tablolar (BağışKalemi, Stok, DağıtımKalemi).
- **Benim kararım / doğrulamam:** Önerilen 11 tabloyu PDF'teki dört varlıkla (malzeme, bağış, ihtiyaç noktası, dağıtım kaydı) karşılaştırdım. Kullanıcı tablosunu takvime uygun olarak 5. haftaya bıraktık. Stoğu ayrı tabloda tutma kararını hızlı sorgu ve kritik stok uyarısı için kabul ettim.
- **Bu kodu açıklayabiliyor muyum? (E/H):** E

### Kayıt 3 — İskelet kod
- **Tarih:** 09.10.2026
- **Araç:** Claude
- **İstem:** "Tkinter ile sol menülü, modül yer tutuculu boş ana pencere iskeleti yaz."
- **Çıktı:** `main.py`, `frontend/main_window.py`, `services/modul_servisi.py`, `models/entities.py`, testler.
- **Benim kararım / doğrulamam:** `python main.py` ile pencerenin açıldığını, `python -m unittest` ile 3 testin geçtiğini kontrol ettim.
- **Bu kodu açıklayabiliyor muyum? (E/H):** E

---

## Hafta 4 — Veritabanı Tasarımı ve Veri Erişim Katmanı

### Kayıt 4 — SQL şema ve kısıtlar
- **Tarih:** 09.10.2026
- **Araç:** Claude
- **İstem:** "ER diyagramıma göre SQLite şemasını yaz; FK'lerde RESTRICT/CASCADE seçimini, CHECK kısıtlarını ve indeksleri gerekçeleriyle öner."
- **Çıktı:** `001_ilk_sema.sql` (11 tablo, 15 indeks), migration çalıştırıcısı (`sema_surumu` tablosu).
- **Benim kararım / doğrulamam:** `python -m backend.data.sorgu_ornekleri` çıktısında 5 kısıt ihlalinin reddedildiğini ve bağış silinince kalemlerinin de silindiğini (CASCADE) gördüm. bagis_kalemi ilişkisinin açıklaması Veritabani.md'de.
- **Bu kodu açıklayabiliyor muyum? (E/H):** E

### Kayıt 5 — Repository (CRUD) ve ORM karşılaştırması
- **Tarih:** 09.10.2026
- **Araç:** Claude
- **İstem:** "ORM mi saf SQL mi? Tekrarı azaltan genel bir CRUD repository sınıfı yaz; değerleri parametreli sorguyla gönder."
- **Çıktı:** `TemelRepository` (dataclass alanları = kolonlar, enum/tarih dönüşümü), tablo repository'leri, bileşik anahtarlı `StokRepository` (upsert).
- **Benim kararım / doğrulamam:** ORM yerine saf SQL kullanıldı; böylece sorguları görüp açıklayabiliyorum ve ek paket gerekmiyor. Değerlerin `?` parametresiyle gönderildiğini, SQL metnine eklenmediğini kodda kontrol ettim.
- **Bu kodu açıklayabiliyor muyum? (E/H):** E

### Kayıt 6 — Sentetik veri ve testler
- **Tarih:** 09.10.2026
- **Araç:** Claude
- **İstem:** "KVKK'ya uygun, kendi içinde tutarlı (stok = bağış − dağıtım) sentetik örnek veri ve kısıt testleri yaz."
- **Çıktı:** `ornek_veri.py`, `kurulum.py`, `sorgu_ornekleri.py`, `tests/test_veritabani.py` (16 test).
- **Benim kararım / doğrulamam:** Örnek verideki bağışçı adlarının "Anonim Bağışçı" / "Örnek ... A.Ş.", telefonların 0555 000 00 NN ve e-postaların example.com olduğunu, yani gerçek kişi verisi olmadığını kontrol ettim. 19 testin hepsi geçti.
- **Bu kodu açıklayabiliyor muyum? (E/H):** E

---

## Hafta 5 — Kullanıcı Yönetimi ve Kimlik Doğrulama

### Kayıt 7 — Güvenli parola saklama ve güvenlik açıkları araştırması
- **Tarih:** 09.10.2026
- **Araç:** Claude
- **İstem:** "Python standart kütüphanesiyle güvenli parola saklama nasıl yapılır? bcrypt, PBKDF2 ve düz SHA-256'yı karşılaştır. Kimlik doğrulamada yaygın OWASP açıkları neler?"
- **Çıktı:** PBKDF2-HMAC-SHA256 (600.000 tur, 16 bayt tuz), `compare_digest`, genel hata mesajı, hesap kilitleme önerileri; `backend/guvenlik.py`.
- **Benim kararım / doğrulamam:** bcrypt ek paket gerektirdiği için Python'un kendi `hashlib.pbkdf2_hmac` fonksiyonu seçildi. Testte aynı parolanın iki farklı hash ürettiğini ve veritabanında düz parolanın olmadığını gördüm.
- **Bu kodu açıklayabiliyor muyum? (E/H):** E

### Kayıt 8 — Oturum/token ve rol tabanlı erişim
- **Tarih:** 09.10.2026
- **Araç:** Claude
- **İstem:** "Masaüstü uygulamada oturum/token yönetimi ve Yönetici/Kurum/Depo rolleri için yetkilendirme katmanı tasarla; yetki kontrolü sadece arayüzde olmasın."
- **Çıktı:** `002_kullanici.sql` (kullanici, oturum), `KimlikServisi`, `yetki.py` (rol → modül tablosu), hata sınıfları.
- **Benim kararım / doğrulamam:** JWT yerine veritabanında tutulan oturum seçildi; çıkışta oturum hemen kapatılabiliyor. Rol yetkilerini afet senaryosuna göre belirledim: depo görevlisi stok ve bağış, kurum ihtiyaç ve dağıtım. Testlerde Depo rolünün dağıtım modülüne giremediğini gördüm.
- **Bu kodu açıklayabiliyor muyum? (E/H):** E

### Kayıt 9 — Giriş/kayıt ekranı ve testler
- **Tarih:** 09.10.2026
- **Araç:** Claude
- **İstem:** "Tkinter ile giriş ve kayıt penceresi yaz; çıkış yapınca giriş ekranına dönülsün. Kimlik doğrulama için birim testleri yaz."
- **Çıktı:** `frontend/giris_penceresi.py`, ana pencerede kullanıcı/rol/çıkış ve Kullanıcılar sayfası, `tests/test_kimlik.py` (19 test).
- **Benim kararım / doğrulamam:** Uygulamayı üç test kullanıcısıyla açıp kilitli menüleri ve "Erişim engellendi" sayfasını kontrol ettim (ekran görüntüleri). 38 testin hepsi geçti.
- **Bu kodu açıklayabiliyor muyum? (E/H):** E

---

## Hafta 6 — Çekirdek Modül A: Envanter Yönetimi

### Kayıt 10 — Envanter veri modeli (hareket tablosu)
- **Tarih:** 21.10.2026
- **Araç:** Claude
- **İstem:** "Envanter için stok hareketlerini nasıl modellemeliyim? Anlık stok ile hareket geçmişi ayrı mı tutulmalı, tutarlılık nasıl sağlanır? Hafta 5'ten kalan veritabanlarındaki stoklar ne olacak?"
- **Çıktı:** `003_stok_hareketi.sql` (CHECK ile `sonraki = önceki + değişim`, açılış devri), `StokHareketi`, `HareketTuru`, `StokHareketiRepository`.
- **Benim kararım / doğrulamam:** Stoğu ayrı tutmaya (hızlı ekran), hareketleri silinmeyen kayıt yapmaya karar verdim. Mevcut veritabanımda migration'ın açılış hareketlerini oluşturduğunu Hareket Geçmişi ekranında gördüm.
- **Bu kodu açıklayabiliyor muyum? (E/H):** E

### Kayıt 11 — İş kuralları ve doğrulama
- **Tarih:** 21.10.2026
- **Araç:** Claude
- **İstem:** "Envanter modülü için hangi iş kuralları ve doğrulamalar gerekli? Depo görevlisi sadece kendi deposunu görsün; stok eksiye düşmesin; her kural için test yaz."
- **Çıktı:** `EnvanterServisi` (K1–K8), `tests/test_envanter.py` (22 test).
- **Benim kararım / doğrulamam:** Birime göre tam sayı kuralını (battaniye 2,5 olmaz) ve sayımda açıklama zorunluluğunu afet deposu senaryosuna göre ekledik. Test sırasında "GIDA" ile "Gıda"nın farklı sayıldığı hata bulundu ve Türkçe karşılaştırma ile düzeltildi.
- **Bu kodu açıklayabiliyor muyum? (E/H):** E

### Kayıt 12 — Envanter ekranı ve refaktör
- **Tarih:** 21.10.2026
- **Araç:** Claude
- **İstem:** "Tkinter ile 3 sekmeli envanter ekranı yaz (stok, hareket geçmişi, malzeme tanımları); hata mesajı pencereyi kapatmasın. Listeler Türkçe alfabeye göre sıralansın."
- **Çıktı:** `frontend/envanter_sayfasi.py` (frontend deposu), `tr_sirala()` refaktörü, ana pencere bağlantısı.
- **Benim kararım / doğrulamam:** `depo1` ve `yonetici` ile ekranı açıp çıkış, giriş, sayım ve yetersiz stok uyarısını denedim (ekran görüntüleri). Depo görevlisinde depo seçiminin kilitli olduğunu kontrol ettim.
- **Bu kodu açıklayabiliyor muyum? (E/H):** E

### Kayıt 13 — Kullanıcılar sayfası: rolü düzenle
- **Tarih:** 23.10.2026
- **Araç:** Claude
- **İstem:** "Kullanıcılar sayfasına rol düzenleme ekle. Yalnızca Yönetici yapabilsin, kontrol backend'de olsun; kimin kimi ne zaman değiştirdiği kaydedilsin."
- **Çıktı:** `004_rol_degisikligi.sql`, `RolDegisikligi`, `RolDegisikligiRepository`, `KimlikServisi.rol_degistir / rol_gecmisi`, 7 test; frontend'de `frontend/kullanicilar_sayfasi.py` (rolü düzenle penceresi, son değişiklikler tablosu).
- **Benim kararım / doğrulamam:** Kendi rolünü değiştirmeyi yasakladık; son yönetici yanlışlıkla kendini düşürürse sistem yöneticisiz kalırdı. Rolü değişen kişinin oturumunu kapatma kuralını yetkisi düşen birinin çalışmaya devam etmemesi için ekledik. Ekranı gerçek veritabanının bir kopyası üzerinde denedim.
- **Bu kodu açıklayabiliyor muyum? (E/H):** E

---

## Hafta 7 — Çekirdek Modül B: Bağış Girişi ve İhtiyaç Eşleştirme

### Kayıt 14 — Bağış ve eşleştirme veri modeli
- **Tarih:** 29.10.2026
- **Araç:** Claude
- **İstem:** "Bağışları ihtiyaç noktalarıyla eşleştirmek için veri modeli öner. Talebin ne kadarının karşılandığı nasıl hesaplanır? Talep durumu elle mi tutulmalı, hesaplanmalı mı?"
- **Çıktı:** `005_eslestirme.sql` (dağıtım kalemi → talep bağı, eski verinin bağlanması, durumların yeniden hesaplanması); karşılanan / kalan / rezerve / uygun stok kavramları.
- **Benim kararım / doğrulamam:** Talep durumunun hesaplanmasına karar verdik; örnek veride kuru gıda yolda olduğu hâlde talebin "Bekliyor" görünmesi bunun gerekçesi oldu. Migration'ı gerçek veritabanımın bir kopyasında denedim; durumlar doğru hesaplandı.
- **Bu kodu açıklayabiliyor muyum? (E/H):** E

### Kayıt 15 — İş kuralları, fazla/eksik ve durum güncelleme
- **Tarih:** 29.10.2026
- **Araç:** Claude
- **İstem:** "Bağış girişi ve ihtiyaç eşleştirme için iş kuralları yaz: fazla gönderim engellensin, stok yetmezse eksik raporlansın, en yakın depo önerilsin, dağıtım durumları kontrollü değişsin. Her kural için test yaz."
- **Çıktı:** `BagisServisi` (B1–B8), `EslestirmeServisi` (E1–E9), Haversine mesafe, Stok–Talep Dengesi, `tests/test_bagis_eslestirme.py` (26 test).
- **Benim kararım / doğrulamam:** Gıdada son kullanma tarihinin zorunlu olmasını afet senaryosu için ekledik. Stoğun planlamada değil "Yolda" adımında düşmesine, planlanan miktarın rezerve sayılmasına karar verdik. 94 testin geçtiğini gördüm.
- **Bu kodu açıklayabiliyor muyum? (E/H):** E

### Kayıt 16 — Entegrasyon refaktörü ve ekranlar
- **Tarih:** 29.10.2026
- **Araç:** Claude
- **İstem:** "Bağış birden çok kalemi stoğa eklerken hepsi tek transaction'da olsun; Envanter'in kurallarını tekrar yazmadan kullan. Bağış ve İhtiyaç Eşleştirme ekranlarını yaz."
- **Çıktı:** `EnvanterServisi.stok_hareketi_uygula / miktari_dogrula / depo_sahipligi`; frontend'de `bagis_sayfasi.py`, `ihtiyac_sayfasi.py`, `ortak.py`.
- **Benim kararım / doğrulamam:** Ekranları gerçek veritabanının kopyasında `depo1` ve `kurum1` hesaplarıyla denedim. Tablolar ekran ölçeklemesinde taşıyordu, sütunları daralttık. Eksik uyarısını hijyen kiti talebinde gördüm.
- **Bu kodu açıklayabiliyor muyum? (E/H):** E

---

## Hafta 8 — VİZE: Ara Sürüm, Entegrasyon

### Kayıt 17 — Entegrasyon hatalarını ayıklama
- **Tarih:** 04.11.2026
- **Araç:** Claude
- **İstem:** "Modülleri uçtan uca deneyen bir entegrasyon testi yaz: bağış → talep → eşleştirme → yola çıkış → teslim. Modüllerin sınırında hata var mı bul ve nedenini açıkla."
- **Çıktı:** `tests/test_entegrasyon.py` (uçtan uca senaryo, rol değişikliği, rollback, komut satırı); bulunan iki hata için düzeltme: **K9** (rezerve stok Envanter'den çıkarılamaz, `stok_cikisi` + `depo_envanteri` rezerve sütunu) ve **K7** genişletmesi (bağış/talep/dağıtımda geçen malzeme). İki regresyon testi.
- **Benim kararım / doğrulamam:** Hatayı kendim adım adım yeniden ürettim: 180 koli planla, 200 koli çıkış yap, dağıtım yola çıkamıyor. Çözüm olarak çıkışı engellemeyi seçtim; alternatif "dağıtımı otomatik azaltmak" sessizce talebi eksik bırakacağı için reddedildi. Sayım düzeltmesine kural koymadık: sayım fiziksel gerçeği yazar. İlk test denemesinde testin kendisi yanlış varsayım yapmıştı (önerinin tek depodan geleceğini sanmıştı); kod değil test düzeltildi. 101 backend testinin geçtiğini gördüm.
- **Bu kodu açıklayabiliyor muyum? (E/H):** E (satır satır açıklama: `sozlu-hazirlik/hafta-08.md`)

### Kayıt 18 — Refaktör, ara sürüm ve demo hazırlığı
- **Tarih:** 04.11.2026
- **Araç:** Claude
- **İstem:** "Vize için bilinen eksikleri kapat: panelde hangi modülün hazır olduğu görünsün, Rota/Dağıtım menüsü boş sayfa açmasın. Arayüz için her rolde her sayfayı açan bir test yaz. Semantic versioning'e göre ara sürümü etiketle, CHANGELOG ve 7 dakikalık demo senaryosu hazırla."
- **Çıktı:** `ModulBilgisi.durum` (Hazır/Kısmen/Planlandı), panelde Durum sütunu, Dağıtım menüsü → Dağıtımlar sekmesi (`ilk_sekme`), Envanter'de Rezerve sütunu; frontend `tests/test_arayuz.py` (5 test); `demo.bat`; iki depoda `CHANGELOG.md`; `docs/Demo-Senaryosu.md`; `v0.6.0` etiketi ve frontend'in `@v0.6.0`'a sabitlenmesi.
- **Benim kararım / doğrulamam:** Sürüm numarası olarak `v0.6.0`'ı seçtim: Hafta 7 `0.5.0` idi ve bu hafta yeni özellik (durum, rezerve gösterimi) de var, yalnızca düzeltme değil. Demo verisini gerçek veritabanından ayırdım ki demo her seferinde aynı sonucu versin. `demo.bat`'ı çalıştırıp gerçek veritabanının değişmediğini dosya tarihinden kontrol ettim; demo senaryosunu baştan sona uygulamada denedim.
- **Bu kodu açıklayabiliyor muyum? (E/H):** E

## Ara eklenti (v0.6.1) — Parola sıfırlama

### Kayıt 19 — "Şifremi unuttum" yerine Yönetici parola sıfırlaması
- **Tarih:** 17.11.2026
- **Araç:** Claude
- **İstem:** "Giriş sayfasında şifremi unuttum neden yok?" sorusunun ardından: "Yönetici parolayı sıfırlasın, sistem geçici parola versin, kullanıcı ilk girişte kendi parolasını belirlemek zorunda olsun; oturumlar kapansın, işlem kayda geçsin; testleri yaz."
- **Çıktı:** `006_parola_sifirlama.sql`, `KimlikServisi.parola_sifirla / parola_yenile / parola_sifirlama_gecmisi`, `guvenlik.gecici_parola_uret`, `ParolaDegistirilmeli`; `giris_yap`'ın `_kimlik_dogrula` + `_oturum_ac` olarak ayrılması; frontend'de "Parolayı Sıfırla" düğmesi, geçici parola penceresi, "Parolamı unuttum" bilgisi ve "Yeni Parola Belirle" formu; 11 backend + 1 arayüz testi.
- **Benim kararım / doğrulamam:** E-posta ile sıfırlamayı reddettim: uygulama internetsiz çalışıyor ve kullanıcıdan e-posta alınmıyor; doğrulamasız bir "yeni parola" ekranı ise hesabı başkasına açardı. Geçici parolayla oturum açılmamasını seçtim (yalnızca menüyü kilitlemek yerine): yetki kuralında olduğu gibi kontrol backend'de. Geçici parolanın da 5 hatalı denemede kilide girdiği ve migration'ın mevcut veritabanındaki hesapları bozmadığı testlerle doğrulandı (112 backend + 6 arayüz testi geçiyor).
- **Bu kodu açıklayabiliyor muyum? (E/H):** E

## Hafta 9 — Harici API Entegrasyonu: Harita / Rota

### Kayıt 20 — API belgesini çözümleme ve istemci
- **Tarih:** 18.11.2026
- **Araç:** Claude
- **İstem:** "OpenRouteService directions API'sinin istek/yanıt biçimini çözümle: kimlik doğrulama, koordinat sırası, hata kodları ve hız sınırı. Ek paket kullanmadan (urllib) bir istemci yaz; anahtar ortam değişkeninden gelsin, zaman aşımı olsun, her hata ayrı bir türe çevrilsin."
- **Çıktı:** `backend/entegrasyon/harita_api.py` (`OrsIstemcisi`, `yaniti_ayristir`, `HaritaApiHatasi`, 9 hata türü, istemci tarafı hız sınırı, 429 sonrası bekleme); `config.ayar` ve `.env` okuyucu; `.env.example`.
- **Benim kararım / doğrulamam:** Servis olarak ORS'u seçtim (Google ödeme bilgisi istiyor, OSRM demo sunucusunda anahtar yok). Anahtarı URL yerine başlığa koymayı ve `.env`'i proje klasörü yerine veri klasöründe aramayı ben istedim: depoya hiç girmesin. python-dotenv yerine kendi küçük okuyucumuzu seçtim (ek bağımlılık olmasın). Gerçek ORS sunucusuna geçersiz anahtarla istek gönderildi; 403 yanıtı `anahtar_gecersiz` olarak yakalandı. Geçerli anahtarla canlı deneme anahtarı tanımlayınca yapılacak.
- **Bu kodu açıklayabiliyor muyum? (E/H):** E (satır satır: `sozlu-hazirlik/hafta-09.md`)

### Kayıt 21 — Rota servisi, geri dönüş, önbellek, ekran ve testler
- **Tarih:** 18.11.2026
- **Araç:** Claude
- **İstem:** "Dağıtım için rota servisi yaz: önce önbellek, sonra API; API hata verirse uygulama durmasın, kuş uçuşu tahmin göstersin ve nedenini söylesin. Rota / Dağıtım Planı için ayrı bir sayfa yap, rotayı çiz. Gerçek servise gitmeden her hata durumunu test et."
- **Çıktı:** `backend/services/rota_servisi.py`, `007_rota_onbellek.sql`, `RotaOnbellekRepository`; frontend `rota_sayfasi.py` (liste, mesafe/süre, Canvas çizimi, uyarı, durum düğmeleri); `tests/test_rota.py` (22 test, sahte gönderici ve yerel sunucuyla gerçek zaman aşımı), arayüz testi.
- **Benim kararım / doğrulamam:** Tahmini önbelleğe yazmamaya karar verdim (servis düzelince gerçek rota gelsin). Eşleştirme sıralamasını bilerek kuş uçuşu bıraktım: her öneri depo sayısı kadar istek demek. Harita karosu (tkintermapview) yerine Canvas çizimini seçtim; ek paket ve ikinci bir dış servis gerekmesin. Bir test Windows'ta kapalı porta bağlanmanın 2 sn sürmesi yüzünden zaman aşımı veriyordu; işletim sistemine bağlı olduğu için kaldırdım, bağlantı hatası sahte gönderiyle deneniyor. Tahmini mesafe elle hesaplanıp (53,6 km × 1,3 = 69,7 km) ekranla karşılaştırıldı. 134 backend + 6 arayüz testi geçiyor.
- **Bu kodu açıklayabiliyor muyum? (E/H):** E

## Hafta 10 — Yapay Zekâ Bileşeni: Dağıtım Önceliği ve Rota Önerisi

### Kayıt 22 — LLM API entegrasyonu, çıktı doğrulama ve kural tabanlı yedek
- **Tarih:** 27.11.2026
- **Araç:** Claude
- **İstem:** "Açık talepleri dağıtım önceliğine göre sıralayan bir yapay zekâ bileşeni kur: resmi Anthropic SDK, yapılandırılmış JSON çıktı, her hata türü ayrı. Yapay zekâ çıktısını kontrol eden kurallar yaz (uydurma, eksik, çift, sıra, puan, gerekçe); bozuksa ya da yanıt yoksa kural tabanlı sıraya dön. Her isteği kaydet. Arayüz beklerken donmasın."
- **Çıktı:** `backend/entegrasyon/yapay_zeka.py` (`ClaudeIstemcisi`, 11 hata türü); `backend/services/oncelik_servisi.py` (`girdi_hazirla`, `kural_puani`, `cikti_dogrula` D1–D6 + uyarılar, `sonuclandir`, `dagitimi_planla`); `008_yapay_zeka_kaydi.sql`; `RotaServisi.depo_nokta_rotasi`; frontend `oneri_sayfasi.py` (ayrı iş parçacığı + kuyruk); `tests/test_oncelik.py` (27) ve arayüz testi.
- **Benim kararım / doğrulamam:** Kural tabanlı yöntemi yedek ve karşılaştırma ölçütü olarak her zaman açık tuttum; yapay zekâ yalnızca sırayı önerir, dağıtımı insan onaylar. Şemaya ek olarak kod doğrulaması istedim (şema uydurma id'yi yakalayamaz). Tanınmayan istisnanın yutulmamasını istedim. Öneri hazırlanırken harita servisine yeni istek gönderilmemesini seçtim (hız sınırı, bekleme). Testte D6 kuralı kendi test verimi reddetti; kod değil test düzeltildi. Gerçek API'ye geçersiz anahtarla istek gönderildi: 401 `anahtar_gecersiz` olarak yakalandı, ekranda kural tabanlı sıra ve nedeni göründü. Geçerli anahtarla canlı deneme anahtarı tanımlayınca yapılacak. 161 backend + 7 arayüz testi geçiyor.
- **Bu kodu açıklayabiliyor muyum? (E/H):** E (satır satır: `sozlu-hazirlik/hafta-10.md`)

### Kayıt 23 — Ürünün istemi (v1) ve çıktı şeması
- **Tarih:** 27.11.2026
- **Araç:** Claude
- **İstem:** "Afet lojistiği için dağıtım önceliği istemi tasarla: ölçütler önem sırasıyla (hayati risk ve malzeme türü, nüfus, bekleme, karşılanabilirlik, rota süresi), ölçülebilir kurallar, kişisel veri yok, veri etiketli JSON. Çıktı şeması: talep_id, sira, puan, gerekce + genel değerlendirme."
- **Çıktı:** `SISTEM_ISTEMI` ve `CIKTI_SEMASI` (`oncelik_servisi.py`), `ISTEM_SURUMU = "v1"`; kullanıcı mesajı `<talepler>` etiketi içinde id sıralı JSON (`OncelikGirdisi.istem_metni`); belge: `docs/Yapay-Zeka-Bileseni.md` §4.
- **Benim kararım / doğrulamam:** Ölçütlerin sırasını ve "stok yoksa listede tut ama hayati değilse üste koyma" kuralını ben belirledim. İstemdeki her kuralın kodda da (D1–D6) denetlenmesini istedim: istem söyler, kod kontrol eder. Biçimi istemle değil JSON şemasıyla sabitledim. Aynı verinin her seferinde aynı istemi üretmesi testle doğrulandı; modele giden alanların listesi testle sabitlendi (kişisel veri yok). İstem değişirse sürüm artırılacak.
- **Bu kodu açıklayabiliyor muyum? (E/H):** E

## Hafta 11 — İleri Modül: Takip ve Şeffaflık

### Kayıt 24 — Takip veri modeli, teslim onayı kuralları ve eski verinin taşınması
- **Tarih:** 28.11.2026
- **Araç:** Claude
- **İstem:** "Bağıştan teslime izlenebilirlik için veri modeli öner: stok hareketinin kaynağı, teslim onayı ve kalemleri. Teslim onayı için iş kuralları ve doğrulama yaz; eski kayıtları açıklama metninden dolduran bir migration hazırla. Eksik teslim talebi yeniden açsın."
- **Çıktı:** `009_takip.sql` (kaynak kolonları + doldurma, `teslim_onayi`, `teslim_kalemi`, eski teslimler için aktarım onayı); `TakipServisi.teslim_onayla` (T1–T6); `EslestirmeServisi.teslimi_isle`; karşılanan miktarın sağlam teslimle hesaplanması; örnek verinin gerçek hareket zinciri; frontend teslim penceresi ve Takip sayfası; `tests/test_takip.py`.
- **Benim kararım / doğrulamam:** Teslimin yalnızca onayla olmasını (T1), teslim alan olarak kişi adı değil görev/birim istenmesini, kaybın kolon değil türetilmiş olmasını seçtim. Stoğa girmiş bağışın silinemez olması yeni bir kısıt getirdi; eski "bağış silinince kalemleri silinir" testi kırıldı; test hareketi olmayan bir bağışla CASCADE'i, hareketli bağışla RESTRICT'i gösterecek şekilde yeniden yazıldı. Migration'ın olmayan bir bağışa bağlamadığı testle doğrulandı. 181 backend + 9 arayüz testi geçiyor.
- **Bu kodu açıklayabiliyor muyum? (E/H):** E (satır satır: `sozlu-hazirlik/hafta-11.md`)

### Kayıt 25 — Bağış izi (FIFO), şeffaflık özeti ve öneri sayfası düzeltmesi
- **Tarih:** 28.11.2026
- **Araç:** Claude
- **İstem:** "Bir bağışın her kaleminin hangi dağıtımla nereye gittiğini hesapla; stok karıştığı için ilk giren ilk çıkar kabul et. Malzeme bazında bağıştan teslime şeffaflık özeti çıkar. Depo görevlisi yalnızca kendi deposunu görsün. Öneri sayfası açılışta boş görünüyor; yapay zekâya sormadan kural sırasını göster."
- **Çıktı:** `fifo_dagilimi`, `bagis_izi` (takip kodu), `seffaflik_ozeti`; `OncelikServisi.onizleme` / `son_oneri`; öneri sayfasının açılışta ön izleme göstermesi.
- **Benim kararım / doğrulamam:** FIFO'nun bir tahmin olduğunu ekrana yazdırmayı istedim (bağışçıyı yanıltmamak için). Ön izlemenin kayıt yazmamasını seçtim (her sayfa açılışı şeffaflık kaydını kirletmesin). FIFO bir birim testiyle (100 + 50 giriş, 120 + 10 çıkış), bağış izinin her kalemi eksiksiz paylaştırdığı ve özetin "giren − çıkan = depoda" eşitliği testlerle doğrulandı.
- **Bu kodu açıklayabiliyor muyum? (E/H):** E

## Hafta 12 — Raporlama/Bildirim: Dağıtım Raporu ve Bildirimler

### Kayıt 26 — Metrikler, toplulaştırma ve israf göstergeleri
- **Tarih:** 28.11.2026
- **Araç:** Claude
- **İstem:** "Dağıtım için hangi metrikler anlamlı? Karşılanan ihtiyaç oranını, teslim süresini, israf göstergelerini (son kullanma, atıl stok, kayıp) SQL toplulaştırmasıyla hesapla; farklı birimleri yanlış toplama. CSV dışa aktarma ekle. Beklenen değerleri örnek veriden çıkar."
- **Çıktı:** `RaporServisi` (özet, malzeme/nokta dökümü, SKT riski, atıl stok, kayıp, CSV); `depoda_kalan_bagis_kalemleri`; Şeffaflık Raporu sayfası ve Canvas grafikleri (`grafik.py`); `tests/test_rapor.py` metrik testleri.
- **Benim kararım / doğrulamam:** Genel oranın talep bazında ortalama olmasını (birimler karışmasın), yolda/planlı miktarın karşılanmış sayılmamasını, SKT riskinin yalnızca depoda kalan partiyi saymasını seçtim. Grafiklerde 0–100 sabit ölçek ve durum adını şart koştum. Örnek veriden %21,9 ve Battaniye %30 elle hesaplandı ve testlere yazıldı. İlk ekran görüntüsünde değer yazısı kesiliyor ve eksende "4,5" çıkıyordu; ikisi düzeltildi.
- **Bu kodu açıklayabiliyor muyum? (E/H):** E (satır satır: `sozlu-hazirlik/hafta-12.md`)

### Kayıt 27 — Bildirim kuralları, okundu bilgisi ve zamanlama
- **Tarih:** 28.11.2026
- **Araç:** Claude
- **İstem:** "Kritik stok, son kullanma, uzun bekleyen öncelikli talep, uzun yolda ve sorunlu teslim için bildirim kuralları yaz; role ve depoya göre süz; okundu bilgisini kullanıcıya özel tut; arayüz sayıyı dakikada bir güncellesin."
- **Çıktı:** `BildirimServisi`, `010_bildirim.sql`; frontend üst bant düğmesi ve `BildirimPenceresi`; testler.
- **Benim kararım / doğrulamam:** Bildirimlerin saklanmayıp hesaplanmasını (veriyle çelişmesin), anahtarın seviyeyi içermesini (durum ağırlaşınca yeniden okunmamış), seviyenin yazıyla da gösterilmesini seçtim. Son kullanma bildirimi ilk sürümde depo görevlisinin giremediği Rapor sayfasına gidiyordu; Envanter'e yönlendirildi. Süresi geçmiş tarihli bağış servis tarafından zaten reddedildiği için test, saati ileri alarak yapıldı. 194 backend + 11 arayüz testi geçiyor.
- **Bu kodu açıklayabiliyor muyum? (E/H):** E

## Hafta 13 — Test ve Hata Ayıklama

### Kayıt 28 — Kapsam ölçümü ve sınır/hata senaryosu testleri
- **Tarih:** 29.11.2026
- **Araç:** Claude
- **İstem:** "Test kapsamını dal kapsamıyla ölç. Kapsamı düşük servislerde hiç çalışmayan doğrulama kollarını bul ve onları deneyen sınır/hata senaryosu testleri yaz: kötü sayı ve tarih girişi, üst sınırlar, olmayan kayıtlar, yetki, süresi dolmuş oturum. Mutlu yol dışında bir uçtan uca senaryo ekle (eksik/hasarlı teslim)."
- **Çıktı:** `tests/test_sinir_durumlari.py` (33 test), `.coveragerc`, `pyproject.toml` geliştirici bağımlılığı, `docs/Test-Raporu.md`; başlangıç ve son kapsam çıktıları.
- **Benim kararım / doğrulamam:** Testlerin beklenen değerlerini elle hesapladım (Un 35/40 = %87,5; FIFO: 40 dağıtımda, 10,5 depoda). İlk çalıştırmalarda 8 test kırmızıydı ve hepsi testteki yanlış varsayımdı (örnek veride olmayan "Genç" noktası, `son_kullanma` yerine `son_kullanma_tarihi` sütunu, oturum tablosundaki `son_kullanma > olusturma` kısıtı, bildirim anahtarının biçimi, `BagisIzi` alan adı): kod değil test düzeltildi. Gerçek hatalar ise ayrı çıktı (Kayıt 29). Kapsamı iki sayıyla raporlamaya karar verdim (%93 tüm paket, %96 alt süreçte çalışan demo betikleri hariç); yalnızca yüksek sayıyı yazmak yanıltırdı. 227 backend + 13 arayüz testi geçiyor.
- **Bu kodu açıklayabiliyor muyum? (E/H):** E (sözlü hazırlık: `sozlu-hazirlik/hafta-13.md`)

### Kayıt 29 — Hata ayıklama ve düzeltmeler (H13-1 … H13-5)
- **Tarih:** 29.11.2026
- **Araç:** Claude
- **İstem:** "Sınır testlerinin bulduğu hataları adım adım ayıkla: önce eski sürümde yeniden üret, kök nedeni göster, en küçük düzeltmeyi yap, her hataya regresyon testi koy. Exe'de beklenmeyen bir hata olursa kullanıcı ne görüyor, onu da çöz."
- **Çıktı:** `envanter_servisi._sayi` (H13-1), `bagis_servisi.tarih_cevir` (H13-2), `takip_servisi` bağış izinde sağlam miktar (H13-3), frontend `hata_yakalayici.py` (H13-4), `bildirim_servisi._sayfa` (H13-5); `docs/Hata-Kaydi.md`.
- **Benim kararım / doğrulamam:** H13-1'de ilk tahmin "kg biriminde stoğa NaN yazılıyor" idi ve ilk commit mesajına öyle girdi. `v0.10.0`'ı ayrı bir çalışma kopyasında (`git worktree`) çalıştırınca SQLite'ın NaN'ı NULL saklayıp NOT NULL kısıtıyla reddettiği görüldü; açıklama ayrı bir commit'le düzeltildi. H13-2'yi de eski sürümde yeniden ürettim (`TypeError`). H13-5'i, H12-1 için yalnızca tek örneği değil "her rol, gördüğü her bildirimin sayfasına girebilir" kuralını test etmeyi seçince buldum. Beklenmeyen hatalar için her düğmeye `try/except Exception` koymak yerine tek bir kanca (`report_callback_exception`) seçtim: hata yutulmaz, `hata.log`'a yazılır. Sayımın rezervenin altına inebilmesini (B-1) bilerek düzeltmedim (Hafta 8 kararı: sayım fiziksel gerçeği yazar); davranışını deneyip kaydettim.
- **Bu kodu açıklayabiliyor muyum? (E/H):** E

## Hafta 14 — Dokümantasyon, Arayüz İyileştirme ve Dağıtım Hazırlığı

### Kayıt 30 — Teknik dokümantasyon, Servis API, README ve belge testleri
- **Tarih:** 29.11.2026
- **Araç:** Claude
- **İstem:** "Projeye bir giriş belgesi yaz: okuyucu türüne göre yol, mimari özeti, tüm ayarların tablosu, modüller, veri modeli, dağıtım. Servis API listesini elle değil koddan üret ve güncelliğini test et. README'yi tamamla: hızlı başlangıç, ayarlar, erişilebilirlik, sorun giderme. Kurulum adımlarını temiz bir klasörde GitHub'dan sıfırdan dene; gerçek veriye dokunma."
- **Çıktı:** `docs/Teknik-Dokumantasyon.md`, `backend/api_belgesi.py` → `docs/Servis-API.md`, 43 metoda belge dizesi, `tests/test_belgeler.py`, frontend README bölümleri, temiz kurulum günlüğü.
- **Benim kararım / doğrulamam:** Belge dizelerinden üçü ilk hâliyle yanlıştı (panel özetinin içeriği, talep listesinin "yolda" alanı, dağıtım durum geçişleri); kodla karşılaştırıp düzelttim. Tablo sayısını ("11 + 9") veritabanından saydırdım: 22 çıktı, düzelttim. Belge testi yazarken `.env.example`'daki `AFET_DB_YOLU`'nun hiç okunmadığını buldum (H14-1). Temiz ortam denemesinde frontend kurulumu baştan sona geçti; backend'de kırmızı kalan iki test, o anda henüz yazılmamış CHANGELOG girdisi ve haftalık raporu bekleyen belge testleriydi (beklenen).
- **Bu kodu açıklayabiliyor muyum? (E/H):** E (sözlü hazırlık: `sozlu-hazirlik/hafta-14.md`)

### Kayıt 31 — Kullanılabilirlik, ayar doğrulaması ve exe derleme betiği
- **Tarih:** 29.11.2026
- **Araç:** Claude
- **İstem:** "Envanter aramasını Türkçe karakter ve kategori adıyla çalışır yap. Her iletişim penceresinde Enter/Esc ve ilk alana odak olsun. Yanlış bir ayar uygulamayı düşürmesin. Exe derlemesini depoya al: ayrı sanal ortam, sabit PyInstaller, sürüm bilgisi koddan, derlenen exe'yi doğrula."
- **Çıktı:** `tr_aksansiz`, `arama_eslesir`, `ortak.klavye`, üst bant düzeltmesi; `sayi_ayari`, `secenek_ayari`, `AYAR_UYARILARI`; frontend `dagitim/` (`exe_derle.ps1`, `afet_lojistik_exe.py`, `surum_dosyasi.py`, `README.md`); arama, klavye ve ayar testleri.
- **Benim kararım / doğrulamam:** Aramada kelimelerin hepsinin geçmesini (VE) seçtim ("gida konserve" daraltsın). Yanlış ayarda uygulamayı durdurmak yerine varsayılan + görünür uyarı seçtim. Ayar uyarısını `main.py`'ye eklerken düzenleme betiğindeki `\n` kaçışı gerçek satır sonuna dönüştü ve `main.py` derlenmez oldu; 14 arayüz testi bunu yakalamadı, temiz ortam denemesi yakaladı (H14-3). Düzelttim ve `main.py`'yi derleyen bir test ekledim. Derleme betiğini gerçekten çalıştırdım: 21,2 MB exe üretti, `--kontrol` geçti.
- **Bu kodu açıklayabiliyor muyum? (E/H):** E

## Hafta 15 — Final Entegrasyon ve Savunma Hazırlığı

### Kayıt 32 — Final doğrulama: demo testi, GUI provası, sürüm 1.0.0
- **Tarih:** 29.11.2026
- **Araç:** Claude
- **İstem:** "Savunma demosunu adım adım otomatik teste çevir: ekranda söyleyeceğim her sayıyı denetlesin. Aynı senaryoyu arayüz üzerinden çalıştırıp her adımın ekran görüntüsünü al. Sürümü 1.0.0 yap, etiketli sürümü temiz ortamda dene."
- **Çıktı:** `tests/test_final_senaryo.py`, final ekran görüntüleri (`final-01 … final-11`), sürüm 1.0.0, sürüm tutarlılığı testi.
- **Benim kararım / doğrulamam:** Senaryonun sayılarını (7 bekleyen talep, 5 bildirim, 48,9 / 63,6 km, %21,9 → %32,4, sağlam ulaşan 35, kalan 5) önce çalıştırarak çıkardım, sonra teste yazdım; karşılanma oranını elle de hesapladım: (1 + 0,667 + 0,3 + 0,95) / 9 = %32,4. Sürümü yükseltirken `v0.12.0` etiketinde `pyproject.toml`'ın 0.11.0'da kaldığını gördüm (H15-1), test ekledim. GUI provasında Ana Panel açıklamasının kesildiğini gördüm (H15-2). Hafta 15'te yeni özellik eklemedim, yalnızca düzeltme ve belge.
- **Bu kodu açıklayabiliyor muyum? (E/H):** E (sözlü hazırlık: `sozlu-hazirlik/hafta-15.md`)

### Kayıt 33 — Savunma demosu, sunum ve jüri soruları
- **Tarih:** 29.11.2026
- **Araç:** Claude
- **İstem:** "10 dakikalık savunma demo senaryosu yaz (bir şey ters giderse planıyla). 14 slaytlık sunum hazırla: her slaytta tek mesaj, demo ekran görüntüleriyle. Olası jüri sorularını ve kısa cevaplarını çıkar; teknik belgeye ölçeklendirme ve 'yeniden yapsam' ekle."
- **Çıktı:** `docs/Savunma-Demo-Senaryosu.md`, `docs/sunum/Savunma-Sunumu.html` → PDF, `docs/sunum/Konusma-Notlari.md`, `docs/sozlu-hazirlik/hafta-15.md`, Teknik dokümantasyon §10–11.
- **Benim kararım / doğrulamam:** Sunumu PowerPoint yerine HTML → PDF olarak hazırladık: bu bilgisayarda PowerPoint/LibreOffice yok ve her slaydı ekran görüntüsüyle kontrol edebilmek istedim; PDF her bilgisayarda tam ekran açılır. Her slaydı görüntü olarak inceledim, taşma yok. Jüri sorularının cevaplarını kodla karşılaştırdım (D1–D6 tanımları, parola ayarları). Sunumdaki konuşmayı kendi cümlelerimle yapacağım; notlar yalnızca ipucu.
- **Bu kodu açıklayabiliyor muyum? (E/H):** E

## Final sonrası (v1.0.1)

### Kayıt 34 — Önerilen üç test ve modüllerin sade dille açıklaması
- **Tarih:** 30.11.2026
- **Araç:** Claude
- **İstem:** "Test-Raporu §6'da önerilen üç testi yaz; teknik dokümantasyondaki modül açıklamalarını sözlü anlatıma uygun, sade cümlelerle yeniden yaz (ne yapar, en önemli kuralı neden var, koda nereden bakılır)."
- **Çıktı:** `tests/test_sinir_durumlari.py` → `OnerilenTestler` (3 test), `docs/Teknik-Dokumantasyon.md` §4.1.
- **Benim kararım / doğrulamam:** Ders planı bu iki işi öğrencinin kendisinin yapmasını istiyor; bunları yapay zekâ ile yazdığımı burada açıkça kaydediyorum. Beklenen değerleri elle hesapladım (60 − 35 = 25; 20 gün kalan parti 21 gün sonra "1 gün önce geçti"); üç test ilk çalıştırmada geçti, yani kodda hata bulmadı, var olan davranışı güvenceye aldı. Sade açıklamaları kodla karşılaştırdım (kilit 5 deneme / 5 dakika, rota önbelleği 7 gün, dakikada 30 istek). Sözlü sınavda bu açıklamaları kendi sözlerimle, kodu açarak anlatacağım.
- **Bu kodu açıklayabiliyor muyum? (E/H):** E
