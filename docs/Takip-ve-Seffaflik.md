# Takip ve Şeffaflık Modülü (Hafta 11)

**Amaç:** "Bağışım nereye ulaştı?" sorusunu cevaplamak. Bağışın depoya girişinden ihtiyaç noktasında teslim alınmasına kadar izlenebilir bir zincir, teslimin doğrulanması ve herkesin görebileceği bir özet.

| Parça | Dosya | Görev |
|---|---|---|
| Veri | `009_takip.sql` | Stok hareketinde `bagis_id` / `dagitim_id` (takip kaydı); `teslim_onayi`, `teslim_kalemi` |
| İş katmanı | `backend/services/takip_servisi.py` | Teslim onayı (T1–T6), bağış izi (FIFO), şeffaflık özeti, sahiplik |
| Entegrasyon | `eslestirme_servisi.teslimi_isle`, `varliklar.durum_listesi` | Teslim → dağıtım durumu, talep durumu (sağlam teslim edilenle) |
| Arayüz | frontend `takip_sayfasi.py`, `teslim_penceresi.py` | Teslim Onayı, Bağış İzi, Şeffaflık Özeti; Rota sayfasından da teslim |
| Test | `tests/test_takip.py` (17), frontend `test_arayuz.py` | Kurallar, migration, FIFO, sahiplik, uçtan uca |

## 1. Veri modeli

```mermaid
erDiagram
    BAGIS ||--o{ STOK_HAREKETI : "giriş (bagis_id)"
    DAGITIM ||--o{ STOK_HAREKETI : "çıkış / iade (dagitim_id)"
    DAGITIM ||--o| TESLIM_ONAYI : "tek onay"
    TESLIM_ONAYI ||--|{ TESLIM_KALEMI : "kalem kalem"
    DAGITIM_KALEMI ||--o| TESLIM_KALEMI : "sağlam / hasarlı"
    KULLANICI |o--o{ TESLIM_ONAYI : "onaylar"
```

- **Takip kaydı:** Önceden hareketin kaynağı yalnızca açıklama metnindeydi ("Bağış #12 - …"). Metin aranarak iz sürülmez; kaynak artık **kolonda** ve yabancı anahtarla bağlı. Migration eski kayıtları açıklamadan doldurur (SQLite `CAST('12 - …' AS INTEGER)` baştaki sayıyı alır); var olmayan bağışa bağlamaz.
- **Teslim onayı:** dağıtım başına **tek** kayıt (`UNIQUE`), değiştirilemez. Teslim alan bir **görev/birim** adıdır ("Kriz masası sorumlusu"); kişi adı istenmez.
- **Teslim kalemi:** `gonderilen`, `teslim_edilen` (sağlam), `hasarli`; kayıp = gönderilen − sağlam − hasarlı. Veritabanı `CHECK`: sağlam + hasarlı ≤ gönderilen.
- **Eski veri:** Migration'dan önce "Teslim edildi" olmuş dağıtımlara "Tam" sayılan aktarım onayı eklenir (`onaylayan_id` boş = sistem); böylece her teslimin bir onayı vardır.
- **Silme:** Stoğa girmiş bağış artık silinemez (`stok_hareketi.bagis_id` RESTRICT): iz kaybolmaz.

## 2. İş kuralları (teslim onayı)

| Kod | Kural | Neden |
|---|---|---|
| T1 | Yalnızca "Yolda" dağıtım onaylanır; "Teslim edildi" durumuna başka yoldan geçilmez | Teslim, kanıtı (kim, ne kadar) olmadan kaydedilmesin |
| T2 | Teslim alan 3–80 karakter (görev/birim) | Sorumluluk belli olsun; kişisel veri gerekmez |
| T3 | Her kalem için 0 ≤ sağlam, 0 ≤ hasarlı, sağlam + hasarlı ≤ gönderilen; adet/koli/paket tam sayı; bütün kalemler bir kez | Gönderilenden fazlası teslim alınamaz; kalem atlanmasın |
| T4 | Eksik ya da hasarlı teslimde açıklama zorunlu (≥ 5 karakter) | "Neden eksik?" sorusu kayıtta cevaplı olsun |
| T5 | Teslim zamanı gelecekte olamaz, yola çıkıştan önce olamaz | Zaman çizelgesi tutarlı olsun |
| T6 | Yetki: dağıtım modülü (Yönetici, Kurum); tek onay, değiştirilemez | Depo görevlisi teslim almaz; denetim izi |

