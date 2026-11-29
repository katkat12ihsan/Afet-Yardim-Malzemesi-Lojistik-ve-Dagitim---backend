# Mimari Şema — P16 Afet Yardım Malzemesi Lojistik ve Dağıtım

**Uygulama türü:** Python masaüstü uygulaması
**Teknoloji yığını:** Python 3.12 · Tkinter/ttk (arayüz) · SQLite (`sqlite3`, veritabanı) · unittest (test)

## Katmanlı mimari (3 katman + ortak varlık katmanı)

```mermaid
flowchart TB
    K([Kullanıcı: depo / yardım kuruluşu görevlisi])
    subgraph UI["Sunum Katmanı — frontend"]
        AP[AnaPencere: menü + sayfalar<br/>Tkinter / ttk]
    end
    subgraph BL["İş Katmanı — backend/services"]
        S1[Envanter / Bağış / İhtiyaç eşleştirme<br/>Dağıtım planı / Rapor servisleri]
    end
    subgraph INT["Entegrasyon — backend/entegrasyon"]
        H1[harita_api.py: OpenRouteService<br/>REST, zaman aşımı, hata türleri]
        H2[yapay_zeka.py: Claude<br/>anthropic SDK, JSON şeması, hata türleri]
    end
    subgraph DAL["Veri Erişim Katmanı — backend/data"]
        D1[database.py: bağlantı<br/>repository sınıfları: CRUD]
    end
    DB[(SQLite<br/>afet_lojistik.db)]
    M[[Varlık Katmanı — backend/models<br/>Malzeme, Bağış, Depo, İhtiyaçNoktası, Dağıtım ...]]
    EXT[/Harici servisler: Harita-Rota API · Claude API/]

    K --> AP --> S1 --> D1 --> DB
    S1 --> H1 -- HTTPS --> EXT
    S1 --> H2 -- HTTPS --> EXT
    AP -.- M
    S1 -.- M
    D1 -.- M
```

Görsel sürüm: [mimari-sema.svg](mimari-sema.svg)

## Katmanların görevleri

| Katman | Klasör | Görev | Yapmaması gereken |
|---|---|---|---|
| Sunum | `frontend` | Pencereler, formlar, tablolar; kullanıcı girdisini alıp iş katmanına iletmek | SQL yazmak, iş kuralı uygulamak |
| İş | `backend/services` | Doğrulama, stok yeterli mi?, ihtiyaç–stok eşleştirme, öncelik/rota önerisi | Tkinter'a bağımlı olmak |
| Veri erişim | `backend/data` | Veritabanı bağlantısı, CRUD sorguları | İş kararı vermek |
| Varlık | `backend/models` | ER diyagramındaki tabloların Python karşılığı (dataclass) | Başka katmana bağımlı olmak |
| Entegrasyon (H9) | `backend/entegrasyon` | Dış servisle konuşmak: istek, yanıtı ayrıştırma, hataları tek türe çevirme | İş kararı vermek (rota alınamazsa ne yapılacağı serviste), veritabanına yazmak |

**Frontend / backend ayrımı:** Sunum katmanı `frontend/` klasöründe; iş, veri erişim ve varlık katmanları `backend/` klasöründe. Frontend yalnızca backend'in servislerini çağırır, backend frontend'i hiç tanımaz.

**Bağımlılık yönü tek yönlüdür:** Sunum → İş → Veri. Alt katman üst katmanı tanımaz. Bu sayede ör. arayüz Tkinter'dan başka bir kütüphaneye geçse iş ve veri katmanı değişmez; iş kuralları arayüz açılmadan `unittest` ile test edilebilir.

## Depo ve klasör yapısı

Proje iki ayrı GitHub deposundan oluşur. Ayrım, katmanların bağımlılık yönüyle aynıdır: frontend backend'e bağımlıdır, backend frontend'i tanımaz.

