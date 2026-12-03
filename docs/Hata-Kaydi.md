# Hata Kaydı: düzeltilen ve bilinen hatalar

Projede bulunan hataların listesi: ne oldu, nasıl bulundu, nasıl düzeltildi, hangi test geri gelmesini engelliyor.
Son güncelleme: Hafta 15, final sürüm (`v1.0.0`). Toplam 15 düzeltilen hata, 6 bilinen kısıt. Test sonuçları için: [Test-Raporu.md](Test-Raporu.md).

## Düzeltilen hatalar

| No | Hafta | Hata | Kök neden | Düzeltme | Regresyon testi |
|---|---|---|---|---|---|
| H6-1 | 6 | "GIDA" ile "Gıda" farklı kategori sayılıyordu | Python'un `lower()`'ı Türkçe I/İ'yi bilmez | `tr_kucuk` ile Türkçe karşılaştırma | `test_envanter.test_ayni_adli_malzeme_ve_kategori_eklenemez` |
| H8-1 (K9) | 8 | Planlanmış dağıtıma ayrılan stok Envanter'den çıkarılabiliyordu, sonra dağıtım "yetersiz stok" ile yola çıkamıyordu | Envanter rezerveyi bilmiyordu (modül sınırı) | `stok_cikisi` serbest stoğu (stok − rezerve) denetler | `test_entegrasyon.test_hata1_rezerve_stok_envanterden_cikarilamaz` |
| H8-2 (K7) | 8 | Talepte/bağışta geçen malzemenin birimi değiştirilebiliyordu (eski miktarların anlamı bozuluyordu) | "Kullanımda mı?" yalnızca stok ve hareketlere bakıyordu | Bağış, talep, dağıtım kalemleri de denetlenir | `test_entegrasyon.test_hata2_talepte_gecen_malzemenin_birimi_degismez` |
| H11-1 | 11 | Yapay zekâ önerisi sayfası açılışta boş görünüyordu (kullanıcı bildirdi) | Sayfa yalnızca "Öneri Al"a basınca dolduruluyordu | Açılışta son öneri ya da kural tabanlı ön izleme | `test_oncelik` ön izleme testleri |
| H12-1 | 12 | Son kullanma bildirimi depo görevlisini giremediği Rapor sayfasına götürüyordu | Bildirim sayfası rol yetkisi düşünülmeden seçilmişti | Envanter sayfasına yönlendirme | `test_sinir_durumlari.test_her_rol_bildiriminin_sayfasina_girebilir` (Hafta 13'te eklendi) |
| H12-2 | 12 | Sayım ekseninde "4,5 talep" ara değeri | Eksen ara çizgisi kesirli hesaplanıyordu | Sayım ekseninde ara değer tam sayıya yuvarlanır | Ekran görüntüsüyle doğrulandı |
| **H13-1** | 13 | Miktar kutusuna `nan` yazınca uygulama çöküyordu; `1e3`, `1_000` sessizce 1000 kabul ediliyordu | `float()` bu metinleri sayı kabul eder | Metin biçimi denetimi + `math.isfinite` | `test_sinir_durumlari.test_H13_1_...` ve frontend `test_envanterde_gecersiz_sayi_mesajla_reddedilir` |
| **H13-2** | 13 | Son kullanma tarihi `datetime` nesnesi olarak verilince `TypeError` | `datetime`, `date`'in alt sınıfı; `isinstance(x, date)` onu da kabul edip olduğu gibi döndürüyordu | Önce `datetime` mı diye bakılır, `.date()`'e çevrilir | `test_sinir_durumlari.test_H13_2_...` |
| **H13-3** | 13 | Bağış izinde eksik/hasarlı teslimde "ulaşan" = gönderilenin tamamı (40 gönderildi, 35 sağlam, ekranda 40) | Hafta 11'de iz yalnızca dağıtım durumuna bakıyordu; teslim kalemindeki sağlam miktarı kullanmıyordu | Her iz parçasına teslim kaleminin sağlam oranı uygulanır (`IzSatiri.saglam`) | `test_sinir_durumlari.test_hasarli_teslim_rapora_bildirime_ve_bagis_izine_yansir` |
| **H13-4** | 13 | Düğme komutunda beklenmeyen bir hata olursa exe'de hiçbir şey olmuyordu (mesaj yok, iz yok) | Tkinter hatayı konsola yazar; pencereli exe'de konsol yok | `report_callback_exception`: anlaşılır mesaj + `~/AfetLojistik/hata.log` | frontend `test_beklenmeyen_hata_mesaj_gosterir_ve_hata_log_yazar` |
| **H13-5** | 13 | Kurum kritik stok bildirimini görüyor ama "İlgili Sayfaya Git" onu giremediği Envanter'e götürüp "erişim engellendi" açıyordu | H12-1'in aynı türden ikinci örneği: sayfa rol düşünülmeden sabit yazılmış | Sayfa role göre uyarlanır: Envanter → İhtiyaç (Stok–Talep Dengesi), o da yoksa Panel | `test_her_rol_bildiriminin_sayfasina_girebilir` (her rol × her bildirim) |

| **H14-1** | 14 | `.env` dosyasındaki `AFET_DB_YOLU` yok sayılıyordu, oysa `.env.example` o satırı gösteriyordu | `config.py` bu değeri yalnızca ortam değişkeninden (`os.getenv`) okuyordu | `config.ayar()` ile okunur (ortam değişkeni > `.env` > varsayılan) | `test_belgeler.test_env_ornegindeki_her_ayar_okunuyor` |
| **H14-2** | 14 | `.env`'de sayısal bir ayara yanlış değer (`HARITA_ZAMAN_ASIMI_SN=alti`) yazılınca uygulama hiç açılmıyordu (exe'de mesaj da yok) | `float(...)` modül içe aktarılırken `ValueError` | `sayi_ayari` / `secenek_ayari`: varsayılan + uyarı (giriş ekranı, `--kontrol`) | `test_belgeler.AyarTestleri` (alt süreçte içe aktarma dahil) |
| **H14-3** | 14 | `main.py` sözdizimi hatası: uygulama açılmıyordu (yalnızca `hafta-14` dalında, sürüme girmedi) | Benim düzenleme betiğimde `\n` kaçışı gerçek satır sonuna dönüştü; arayüz testleri `main.py`'yi içe aktarmıyordu | Satır düzeltildi | frontend `test_baslangic_dosyalari_derlenir` (main.py ve dagitim betikleri derlenir, `import main`) |

