# Final Savunma — Konuşma Notları

Sunum: [Savunma-Sunumu.pdf](Savunma-Sunumu.pdf) (kaynak: [Savunma-Sunumu.html](Savunma-Sunumu.html)) · Demo: [Savunma-Demo-Senaryosu.md](../Savunma-Demo-Senaryosu.md) · Soru hazırlığı: [sozlu-hazirlik/hafta-15.md](../sozlu-hazirlik/hafta-15.md)

**Süre planı (≈ 20 dk):** slaytlar 1–11 ≈ 8 dk → canlı demo (slayt 12) ≈ 10 dk → slayt 13–14 ≈ 2 dk → sorular.
Notlar ipucudur, okunmaz; her slaytta tek bir mesaj var (kalın yazılan).

| Slayt | Mesaj | Söylenecekler (kendi cümlelerimle) |
|---|---|---|
| 1 | **Ne yaptım** | Proje adı, ders; bir cümleyle: bağıştan teslime malzemeyi izleyen, internetsiz çalışan masaüstü uygulaması. |
| 2 | **Afette üç soru** | Ne nerede, ne nereye, ulaştı mı. Bağlantı olmayabilir: bu yüzden masaüstü ve SQLite. |
| 3 | **Tek akış** | Soldan sağa bir bağışın yolculuğu; her kutunun altında hafta numarası. Kimlik her şeyin önünde, veritabanı altında. |
| 4 | **Katmanlar** | Arayüz SQL yazmaz; iş kuralları servislerde ve testli. Bedeli tek bilgisayar; ölçeklendirmeyi sona bırakıyorum. |
| 5 | **Roller** | Üç rol; yetki backend'de. Parola düz saklanmaz (PBKDF2), kilit, vardiya kadar oturum. |
| 6 | **Kurallar** | Bir örnek anlat: rezerve stok (Hafta 8'de entegrasyon testinin bulduğu hata). "Stok = hareketlerin toplamı" cümlesini vurgula. |
| 7 | **Yapay zekâ öneri verir, karar insanda** | Neden yapay zekâ (çok etken + gerekçe), neden güvenmiyorum (D1–D6, kural tabanlı yedek, kayıt). Kişisel veri gitmiyor. |
| 8 | **35 / 40** | Bağışçının sorusu. Hasarlı teslim; eksik miktar talebe geri döner; FIFO bir tahmin ve ekranda yazıyor. |
| 9 | **%21,9 → %32,4** | Neden ortalama (birimler toplanamaz), neden yolda olan sayılmaz. İsraf göstergeleri. |
| 10 | **Testler kötü girdiyi de deniyor** | Sayılar; üç hata hikâyesinden birini anlat (önerim: `nan` ya da temiz kurulumda bulunan `main.py`). |
| 11 | **Kullanıma hazır** | Exe, kaynaktan kurulum, anahtarların depoda olmadığı; belgeler koddan güncel tutuluyor. |
| 12 | **Demo** | Uygulamaya geç (DEMO kısayolu); `Savunma-Demo-Senaryosu.md` adımları. Bir şey ters giderse: kısayolu yeniden aç ya da final ekran görüntüleri. |
| 13 | **Dürüst değerlendirme** | İyi giden / eksik / yeniden yapsam; ölçeklendirme yolu (servis katmanı aynı, veri ve arayüz değişir). |
| 14 | **Sorular** | GitHub ve v1.0.0; başlangıç noktası teknik dokümantasyon. |

**Sunumdan önce (10 dk):**
1. `python -m unittest tests.test_final_senaryo` (backend) → OK: demodaki sayılar doğru.
2. Masaüstünde DEMO kısayolunu bir kez aç/kapat (exe ilk açılışta birkaç saniye sürer).
3. PDF'i tam ekran aç; demo için Alt+Tab ile uygulamaya geç.
4. Parolaları ekranda değil kâğıtta tut.
