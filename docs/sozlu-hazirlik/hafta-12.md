# Hafta 12 Sözlü Sınav Hazırlığı — Dağıtım Raporu ve Bildirimler

> Modül belgesi: [Rapor-ve-Bildirim.md](../Rapor-ve-Bildirim.md).

## Haftanın 5 sorusu

### 1) Karşılanan ihtiyaç oranını nasıl hesapladın?
Her talep için **sağlam teslim edilen / talep miktarı** (en fazla %100), sonra talepler üzerinden **ortalama**. Neden toplam değil: talepler farklı birimlerde (adet, koli, paket); "400 adet + 300 koli" toplanamaz. Malzeme bazında ise birim aynı olduğu için Σ teslim / Σ talep. Yolda ve planlı miktarı **saymıyorum**: henüz ulaşmamış malzeme ihtiyacı karşılamamıştır. Örnek veride: (1 + 40/60 + 150/500 + 6 × 0) / 9 = **%21,9**; test bu sayıyı birebir denetliyor.

### 2) İsrafı nasıl azalttığını gösterdin?
Üç gösterge: (1) **SKT riski:** son kullanma ≤ 60 gün ya da geçmiş partilerin **depoda kalan** kısmı ve aynı malzemenin açık talebi: "önce bu partiyi gönder". (2) **Atıl stok:** talebi olmayan malzeme: başka yere yönlendirilebilir. (3) **Hasarlı/kayıp:** taşıma kaybı. Bildirimler SKT'si yaklaşanı rapora girmeden ekrana getiriyor; kritik stok ve uzun yoldaki dağıtım da öyle.

### 3) Hangi metrikleri neden seçtin?
Karar soruları üzerinden: "İhtiyaç karşılandı mı?" → ortalama karşılanma + tam/kısmen/ulaşmadı dağılımı. "Neyi eksik?" → malzeme bazında. "Kim geride?" → nokta bazında. "Ne kadar hızlı?" → teslim süresi (ortalama ve medyan: medyan tek bir aşırı geç teslimden etkilenmez). "Yolda kayıp var mı?" → tam teslim oranı. "Ne çürüyecek?" → SKT riski.

### 4) Görseli hangi veriden ürettin?
Grafikler rapor servisinin döndürdüğü nesnelerden (`RaporOzeti`, `MalzemeSatiri`); onlar da `ihtiyac_talebi`, `dagitim_kalemi`, `teslim_kalemi` toplulaştırmasından. Aynı veri yan sekmede tablo olarak da var. Görselde: ölçek 0'dan başlar, yüzde ekseni hep 0–100 (büyütülmez), her çubukta mutlak sayı ("150/500"), durum çubuklarında durumun adı (renk tek başına anlam taşımaz), sayım ekseninde kesirli ara değer yok.

### 5) Yanlış/eksik veri sonucu nasıl etkiler?
- Teslim onayına yanlış sağlam miktar girilirse karşılanma ve ulaşma oranı bozulur: bu yüzden T3 kuralı (sağlam + hasarlı ≤ gönderilen) ve tek, değiştirilemez onay.
- SKT girilmemişse SKT riski hesaplanamaz: özette "SKT girilmemiş gıda/sağlık kalemi" sayısı ayrı gösteriliyor, sessizce yok sayılmıyor.
- Talebi olmayan malzemede oran tanımsız: sıfıra bölmek yerine "-".
- Kritik seviye girilmemişse (0) kritik stok bildirimi çıkmaz: bu bir veri eksikliği, kural değil.

## Aşama 1 — Bir bildirimin yolculuğu
1. `AnaPencere.bildirim_sayisini_guncelle` → `BildirimServisi.okunmamis_sayisi(token)` → `bildirimler(token)`.
2. Rol ve depo: Depo yalnızca kendi deposunun BK, BS, BY'si; Kurum BT, BY, BE, BK; Yönetici hepsi.
3. Her kural kendi SQL'i (ör. BT: `durum = 'Bekliyor' AND oncelik >= 3 AND talep_tarihi <= şimdi - 3 gün`).
4. `bildirim_okundu`'dan okunanlar işaretlenir; okunmamış ve kritik önce sıralanır.
5. Düğme "Bildirimler (n)" olur; `after(60 000)` ile kendini yeniden planlar; pencere kapanınca `after_cancel`.

## Aşama 2 — Kararlar
| Karar | Neden | Alternatif |
|---|---|---|
| Bildirim saklanmaz, hesaplanır | Veriyle çelişemez; durum düzelince kalkar | Tabloya yazmak: "stok tamamlandı ama bildirim duruyor" |
| Okundu anahtarı seviyeyi içerir | Durum ağırlaşınca yeniden dikkat çekilsin | Bir kez okununca hep gizli |
| Grafikler Canvas | Ek paket yok, exe küçük | matplotlib: güzel ama büyük bağımlılık |
| Talep bazında ortalama | Birimler karışmaz | Ağırlıklı toplam: birim karışır |
| Medyan da gösterilir | Aykırı değere dayanıklı | Yalnız ortalama |
| CSV (UTF-8 BOM, `;`) | Türkçe Excel doğrudan açar | Virgül ayraç: Türkçe Excel tek sütun yapar |

## Aşama 3 — Satır düzeyi: `RaporServisi.ozet` çekirdeği
```python
talepler = self._talep_teslimleri()                                    # her talep: miktar, teslim, yolda
oranlar = [min(t["teslim"] / t["miktar"], 1.0) for t in talepler if t["miktar"] > 0]   # 1
tam = sum(1 for t in talepler if t["teslim"] >= t["miktar"] - 1e-9)    # 2
hic = sum(1 for t in talepler if t["teslim"] <= 0)                     # 3
ortalama = round(statistics.mean(oranlar) * 100, 1) if oranlar else None   # 4
```
1. `min(..., 1.0)`: fazla teslim (ör. yuvarlama) %100'ü aşmasın; `miktar > 0`: sıfıra bölme yok.
2. `- 1e-9`: kesirli kg'da 99,999999 tam sayılsın.
4. Talep yoksa `None` → ekranda "-" (0 yazmak "hiç karşılanmadı" gibi yanıltırdı).

**Silsen ne olur?** 1'de `min` silinirse bir talep %120 olabilir, ortalama şişer. 4'te `if oranlar` silinirse boş veritabanında `StatisticsError`.

## Teorik kavramlar
- **Toplulaştırma:** SUM/COUNT/AVG ve GROUP BY; birim ve ağırlık tutarlılığı.
- **Görselleştirme:** sıfırdan başlayan ölçek, tek seri tek renk, renk + etiket, tablo görünümü.
- **Raporlama:** metrik = karar sorusunun cevabı; tanım belgede yazılı ve testli.

## Sık yapılan hatalar (bende olmamalı)
| Hata | Önlem |
|---|---|
| Yanıltıcı görsel | 0–100 sabit ölçek, mutlak sayı etiketi, durum adı |
| Yanlış toplulaştırma | Birimler toplanmaz; talep bazında ortalama |
| Eksik veriyi göz ardı etmek | "-" ve "SKT girilmemiş kalem" sayısı; elle hesaplanmış test değerleri |
