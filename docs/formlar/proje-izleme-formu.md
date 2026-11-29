# 6. Proje İzleme Formu

| Öğrenci | Numara | Proje (Kod/Ad) | Tarih |
|---|---|---|---|
| İhsan Katkat | 251161036 | P16 · Afet Yardım Malzemesi Lojistik ve Dağıtım | 28.11.2026 |

| Modül | Planlanan Hafta | Durum | Tamamlanma % | Not |
|---|---|---|---|---|
| Proje iskeleti, mimari, ER | 3 | Tamamlandı | 100 | frontend/backend ayrımı, katmanlı mimari |
| Veritabanı ve veri erişim katmanı | 4 | Tamamlandı | 100 | 11 tablo, 15 indeks, CRUD, 19 test |
| Kimlik doğrulama ve kullanıcı/rol | 5 | Tamamlandı | 100 | PBKDF2 parola, oturum token'ı, 3 rol, 38 test |
| Envanter yönetimi | 6 | Tamamlandı | 100 | Stok hareketi tablosu, 8 iş kuralı, 3 sekmeli ekran, 22 test |
| Bağış girişi | 7 | Tamamlandı | 100 | 8 iş kuralı (B1–B8); stoğa Envanter'in giriş yolundan, tek transaction |
| İhtiyaç eşleştirme | 7 | Tamamlandı | 100 | En yakın depo önerisi, fazla/eksik, Stok–Talep Dengesi, dağıtım durumu (E1–E9) |
| **Ara sürüm entegrasyonu (vize)** | 8 | Tamamlandı | 100 | `v0.6.0` etiketi; uçtan uca entegrasyon testi; 2 entegrasyon hatası düzeltildi (K9, K7); 101 + 5 test |
| Rota / dağıtım planı (harita API) | 9 | Tamamlandı | 100 | OpenRouteService; 9 hata türü, önbellek, hız sınırı; servis yoksa kuş uçuşu tahmin; Rota sayfası ve çizim; 22 + 1 test. Geçerli anahtarla canlı deneme öğrenci anahtarı tanımlayınca yapılacak |
| Yapay zekâ önerisi | 10 | Tamamlandı | 100 | Claude (JSON şeması), istem v1, doğrulama D1–D6 + uyarılar, kural tabanlı yedek, şeffaflık kaydı, öneri sayfası; 27 + 1 test. Geçerli anahtarla canlı deneme öğrenci anahtarı tanımlayınca yapılacak |
| Takip ve şeffaflık | 11 | Tamamlandı | 100 | Takip kaydı (hareket kaynağı), teslim onayı T1–T6, eksik teslim talebi yeniden açar, bağış izi (FIFO), şeffaflık özeti; 17 + 2 test |
| Şeffaflık raporu ve bildirimler | 12 | Tamamlandı | 100 | Metrikler (talep bazında ortalama, malzeme/nokta), Canvas grafikleri, israf, CSV; 5 bildirim kuralı, okundu; 13 + 2 test |
| Test ve hata ayıklama | 13 | Tamamlandı | 100 | 33 sınır/hata testi (toplam 227 + 13); dal kapsamı %96; H13-1…H13-5 düzeltildi, her birine regresyon testi; 6 bilinen hata kayıtlı |
| Dokümantasyon, arayüz iyileştirme, dağıtım | 14 | Tamamlandı | 100 | Teknik dokümantasyon + Servis API (koddan, testli); README temiz ortamda; arama/klavye/üst bant; `dagitim/exe_derle.ps1`; H14-1…3 düzeltildi; 243 + 15 test |
| **Final entegrasyon ve savunma** | 15 | Tamamlandı | 100 | `v1.0.0`; demo test olarak (`test_final_senaryo.py`), GUI provası, temiz kurulum; sunum (14 slayt), konuşma notları, jüri soruları; 245 + 15 test |
