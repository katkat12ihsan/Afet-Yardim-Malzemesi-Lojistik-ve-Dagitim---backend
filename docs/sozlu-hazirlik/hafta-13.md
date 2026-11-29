# Hafta 13 Sözlü Sınav Hazırlığı — Test ve Hata Ayıklama

> Belgeler: [Test-Raporu.md](../Test-Raporu.md) · [Hata-Kaydi.md](../Hata-Kaydi.md) · test dosyası `tests/test_sinir_durumlari.py`.

## Haftanın 5 sorusu

### 1) Birim ve entegrasyon testi farkı nedir?
**Birim testi** tek bir parçayı tek başına dener: ör. `EnvanterServisi.stok_cikisi` stoğu eksiye düşürüyor mu (K1)? Hızlıdır, hata nerede ise orayı gösterir. **Entegrasyon testi** parçaları birlikte dener: bağış → talep → eşleştirme → yola çıkış → teslim → rapor. Hafta 8'deki iki hata (rezerve stok, birim değişikliği) **birim testlerinde görünmüyordu**; her modül kendi içinde doğruydu, hata modüllerin sınırındaydı. Bende 188 birim, 33 sınır/hata, 7 uçtan uca test var; arayüzde 13 duman testi.

### 2) Hangi senaryoları test ettin, neden?
Önce **kritik iş kuralları** (stok eksiye düşmez, fazla gönderim yok, teslim tek ve değiştirilemez), çünkü bunlar bozulursa veri yanlış olur. Sonra **kullanıcının yazabileceği her şey**: boş, negatif, `nan`, `1e3`, 31 Şubat, bugün/dün tarihli son kullanma. Sonra **yetki**: Depo görevlisi başka deponun bağışını göremez, pasif hesabın açık oturumu kapanır. En son **sorunlu yol**: mutlu yol Hafta 8'de vardı; bu hafta eksik/hasarlı teslim zincirini baştan sona denedim.

### 3) Bir sınır durumu (edge case) örnekle.
`MAKS_TEK_HAREKET = 100.000`: tam 100.000 kabul, 100.000,001 red (sınırın kendisi ve bir fazlası). Bir diğeri: `0,0004` kg üç basamağa yuvarlanınca 0 olur ve "0'dan büyük olmalı" ile reddedilir. Tarihte: son kullanma **bugün** ise kabul (bugün hâlâ kullanılabilir), **dün** ise red. Ad karşılaştırmasında: "İlkay Işık" ile "ilkay  ışık" aynı bağışçı (Türkçe büyük/küçük harf + fazla boşluk).

### 4) Bulduğun bir hatayı nasıl ayıkladın? (H13-1)
1. **Belirti:** miktar kutusuna `nan` yazınca "sayı olmalı" mesajı yerine `ValueError`; exe'de düğme hiçbir şey yapmıyor.
2. **Yeniden üretme:** küçük betik, iki birimde (adet, kg) 6 girdi.
3. **İzleme:** `float("nan")` hata vermiyor; NaN her karşılaştırmada `False` olduğu için `< 0`, `== 0`, `> 100.000` denetimlerinin hepsinden geçiyor; adet'te `int(nan)` çöküyor.
4. **Hipotezi doğrulama:** "kg'da stoğa NaN yazılıyor" sandım; eski sürümü ayrı çalışma kopyasında çalıştırınca SQLite'ın NaN'ı NULL saklayıp NOT NULL kısıtıyla reddettiği çıktı. Açıklamayı düzelttim.
5. **Düzeltme:** metin yalnızca `-?[0-9]+(\.[0-9]+)?` olabilir + `math.isfinite`.
6. **Regresyon testi:** 11 metin × 2 birim; eski kodda kırmızı, yenide yeşil.

### 5) Neden %100 kapsam hedeflenmez?
Kapsam "satır en az bir kez çalıştı" demektir, "doğru sonuç verdi" demek değil. `nan` hatası (H13-1) %91 kapsamlı kodda vardı: o satırlar çalışıyordu ama yanlış girdiyle hiç denenmemişti. Son yüzdeleri kapatmak için yapay testler gerekir (ör. bozuk migration dosyası üretmek), bakım yükü getirir, gerçek bir riski azaltmaz. Hedefim: kritik kurallar ve hata yolları neredeyse tamamen, toplam makul (%96, demo betikleri hariç; tüm paket %93).

