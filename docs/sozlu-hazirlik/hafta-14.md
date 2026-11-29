# Hafta 14 Sözlü Sınav Hazırlığı — Dokümantasyon, Arayüz İyileştirme ve Dağıtım Hazırlığı

> Belgeler: [Teknik-Dokumantasyon.md](../Teknik-Dokumantasyon.md) · [Servis-API.md](../Servis-API.md) · frontend `README.md` ve `dagitim/README.md`.

## Haftanın 5 sorusu

### 1) README'de hangi bölümler olmalı?
Okuyanın sorusuna göre: **Ne bu?** (bir paragraf problem/çözüm) → **Nasıl çalıştırırım?** (gereksinimler, kurulum komutları, test hesapları) → **Nasıl ayarlarım?** (ortam değişkenleri, anahtar yoksa ne olur) → **Bir şey ters giderse?** (sorun giderme tablosu) → **Nerede ne var?** (klasör yapısı, belgeler, test komutu). Bende frontend README'nin başında "Hızlı başlangıç" tablosu var: kullanıcı exe'yi açar, değerlendirici `baslat.bat`'a tıklar, geliştirici elle kurar. Kurulum komutlarını kâğıtta değil **temiz bir klasörde GitHub'dan sıfırdan** denedim.

### 2) Ortam değişkenlerini neden kullanıyorsun?
API anahtarı gibi gizli bilgi **kodla birlikte dolaşmasın** diye: depo herkese açık, anahtar kodda olsaydı herkes görürdü. Aynı kod farklı bilgisayarda farklı anahtarla ya da anahtarsız çalışır. Okuma sırası: ortam değişkeni → depo dışındaki `AfetLojistik\.env` → varsayılan. Bu hafta iki hata buldum: `.env`'deki `AFET_DB_YOLU` hiç okunmuyordu (H14-1), sayı beklenen ayara yanlış değer yazılınca uygulama açılmıyordu (H14-2). Artık bir test `.env.example`'daki her ayarın gerçekten okunduğunu ve depoda anahtar deseni olmadığını denetliyor.

### 3) Projeni başka biri nasıl çalıştırır?
Üç yol: (1) **Exe:** `AfetLojistik.exe`'ye çift tıklar, Python gerekmez; `--demo` temiz demo verisi. (2) **Kaynaktan:** frontend deposunu klonlar, `baslat.bat`'a tıklar: sanal ortam kurulur, backend GitHub'daki **etiketli sürümden** iner, örnek veri ve test hesapları oluşur. (3) **Geliştirici:** iki depo yan yana, `pip install -e`. Temiz ortam denemesinde frontend tarafı baştan sona geçti (15 arayüz testi), backend'de yalnızca o anda bilerek kırmızı olan iki belge testi kaldı (CHANGELOG girdisi ve haftalık rapor henüz yazılmamıştı).

### 4) Hangi kullanılabilirlik iyileştirmesini yaptın?
- **Arama:** "cadir" yazınca "Çadır" bulunmuyordu; artık Türkçe karakter ve büyük/küçük harf gözetmez, kategori adıyla da arar ("gida konserve"). Sonuç yoksa ne yazılacağını söyler, Esc temizler.
- **Klavye:** her pencerede Enter kaydeder, Esc kapatır, imleç ilk alanda; fareye dokunmadan çalışılabilir (erişilebilirlik).
- **Üst bant:** 1040 piksel genişlikte kullanıcı adı ve rol kesiliyordu; başlık kısaldı.
- **Ayar uyarısı** giriş ekranında; beklenmeyen hata mesajı (Hafta 13).

### 5) Dağıtımda karşılaşabileceğin bir sorun nedir?
- **SmartScreen / antivirüs:** exe imzasız, tek dosya PyInstaller exe'si açılışta kendini geçici klasöre açar; bazı antivirüsler şüphelenir. Çözüm: "Yine de çalıştır" ya da kaynaktan derlemek; kalıcı çözüm kod imzalama sertifikası.
- **Yanlış ayar:** `.env`'de bir yazım hatası uygulamayı hiç açmıyordu (H14-2); artık varsayılan + uyarı.
- **Sürüm uyumsuzluğu:** eski exe, yeni sürümün migration uyguladığı veritabanını açarsa yeni sütunları bilmez; her zaman son exe.
- **"Bende çalışıyor":** derleme geliştiricinin bilgisayarına bağlıydı; artık `dagitim\exe_derle.ps1` ayrı sanal ortamda, sabit PyInstaller sürümüyle, etiketli backend'den derliyor ve exe'yi `--kontrol` ile doğruluyor.

