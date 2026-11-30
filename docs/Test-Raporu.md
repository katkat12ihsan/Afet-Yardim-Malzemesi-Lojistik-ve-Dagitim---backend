# Test Sonuç Raporu (Hafta 13)

> **`v1.0.1`:** §6'daki üç önerilen test eklendi → backend **248** test.
>
> **Final (`v1.0.0`) güncellemesi:** backend **245** test (Hafta 14: belge ve ayar testleri 11, arama 7; Hafta 15: final senaryo 1, sürüm tutarlılığı 1), frontend **15** arayüz testi; hepsi geçiyor. Kapsam ölçümü Hafta 13'teki gibidir (%96 / %93). Hafta 14–15'te bulunan hatalar: [Hata-Kaydi.md](Hata-Kaydi.md) (H14-1…H15-2).

**Sürüm:** `v0.11.0` · **Tarih:** 29.11.2026 · **Ortam:** Windows 11, Python 3.12, SQLite (bellek içi test veritabanı)
**Sonuç:** backend **227 / 227** test geçti, frontend **13 / 13** test geçti. Hata yok, atlanan test yok.
Ham çıktılar: [hafta-13-test-ciktisi.txt](ekran-goruntuleri/hafta-13-test-ciktisi.txt), [hafta-13-arayuz-test-ciktisi.txt](ekran-goruntuleri/hafta-13-arayuz-test-ciktisi.txt), [hafta-13-kapsam-son.txt](ekran-goruntuleri/hafta-13-kapsam-son.txt), başlangıç ölçümü [hafta-13-kapsam-baslangic.txt](ekran-goruntuleri/hafta-13-kapsam-baslangic.txt).

## 1. Nasıl çalıştırılır

```powershell
# backend klasöründe
python -m unittest                         # tüm testler (≈ 9 sn)
python -m unittest tests.test_sinir_durumlari -v
pip install -e ".[gelistirme]"             # yalnızca kapsam ölçümü için: coverage
python -m coverage run -m unittest; python -m coverage report
# frontend klasöründe (gerçek pencereler açılır, geçici veritabanı kullanılır)
.venv\Scripts\python.exe -m unittest
```

Testler gerçek veritabanına (`~/AfetLojistik/afet_lojistik.db`) **dokunmaz**: backend testleri `:memory:`, arayüz testleri geçici klasör kullanır. Harita ve yapay zekâ testleri gerçek servise **gitmez** (sahte yanıt ya da anahtarsız istemci).

## 2. Test piramidi: hangi düzeyde ne var

| Düzey | Dosya(lar) | Sayı | Ne dener |
|---|---|---|---|
| **Birim** | `test_kimlik`, `test_envanter`, `test_bagis_eslestirme`, `test_rota`, `test_oncelik`, `test_takip`, `test_rapor`, `test_veritabani`, `test_iskelet` | 188 | Tek servis, tek iş kuralı (K1–K9, B1–B8, E1–E9, T1–T6, D1–D6, metrikler) |
| **Sınır / hata** (Hafta 13) | `test_sinir_durumlari` | 33 | Geçersiz giriş, sınır değerler, olmayan kayıt, süresi dolmuş/pasif oturum, SQL enjeksiyonu denemesi, her rol × her bildirimin sayfası |
| **Entegrasyon / uçtan uca** | `test_entegrasyon` + `test_sinir_durumlari.KismiTeslimSenaryosu` | 6 + 1 | Bağış → talep → eşleştirme → yola çıkış → teslim → rapor/bildirim/bağış izi; rol değişikliğinin tüm modüllere yansıması; geri alma (rollback); komut satırı |
| **Arayüz (duman)** | frontend `test_arayuz` | 13 | Her rolde her sayfa ve sekme açılır; parola sıfırlama, rota, öneri, teslim, rapor, bildirim; beklenmeyen hata yakalayıcı |

Piramidin tabanı geniş: çoğu test hızlı birim testi; uçtan uca testler az ama bütün zinciri kapsıyor.

## 3. Test kapsamı (coverage, dal kapsamı dahil)

| Ölçüm | Satır | Eksik | Dal | Eksik dal | Kapsam |
|---|---|---|---|---|---|
| Başlangıç (v0.10.0, tüm paket) | 2620 | 193 | 612 | 63 | **%91** |
| Son (v0.11.0, tüm paket) | 2644 | 167 | 622 | 37 | **%93** |
| Son (v0.11.0, `.coveragerc`: komut satırı demo betikleri hariç) | 2549 | 72 | 600 | 37 | **%96** |
| Frontend (arayüz testleriyle) | | | | | **%71** |