**Sonuç:** hasarlı varsa "Hasarlı", sağlam < gönderilen ise "Eksik", değilse "Tam".

**Önceki modüllerle tutarlılık:** Talebin karşılanan miktarı artık teslim onayı olan kalemde **sağlam teslim edilen** miktardır. 200 battaniye gönderilip 180 sağlam teslim edildiyse, gelmeyen 20 talebe geri döner: talep "Kısmen karşılandı" olur, Eşleştirme ve Yapay Zekâ Önerisi kalan 20'yi yeniden görür. Stok ise yola çıkışta düşmüştür (Hafta 7); kaybolan malzeme depoya geri yazılmaz, kayıp olarak görünür.

## 3. Şeffaf görünüm

**Bağış izi (takip kodu):** Her bağışın kodu `BG-00012` biçiminde (bağışçıya verilebilir). Kodla ya da listeden seçilince her kalem için: hangi dağıtımla hangi noktaya gitti, dağıtımın durumu ve teslim sonucu, ne kadarı hâlâ depoda.

**Neden "tahmini"?** Aynı depodaki aynı malzeme karışır: 400 koli A bağışı ve 60 koli B bağışı rafta ayırt edilmez. Bu yüzden dağılım **ilk giren ilk çıkar (FIFO)** kabulüyle hesaplanır (`fifo_dagilimi`): girişler bir kuyruğa eklenir, her çıkış kuyruğun başından tüketir. Ekranda bu not yazılı. Alternatif "her çıkışı orantılı paylaştırmak" daha karmaşık ve bağışçı için okunması zor.

**Şeffaflık özeti:** malzeme bazında bağışla giren, dağıtıma çıkan, sağlam teslim edilen, hasarlı/kayıp, depoda kalan, açık talep ve **ulaşma oranı** (sağlam teslim / dağıtıma çıkan).

**Erişim ve sahiplik:** Depo görevlisi yalnızca kendi deposuna gelen bağışları ve kendi deposunun özetini görür; başka deponun bağışını izlemek `YetkisizErisim`. Teslim Onayı sekmesi Depo rolünde yoktur (kural backend'de, sekme yalnızca kolaylık).

## 4. Kullanım

1. **Rota / Dağıtım Planı** ya da **Takip → Teslim Onayı**: yoldaki dağıtımı seç → **Teslim Onayı Ver**.
2. Teslim alan, zaman, kalem kalem sağlam/hasarlı (varsayılan: tamamı sağlam), gerekirse açıklama → **Teslimi Onayla**. Hata pencere kapanmadan kırmızıyla görünür.
3. **Bağış İzi**: kod yaz (`BG-00001`) ya da listeden seç.
4. **Şeffaflık Özeti**: malzeme bazında tablo.

## 5. Test

`tests/test_takip.py` (17): örnek veride her bağış girişi ve dağıtım çıkışı kaynağıyla; migration 009'un eski veriyi doldurması (olmayan bağışa bağlamaması dahil); T1–T6 her biri; eksik/hasarlı teslimde talebin yeniden açılması; FIFO birim testi; takip kodu; bağış izinin kalemi eksiksiz paylaştırması; depo sahipliği; özetin tutarlılığı (giren − çıkan = depoda); uçtan uca eksik teslim. Arayüz: teslim penceresi (hata → düzelt → onay), bağış izi, özet; Depo rolünde teslim sekmesi yok.
