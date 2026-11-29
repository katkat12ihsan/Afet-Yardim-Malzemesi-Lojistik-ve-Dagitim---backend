# Final Savunma Demo Senaryosu (Hafta 15 · sürüm `v1.0.0`)

**Hedef:** Sistemin tamamını uçtan uca, çalışır hâlde **yaklaşık 10 dakikada** göstermek; her adımda hangi modülün çalıştığını ve neden öyle tasarlandığını söylemek.
**Hikâye:** Kiğı Okul Toplanma Alanı 100 paket hijyen kiti istiyor; depolarda yalnızca 90 paket var. Bir bağış geliyor, yapay zekâ/kural önceliği talebi öne alıyor, iki depodan dağıtım planlanıyor, rota hesaplanıyor, malzeme yola çıkıyor, bir kısmı hasarlı teslim ediliyor; bağışçı bağışının nereye ulaştığını görüyor, rapor ve bildirimler değişiyor.

**Prova:** Bu senaryonun her sayısı otomatik testte denetlenir: `tests/test_final_senaryo.py` (`python -m unittest tests.test_final_senaryo`). Sunumdan önce çalıştır: yeşilse ekranda söyleyeceğin sayılar doğrudur. Ekran görüntüleri: `docs/ekran-goruntuleri/final-*.png` (sunumda yedek olarak da kullanılır).

## Hazırlık (sunumdan önce, 2 dakika)

