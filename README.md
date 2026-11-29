# P16 · Afet Yardım Malzemesi Lojistik ve Dağıtım — **Backend**

Bağış malzemelerinin envanterini yönetip ihtiyaç noktalarına dağıtımı planlayan **Python masaüstü uygulaması**nın backend'i: varlık, iş ve veri erişim katmanları, veritabanı şeması, kimlik doğrulama ve testler.

| Depo | İçerik |
|---|---|
| **Backend (bu depo)** | `backend/` paketi, `tests/`, proje dokümantasyonu (`docs/`) |
| [Frontend](https://github.com/katkat12ihsan/Afet-Yardim-Malzemesi-Lojistik-ve-Dagitim---frontend) | Tkinter masaüstü arayüzü (`frontend/`, `main.py`) |

Proje dokümantasyonu (haftalık raporlar, formlar, AI günlüğü) bu depodadır.

> Bilgisayar Uygulamaları I — Proje Tabanlı Öğrenme dersi projesi
> Durum: **FİNAL SÜRÜM [`v1.0.0`](https://github.com/katkat12ihsan/Afet-Yardim-Malzemesi-Lojistik-ve-Dagitim---backend/tree/v1.0.0)** · tüm modüller hazır ve uçtan uca doğrulandı · [Teknik dokümantasyon](docs/Teknik-Dokumantasyon.md) · [Savunma demosu](docs/Savunma-Demo-Senaryosu.md) · [Sunum](docs/sunum/Savunma-Sunumu.pdf) · [Test raporu](docs/Test-Raporu.md) · [Değişiklik günlüğü](CHANGELOG.md)

## Problem ve amaç

Bağış malzemeleri envanteri ve dağıtımı düzensiz olduğunda israf ve eksik dağıtım oluşuyor. Bu proje; malzeme envanterini yöneten, bağışları kaydeden, ihtiyaç noktalarının talepleriyle stoğu eşleştiren ve dağıtımı planlayan bir sistem kurmayı amaçlar. Hedef kullanıcılar yardım kuruluşları ve depolardır.

## Modüller ve takvim

| Modül | Hafta |
|---|---|
| Kurulum, mimari, ER diyagramı | 3 ✅ |
| Veritabanı ve veri erişim katmanı | 4 ✅ |
| Kullanıcı yönetimi ve kimlik doğrulama | 5 ✅ |
| Envanter yönetimi | 6 ✅ |
| Bağış girişi ve ihtiyaç eşleştirme | 7 ✅ |
| **Vize: ara sürüm `v0.6.0`, uçtan uca entegrasyon** | 8 ✅ |
| Harita / rota API entegrasyonu | 9 ✅ |
| Yapay zekâ: dağıtım önceliği ve rota önerisi | 10 ✅ |
| Takip ve şeffaflık modülü | 11 ✅ |
| Dağıtım raporu ve bildirimler | 12 ✅ |
| Test, dokümantasyon, dağıtım hazırlığı | 13–15 ✅ |

## Teknolojiler

- Python 3.12
- Tkinter / ttk — masaüstü arayüz ([frontend deposu](https://github.com/katkat12ihsan/Afet-Yardim-Malzemesi-Lojistik-ve-Dagitim---frontend))
- SQLite (`sqlite3`) — ilişkisel veritabanı (Python ile birlikte gelir)
- unittest — birim testleri

## Kurulum

Backend kurulabilir bir Python paketidir (`pyproject.toml`); tek dış bağımlılığı yapay zekâ için resmi Anthropic SDK'dır (`anthropic`, pip ile otomatik kurulur).

```bash
git clone https://github.com/katkat12ihsan/Afet-Yardim-Malzemesi-Lojistik-ve-Dagitim---backend.git
cd Afet-Yardim-Malzemesi-Lojistik-ve-Dagitim---backend
python -m venv .venv
.venv\Scripts\activate
pip install -e .
python -m backend.data.kurulum --ornek-veri
```

Uygulamanın arayüzü için [frontend deposunun](https://github.com/katkat12ihsan/Afet-Yardim-Malzemesi-Lojistik-ve-Dagitim---frontend) kurulum adımlarını izleyin; frontend bu paketi `requirements.txt` üzerinden GitHub'dan kurar.

Veritabanı varsayılan olarak ev klasöründe, `C:\Users\<kullanıcı>\AfetLojistik\afet_lojistik.db` dosyasındadır (Linux/macOS: `~/AfetLojistik`). Böylece backend ve frontend, hangi klasörden çalıştırılırsa çalıştırılsın aynı veritabanını kullanır; yol `AFET_DB_YOLU` ortam değişkeniyle değiştirilebilir. (AppData bilerek kullanılmaz: Windows, paket olarak kurulmuş uygulamaların içinden çalışan programların AppData'ya yazdıklarını başka bir klasöre yönlendirir ve aynı bilgisayarda iki ayrı veritabanı oluşur.)

Uygulama açılışında giriş ekranı gelir. `--ornek-veri` her rolden bir test kullanıcısı ekler: `yonetici`, `kurum1`, `depo1` (parolalar `backend/data/ornek_veri.py` → `KULLANICILAR`; yalnızca yerel demo içindir). Hiç kullanıcı yoksa kayıt ekranından ilk Yönetici hesabı açılabilir.

| Rol | Erişebildiği modüller |
|---|---|
| Yönetici | Tümü + Kullanıcılar |
| Kurum | Panel, İhtiyaç, Dağıtım, YZ Önerisi, Takip, Rapor |
| Depo | Panel, Envanter, Bağış, Takip |

Veritabanı demosu (sorgular + kısıt denemeleri, kalıcı değişiklik yapmaz):

```bash
python -m backend.data.sorgu_ornekleri
```

Testler (245 test: birim + uçtan uca entegrasyon + regresyon + harita API + yapay zekâ; internet ve API anahtarı gerekmez):

```bash
python -m unittest
pip install -e ".[gelistirme]"                     # yalnızca kapsam ölçümü için
python -m coverage run -m unittest; python -m coverage report
```

Sonuçlar, kapsam ve bilinen hatalar: [Test raporu](docs/Test-Raporu.md) · [Hata kaydı](docs/Hata-Kaydi.md).

Belirli bir sürümün kodu: `git checkout v0.6.0` (vize ara sürümü). Sürümler ve değişiklikler: [CHANGELOG.md](CHANGELOG.md).

Gizli bilgiler (API anahtarları) koda yazılmaz; `tests/test_belgeler.py` depodaki her dosyayı anahtar desenlerine karşı tarar. Tüm ayarlar ve varsayılanları: [Teknik dokümantasyon › Ayarlar](docs/Teknik-Dokumantasyon.md#3-ayarlar-ve-ortam-değişkenleri). Harita API anahtarı (OpenRouteService, ücretsiz) **ortam değişkeni** olarak ya da depo dışındaki `C:\Users\<kullanıcı>\AfetLojistik\.env` dosyasında verilir (şablon: `.env.example`):

```bat
setx HARITA_API_ANAHTARI "anahtariniz"
```

Anahtar yoksa uygulama yine çalışır; mesafeler kuş uçuşu tahmin olarak gösterilir. Yapay zekâ önerisi için Anthropic API anahtarı aynı yolla `LLM_API_ANAHTARI` (ya da `ANTHROPIC_API_KEY`) olarak verilir; yoksa kural tabanlı öncelik sıralaması kullanılır. `.env` dosyası depoya yüklenmez.

## Dokümantasyon

**Başlangıç noktası: [Teknik dokümantasyon](docs/Teknik-Dokumantasyon.md)** (mimari, modüller, ayarlar, dağıtım) · [Servis API başvurusu](docs/Servis-API.md) (koddan üretilir: `python -m backend.api_belgesi`)

- [ER diyagramı](docs/ER-Diyagrami.md) ([görsel](docs/er-diyagrami.svg))
- [Mimari şema](docs/Mimari.md) ([görsel](docs/mimari-sema.svg))
- [Veritabanı tasarımı: migration, kısıtlar, indeksler](docs/Veritabani.md)
- [Güvenlik notu: parola, oturum, rol tabanlı erişim, rol düzenleme](docs/Guvenlik-Notu.md)
- [Envanter Yönetimi: veri modeli, iş kuralları K1–K9, akış](docs/Envanter.md)
- [Bağış Girişi ve İhtiyaç Eşleştirme: B1–B8, E1–E9, fazla/eksik, dağıtım durumu](docs/Bagis-ve-Eslestirme.md)
- [Rota / Dağıtım Planı: harita/rota API, hata yönetimi, hız sınırı, önbellek, anahtar saklama](docs/Rota-API.md)
- [Yapay Zekâ Bileşeni: öncelik verisi, istem (v1), çıktı doğrulama D1–D6, kural tabanlı yedek, şeffaflık](docs/Yapay-Zeka-Bileseni.md)
- [Takip ve Şeffaflık: takip kaydı, teslim onayı T1–T6, bağış izi (FIFO), şeffaflık özeti](docs/Takip-ve-Seffaflik.md)
- [Dağıtım Raporu ve Bildirimler: metrikler, toplulaştırma kararları, grafikler, israf, bildirim kuralları](docs/Rapor-ve-Bildirim.md)
- [Test sonuç raporu: test piramidi, kapsam, senaryolar](docs/Test-Raporu.md) · [Hata kaydı: düzeltilen ve bilinen hatalar, adım adım ayıklama](docs/Hata-Kaydi.md)
- [Vize demo senaryosu (7 dakika)](docs/Demo-Senaryosu.md) · [Değişiklik günlüğü](CHANGELOG.md)
- **Final:** [Savunma demo senaryosu (10 dakika)](docs/Savunma-Demo-Senaryosu.md) · [Sunum (PDF)](docs/sunum/Savunma-Sunumu.pdf) · [Konuşma notları](docs/sunum/Konusma-Notlari.md)
- [Sözlü sınav hazırlıkları](docs/sozlu-hazirlik/)
- [Haftalık raporlar](docs/haftalik-raporlar/): her hafta için ilerleme raporu ve AI kullanım günlüğü, [Word](docs/haftalik-raporlar/word/) ve [PDF](docs/haftalik-raporlar/pdf/) olarak
- [Yapay zekâ kullanım günlüğü](docs/ai-kullanim-gunlugu.md) (tüm haftalar; haftalık Word/PDF sürümleri raporların yanında)
- Formlar: [öz değerlendirme](docs/formlar/oz-degerlendirme.md) · [risk analizi](docs/formlar/risk-analizi.md) · [proje takvimi](docs/formlar/proje-takvimi.md) · [proje izleme](docs/formlar/proje-izleme-formu.md) · [haftalık kontrol listesi](docs/formlar/haftalik-kontrol-listesi.md) · [GitHub kontrol listesi](docs/formlar/github-kontrol-listesi.md)

## Klasör yapısı

```
pyproject.toml           paket tanımı (pip install), sürüm 1.0.0; bağımlılık: anthropic
CHANGELOG.md             sürümler ve değişiklikler
backend/                 arayüzden bağımsız çekirdek
  config.py              ayarlar (ortam değişkeni > ~/AfetLojistik/.env > varsayılan)
  guvenlik.py            parola hash (PBKDF2), token
  models/                varlık katmanı (ER -> dataclass)
  entegrasyon/           harici servisler (H9: OpenRouteService rota istemcisi, H10: Claude istemcisi)
  services/              iş katmanı (kimlik, yetki, envanter, bağış, eşleştirme, rota, öncelik/yapay zekâ, takip, rapor, bildirim, özet, modül planı)
  data/                  veri erişim katmanı (SQLite)
    migrations/          numaralı şema dosyaları (001 ilk şema, 002 kullanıcı, 003 stok hareketi, 004 rol değişikliği, 005 eşleştirme, 006 parola sıfırlama, 007 rota önbelleği, 008 yapay zekâ kayıtları, 009 takip ve teslim onayı, 010 bildirim okundu)
    repositories/        CRUD sınıfları
tests/                   birim + entegrasyon testleri (245 test)
docs/                    ER, mimari, raporlar, formlar, AI günlüğü, ekran görüntüleri
```

**Kural:** Frontend yalnızca `backend.services` ve `backend.models` kullanır; backend frontend'i hiç tanımaz. Bu yüzden backend ayrı bir depoda durabilir ve testleri pencere açmadan çalışır.

## Veri gizliliği

Projede yalnızca **sentetik/anonim** veri kullanılır; gerçek kişisel veri (KVKK) girilmez.