## Aşama 1 — Bir belgenin "güncel" kalması: `tests/test_belgeler.py`
1. `test_servis_api_belgesi_kodla_guncel`: `api_belgesi.uret()` çıktısı ile depodaki `Servis-API.md` aynı mı? Bir metodun imzası değişip belge yenilenmezse kırmızı.
2. `test_her_acik_servis_metodu_belgelenmis`: alt çizgisiz her servis metodunun belge dizesi var mı?
3. `test_env_ornegindeki_her_ayar_okunuyor`: `.env.example`'daki anahtarlar = `config.py`'de `ayar()` ile okunanlar (H14-1'i bu bulurdu).
4. `test_belgelerdeki_goreli_baglantilar_var`: README ve `docs/*.md` içindeki her göreli bağlantı var olan bir dosyaya gidiyor mu?
5. `test_depoda_gizli_anahtar_yok`: `git ls-files` → her metin dosyasında Anthropic/ORS anahtar desenleri ve `API_ANAHTARI=<uzun değer>`.

## Aşama 2 — Kararlar
| Karar | Neden | Alternatif |
|---|---|---|
| Servis API belgesi koddan üretilir | Elle yazılan liste kod değişince eskir; test eskidiğini yakalar | Elle yazmak; Sphinx (ek paket, HTML) |
| Teknik dokümantasyon bir "giriş noktası", ayrıntı modül belgelerinde | Okuyucu türüne göre yol; tekrar yok | Tek dev belge |
| Yanlış ayar → varsayılan + görünür uyarı | Uygulama açılsın ama kullanıcı sorunu görsün | Açılışta hata vermek (exe'de görünmez); sessizce varsayılan (sorun gizlenir) |
| Arama: kelimelerin hepsi (VE), malzeme ya da kategori | "gida konserve" daraltır; tek kelime genişler | Tam eşleşme; VEYA (çok sonuç) |
| Exe derleme betiği depoda, ayrı sanal ortam, sabit sürüm | Başkası da aynı exe'yi üretebilsin; uygulamanın `.venv`'i bozulmasın | Geliştiricinin bilgisayarında elle |
| Temiz ortamda GitHub'dan deneme, veri klasörü geçici | "Bende çalışıyor" değil; gerçek veriye dokunmadan | Kendi geliştirme klasöründe denemek |

## Aşama 3 — Satır düzeyi: `config.sayi_ayari`
```python
def sayi_ayari(ad, varsayilan, tam_sayi=False):
    metin = ayar(ad).strip()                                   # 1
    if not metin:
        return varsayilan                                      # 2
    try:
        deger = int(metin) if tam_sayi else float(metin.replace(",", "."))   # 3
    except ValueError:
        deger = None
    if deger is None or not 0 < deger < float("inf"):           # 4
        AYAR_UYARILARI.append(f"{ad}='{metin}' geçerli bir pozitif sayı değil; ...")
        return varsayilan                                      # 5
    return deger
```
1. Ortam değişkeni → `.env` → boş.
2. Ayar verilmemişse sessizce varsayılan (normal durum, uyarı yok).
3. Türkçe virgül kabul ("7,5").
4. `0 < x < inf`: negatif, sıfır, `inf` ve `nan` reddedilir (`nan` her karşılaştırmada `False`; Hafta 13'teki dersin aynısı).
5. Uygulama açılır, uyarı giriş ekranında ve `--kontrol` raporunda görünür.

**Silsen ne olur?** 4'ü silersen `HARITA_ZAMAN_ASIMI_SN=0` ya da `-5` kabul edilir; zaman aşımı 0 ya da eksi olan bir istek ya hemen başarısız olur ya da hiç gönderilemez, yani rota hep tahmine düşer ve nedeni yanıltıcı görünür.

## Teorik kavramlar
- **Teknik dokümantasyon:** okuyucuya göre (kullanıcı, kurucu, geliştirici); kodla güncel kalmalı.
- **Ortam değişkeni / gizli yönetimi:** gizli bilgi kodda değil ortamda; `.env` depo dışında; şablon (`.env.example`) depoda.
- **Dağıtım:** kaynaktan, tek dosya exe, kurulum programı, web; her birinin artısı/eksisi (`dagitim/README.md`).
- **Erişilebilirlik:** klavyeyle kullanım, renk tek başına anlam taşımaz, grafiklerin tablo karşılığı, anlaşılır hata mesajı.

## Sık yapılan hatalar (bende olmamalı)
| Hata | Önlem |
|---|---|
| Eksik/eski README | Temiz ortamda denendi; belge testleri bağlantıları ve ayarları denetliyor |
| Gizli anahtarı depoya koymak | `.env` depo dışında; test her dosyayı anahtar desenine karşı tarıyor |
| Dokümantasyonu son güne bırakmak | Her hafta modül belgesi + sözlü hazırlık; bu hafta yalnızca giriş belgesi ve API başvurusu eklendi |