## Aşama 1 — Bir testin yolculuğu: `test_hasarli_teslim_rapora_bildirime_ve_bagis_izine_yansir`
1. `Sistem.setUp`: bellek içi veritabanı, migration'lar, örnek veri, main.py'deki servis zincirinin aynısı.
2. 50,5 kg Un bağışı → 40 kg talep → eşleştirme → **yola çıkış** (stok 10,5'e düşer).
3. Teslim: önce 35 sağlam + 6 hasarlı (toplam 41 > 40) **reddedilmeli** (T3); sonra 35 sağlam + 2,5 hasarlı.
4. Rapor: talep "kısmen", Un karşılanma %87,5 (35/40, elle hesap); hasarlı/kayıp listesinde Un.
5. Bildirim: Kurum'da `teslim:<id>` (Hasarlı teslim: Yayladere).
6. Bağış izi: 40 dağıtımda (sağlam 35), 10,5 depoda. **H13-3 burada çıktı:** "ulaşan" önce 40 dönüyordu.
7. İkinci onay denemesi reddedilir; stok = hareketlerin toplamı.

## Aşama 2 — Kararlar
| Karar | Neden | Alternatif |
|---|---|---|
| Sınır testleri ayrı dosyada | Hangi testin "kötü girdi" için olduğu belli; kapsam raporuyla eşleşir | Her servisin test dosyasına dağıtmak |
| Her düzeltilen hataya kalıcı test | Regresyon: hata geri gelirse kırılır | Elle denemek: unutulur |
| Tek örnek yerine genel kural testi ("her rol × her bildirim") | H12-1'in kardeşi H13-5'i ilk çalıştırmada buldu | Yalnızca bildirilen örneği test etmek |
| Beklenmeyen hata için `report_callback_exception` + `hata.log` | Exe'de konsol yok; hata görünür ve kayıtlı olmalı | Her düğmeye `try/except Exception`: hataları yutar |
| Kapsamı iki sayıyla raporlamak (%93 / %96) | Alt süreçte çalışan betikler aracın göremediği yerde; gizlemek yanıltır | Yalnızca yüksek sayıyı yazmak |
| Gerçek API'ye testte gitmemek | Ücretli, ağa bağlı, tekrarlanamaz | Canlı testler: yavaş ve kararsız |

## Aşama 3 — Satır düzeyi: `EnvanterServisi._sayi`
```python
if isinstance(deger, bool):                              # 1
    raise DogrulamaHatasi(f"{alan} sayı olmalı.")
if isinstance(deger, str):
    deger = deger.strip().replace(",", ".")              # 2
    if not deger:
        raise DogrulamaHatasi(f"{alan} boş olamaz.")
    if not _SAYI_METNI.fullmatch(deger):                 # 3
        raise DogrulamaHatasi(f"{alan} sayı olmalı (ör. 25 ya da 12,5).")
try:
    sayi = float(deger)
except (TypeError, ValueError):                          # 4
    raise DogrulamaHatasi(f"{alan} sayı olmalı.") from None
if not math.isfinite(sayi):                              # 5
    raise DogrulamaHatasi(f"{alan} sayı olmalı.")
return round(sayi, 3)                                    # 6
```
1. `True` Python'da 1'dir; yanlışlıkla onay kutusu değeri gelirse "1 adet" olmasın.
2. Türkçe ondalık virgül; baştaki/sondaki boşluk.
3. `fullmatch`: metnin **tamamı** kalıba uymalı (`match` olsaydı "12abc" geçerdi).
4. `None`, liste gibi değerler; `from None`: kullanıcıya iç hata zinciri gösterilmez.
5. Koddan doğrudan `float("nan")` gelirse (metin değilse 3. adım çalışmaz).
6. Kesirli kg'da 0,1 + 0,2 = 0,30000000000000004 gibi taşmalar birikmesin.

**Silsen ne olur?** 3'ü silersen `nan` yeniden çöker, `1e3` 1000 olur. 5'i silersen arayüz değil ama başka bir modül `float("nan")` gönderirse kg'da `IntegrityError`.

## Teorik kavramlar
- **Test piramidi:** çok sayıda hızlı birim testi, daha az entegrasyon, en az uçtan uca/arayüz.
- **Edge case:** sınırın kendisi, bir fazlası/eksiği, boş, çok büyük, biçimsiz, Türkçe karakter.
- **Regresyon:** düzeltilen hatanın geri gelmesi; her düzeltmeye test.
- **Test kapsamı (coverage):** satır ve **dal** kapsamı (`--branch`: `if`'in iki kolu da çalıştı mı?).

## Sık yapılan hatalar (bende olmamalı)
| Hata | Önlem |
|---|---|
| Yalnızca mutlu yolu test etmek | `test_sinir_durumlari.py`: 33 kötü girdi/hata senaryosu; sorunlu teslim zinciri |
| Testleri sona bırakmak | Her hafta modülüyle birlikte test yazıldı (Hafta 4'ten beri); Hafta 13 eksikleri kapattı |
| Hataları belgelememek | `Hata-Kaydi.md`: 11 düzeltilen + 6 bilinen; her birinin testi |
