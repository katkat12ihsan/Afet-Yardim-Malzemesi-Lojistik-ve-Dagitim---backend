# 1. Risk Analizi

| Öğrenci | Numara | Proje (Kod/Ad) | Tarih |
|---|---|---|---|
| İhsan Katkat | 251161036 | P16 · Afet Yardım Malzemesi Lojistik ve Dağıtım | 09.10.2026 |

**Skor:** Olasılık (1–3) × Etki (1–3). 1–2 düşük, 3–4 orta, 6–9 yüksek risk. Yüksek riskler için mutlaka önlem tanımlanır.

| No | Risk | Kategori | Ol. | Etki | Skor | Önlem / Aksiyon |
|---|---|---|---|---|---|---|
| 1 | Tkinter ile karmaşık ekranlar (tablo, form, harita) beklenenden uzun sürüyor | Teknik | 2 | 3 | **6** | Ortak form/tablo bileşenleri yazmak; harita için hazır `tkintermapview` paketi; kapsamı gerekirse daraltmak |
| 2 | Harita/rota API'sinin limiti, ücreti veya anahtar zorunluluğu (Hafta 9) | Dış | 2 | 2 | 4 | Ücretsiz OSRM/OpenStreetMap; sonuçları önbelleğe almak; API yoksa kuş uçuşu mesafeye düşmek — **Hafta 9'da uygulandı:** ücretsiz OpenRouteService (40/dk, 2000/gün); 7 günlük önbellek; istemci tarafı 30/dk sınır ve 429 sonrası bekleme; anahtar yok/hata/zaman aşımında kuş uçuşu × 1,3 tahmin |
| 3 | Yapay zekâ çıktısı hatalı veya anlaşılmadan kullanılıyor | AI/Etik | 2 | 3 | **6** | AI günlüğü; her kodu açıklama; birim testiyle doğrulama — **Hafta 10'da ürün için de uygulandı:** JSON şeması + D1–D6 doğrulama, uyarılar, kural tabanlı yedek ve kural sırasıyla yan yana gösterim, karar insanda, her istek kayıtta |
| 4 | Haftalık teslimlerin birikmesi | Zaman | 3 | 2 | **6** | Haftalık küçük hedefler; hafta içinde erken commit |
| 5 | Stok tutarsızlığı (bağış/dağıtım kaydedilip stok güncellenmemesi) | Teknik | 1 | 3 | 3 | Giriş/çıkış + stok güncellemesi tek transaction; `CHECK (miktar >= 0)`; testler — **Hafta 6'da uygulandı** (stok + hareket tek transaction, CHECK kısıtları, K8 testi); **Hafta 13:** geçersiz sayı (`nan`, `1e3`) girişi reddedilir, veritabanı NOT NULL/CHECK kısıtları ikinci savunma hattı olarak doğrulandı |
| 6 | LLM API'sine kişisel veri gönderilmesi (KVKK) | AI/Etik | 1 | 3 | 3 | Yalnızca sentetik veri; LLM'e sadece malzeme/miktar/öncelik gönderilir, kişi bilgisi gönderilmez — **Hafta 10'da uygulandı:** modele giden alanlar `TalepGirdisi.model_icin` ile sınırlı (testli); gönderilen veri kayıtta görülebilir |
| 7 | API anahtarının depoya yüklenmesi | Güvenlik | 1 | 3 | 3 | Ortam değişkeni, `.env` `.gitignore`'da, `.env.example` şablonu |
| 8 | Veritabanı dosyasının bozulması / kaybı | Teknik | 1 | 2 | 2 | Şema migration'da, örnek veri komutla yeniden kurulabiliyor; Hafta 14'te yedekleme özelliği |
