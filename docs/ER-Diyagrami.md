# ER Diyagramı — P16 Afet Yardım Malzemesi Lojistik ve Dağıtım

Görsel sürüm: [er-diyagrami.svg](er-diyagrami.svg). Fiziksel şema (SQL): [001_ilk_sema.sql](../backend/data/migrations/001_ilk_sema.sql), açıklaması: [Veritabani.md](Veritabani.md). Aşağıdaki Mermaid diyagramı GitHub'da otomatik çizilir.

```mermaid
erDiagram
    KATEGORI ||--o{ MALZEME : "sınıflandırır"
    BAGISCI  ||--o{ BAGIS : "yapar"
    DEPO     ||--o{ BAGIS : "teslim alır"
    BAGIS    ||--|{ BAGIS_KALEMI : "içerir"
    MALZEME  ||--o{ BAGIS_KALEMI : "bağışlanır"
    DEPO     ||--o{ STOK : "barındırır"
    MALZEME  ||--o{ STOK : "stoklanır"
    IHTIYAC_NOKTASI ||--o{ IHTIYAC_TALEBI : "talep eder"
    MALZEME  ||--o{ IHTIYAC_TALEBI : "talep edilir"
    DEPO     ||--o{ DAGITIM : "gönderir"
    IHTIYAC_NOKTASI ||--o{ DAGITIM : "teslim alır"
    DAGITIM  ||--|{ DAGITIM_KALEMI : "içerir"
    DEPO     |o--o{ KULLANICI : "görevlisi (Depo rolü)"
    KULLANICI ||--o{ OTURUM : "açar"
    DEPO     ||--o{ STOK_HAREKETI : "hareket görür"
    MALZEME  ||--o{ STOK_HAREKETI : "hareket görür"
    KULLANICI |o--o{ STOK_HAREKETI : "yapar"
    KULLANICI ||--o{ ROL_DEGISIKLIGI : "rolü değişir"
    KULLANICI ||--o{ ROL_DEGISIKLIGI : "değiştirir"
    KULLANICI ||--o{ PAROLA_SIFIRLAMA : "parolası sıfırlanır"
    KULLANICI ||--o{ PAROLA_SIFIRLAMA : "sıfırlar"
    MALZEME  ||--o{ DAGITIM_KALEMI : "dağıtılır"
    IHTIYAC_TALEBI |o--o{ DAGITIM_KALEMI : "karşılanır (Hafta 7)"
    DEPO     ||--o{ ROTA_ONBELLEK : "çıkış noktası (Hafta 9)"
    IHTIYAC_NOKTASI ||--o{ ROTA_ONBELLEK : "varış noktası"
    KULLANICI ||--o{ YAPAY_ZEKA_KAYDI : "öneri ister (Hafta 10)"
    BAGIS |o--o{ STOK_HAREKETI : "giriş kaynağı (Hafta 11)"
    DAGITIM |o--o{ STOK_HAREKETI : "çıkış/iade kaynağı"
    DAGITIM ||--o| TESLIM_ONAYI : "teslim onayı (Hafta 11)"
    TESLIM_ONAYI ||--|{ TESLIM_KALEMI : "kalem kalem"
    KULLANICI ||--o{ BILDIRIM_OKUNDU : "okudu (Hafta 12)"
    DAGITIM_KALEMI ||--o| TESLIM_KALEMI : "teslim edilen"

    KATEGORI {
        int id PK
        string ad UK
    }
    MALZEME {
        int id PK
        int kategori_id FK
        string ad
        string birim
        string aciklama
    }
    DEPO {
        int id PK
        string ad
        string il
        string ilce
        string adres
        float enlem
        float boylam
    }
    BAGISCI {
        int id PK
        string ad
        string tur
        string telefon
        string eposta
    }
    BAGIS {
        int id PK
        int bagisci_id FK
        int depo_id FK
        datetime tarih
        string aciklama
    }
    BAGIS_KALEMI {
        int id PK
        int bagis_id FK
        int malzeme_id FK
        float miktar
        date son_kullanma_tarihi
    }
    STOK {
        int depo_id PK,FK
        int malzeme_id PK,FK
        float miktar
        float kritik_seviye
    }
    IHTIYAC_NOKTASI {
        int id PK
        string ad
        string il
        string ilce
        string adres
        float enlem
        float boylam
        int nufus_tahmini
        int oncelik
    }
    IHTIYAC_TALEBI {
        int id PK
        int ihtiyac_noktasi_id FK
        int malzeme_id FK
        float miktar
        datetime talep_tarihi
        string durum
    }
    DAGITIM {
        int id PK
        int depo_id FK
        int ihtiyac_noktasi_id FK
        datetime planlanan_tarih
        datetime teslim_tarihi
        string durum
        string arac_plaka
    }
    KULLANICI {
        int id PK
        string kullanici_adi UK
        string ad_soyad
        string parola_hash
        string rol
        int depo_id FK
        bool aktif
        int basarisiz_giris
        datetime kilitli_bitis
        datetime olusturma_tarihi
        datetime son_giris
        bool parola_degistirmeli
    }
    PAROLA_SIFIRLAMA {
        int id PK
        int kullanici_id FK
        int sifirlayan_id FK
        datetime tarih
    }
    BILDIRIM_OKUNDU {
        int kullanici_id PK, FK
        string anahtar PK
        datetime tarih
    }
    TESLIM_ONAYI {
        int id PK
        int dagitim_id FK, UK
        string teslim_alan
        datetime teslim_tarihi
        string sonuc
        string aciklama
        int onaylayan_id FK
        datetime kayit_tarihi
    }
    TESLIM_KALEMI {
        int id PK
        int teslim_onayi_id FK
        int dagitim_kalemi_id FK, UK
        float gonderilen
        float teslim_edilen
        float hasarli
    }
    YAPAY_ZEKA_KAYDI {
        int id PK
        datetime tarih
        int kullanici_id FK
        string model
        string istem_surumu
        int talep_sayisi
        string girdi
        string cikti
        string durum
        string aciklama
        int sure_ms
        int giris_token
        int cikis_token
    }
    ROTA_ONBELLEK {
        int depo_id PK, FK
        int ihtiyac_noktasi_id PK, FK
        string koordinatlar
        float mesafe_km
        float sure_dk
        string geometri
        datetime tarih
    }
    STOK_HAREKETI {
        int id PK
        int depo_id FK
        int malzeme_id FK
        string tur
        float degisim
        float onceki_miktar
        float sonraki_miktar
        string aciklama
        int kullanici_id FK
        datetime tarih
        int bagis_id FK
        int dagitim_id FK
    }
    ROL_DEGISIKLIGI {
        int id PK
        int kullanici_id FK
        string eski_rol
        string yeni_rol
        int eski_depo_id FK
        int yeni_depo_id FK
        int degistiren_id FK
        datetime tarih
    }
    OTURUM {
        int id PK
        int kullanici_id FK
        string token_hash UK
        datetime olusturma
        datetime son_kullanma
        datetime cikis_zamani
    }
    DAGITIM_KALEMI {
        int id PK
        int dagitim_id FK
        int malzeme_id FK
        float miktar
        int ihtiyac_talebi_id FK
    }
```

