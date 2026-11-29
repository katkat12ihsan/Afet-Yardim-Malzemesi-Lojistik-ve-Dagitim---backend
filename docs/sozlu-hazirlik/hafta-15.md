# Hafta 15 Sözlü Sınav Hazırlığı — Final Entegrasyon ve Savunma

> Belgeler: [Savunma-Demo-Senaryosu.md](../Savunma-Demo-Senaryosu.md) · [Teknik-Dokumantasyon.md](../Teknik-Dokumantasyon.md) §10–11 · sunum `docs/sunum/`.
> Kural: her cevabı **kodu ya da ekranı göstererek** verebilmeliyim. Ezber değil, "nerede, neden".

## Haftanın 5 sorusu

### 1) Sistemin tamamını uçtan uca anlat.
Bağış bir depoya gelir: **Bağış** servisi kalemleri doğrular (son kullanma, birim) ve stoğu **Envanter**'in tek yolundan artırır; her değişiklik bir hareket kaydıdır. İhtiyaç noktası talep açar. **Öncelik** bileşeni açık talepleri sıralar (Claude varsa gerekçeli, yoksa kural tabanlı; çıktı D1–D6 ile doğrulanır). **Eşleştirme** talebe en yakın depodan, rezerve düşülmüş uygun stokla dağıtım önerir; insan onaylar. **Rota** depo–nokta mesafesini ve süresini verir (servis yoksa tahmin). Dağıtım yola çıkınca stok düşer, **Takip**'te teslim onayıyla (sağlam/hasarlı/eksik) kapanır; eksik kalan talebe geri döner. Bağışçı takip koduyla bağışının nereye ulaştığını görür. **Rapor** karşılanma oranını, teslim süresini ve israfı; **Bildirim** dikkat isteyen durumları hesaplar. Her şeyin önünde **Kimlik ve yetki**: her servis çağrısı token ve rol denetler. Demo: `Savunma-Demo-Senaryosu.md`, test: `test_final_senaryo.py`.

### 2) Mimari kararlarının artı/eksilerini değerlendir.
Teknik dokümantasyon §11'deki tablo. Üç tanesini öne çıkarırım: (1) **Masaüstü + SQLite:** internetsiz çalışır ve tek tıkla kurulur (afet bölgesi için artı), ama tek bilgisayar (eksi). (2) **Stok = hareketlerin toplamı, tek transaction:** stok hiç tutarsızlaşmadı, her değişikliğin geçmişi var; bedeli iki tabloya yazmak. (3) **Hesaplanan durum/bildirim:** veriyle çelişmez; bedeli her açılışta sorgu.

### 3) Yapay zekâyı nerede, neden kullandın?
İki ayrı yerde:
- **Üründe (Hafta 10):** dağıtım önceliği önerisi. Neden: öncelik birçok etkeni (nokta önceliği, bekleme, nüfus, stok, mesafe) birlikte tartmayı ve **gerekçe yazmayı** gerektiriyor. Ama yapay zekâya güvenmiyorum: JSON şeması + D1–D6 doğrulaması (uydurma talep, eksik/çift sıra reddedilir), geçmezse kural tabanlı sıra, karar insanda, her istek kayıtlı, kişisel veri gönderilmiyor.
- **Geliştirmede (her hafta):** Claude ile kod taslağı, test senaryosu, belge taslağı. Her kaydın "benim kararım/doğrulamam" kısmı AI günlüğünde (Kayıt 1–33). Örnekler: yapay zekânın "kg'da stoğa NaN yazılıyor" tahmini eski sürümde denenince yanlış çıktı (H13-1); onun yaptığı bir düzenleme `main.py`'yi bozdu, temiz ortam denemem yakaladı (H14-3).

### 4) Projeni nasıl ölçeklendirirsin?
Servis katmanı aynı kalır; değişen veri ve sunum katmanı (Teknik dokümantasyon §10): SQLite → PostgreSQL (repository'ler SQL'i tek yerde tutuyor), servisler web API arkasına, Tkinter yerine web/mobil arayüz. Yetki zaten backend'de, güvenlik modeli değişmez. Eşleştirmede bölge bazında bölme, mesafe önbelleği; harita için matris API; yapay zekâ için yalnızca değişen talepler ve önbellek; kural tabanlı yedek her ölçekte çalışır.

### 5) Yeniden yapsan neyi farklı yapardın?
§11: (1) sınır durumu testlerini ilk günden yazmak (H13-1 ve H13-3 geç bulundu), (2) belgeyi baştan koddan üretmek (H14-1, H15-1 elle yazılan belgenin kodla çelişmesiydi), (3) arayüzü baştan geniş ve satır kıran tasarlamak, (4) sürüm numarasını tek yerde tutmak, (5) çok kullanıcı gerekseydi web API + PostgreSQL.

## Olası jüri soruları (kısa cevaplar)