1. Masaüstündeki **"Afet Lojistik - DEMO (temiz örnek veri)"** kısayolu (ya da frontend'de `demo.bat`). Demo veritabanı her açılışta sıfırdan kurulur; gerçek veri değişmez.
2. Hesaplar: `yonetici`, `kurum1`, `depo1` (parolalar: backend `backend/data/ornek_veri.py` → `KULLANICILAR`). Kâğıda yazıp yanına koy.
3. İnternet ve API anahtarı **gerekmez**: rota kuş uçuşu tahmin, öncelik kural tabanlı olarak çalışır ve bu demoda bilerek böyle (aşağıdaki "Anahtar varsa" notu).
4. Yanında açık: VS Code'da backend (kod sorulursa: `envanter_servisi.py`, `takip_servisi.py`), bir terminal (testler), tarayıcıda GitHub `v1.0.0` etiketi.

## Adımlar

| # | Süre | Kim | Ne yapılır | Ekranda görülen | Ne söylenir (hafta) |
|---|---|---|---|---|---|
| 1 | 0:30 | — | `kurum1` + yanlış parola | "Kullanıcı adı veya parola hatalı." | "Parolalar PBKDF2 ile özetli; hangisinin yanlış olduğunu söylemiyorum; 5 hatada 5 dakika kilit." (5) |
| 2 | 1:00 | `yonetici` | Ana Panel → **Bildirimler (5)** | 12 malzeme, 3 depo, 5 nokta, **7 bekleyen talep**, **1 kritik stok**; bildirimlerde Solhan battaniye tükendi | "Kartlar ve bildirimler veritabanından o an hesaplanıyor, saklanmıyor; veriyle çelişemez." (3, 12) |
| 3 | 1:00 | `depo1` | Menüde İhtiyaç/Rapor **kilitli**. Envanter → Ara: **`hijyen`** | Bebek bezi + Hijyen kiti (kategori adıyla), Hijyen kiti **0** | "Yetki backend'de: arayüzü atlatsam da servis reddeder. Arama Türkçe karakter istemez, kategoriyle de arar." (5, 6, 14) |
| 4 | 1:00 | `depo1` | Bağış Girişi → yeni bağışçı "Bingöl Eczacılar Odası", Hijyen kiti **40 paket** → Kaydet | Bağış **BG-00007**; Envanter'de Hijyen kiti 40, hareket geçmişinde "Bağış #7" | "Bağış stoğu kendi SQL'iyle değil Envanter'in yolundan artırıyor; stok = hareketlerin toplamı. Takip kodu bağışçıya verilir." (7, 11) |
| 5 | 1:00 | `kurum1` | Yapay Zekâ Önerisi | Kural tabanlı ön izleme; Kiğı hijyen kiti listede; "API anahtarı tanımlı değil" | "Anahtar varsa Claude gerekçeli sıra önerir; çıktı D1–D6 kurallarıyla doğrulanır, geçmezse kural tabanlı sıraya düşer. Karar her zaman insanda; her istek kayıtlı." (10) |
| 6 | 1:00 | `kurum1` | İhtiyaç Eşleştirme → Kiğı / Hijyen kiti | Öneri: **Bingöl 40 (48,9 km) + Genç 60 (64,7 km)**, "tamamı karşılanabiliyor" → plaka `12 AFT 15` → **Dağıtımı Planla** | "Bağıştan önce öneri 'eksik 10' diyordu; bağış veriyi değiştirdi. En yakın depo önce; rezerve stok düşülmüş." (7, 8) |
| 7 | 1:00 | `kurum1` | Rota / Dağıtım Planı → #5 (Bingöl) | **63,6 km · 1 sa 16 dk**, "Tahmini (kuş uçuşu × 1,3)" ve nedeni; rota çizimi → **Yola Çıkar** (iki dağıtım) | "Harita servisi yoksa ya da hata verirse uygulama durmuyor, tahmine geçip nedenini söylüyor. Stok planlamada değil yola çıkışta düşüyor." (9) |
| 8 | 1:00 | `kurum1` | Takip → Teslim Onayı → #5: teslim alan "Okul müdürü", sağlam **35**, hasarlı **3**, açıklama → Onayla; #6: 60 tam | Teslim "Hasarlı"; talep yeniden açılır: **kalan 5** | "Teslim onaysız olmaz; 35+3 ≤ 40 kuralı (T3). Eksik gelen 2 paket kayıp; karşılanmayan 5 paket talebe geri döndü, yeniden eşleştirilebilir." (11) |
| 9 | 0:45 | `kurum1` | Takip → Bağış İzi → `BG-00007` | 40 paket → Dağıtım #5, **Hasarlı · sağlam 35**, "sağlam ulaşan: 35" | "Bağışçıya 'bağışınızın 35 paketi Kiğı'ya sağlam ulaştı' diyebiliyorum. Dağılım FIFO tahmini; ekranda yazıyor." (11, 13) |
| 10 | 0:45 | `yonetici` | Şeffaflık Raporu | Ortalama karşılanma **%21,9 → %32,4**, grafikler; İsraf sekmesi; CSV | "Oran talep bazında ortalama: adet ve koli toplanamaz. Yolda olan karşılanmış sayılmaz." (12) |
| 11 | 1:00 | — | Terminal: backend `python -m unittest` (≈250 test), frontend 15 arayüz testi; GitHub `v1.0.0`; `AfetLojistik.exe --kontrol` | Tümü OK | "Testler kritik kuralları, sınır durumlarını ve bu senaryonun kendisini denetliyor. Exe etiketten, depodaki betikle derlendi." (13, 14, 15) |

**Toplam ≈ 10 dakika.** Kısa sürüm (5 dk): 2, 4, 6, 8, 9.

## Anahtar varsa (isteğe bağlı gösterim)

`HARITA_API_ANAHTARI` tanımlıysa adım 7'de kaynak "OpenRouteService", mesafe karayolu. `LLM_API_ANAHTARI` tanımlıysa adım 5'te **Öneri Üret** Claude'a sorar (birkaç saniye; pencere donmaz), gerekçe ve "kural sırasına göre ▲▼" görünür. Anahtarlar `C:\Users\<kullanıcı>\AfetLojistik\.env` dosyasına yazılır, hiçbir zaman depoya ya da sunuma değil. Canlı denemeyi sunumdan önce yap; olmazsa anahtarsız demo aynı akışı gösterir.

## Bir şey ters giderse

| Durum | Ne yapılır |
|---|---|
| Adım yanlış yapıldı (ör. bağış iki kez girildi) | Uygulamayı kapat, DEMO kısayolunu yeniden aç: veri baştan kurulur (≈ 5 sn) |
| Exe açılmıyor / SmartScreen | "Ek bilgi" → "Yine de çalıştır"; olmazsa frontend'de `demo.bat` (kaynaktan) |
| Beklenmeyen hata mesajı | Uygulama kapanmaz; mesajı göster, `AfetLojistik\hata.log`'u aç: "hata görünür ve kayıtlı" (Hafta 13) |
| Projeksiyon/bilgisayar sorunu | `docs/ekran-goruntuleri/final-01 … final-11.png` sırasıyla göster; terminalde `python -m unittest tests.test_final_senaryo` |
| Zaman daraldı | Kısa sürüm (2, 4, 6, 8, 9) |

## Gösterilen bağlantılar

```
Kimlik (H5) ──oturum/rol──▶ her servis
Bağış (H7) ──stok_hareketi_uygula (bagis_id)──▶ Envanter (H6) ──▶ stok + stok_hareketi
Öncelik (H10) ──talepler, öneri──▶ Eşleştirme (H7) ──rota──▶ Rota (H9)
Eşleştirme ──dağıtım planı (rezerve)──▶ "Yolda": stok_hareketi_uygula (dagitim_id)
Takip (H11) ──teslim onayı (sağlam/hasarlı)──▶ talep durumu, bağış izi (FIFO)
Rapor/Bildirim (H12) ──yalnızca okur──▶ talepler, teslim kalemleri, stok, partiler
```