`kurulum.py` ve `sorgu_ornekleri.py` `KomutSatiriTesti` tarafından **alt süreçte** çalıştırılır; kapsam aracı alt süreci görmediği için %0 görünür. Bu yüzden `.coveragerc` onları dışarıda tutar ve iki sayıyı da veriyorum (gizlemek yerine).

Servis katmanında değişim (Hafta 13 testleriyle):

| Dosya | Önce | Sonra |
|---|---|---|
| `bagis_servisi.py` | %87 | %95 |
| `eslestirme_servisi.py` | %93 | %97 |
| `envanter_servisi.py` | %91 | %97 |
| `kimlik_servisi.py` | %95 | %99 |

**Kalan boşluklar ve neden bilerek bırakıldı:**
- `entegrasyon/yapay_zeka.py` %90: gerçek SDK istemcisinin oluşturulduğu satırlar (geçerli anahtar ister; testler bilerek sahte istemci kullanır, ücretli servise gitmez) ve "SDK kurulu değil" kolu.
- `database.py` %82: bir migration betiği SQL hatası verirse geri alma (rollback) kolu; bunu denemek için bozuk bir migration dosyası üretmek gerekir, gerçek kullanımda olmayan bir durum.
- Frontend %71: hata iletişim kutularının bazı kolları. Servis tarafında aynı kurallar zaten test ediliyor; arayüz testi "sayfa açılıyor, akış çalışıyor"u doğrular.

**Neden %100 hedeflenmez?** Kapsam "bu satır en az bir kez çalıştı" demektir, "doğru çalışıyor" demek değildir. Son %5'i kapatmak için yazılan testler çoğunlukla yapay (ör. diski bozmak) ve bakım yükü getirir. Hedef: **kritik iş kuralları ve hata yolları** %100'e yakın, geri kalan makul düzeyde.

## 4. Hangi senaryoları test ettim, neden

| Alan | Senaryo | Neden |
|---|---|---|
| Sayı girişi | `nan`, `inf`, `1e3`, `1_000`, `12,`, `+5`, `on iki`, `True`, `None` → hepsi reddedilir; `" 12,5 "` ve `0.25` kabul | Kullanıcı kutuya her şeyi yazabilir; **H13-1** buradan çıktı |
| Sınır değer | Tam 100.000 kabul, 100.000,001 red; `0,0004` → 0'a yuvarlanır → red | "Sınırın kendisi" ve "bir fazlası" en sık hata yeri |
| Tarih | 4 biçim kabul; `31.02.2027`, `30-06-2027`, `yarın` red; son kullanma **bugün** kabul, **dün** red; `datetime` nesnesi kabul | **H13-2** buradan çıktı |
| Bağış | 50 kalem kabul / 51 red; geçersiz telefon/e-posta/tür; "İlkay Işık" = "ilkay  ışık" (Türkçe büyük-küçük harf + fazla boşluk); hatalı ikinci kalemde birinci de yazılmaz | Veri tekrarı ve yarım kayıt önlenmeli (B3, B6, B8) |
| Eşleştirme | Olmayan talep/nokta/dağıtım; iki kez iptal; aynı depo iki kez; boş atama; talepten fazla; iptal edilmiş talebe eşleştirme; hiçbirinde dağıtım oluşmaz | Hatalı istek "yarım dağıtım" bırakmamalı (E1–E9) |
| Kimlik | Boş/uydurma token; süresi dolmuş oturum; hesabı pasifleştirilen kullanıcının açık oturumu; iki kez çıkış; kullanıcı adı sınırları; `' OR '1'='1` | Güvenlik: oturum ve parametreli sorgular |
| Uçtan uca | Kesirli (kg) bağış → talep → eşleştirme → yola çıkış → **eksik/hasarlı** teslim → rapor (%87,5), sorunlu teslim bildirimi, bağış izi (FIFO), tek onay kuralı | Mutlu yol Hafta 8'de vardı; **sorunlu yol** yoktu. **H13-3** buradan çıktı |
| Bildirim | Her rol, gördüğü her bildirimin "İlgili Sayfa"sına girebilmeli (saat 400 gün ileri: SKT, bekleyen, yolda, kritik stok) | H12-1'in genel hâli; **H13-5** buradan çıktı |
| Arayüz | Düğme komutunda beklenmeyen hata → mesaj + `hata.log` | **H13-4**: exe'de konsol yok |