| **H15-1** | 15 | `v0.12.0` etiketinde paket sürümü (`pyproject.toml`) 0.11.0'da, modül planındaki `GUNCEL_HAFTA` 13'te kalmıştı; `pip show` yanlış sürüm gösteriyordu (uygulamanın gösterdiği sürüm doğruydu) | Sürüm üç yerde tutuluyor, Hafta 14'te biri unutuldu | 1.0.0'da üçü aynı | `test_belgeler.test_paket_surumu_uygulama_surumuyle_ayni` |
| **H15-2** | 15 | Ana Panel'deki açıklama tek satırda kalıp iki yandan kesiliyordu | Etikette satır kırma yoktu | `wraplength` | Final GUI provasının ekran görüntüsünde görüldü |

| **H15-3** | 15+ | Gerçek veritabanında Bağış İzi "hiçbir şey göstermiyor"du (kullanıcı bildirdi): kalemler "sağlam ulaşan: 0" ile, altları boş | O bağışlar takip kaydından (Hafta 11) önce oluşturulmuş; stok "Açılış" devriyle girilmiş, bağışın giriş hareketi yok. Kod doğru çalışıyordu ama nedenini söylemiyordu | `BagisIzi.uyari`: ekranda neden yazılır, kalemde "iz yok (eski kayıt)" | `TakipKoduTestleri.test_giris_hareketi_olmayan_eski_bagis_nedenini_soyler`, frontend `test_bagis_izi_kod_yazilisi_ve_eski_kayit_uyarisi` |
| **H15-4** | 15+ | Boş kutuda "'' takip koduyla bağış bulunamadı" uyarısı; `BG00002`, `BG 00002` gibi yazılışlar tanınmıyordu | Ayrıştırıcı yalnızca `BG-` önekini biliyordu, boş girdi ayrıca ele alınmıyordu | Esnek ayrıştırma, boş kodda yönlendirici mesaj | `TakipKoduTestleri.test_kod_yazilislari`, `test_bos_kod_anlasilir_mesaj` |

