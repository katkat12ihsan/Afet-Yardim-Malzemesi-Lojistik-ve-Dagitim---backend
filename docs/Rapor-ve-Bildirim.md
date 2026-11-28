# Dağıtım Raporu ve Bildirimler (Hafta 12)

**Amaç:** Dağıtımın ne kadar işe yaradığını ölçmek (karşılanan ihtiyaç, teslim süresi, ulaşma), israfı görünür kılmak (son kullanma, atıl stok, kayıp) ve dikkat isteyen durumları kullanıcıya bildirmek.

| Parça | Dosya | Görev |
|---|---|---|
| İstatistik | `backend/services/rapor_servisi.py` | Toplulaştırma sorguları, metrikler, israf, CSV |
| Bildirim | `backend/services/bildirim_servisi.py`, `010_bildirim.sql` | Güncel veriden bildirim; okundu bilgisi |
| Ortak | `takip_servisi.depoda_kalan_bagis_kalemleri` | FIFO ile partinin depoda kalan kısmı |
| Arayüz | frontend `rapor_sayfasi.py`, `grafik.py`, `bildirim_penceresi.py` | Kartlar, grafikler, tablolar, CSV; üst bantta bildirim |
| Test | `tests/test_rapor.py` (13), frontend `test_arayuz.py` | Elle hesaplanmış değerlerle |

## 1. Metrikler ve neden bunlar

| Metrik | Tanım | Neden |
|---|---|---|
| **Ortalama karşılanma** | Her talep için min(sağlam teslim / talep, 1); talepler üzerinden **ortalama** | "İhtiyaç karşılandı mı?" sorusunun ana cevabı |
| **Tam / kısmen / ulaşmadı** | Talep sayıları | Ortalamanın gizlediği dağılım (yarı yarıya mı, bir kısmı tam bir kısmı hiç mi?) |
| **Malzeme bazında karşılanma** | Σ sağlam teslim / Σ talep (aynı malzeme = aynı birim) | Hangi malzemede eksik var: bağış kampanyası için |
| **Nokta bazında** | Talep sayısı, tam karşılanan, ortalama karşılanma, son teslim | Hangi nokta geride kaldı |
| **Teslim süresi** | Yola çıkıştan teslim onayına saat; ortalama ve **medyan** | Hız; medyan tek bir çok geç teslimden etkilenmez |
| **Tam teslim oranı** | "Tam" onay / tüm onaylar | Yolda kayıp/hasar sıklığı |
| **SKT riski** | Son kullanma ≤ 60 gün ya da geçmiş partilerin **depoda kalan** kısmı | İsraf: tarihi geçecek malzeme |
| **Atıl stok** | Açık talebi olmayan malzemenin uygun stoğu | İsraf: başka bölgeye/kuruma yönlendirilebilir |
| **Hasarlı/kayıp** | Teslim onaylarından (Hafta 11) | İsraf: taşıma kaybı |

**Toplulaştırma kararları (yanlış toplulaştırmayı önlemek için):**
- **Farklı birimler toplanmaz.** 400 adet su + 120 koli gıda = "520" anlamsızdır. Bu yüzden genel oran **talep bazında ortalama** (her talep eşit ağırlık); malzeme oranı ise aynı birimde olduğu için toplamlardan.
- **Yolda/planlı miktar karşılanmış sayılmaz.** Talep durumu (Hafta 7) planlanan miktarı da sayar; rapor ise yalnızca **ulaşan** sağlam miktarı. İkisi ayrı sütunlarda.
- **Tamamı dağıtılmış parti SKT riski değildir.** SKT'si yaklaşan bir bağışın gerçekten rafta durup durmadığı FIFO ile bulunur.
- **Eksik veri:** talebi olmayan malzeme oran hesabına girmez (sıfıra bölme yerine "-"); SKT'si girilmemiş gıda/sağlık kalemleri sayısı özette ayrı tutulur (SKT riski olarak hesaplanamaz).