## Varlıklar

| Varlık | Açıklama | Birincil anahtar |
|---|---|---|
| **Kategori** | Malzeme grubu (Gıda, Barınma, Hijyen, Sağlık…) | `id` |
| **Malzeme** | Dağıtılabilen ürün tanımı (birimiyle: adet, koli, kg…) | `id` |
| **Depo** | Bağışların toplandığı ve dağıtımın çıktığı yer | `id` |
| **Bağışçı** | Bağışı yapan kişi/kurum (yalnızca **sentetik** veri) | `id` |
| **Bağış** | Bir bağışçının bir depoya yaptığı tek teslimat (başlık) | `id` |
| **Bağış Kalemi** | Bağışın içindeki malzeme + miktar satırları | `id` |
| **Stok** | Hangi depoda hangi malzemeden ne kadar olduğu | `(depo_id, malzeme_id)` bileşik |
| **İhtiyaç Noktası** | Yardım ulaştırılacak yer (çadır kent, okul…) | `id` |
| **İhtiyaç Talebi** | Bir noktanın bir malzemeye olan ihtiyacı | `id` |
| **Dağıtım (dağıtım kaydı)** | Depo → ihtiyaç noktası sevkiyatı (başlık) | `id` |
| **Dağıtım Kalemi** | Sevkiyattaki malzeme + miktar satırları | `id` |