**H14-3 nasıl bulundu?** README'deki kurulum adımlarını temiz bir klasörde GitHub'dan sıfırdan çalıştıran deneme, son adımda (`import main`) hata verdi. 14 arayüz testi yeşildi, çünkü hiçbiri `main.py`'yi açmıyordu. Ders: testlerin kapsamadığı tek dosya tam da başlangıç noktasıydı; artık bir test onu derliyor.

H12-1 düzeltilirken yalnızca bildirilen örnek (SKT → Depo) düzeltilmiş, aynı türden hata (kritik stok → Kurum) kalmıştı. Hafta 13'te tek örnek yerine **genel kuralı** test ettim ("her rol, gördüğü her bildirimin sayfasına girebilir"); test ilk çalıştırmada H13-5'i buldu.

Testin kendisinin yanlış olduğu durumlar da oldu (kod değil test düzeltildi): Hafta 8'de önerinin tek depodan geleceği varsayımı, Hafta 10'da D6 kuralını ihlal eden test verisi, Hafta 13'te bildirim anahtarının biçimi ("BE" kısaltması belgede, anahtar `teslim:<id>`). Bunları da kaydediyorum: kırmızı test her zaman kodda hata demek değildir.

## Adım adım ayıklama: H13-1 ("nan" miktarı)

**1. Belirti.** Sınır testlerini yazarken miktar kutusuna sayı olmayan ama Python'un sayı sandığı metinler denedim. `stok_girisi(..., "nan")` bir `DogrulamaHatasi` ("Miktar sayı olmalı") beklerken başka bir hata verdi:
```
Battaniye 'nan' ValueError cannot convert float NaN to integer
```
Arayüz yalnızca iş kuralı hatalarını (`IsKuraliHatasi`) yakaladığı için bu hata pencerede görünmez; exe'de düğmeye basılır ve **hiçbir şey olmaz**.

**2. Yeniden üretme.** Küçük bir betikle her birimde ayrı denedim:

| Girdi | adet (Battaniye) | kg (Un) |
|---|---|---|
| `nan` | `ValueError` | `IntegrityError: NOT NULL constraint failed: stok.miktar` |
| `inf` | doğru red (üst sınır) | doğru red |
| `1e3` | **kabul, 1000** | **kabul, 1000** |
| `1_000` | **kabul, 1000** | **kabul, 1000** |

**3. İzleme: değer nerede bozuluyor?** `EnvanterServisi._miktar` → `_sayi`:
```python
deger = "nan".strip().replace(",", ".")   # "nan"
float("nan")                              # nan  -> hata vermiyor! (beklenti: ValueError)
round(nan, 3)                             # nan
nan < 0          # False   -> "negatif" denetimi geçiyor
nan == 0         # False   -> "sıfır" denetimi geçiyor
nan > 100_000    # False   -> "üst sınır" denetimi geçiyor
int(nan)         # ValueError   (adet: tam sayı denetimi) -> ÇÖKME
```
NaN'ın her karşılaştırmada `False` vermesi yüzünden **tüm denetimlerden sessizce geçiyor**. kg'da tam sayı denetimi yok, değer veritabanına kadar gidiyor.

**4. Hipotez ve doğrulama.** İlk tahminim "kg'da stoğa NaN yazılıyor" idi ve ilk düzeltme commit mesajına da öyle yazdım. Eski sürümü (`v0.10.0`) ayrı bir çalışma kopyasında açıp aynı betiği çalıştırınca **yanlış** olduğu çıktı: SQLite NaN'ı `NULL` olarak saklar, `stok.miktar NOT NULL` kısıtı da `IntegrityError` ile reddeder. Yani veri bozulmuyordu ama uygulama yine anlaşılır mesaj vermeden çöküyordu. Kod açıklamasını ve bu kaydı doğrulanmış davranışa göre düzelttim. (Ders: tahmini commit'e yazmadan önce doğrula. Veritabanı kısıtı ikinci savunma hattı olarak işe yaradı.)

