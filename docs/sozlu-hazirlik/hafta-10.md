# Hafta 10 Sözlü Sınav Hazırlığı — Yapay Zekâ Bileşeni: Dağıtım Önceliği ve Rota Önerisi

> **Temel ilke (kılavuz):** Açıklayamadığım kod başarılı sayılmaz. Bu hafta yapay zekâ ürünün çekirdek işlevi: istemi ve çıktı işlemeyi **ben tasarladım**, açıklayabilmeliyim.
> Ayrıntılı modül belgesi: [Yapay-Zeka-Bileseni.md](../Yapay-Zeka-Bileseni.md)

---

## Haftanın 5 sorusu

### 1) Önceliği neye göre belirledin?
Beş ölçüt, önem sırasıyla:
1. **Hayati risk:** noktanın öncelik seviyesi (Kritik > Yüksek > Orta > Düşük) ve malzemenin türü (su, bebek maması, ilk yardım, barınma önce).
2. **Etkilenen kişi sayısı** (nüfus).
3. **Bekleme süresi** (gün).
4. **Karşılanabilirlik:** stok yoksa gönderim şimdi yapılamaz; listede kalır ama hayati değilse üste çıkmaz.
5. **Rota süresi:** uzun yol, aracın erken çıkması gerektiğini söyler; tek başına belirleyici değil.

Aynı ölçütler iki yerde: **istemde** (modele anlatılıyor) ve **kural tabanlı puanda** (formül: öncelik 10–40, nüfus ≤ 20, bekleme ≤ 20, karşılanabilirlik ≤ 10, yol ≤ −10).

### 2) Yapay zekâ önerisini rota ile nasıl birleştirdin?
- **Girdide:** her talep için eşleştirme önerisinin en yakın deposundan ihtiyaç noktasına `yol_km` ve `yol_sure_dk` modele gidiyor (Hafta 9 `RotaServisi.depo_nokta_rotasi`). Önbellekte harita servisinden gelen rota varsa o, yoksa kuş uçuşu × 1,3 tahmin; hangisi olduğu da `rota_kaynagi` alanında. Model süreyi gerekçesinde kullanabiliyor.
- **Çıktıda:** tablonun her satırında depo ve yol (km · süre) görünüyor.
- **Planlamada:** "Dağıtımı Planla" seçili talep için eşleştirme önerisini dağıtım olarak planlıyor; sonra Rota sayfasında yola çıkarılıyor.
- Öneri hazırlanırken harita servisine **yeni istek gönderilmiyor**: 20 talep = 20 istek olurdu, hız sınırı dolar ve ekran bekler.