## İlişkiler

| İlişki | Tür | Nasıl modellendi |
|---|---|---|
| Kategori – Malzeme | 1-N | `malzeme.kategori_id` FK |
| Bağışçı – Bağış | 1-N | `bagis.bagisci_id` FK |
| Depo – Bağış | 1-N | `bagis.depo_id` FK |
| Bağış – Malzeme | **N-N** | `BAGIS_KALEMI` ara tablosu |
| Depo – Malzeme | **N-N** | `STOK` ara tablosu (bileşik PK) |
| İhtiyaç Noktası – Malzeme | **N-N** | `IHTIYAC_TALEBI` ara tablosu |
| Depo – İhtiyaç Noktası | **N-N** | `DAGITIM` (bir depo birçok noktaya, bir nokta birçok depodan) |
| Dağıtım – Malzeme | **N-N** | `DAGITIM_KALEMI` ara tablosu |

1-1 ilişkiye bu projede gerek yok. Örnek: ileride her depoya tek bir sorumlu kullanıcı atanırsa `Depo – DepoSorumlusu` 1-1 olurdu.

## Normalizasyon (1NF – 3NF)

- **1NF:** Her hücrede tek değer var. Bir bağışta birden çok malzeme olabildiği için malzemeler bağış tablosuna sütun olarak (`malzeme1, malzeme2…`) yazılmadı; ayrı `BAGIS_KALEMI` satırları olarak tutuldu.
- **2NF:** Bileşik anahtarlı `STOK` tablosunda `miktar` ve `kritik_seviye` anahtarın tamamına (depo **ve** malzeme) bağlı. Malzeme adı gibi yalnızca `malzeme_id`'ye bağlı bilgi STOK'ta tutulmuyor.
- **3NF:** Geçişli bağımlılık yok. Örneğin malzemenin kategori adı `MALZEME` içinde tekrar yazılmıyor; `kategori_id` üzerinden `KATEGORI` tablosundan geliyor.

## Tasarım kararları