**5. Düzeltme.**
```python
_SAYI_METNI = re.compile(r"-?[0-9]+(\.[0-9]+)?")      # rakam + isteğe bağlı tek ondalık
...
if not _SAYI_METNI.fullmatch(deger):                  # "nan", "1e3", "1_000", "12," red
    raise DogrulamaHatasi(f"{alan} sayı olmalı (ör. 25 ya da 12,5).")
sayi = float(deger)
if not math.isfinite(sayi):                           # kod içinden float("nan") gelirse
    raise DogrulamaHatasi(f"{alan} sayı olmalı.")
```
Eksi işaretine izin var: "−5" için "0'dan büyük olmalı" mesajı, "sayı olmalı" mesajından daha yardımcı. `bool` ayrıca reddedilir (`True` Python'da 1'dir).

**6. Etki alanı.** Bu doğrulama tek yerde (`EnvanterServisi`); bağış, talep ve eşleştirme de onu kullanıyor (Hafta 7 kararı), bu yüzden tek düzeltme hepsini kapsadı. Takip servisinin kendi sayı ayrıştırıcısı Hafta 11'de zaten `isnan`/`isinf` denetliyordu.

**7. Regresyon testi.** `test_H13_1_nan_inf_ve_bilimsel_gosterim_reddedilir`: 11 metin × 2 birim, hiçbir stok satırı oluşmamalı. Eski kodda kırmızı, yeni kodda yeşil.

## Bilinen hatalar ve kısıtlar

| No | Durum | Açıklama | Neden şimdi düzeltilmedi / plan |
|---|---|---|---|
| B-1 | Bilinçli kısıt (testli, v1.0.1) | Sayım düzeltmesi stoğu rezervenin altına indirebilir (50 stok, 30 rezerve, sayım 20). Sonra dağıtım yola çıkarken "Yetersiz stok: depoda 20 kg var, 30 kg istendi" denir ve hiçbir şey değişmez (doğrulandı). | Sayım fiziksel gerçeği yazar (Hafta 8 kararı); engellemek gerçek eksikliği gizler. Dağıtım iptal edilip yeniden planlanmalı. |
| B-2 | **Düzeltildi (Hafta 14)** | Envanter araması aksan duyarlıydı: "cadir" yazınca "Çadır" bulunmuyordu; kategori adıyla arama yoktu | `tr_aksansiz` + `arama_eslesir` (her kelime malzeme ya da kategori adında); `tests/test_arama.py` |
| B-3 | Açık | Harita (OpenRouteService) ve yapay zekâ (Claude) gerçek, geçerli anahtarla denenmedi; yalnızca geçersiz anahtar (403/401) ve zaman aşımı denendi | Anahtarlar kullanıcının `~/AfetLojistik/.env` dosyasına girmesini bekliyor; anahtarsız uygulama kuş uçuşu ve kural tabanlı yedekle çalışıyor |
| B-4 | Kısıt | SQLite tek bilgisayarda çalışır; aynı veritabanını aynı anda birden çok bilgisayar kullanamaz | Ders kapsamı masaüstü uygulama; çok kullanıcılı sürüm için sunucu veritabanı gerekir |
| B-5 | Kısıt | Frontend test kapsamı %71; bazı hata iletişim kutusu kolları yalnızca elle denendi | Aynı kurallar servis testlerinde var; Hafta 15'te elle uçtan uca senaryo |
| B-6 | Kısıt | Exe imzasız: Windows SmartScreen ilk açılışta uyarı gösterebilir | Kod imzalama sertifikası ücretli; OKUBENI ve frontend `dagitim/README.md`'de "Yine de çalıştır" adımı yazılı |
| B-7 | Kısıt | Arayüz yazı boyutu sabit (Windows ölçeklendirmesine uyar, uygulama içinden büyütülemez) | Erişilebilirlik için sonraki adım; Hafta 14'te klavye kullanımı ve hata mesajları iyileştirildi |