## 5. Bulunan ve düzeltilen hatalar

Ayrıntı ve adım adım ayıklama: [Hata-Kaydi.md](Hata-Kaydi.md).

| No | Hata | Bulan test | Durum |
|---|---|---|---|
| H13-1 | Miktar kutusuna `nan` yazınca uygulama çöküyor; `1e3` / `1_000` sessizce 1000 sayılıyor | `test_H13_1_nan_inf_ve_bilimsel_gosterim_reddedilir` | Düzeltildi |
| H13-2 | Son kullanma tarihi `datetime` olarak verilince `TypeError` | `test_H13_2_son_kullanma_datetime_olarak_da_kabul_edilir` | Düzeltildi |
| H13-3 | Bağış izinde eksik/hasarlı teslimde "ulaşan" = gönderilenin tamamı (40 yerine 35 olmalı) | `test_hasarli_teslim_rapora_bildirime_ve_bagis_izine_yansir` | Düzeltildi |
| H13-4 | Beklenmeyen hata exe'de hiçbir iz bırakmadan kayboluyor | frontend `test_beklenmeyen_hata_mesaj_gosterir_ve_hata_log_yazar` | Düzeltildi |
| H13-5 | Kritik stok bildirimi Kurum'u giremediği Envanter sayfasına götürüyor | `test_her_rol_bildiriminin_sayfasina_girebilir` | Düzeltildi |

Her düzeltmenin testi **regresyon testi** olarak kalıcı: hata geri gelirse test kırılır.

Ekran görüntüleri: [bağış izinde sağlam ulaşan (H13-3)](ekran-goruntuleri/hafta-13-bagis-izi-saglam.png) · ["nan" girişi (H13-1)](ekran-goruntuleri/hafta-13-envanter-nan.png).

## 6. Önerilen üç test (v1.0.1'de eklendi)

Ders planı "birkaç anlamlı testi kendisi yazmak" istiyor. Aşağıdaki üç senaryo `tests/test_sinir_durumlari.py` → `OnerilenTestler` sınıfında; beklenen değerler önce elle hesaplandı ve her testin açıklamasında yazılı. Testler Claude ile yazıldı (AI günlüğü Kayıt 34); sözlü sınavda her birini satır satır anlatabilmek için okuyup çalıştırdım:
1. **Sayım rezervenin altına** (`test_sayim_rezervenin_altina_inebilir_ama_dagitim_yola_cikamaz`): 50 kg stok, 30 kg planlı dağıtım; sayımda 20 bulunursa sayım kabul edilir, dağıtım yola çıkarken "Yetersiz stok" verir, stok 20 ve dağıtım "Planlandı" kalır (Bilinen B-1).
2. **Kısmi teslimde kalan talebe döner** (`test_kismi_teslimde_kalan_talebe_doner_ve_fazlasi_eslestirilemez`): 60 talep, 40 gönder, 35 sağlam → karşılanan 35, kalan 25; ikinci eşleştirmede 26 reddedilir, 25 kabul edilir ve talep kapanır.
3. **Son kullanma geçince bildirim yeniden okunmamış** (`test_son_kullanma_gecince_okunmus_bildirim_yeniden_okunmamis_olur`): son kullanması 20 gün sonra olan parti okundu işaretlenir; saat 21 gün ileri alınınca aynı parti "1 gün önce geçti" (Kritik) olarak yeni anahtarla, okunmamış görünür.

Üçü de ilk çalıştırmada geçti: kodda hata bulmadılar, var olan davranışı (B-1, eksik teslimin talebe dönmesi, seviyeli bildirim anahtarı) kalıcı olarak güvenceye aldılar.

## 7. Bilinen hatalar / kısıtlar (düzeltilmedi, kayıtlı)

[Hata-Kaydi.md § Bilinen](Hata-Kaydi.md#bilinen-hatalar-ve-kısıtlar) bölümünde: sayım rezervenin altına inebilir (B-1), envanter araması aksan duyarlı (B-2, Hafta 14'te), canlı harita/yapay zekâ servisleri gerçek anahtarla denenmedi (B-3), tek kullanıcılı SQLite (B-4), frontend kapsamı %71 (B-5).