- **Başlık + kalem yapısı** (Bağış/BağışKalemi, Dağıtım/DağıtımKalemi): fatura mantığı; bir teslimatta birden çok malzeme olabilir. Şeffaflık raporunda (Hafta 11-12) "bu bağış hangi dağıtımla nereye gitti" sorusu bu tablolar üzerinden izlenecek.
- **Stok ayrı tablo:** Stok miktarı her seferinde bağış − dağıtım toplamından da hesaplanabilirdi; ama hızlı sorgu ve kritik seviye uyarısı (Hafta 6) için ayrı tutuldu. Tutarlılık, giriş/çıkış işlemlerinin iş katmanında tek yerden yapılmasıyla sağlanacak.
- **Konum (enlem/boylam)** Depo ve İhtiyaç Noktası'nda tutuldu: Hafta 9 harita/rota API'si ve Hafta 10 yapay zekâ rota önerisi için gerekli.
- **Kullanıcı ve Oturum tabloları** Hafta 5'te `002_kullanici.sql` migration'ı ile eklendi (görsel SVG ilk 11 tabloyu gösterir). Depo rolündeki kullanıcı `depo_id` ile bir depoya bağlıdır; bir kullanıcının birden çok oturumu olabilir (1-N). Ayrıntı: [Guvenlik-Notu.md](Guvenlik-Notu.md).
- **Stok Hareketi tablosu** Hafta 6'da `003_stok_hareketi.sql` ile eklendi: stoğu değiştiren her işlemin silinmeyen kaydı (denetim izi). Depo, malzeme ve kullanıcıya 1-N bağlıdır. Ayrıntı: [Envanter.md](Envanter.md).
- **Rol Değişikliği tablosu** `004_rol_degisikligi.sql` ile eklendi: Yönetici'nin yaptığı her rol/depo değişikliğinin silinmeyen kaydı. Kullanıcıya iki ayrı ilişkiyle bağlıdır: rolü değişen (`kullanici_id`) ve değiştiren (`degistiren_id`). Ayrıntı: [Guvenlik-Notu.md](Guvenlik-Notu.md).
- **Bildirim okundu** Hafta 12'de `010_bildirim.sql` ile eklendi: bildirimler saklanmaz, güncel veriden hesaplanır; yalnızca kullanıcının okuduğu bildirim anahtarları tutulur (bileşik birincil anahtar). Ayrıntı: [Rapor-ve-Bildirim.md](Rapor-ve-Bildirim.md).
- **Takip ve teslim onayı** Hafta 11'de `009_takip.sql` ile eklendi: `stok_hareketi`'ne `bagis_id` ve `dagitim_id` (hareketin kaynağı; eski kayıtlar açıklamadan dolduruldu), dağıtım başına tek `teslim_onayi` ve kalem başına `teslim_kalemi` (gönderilen, sağlam, hasarlı; kayıp türetilir). Ayrıntı: [Takip-ve-Seffaflik.md](Takip-ve-Seffaflik.md).
- **Yapay zekâ kaydı** Hafta 10'da `008_yapay_zeka_kaydi.sql` ile eklendi: her öneri isteği için modele giden veri (JSON), ham yanıt, durum (`gecerli` / `gecersiz` / `hata` / `kural`, CHECK), neden ve token sayıları. Yalnızca eklenir (şeffaflık). Ayrıntı: [Yapay-Zeka-Bileseni.md](Yapay-Zeka-Bileseni.md).
- **Rota önbelleği** Hafta 9'da `007_rota_onbellek.sql` ile eklendi: depo → ihtiyaç noktası karayolu rotası (mesafe, süre, rota çizgisi JSON). Birincil anahtar iki kolonlu `(depo_id, ihtiyac_noktasi_id)`: her çift için tek kayıt, yeniden sorulunca güncellenir (UPSERT). Koordinatlar da saklanır; depo ya da nokta taşınırsa kayıt geçersiz sayılır. Ayrıntı: [Rota-API.md](Rota-API.md).
- **Parola sıfırlama** `006_parola_sifirlama.sql` ile eklendi: `kullanici.parola_degistirmeli` (Yönetici sıfırladıysa kullanıcı girişte yeni parola belirler) ve her sıfırlamanın silinmeyen kaydı. Rol değişikliği gibi kullanıcıya iki ilişkiyle bağlı: parolası sıfırlanan (`kullanici_id`) ve sıfırlayan Yönetici (`sifirlayan_id`). Parolanın kendisi bu tabloda da tutulmaz.
- **Dağıtım kalemi → ihtiyaç talebi** bağı Hafta 7'de `005_eslestirme.sql` ile eklendi: her dağıtım kalemi hangi talebi karşıladığını bilir; talebin karşılanan/kalan miktarı ve durumu bundan hesaplanır. Ayrıntı: [Bagis-ve-Eslestirme.md](Bagis-ve-Eslestirme.md).