### 3) İstemini nasıl tasarladın?
- **Sistem istemi:** rol ("afet lojistik koordinasyon asistanı"), amaç, "kararı insan verir", ölçütler önem sırasıyla ve örnekli, ölçülebilir kurallar (uydurma/atlama/çift yok, sıra 1'den ardışık, puan 0–100 ve sırayla tutarlı, gerekçe ≤ 250 karakter ve yalnızca veriden).
- **Kullanıcı mesajı:** veri `<talepler>…</talepler>` etiketinde JSON; talepler id sırasıyla, yani aynı veri = aynı istem.
- **Biçim istemle değil şemayla:** `output_config.format` ile JSON şeması. Modelin serbest metin yazıp benim onu ayrıştırmam gerekmiyor.
- **Sürüm:** `ISTEM_SURUMU = "v1"`; her kayıtta saklanıyor. İstemi değiştirirsem sürümü artırırım ve eski önerilerin hangi istemle üretildiği bilinir.
- **Kişisel veri yok:** yalnızca nokta adı, malzeme, sayılar.

### 4) Yapay zekâ çıktısı hatalıysa ne yapıyorsun?
Üç katman:
1. **Hiç yanıt yok** (anahtar yok, 401, 429, zaman aşımı, bağlantı, reddetme, kesilme, bozuk JSON): `YapayZekaHatasi(tur)` → **kural tabanlı sıra** + nedeni ekranda.
2. **Yanıt var ama yanlış:** `cikti_dogrula` D1–D6 → uydurma talep, eksik/çift talep, sıra boşluğu, 0–100 dışı ya da tam sayı olmayan puan, boş/uzun gerekçe, sıra–puan çelişkisi → **red**, kural tabanlı sıra + "D2: atlanan talep: 7".
3. **Yanıt doğru ama şüpheli:** uyarı (reddetmez): Kritik talep Düşük talebin altında, 1. sıradaki talep için stok yok, kural sırasından çok farklı.

Her durumda **kayıt** düşüyor (`yapay_zeka_kaydi`): hatalı ham çıktı da saklanıyor.

### 5) Bu işlevi yapay zekâ olmadan yapabilir miydin, farkı ne?
**Evet, zaten yapıyor:** kural tabanlı puan her zaman var; anahtar yokken uygulama onunla çalışıyor.

| | Kural tabanlı | Yapay zekâ |
|---|---|---|
| Sonuç | Her seferinde aynı, test edilebilir | Değişebilir; doğrulama gerekir |
| Maliyet / internet | Yok | Ücretli, internet ister, 10–60 sn |
| Bağlam | Malzeme türünü bilmez: bebek maması uzun yol yüzünden 4. sıraya düşer; çadır ve kuru gıda eşit puan | Malzeme türü, eksik stok ve "ilk hangi araç" birlikte tartılır |
| Açıklama | "Kritik · 1200 kişi · 56 gün · yol 47,5 km" | Doğal dilde gerekçe ve genel değerlendirme |
| Hata | Formül hatası herkesi aynı etkiler, ama görünür | Uydurma/eksik çıktı olabilir → D1–D6 |

Bu yüzden ikisi yan yana: yapay zekâ sırası, "Kural" sütunu ve ▲▼ farkı.

---

## Aşama 1 — Genel kavrayış: "Öneri Üret"e basınca

1. `oneri_sayfasi.py` → `OncelikServisi.girdi_hazirla(token)` (**ana iş parçacığı**, veritabanı): yetki (`oneri` modülü), açık talepler, her biri için `EslestirmeServisi.oneri` (depo, karşılanabilir, eksik) ve `RotaServisi.depo_nokta_rotasi` (km, süre), kural puanı.
2. **Ayrı iş parçacığı:** `yapay_zekaya_sor(girdi)` → `ClaudeIstemcisi.yapilandirilmis_yanit(SISTEM_ISTEMI, istem_metni, CIKTI_SEMASI)` → `client.beta.messages.create(...)`. Düğme kilitli, imleç "bekle", pencere donmaz. Sonuç bir kuyruğa (`queue.Queue`) konur.
3. Ana iş parçacığı `after(150)` ile kuyruğa bakar; sonuç gelince `sonuclandir(token, girdi, yanit, hata)`: doğrulama → yapay zekâ sırası ya da kural tabanlı → kayıt (`islem` transaction).
4. Tablo, gerekçe, genel değerlendirme, uyarılar; kaynak etiketi yeşil (yapay zekâ) ya da turuncu (kural).

**Neden iki iş parçacığı?** Claude düşünerek yanıt verir; 10–60 saniye sürebilir. Ana iş parçacığında olsa pencere "yanıt vermiyor" olurdu. SQLite bağlantısı oluşturulduğu iş parçacığında kullanılmalı; bu yüzden ağ ayrı, veritabanı ana iş parçacığında.

## Aşama 2 — Modül düzeyi: kararlar

| Karar | Neden | Alternatif ve neden seçmedim |
|---|---|---|
| Resmi `anthropic` SDK | Hata sınıfları, yeniden deneme, zaman aşımı hazır; API değişikliklerini SDK izliyor | `urllib` ile elle HTTP (Hafta 9'daki gibi): yapılabilirdi ama hata türlerini ve başlıkları kendim izlemem gerekirdi |
| JSON şemalı çıktı | Biçim garanti; ayrıştırma basit | "JSON döndür" diye istemek: model bazen açıklama metni ekler |
| Şemaya ek kod doğrulaması (D1–D6) | Şema biçimi, kod anlamı denetler (uydurma id'yi şema yakalayamaz) | Yalnızca şemaya güvenmek: kılavuzdaki "AI çıktısını körlemesine kullanmak" |
| Kural tabanlı yedek | Anahtar/internet yoksa, hata olursa uygulama çalışır; karşılaştırma ölçütü | Hata mesajı verip durmak: afet anında öneri hiç olmazdı |
| Kayıt tablosu | "Neden bunu önerdi?" sonradan da cevaplanır | Yalnızca ekranda göstermek: iz kalmazdı |
| Planlama insan onayıyla, öneri yeniden hesaplanarak | Yapay zekâ yalnızca sırayı önerir; miktar ve depo Hafta 7 kurallarıyla | Yapay zekânın planlamayı kendisinin yapması: yanlış bir öneri doğrudan stok hareketine dönüşürdü |
| Rota önbellek/tahmin (servise sormadan) | Hız sınırı ve bekleme | Her talep için harita servisi |
| `effort: medium` | 7–20 talep için yeterli derinlik, daha kısa bekleme | `high`: daha yavaş, ölçülmüş bir kazanç yok |
| `fallbacks: "default"` | Model güvenlik nedeniyle reddederse uygun modelle yeniden denenir | Yok: reddetmede doğrudan kural tabanlı (o da var, zincir reddederse) |

## Aşama 3 — Satır düzeyi

### A) `cikti_dogrula` (`backend/services/oncelik_servisi.py`) — çekirdeği

```python
siralama = veri.get("siralama")
if not isinstance(siralama, list) or not all(isinstance(s, dict) for s in siralama):   # 1
    raise GecersizCikti(["'siralama' bir liste değil"])
beklenen = {t.talep_id for t in girdi.talepler}                                          # 2
for i, s in enumerate(siralama, 1):
    tid, sira, puan, gerekce = s.get("talep_id"), s.get("sira"), s.get("puan"), s.get("gerekce")
    if not isinstance(tid, int) or isinstance(tid, bool): ...                              # 3
    if tid not in beklenen: bulgular.append("D1: ... uydurma")                             # 4
    if not isinstance(puan, int) or isinstance(puan, bool) or not 0 <= puan <= 100: ...    # 5 (D4)
...
ciftler = sorted({t for t in gorulen if gorulen.count(t) > 1})                             # 6 (D2)
eksikler = sorted(beklenen - set(gorulen))                                                 # 7 (D2)
if sorted(siralar) != list(range(1, len(siralama) + 1)): ...                               # 8 (D3)
if bulgular: raise GecersizCikti(bulgular)                                                 # 9
for ust, alt in zip(satirlar, satirlar[1:]):                                               # 10 (D6)
    if ust["puan"] < alt["puan"]: raise GecersizCikti([...])
```

| Satır | Ne yapar |
|---|---|
| 1 | Şema olsa da yapıya güvenmiyorum: liste mi, elemanları sözlük mü? |
| 2 | Girdideki talep kimlikleri: modelin yalnızca bunları kullanması gerekiyor. |
| 3 | `isinstance(True, int)` Python'da **True** döner (bool, int'in alt sınıfı); bu yüzden bool ayrıca dışlanıyor. |
| 4 | D1: uydurma talep. |
| 5 | D4: `"90"` (metin), `75.5`, `True`, `150` reddedilir. |
| 6–7 | D2: çift ve eksik talep: küme farkı. |
| 8 | D3: sıralar 1..N'nin tam karşılığı mı? (boşluk ya da tekrar yok) |
| 9 | Bulgular **toplanıp birlikte** raporlanır: ekranda hepsi görünür, ilk hatada durulmaz. |
| 10 | D6: komşu satırlar karşılaştırılır; üstteki puan düşükse çelişki. |

**"Bu satırı silsen ne olur?"**

| Değişiklik | Sonuç |
|---|---|
| 4 silinir | Model olmayan bir talep uydurursa `talep[...]` sözlüğünde `KeyError` → program çöker. `test_d1_uydurma_talep` kırmızı. |
| 3'te `isinstance(tid, bool)` silinir | `true` talep_id 1 gibi kabul edilir. |
| 7 silinir | Model bir talebi "unutursa" o talep listeden sessizce kaybolur: en kötü hata, çünkü görünmez. |
| 9'da `raise` yerine `return` | Hatalı çıktı kullanılır. |

### B) `ClaudeIstemcisi.yapilandirilmis_yanit` — hata sırası

```python
except Exception as hata:
    cevrilen = self._cevir(hata, anthropic)
    if cevrilen is None:      # tanımadığım hata: yutma, yükselt
        raise
    raise cevrilen from None
```
`_cevir` içinde sıra: `APITimeoutError` → `APIConnectionError` → `AuthenticationError/PermissionDeniedError` → `RateLimitError` → `BadRequestError/NotFoundError` → `APIStatusError`. **Neden bu sıra?** `APITimeoutError`, `APIConnectionError`'ın alt sınıfı; `RateLimitError` vb. `APIStatusError`'ın alt sınıfı. Genel olanı önce yazsam özel olanlar hiç yakalanmazdı (Hafta 9'daki `OSError` sırasıyla aynı ders).

**İzini sür:** Anahtar yok → `girdi_hazirla` 7 talep → `yapay_zekaya_sor` → `ANAHTAR_YOK` → `sonuclandir(hata=...)` → `neden = "yapay zekâ API anahtarı tanımlı değil"`, `durum = "kural"` → kayıt → ekran: Karlıova çadır (85) 1., kuru gıda (85) 2., battaniye (82) 3., bebek maması (77) 4. (Şekil 1).

---

## Teorik kavramlar
- **Model / LLM API:** Büyük dil modeline HTTPS üzerinden istek: sistem istemi + mesajlar → yanıt. Ücret token (metin parçası) sayısına göre; yanıtla birlikte `usage` (giriş/çıkış token) gelir, kayıtta saklıyorum.
- **İstem tasarımı:** Rol, amaç, ölçütler, ölçülebilir kurallar, verinin ayrı ve etiketli verilmesi, çıktı biçiminin şemayla sabitlenmesi; istemin sürümlenmesi.
- **Çıktı doğrulama:** Model olasılıksal çalışır; aynı soruya farklı ve bazen yanlış yanıt verebilir. Biçim (şema) + anlam (kod kuralları) + şüphe (uyarı) katmanları.
- **Etik / şeffaflık:** Kaynak her zaman görünür, karar insanda, kayıt silinmez, kişisel veri gönderilmez, yapay zekâsız yol her zaman açık.

## Sık yapılan hatalar (bende olmamalı)
| Hata | Bendeki önlem |
|---|---|
| AI çıktısını körlemesine kullanmak | D1–D6 + uyarılar; kural sırasıyla yan yana |
| İstemi belgelememek | `SISTEM_ISTEMI` kodda, `ISTEM_SURUMU`, [Yapay-Zeka-Bileseni.md](../Yapay-Zeka-Bileseni.md) §4, AI günlüğü Kayıt 23 |
| Hatalı çıktıyı yönetmemek | 11 hata türü + red; her durumda kural tabanlı ve nedeni; kayıt |

## Soru bankası — kısa cevaplar
| Soru | Cevabım |
|---|---|
| Neden Claude, neden bu model? | Gerekçeli sıralama akıl yürütme işi; Opus 5.5 güncel ve varsayılan model. `LLM_MODEL` ile değiştirilebilir. |
| Model "düşünüyor" mu? | Opus 5.5'te düşünme hep açık; derinliği `effort` ile ayarlıyorum (`medium`). Düşünme metni yanıtta boş gelir; ben yalnızca metin bloğundaki JSON'u alıyorum. |
| Aynı soruya farklı yanıt verirse? | Olabilir. Bu yüzden doğrulama, uyarı ve kural sütunu var; her yanıt kayıtta. |
| Ücret? | Token başına (Opus 5.5: 1 milyon giriş tokenı 4 $, çıkış 20 $; düşünme çıkış sayılır). 7 talepte giriş yaklaşık 2 bin token, çıkış birkaç bin: bir öneri birkaç sent. Kesin değer kayıttaki token sayılarından hesaplanır. |
| Prompt injection? | Veri bizim veritabanımızdan geliyor (nokta adları, sayılar); kullanıcı serbest metni yok. Yine de çıktı doğrulanıyor; model uydurma id yazsa da işlem yapılmıyor. |
| Testlerde neden gerçek model yok? | Ücret, internet, anahtar gerekir; sonuç değişir; hata durumları istendiğinde üretilemez. Sahte SDK + gerçek SDK hata sınıfları. Gerçek API ile: geçersiz anahtar → 401 doğru yakalandı. |