| Depo | İçerik | Bağımlılık |
|---|---|---|
| [Backend](https://github.com/katkat12ihsan/Afet-Yardim-Malzemesi-Lojistik-ve-Dagitim---backend) | Varlık, iş ve veri erişim katmanları; şema; testler; dokümantasyon | Yalnızca Python standart kütüphanesi |
| [Frontend](https://github.com/katkat12ihsan/Afet-Yardim-Malzemesi-Lojistik-ve-Dagitim---frontend) | Tkinter arayüzü ve başlangıç noktası | Backend paketi (`requirements.txt` → GitHub) |

```
Afet-Yardim-Malzemesi-Lojistik-ve-Dagitim---backend/
├── pyproject.toml           # Paket tanımı: frontend bunu pip ile kurar
├── backend/                 # BACKEND: arayüzden bağımsız çekirdek
│   ├── config.py            # Ayarlar; gizli anahtarlar ortam değişkeninden
│   ├── guvenlik.py          # Parola hash, token
│   ├── models/entities.py   # Varlık katmanı (ER → dataclass)
│   ├── entegrasyon/         # Harici servisler (H9: harita/rota API)
│   ├── services/            # İş katmanı
│   └── data/                # Veri erişim katmanı (SQLite, migration'lar, repository'ler)
├── tests/                   # Birim testleri (unittest)
└── docs/                    # ER, mimari, haftalık raporlar, formlar, AI günlüğü

Afet-Yardim-Malzemesi-Lojistik-ve-Dagitim---frontend/
├── main.py                  # Başlangıç noktası (python main.py)
├── frontend/                # FRONTEND: masaüstü arayüz
│   ├── giris_penceresi.py   # Giriş / kayıt
│   ├── main_window.py       # Ana pencere, rol bazlı menü (Tkinter)
│   └── *_sayfasi.py         # Envanter, Bağış, İhtiyaç/Dağıtım, Kullanıcılar sayfaları
├── demo.bat                 # Vize demosu: ayrı demo veritabanı, temiz örnek veri
└── requirements.txt         # afet-lojistik-backend @ git+...backend.git@v0.7.0
```

> Hafta 3–5 boyunca proje tek depoda geliştirildi ([eski tek depo](https://github.com/katkat12ihsan/Afet-Yardim-Malzemesi-Lojistik-ve-Dagitim)); Hafta 6 öncesinde commit geçmişi korunarak iki depoya ayrıldı.

## Neden bu teknolojiler?

- **Python + Tkinter:** Python ile birlikte gelir, ek kurulum gerektirmez; kurumların depo bilgisayarlarında internet olmadan da çalışan bir masaüstü uygulaması hedefleniyor (afet bölgesinde bağlantı kesintisi gerçek bir risk).
- **SQLite:** Sunucu kurulumu gerektirmeyen, tek dosyalık, ilişkisel (yabancı anahtar ve transaction destekli) veritabanı. Tek depo/kurum ölçeği için yeterli; ileride PostgreSQL'e geçilirse yalnızca veri erişim katmanı değişir.
- **Katmanlı mimari:** Modüller (envanter, bağış, eşleştirme, dağıtım, takip, rapor) haftalık olarak eklenecek; her modül aynı üç katmanı izlediği için kod düzenli ve açıklanabilir kalır.

## Modüller ve veri akışı (Hafta 8 · ara sürüm `v0.6.0`)

Vize haftasında modüller uçtan uca birleştirildi. Her modül kendi servis sınıfıdır ve başka bir modülün verisine **SQL ile değil, o modülün servis metodu ile** erişir. Tablolar paylaşılır ama bir tabloyu yalnızca sahibi olan modül değiştirir.

| Modül (hafta) | Servis | Sahip olduğu (yazdığı) veri | Okuduğu veri / kullandığı modül |
|---|---|---|---|
| Kimlik ve yetki (5) | `KimlikServisi`, `yetki.py` | kullanici, oturum, rol_degisikligi | — (diğer tüm servisler buna sorar) |
| Envanter (6) | `EnvanterServisi` | malzeme, kategori, **stok, stok_hareketi** | Kimlik (oturum, rol, depo sahipliği); dağıtım kalemleri (rezerve, K9) |
| Bağış (7) | `BagisServisi` | bagisci, bagis, bagis_kalemi | Envanter (`stok_hareketi_uygula`, `miktari_dogrula`, `depo_sahipligi`) |
| Eşleştirme ve dağıtım (7) | `EslestirmeServisi` | ihtiyac_talebi, dagitim, dagitim_kalemi | Envanter (stok, çıkış/iade yolu); depo ve ihtiyaç noktası koordinatları |
| Rota (9) | `RotaServisi` | rota_onbellek | Dağıtım, depo ve nokta koordinatları; **harita servisi** (`OrsIstemcisi`) |
| Yapay zekâ önerisi (10) | `OncelikServisi` | yapay_zeka_kaydi | Eşleştirme (talepler, öneri, planlama), Rota (`depo_nokta_rotasi`), **Claude** (`ClaudeIstemcisi`) |
| Takip (11) | `TakipServisi` | teslim_onayi, teslim_kalemi | Stok hareketlerinin kaynağı (`bagis_id`, `dagitim_id`), dağıtım ve talepler; `EslestirmeServisi.teslimi_isle` |
| Rapor ve bildirim (12) | `RaporServisi`, `BildirimServisi` | bildirim_okundu | Talepler, dağıtım ve teslim kalemleri, stok, bağış partileri (FIFO, `depoda_kalan_bagis_kalemleri`); yalnızca okur |
| Belgeler ve dağıtım (14) | `api_belgesi.py`, frontend `dagitim/` | — | Servis sınıflarını okuyup `Servis-API.md` üretir; exe derlemesi etiketli backend'i kurar |
| Panel (3–8) | `OzetServisi`, `modul_servisi` | — (yalnızca okur) | talep durumları, kritik stok, modül durumu |

```mermaid
flowchart LR
    U([Kullanıcı]) -->|giriş| K[Kimlik / yetki<br/>H5]
    K -. oturum + rol .-> E & B & S & P
    B[Bağış<br/>H7] -->|stok_hareketi_uygula + giriş| E[Envanter<br/>H6]
    S[Eşleştirme / Dağıtım<br/>H7] -->|uygun stok = stok − rezerve| E
    S -->|Yolda: çıkış · İptal: iade| E
    E -->|rezerve sorgusu K9 · H8| S
    E --> DB[(SQLite)]
    B --> DB
    S --> DB
    K --> DB
    P[Panel<br/>H3–8] -->|okur| DB
```

**Bir isteğin yolculuğu (örnek: dağıtımı "Yolda" yap):**

1. `ihtiyac_sayfasi.py`: kullanıcı **Yola Çıkar**'a basar → `EslestirmeServisi.dagitim_durumu_degistir(token, id, YOLDA)`.
2. Servis `modul_erisimi(token, "dagitim")` ile oturumu ve rolü doğrular (Kimlik).
3. `with islem(baglanti):` transaction açılır. Durum geçişi kontrol edilir (E7). Her kalem için `EnvanterServisi.stok_hareketi_uygula(..., Çıkış)` çağrılır. Envanter stok eksiye düşmesin kuralını (K1) uygular ve hareket kaydı yazar.
4. Herhangi bir kalemde stok yetmezse istisna fırlar, transaction geri alınır: durum da stok da değişmez (`test_yola_cikista_stok_yetmezse_hicbir_sey_degismez`).
5. Başarılıysa talep durumu yeniden hesaplanır; arayüz tabloyu yeniler, panel sayısı değişir.

**Entegrasyon testi yaklaşımı:** Birim testleri bir servisi tek başına dener. `tests/test_entegrasyon.py` ise uygulamanın `main.py`'de kurduğu servis zincirinin aynısını bellek içi veritabanıyla kurar ve senaryoyu baştan sona çalıştırır. Frontend deposundaki `tests/test_arayuz.py` her rolle her sayfayı ve sekmeyi gerçekten açar. Hafta 8'de bulunan iki hata için birer **regresyon testi** yazıldı; hata geri gelirse test kırmızı olur.

## Harici servis entegrasyonu (Hafta 9)

Harita/rota servisi ayrı bir **entegrasyon** katmanında (`backend/entegrasyon/harita_api.py`). İş katmanı HTTP'yi, JSON alan adlarını ve HTTP kodlarını bilmez; yalnızca `ApiRotasi` ya da `HaritaApiHatasi(tur)` görür. Servis değişirse (ör. OpenRouteService yerine başka bir sağlayıcı) yalnızca bu dosya değişir.

```mermaid
flowchart LR
    R[rota_sayfasi.py] -->|dagitim_rotasi| S[RotaServisi]
    S -->|önbellekte var mı?| C[(rota_onbellek)]
    S -->|yoksa| I[OrsIstemcisi]
    I -->|POST + Authorization, 6 sn| ORS[/OpenRouteService/]
    I -. HaritaApiHatasi .-> S
    S -. hata: kuş uçuşu × 1,3 .-> R
```

Ayrıntı: [Rota-API.md](Rota-API.md).

## Yapay zekâ bileşeni (Hafta 10)

`OncelikServisi` üç adımlıdır ve adımlar bilerek ayrıdır: `girdi_hazirla` (veritabanı) → `yapay_zekaya_sor` (yalnızca ağ, ayrı iş parçacığında çalışabilir) → `sonuclandir` (doğrulama, kural tabanlı yedek, kayıt). Böylece arayüz yapay zekâyı beklerken donmaz ve SQLite bağlantısı iş parçacıkları arasında paylaşılmaz. Ayrıntı: [Yapay-Zeka-Bileseni.md](Yapay-Zeka-Bileseni.md).

```mermaid
flowchart LR
    O[oneri_sayfasi.py] -->|ana iş parçacığı| G[girdi_hazirla]
    G --> E[EslestirmeServisi.oneri] & R[RotaServisi.depo_nokta_rotasi]
    O -->|ayrı iş parçacığı| Y[yapay_zekaya_sor] --> C[ClaudeIstemcisi] -->|HTTPS| API[/Claude API/]
    O -->|ana iş parçacığı| S[sonuclandir: D1-D6] --> K[(yapay_zeka_kaydi)]
    S -. geçersiz / hata .-> KT[kural tabanlı sıra]
```

## Takip zinciri (Hafta 11)

```mermaid
flowchart LR
    B[Bağış] -- "Giriş · bagis_id" --> H[(stok_hareketi)]
    D[Dağıtım] -- "Yolda: Çıkış · dagitim_id" --> H
    D -- "teslim onayı (T1-T6)" --> T[teslim_onayi + teslim_kalemi]
    T -- "sağlam teslim" --> TL[Talep durumu]
    H -- "FIFO" --> I[Bağış izi]
```
Ayrıntı: [Takip-ve-Seffaflik.md](Takip-ve-Seffaflik.md).