**İsrafı nasıl azaltıyor?** SKT riski tablosu aynı malzemenin açık talebini de gösterir: "Konserve, 12 gün kaldı, 40 koli depoda, açık talep var → önce bu parti gönderilmeli." Atıl stok, talebi olmayan malzemeyi; hasarlı/kayıp, taşıma sorununu gösterir. Bildirimler bunları kullanıcı rapora girmeden önüne getirir.

## 2. Örnek veriyle elle doğrulama

9 aktif talep (1 iptal hariç): İçme suyu 400/400 tam; Çadır 40/60 ve Battaniye 150/500 kısmen; diğer 6 talep henüz teslim almadı.
Ortalama = (1 + 0,667 + 0,300 + 0 × 6) / 9 = **%21,9**. Battaniye: 150/500 = **%30** (yolda 200, kalan 150). Teslim süreleri 4 sa 20 dk ve 3 sa 35 dk → ortalama ≈ **4 sa**. Testler bu değerleri birebir denetler.

## 3. Grafikler (Tkinter Canvas, ek paket yok)

- **Talep durumu:** üç çubuk (Tam karşılandı / Kısmen / Henüz ulaşmadı), ayrılmış durum renkleri **ve her çubukta durumun adı**: renk tek başına anlam taşımaz.
- **Malzeme bazında karşılanma:** tek seri, tek renk; ölçek **her zaman 0–100** (en yüksek değere göre büyütülmez, fark abartılmaz); her çubukta "%30 · 150/500" (mutlak sayı da).
- Izgara soluk, değer yazıları metin renginde; çubuğun üzerine gelince koyulaşır ve altta ayrıntı satırı çıkar.
- Aynı veri "Malzeme / Nokta" sekmesinde **tablo** olarak da var (grafiği okuyamayan için, ekran okuyucu ve kopyalama için).
- Renkler veri görselleştirme rehberinin doğrulanmış paletinden; sayım ekseninde ara çizgi tam sayı ("4,5 talep" yazılmaz).

## 4. Bildirimler

| Kod | Kural | Seviye | Kim görür |
|---|---|---|---|
| BK | Stok ≤ kritik seviye | Uyarı; 0 ise Kritik | Herkes (Depo yalnızca kendi deposu) |
| BS | Depoda kalan parti, SKT ≤ 30 gün | Uyarı; geçmişse Kritik | Depo (kendi), Yönetici |
| BT | Yüksek/Kritik nokta, "Bekliyor", ≥ 3 gün | Kritik noktada Kritik, Yüksek'te Uyarı | Kurum, Yönetici |
| BY | Yola çıkalı ≥ 24 saat, teslim onayı yok | Uyarı | Herkes (Depo kendi deposu) |
| BE | Son 7 günde Eksik/Hasarlı teslim | Bilgi | Kurum, Yönetici |

- **Saklanmaz, hesaplanır:** bildirim veriyle çelişemez; stok tamamlanınca "kritik stok" kendiliğinden kalkar.
- **Okundu** bilgisi kullanıcıya özel (`bildirim_okundu`). Anahtar seviyeyi içerir: SKT "yaklaşıyor"dan "geçti"ye dönerse yeni anahtar, yeniden okunmamış.
- **Zamanlama:** ana pencere okunmamış sayısını dakikada bir yeniden hesaplatır (Tkinter `after`); pencere kapanınca zamanlayıcı iptal edilir.
- Seviye her zaman yazıyla (▲ Kritik, ● Uyarı, ○ Bilgi). "İlgili Sayfaya Git" bildirimin sayfasını açar (yetkisi olan sayfa).

## 5. Dışa aktarma

`csv_disari_aktar(token, tur, yol)`: malzeme, nokta, skt, atıl. UTF-8 BOM ve noktalı virgül ayraç, ondalıkta virgül: Türkçe Excel'de çift tıkla doğru açılır.