| Soru | Cevap (göster) |
|---|---|
| Stok nasıl eksiye düşmüyor? | `stok_hareketi_uygula`: sonraki miktar < 0 ise hata, hiçbir şey yazılmaz (K1); veritabanında da `CHECK (miktar >= 0)`. İki savunma hattı. |
| Aynı stok iki dağıtıma verilebilir mi? | Hayır: planlanan miktar **rezerve**; uygun stok = stok − rezerve (E3); Envanter'den de çıkarılamaz (K9, Hafta 8 hatası). |
| Parolayı nasıl saklıyorsun? | PBKDF2-HMAC-SHA256, 600.000 tur, kullanıcıya özel tuz; `compare_digest`; 5 hatada kilit. Düz parola hiçbir yerde yok. |
| Yetkiyi arayüzde mi kontrol ediyorsun? | Hayır, her servis metodunda (`modul_erisimi`). Menüdeki kilit sadece kolaylık. Test: Depo rolüyle `talepler()` → `YetkisizErisim`. |
| API anahtarı nerede? | Ortam değişkeni ya da depo dışındaki `AfetLojistik\.env`. Depoda yok; test her dosyayı tarıyor. Anahtarsız uygulama çalışır. |
| Yapay zekâ yanlış sıra verirse? | D1–D6: bilinmeyen talep, eksik/çift sıra, tutarsız puan reddedilir → kural tabanlı sıra ve nedeni ekranda. Karar insanın "Dağıtımı Planla"sı. |
| İnternet yoksa? | Uygulama çalışır: rota kuş uçuşu × 1,3 tahmin, öncelik kural tabanlı; nedeni ekranda yazar. |
| "Karşılanma oranı" nasıl hesaplanıyor? | Her talep için sağlam teslim / talep (en fazla 1), talepler üzerinden ortalama; birimler (adet, koli) toplanmaz. Demo: %21,9 → %32,4. |
| Bağışçı bağışının nereye gittiğini nasıl biliyor? | Hareketler bağış ve dağıtım kimliğini taşıyor (migration 009); aynı malzemenin bağışları karıştığı için dağılım FIFO tahmini, ekranda yazılı. |
| Test kapsamın ne kadar, neden %100 değil? | Dal kapsamı %96 (tüm paket %93). Kalan: gerçek SDK istemcisinin kurulduğu satırlar, bozuk migration'ın geri alınması gibi yapay durumlar. Kapsam "çalıştı" der, "doğru" demez. |
| Bulduğun en ilginç hata? | H13-1: `float("nan")` hata vermiyor; NaN her karşılaştırmada False olduğu için tüm denetimlerden geçti. Ya da H14-3: temiz ortam denemesi, testlerin hiç açmadığı `main.py`'deki hatayı buldu. |
| Exe nasıl üretiliyor? | Frontend `dagitim\exe_derle.ps1`: ayrı sanal ortam, etiketli backend, sabit PyInstaller, sürüm bilgisi koddan, `--kontrol` doğrulaması. |
| Veritabanı şeması nasıl değişiyor? | Yalnızca migration dosyalarıyla (001–010), açılışta eksikler sırayla ve her biri tek transaction'da; mevcut veri korunur. |
| Bu kodu sen mi yazdın? | Yapay zekâ ile birlikte; her haftanın AI günlüğünde istem, çıktı ve benim kararım/doğrulamam var. Her modülü bu belgelerle ve kodu göstererek anlatabiliyorum (`sozlu-hazirlik/hafta-03 … 15`). |
| Uygulamayı gerçek bir afette kullanır mısın? | Tek depo/tek koordinasyon merkezi için evet (internetsiz çalışıyor). Birden çok merkez için önce çok kullanıcılı sürüm (§10) ve gerçek anahtarlarla canlı rota/yapay zekâ denemesi gerekir. |

## Aşama 1 — Final sürümün yolculuğu
1. `hafta-15` dalında son düzeltmeler (H15-1 sürüm tutarlılığı, panel metni), final senaryo testi, belgeler.
2. Testler: backend ≈ 250, frontend 15; `tests/test_final_senaryo.py` demonun sayılarını doğrular.
3. `main`'e birleştirme, **`v1.0.0`** açıklamalı etiket (iki depo), frontend `requirements.txt` → `@v1.0.0`.
4. Temiz ortam: GitHub'dan sıfırdan klon, README adımları, testler.
5. Exe: `v1.0.0` etiketinden `dagitim\exe_derle.ps1`; masaüstüne kurulum, `--kontrol` ve demo veritabanı denemesi, gerçek veritabanının değişmediği kontrolü.

## Sık yapılan hatalar (bende olmamalı)
| Hata | Önlem |
|---|---|
| Son gün büyük değişiklik yapmak | Hafta 15'te yalnızca düzeltme ve belge; yeni özellik yok. Değişiklikler testli. |
| Demoyu prova etmemek | Demo test olarak çalışıyor (`test_final_senaryo.py`); GUI üzerinden de baştan sona çalıştırılıp ekran görüntüleri alındı. |
| AI katkısını açıklayamamak | AI günlüğü (33 kayıt), her kayıtta benim kararım; bu belgedeki 3. soru. |
