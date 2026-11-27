# Yapay Zekâ Bileşeni — Dağıtım Önceliği ve Rota Önerisi (Hafta 10)

**Amaç:** Açık ihtiyaç taleplerini, ihtiyaç ve stok verisine göre **dağıtım önceliğine** sıralamak; her sıra için kısa bir gerekçe ve öneri deposundan noktaya **rota** (km, süre) vermek. Yapay zekâ öneri üretir, **karar insandadır**.

| Parça | Dosya | Görev |
|---|---|---|
| Entegrasyon | `backend/entegrasyon/yapay_zeka.py` | Claude'a istek (resmi `anthropic` SDK), JSON şemalı yanıt, hataları türlere çevirme |
| İş katmanı | `backend/services/oncelik_servisi.py` | Öncelik verisi, kural tabanlı puan, **istem**, **çıktı doğrulama**, rota ile birleştirme, kayıt |
| Veri | `008_yapay_zeka_kaydi.sql`, `repositories/yapay_zeka.py` | Her öneri isteğinin silinmeyen kaydı (şeffaflık) |
| Arayüz | frontend `frontend/oneri_sayfasi.py` | Öneri Üret (ayrı iş parçacığı), tablo, gerekçe, uyarılar, kayıtlar, Dağıtımı Planla |
| Test | `tests/test_oncelik.py` (27), frontend `test_arayuz.py` | Sahte SDK ile her yanıt ve hata türü |

## 1. Akış

```mermaid
flowchart LR
    A[girdi_hazirla<br/>açık talepler + stok + rota] --> B[yapay_zekaya_sor<br/>Claude, JSON şeması]
    B -->|yanıt| C{cikti_dogrula<br/>D1-D6}
    C -->|geçti| D[Yapay zekâ sırası<br/>+ uyarılar]
    C -->|geçmedi| E[Kural tabanlı sıra<br/>+ neden]
    B -->|hata / anahtar yok| E
    D --> F[(yapay_zeka_kaydi)]
    E --> F
    D --> G[Dağıtımı Planla<br/>insan onayı]
    E --> G
```

## 2. Öncelik verisi

Her açık talep (Bekliyor / Kısmen karşılandı) için modele şu alanlar gider. **Kişisel veri yoktur**: kişi adı, telefon, bağışçı bilgisi gönderilmez.

| Alan | Kaynak | Örnek |
|---|---|---|
| `talep_id`, `nokta`, `oncelik`, `nufus` | talep ve ihtiyaç noktası | 6, Kiğı Okul Toplanma Alanı, Yüksek, 450 |
| `malzeme`, `kalan`, `bekleme_gun` | talep (karşılanan düşülmüş), talep tarihi | Hijyen kiti, 100 paket, 53 |
| `karsilanabilir`, `eksik`, `depo` | Eşleştirme önerisi (Hafta 7): uygun stok, en yakın depodan | 90 paket, 10 paket, Genç Ara Depo |
| `yol_km`, `yol_sure_dk`, `rota_kaynagi` | **Rota servisi (Hafta 9)**: önbellekte varsa harita servisi, yoksa kuş uçuşu × 1,3 | 84,1 km, 101 dk, tahmin |
| `kural_puani` | Kural tabanlı puan (aşağıda) | 60 |

Öneri birçok talep için rota istediği için **harita servisine yeni istek gönderilmez** (`servise_sor=False`): önbellek ya da tahmin. Rota sayfasında hesaplanan rotalar önbellekten gelir.

## 3. Kural tabanlı puan (yapay zekâsız yöntem ve karşılaştırma ölçütü)

| Ölçüt | Puan |
|---|---|
| Öncelik | Kritik 40 · Yüksek 30 · Orta 20 · Düşük 10 |
| Nüfus | nüfus / 50, en fazla 20 (1000 kişi = 20) |
| Bekleme | gün × 2, en fazla 20 (10 gün = 20) |
| Karşılanabilirlik | karşılanabilir / kalan × 10 (stok yoksa 0) |
| Yol | − süre_dk / 12, en fazla −10 (2 saatlik yol = −10) |

Puan 0–100. Sıra: puan büyükten küçüğe; eşitlikte uzun bekleyen, sonra küçük `talep_id`. **Kural tabanlı yöntem her zaman çalışır**: anahtar yokken, servis hata verdiğinde ya da yapay zekâ çıktısı doğrulamadan geçmediğinde bu sıra gösterilir. Yapay zekâ sırasının yanında da "Kural" sütunu olarak durur (▲▼ farkı).

**Yapay zekâ ne katıyor?** Kural formülü malzemenin türünü bilmez: Karlıova'da bebek maması (hayati) uzun yol yüzünden 4. sıraya düşer, çadır ve kuru gıda aynı puanı alır. Model malzeme türünü, eksik stoğu ve "ilk hangi araç çıkmalı" gibi bağlamı birlikte tartar ve bunu **gerekçeyle** söyler. Formül ise tekrarlanabilir, ücretsiz ve internetsizdir. İkisi yan yana gösterilir; fark büyükse uyarı çıkar.

## 4. İstem (prompt) — sürüm `v1`

Tam metin: `backend/services/oncelik_servisi.py` → `SISTEM_ISTEMI`. Her kayıtta `istem_surumu` saklanır; istem değişirse sürüm artırılır.

**Tasarım ilkeleri:**
- **Rol ve amaç önce:** "afet lojistik koordinasyon asistanı"; "kararı insan koordinatör verir, sen gerekçeli bir öneri sunarsın".
- **Ölçütler önem sırasıyla ve somut:** hayati risk (öncelik seviyesi + malzeme türü, örnek malzemelerle), nüfus, bekleme, karşılanabilirlik (stok 0 ise ne yapılacağı), rota (süre tek başına belirleyici değil).
- **Ölçülebilir kurallar:** uydurma/atlama/çift yok; sıra 1'den ardışık; puan 0–100 ve sıra ile tutarlı; gerekçe ≤ 250 karakter, yalnızca veriden; kural puanından farklıysa nedenini söyle. Bu kuralların her biri doğrulamada (D1–D6) **kodla da** denetlenir: istem modele söyler, kod kontrol eder.
- **Veri ayrı, etiketli:** kullanıcı mesajında `<talepler> … </talepler>` içinde JSON. Talepler `talep_id` sırasıyla ve sabit anahtar sırasıyla dizilir: aynı veri her zaman aynı istemi üretir (test: `test_istem_belirlenimci_ve_eksiksiz`).
- **Biçim istemle değil şemayla:** yanıt biçimi `output_config.format` JSON şemasıyla sınırlanır (`siralama[]: talep_id, sira, puan, gerekce` + `genel_degerlendirme`, `additionalProperties: false`). Serbest metinden JSON ayıklamak gerekmez.

**Kullanıcı mesajı örneği (kısaltılmış):**
```
Açık talepler (7 adet, JSON):
<talepler>
[{"talep_id": 1, "nokta": "Karlıova Çadır Kent", "oncelik": "Kritik", "nufus": 1200,
  "malzeme": "Çadır (4 kişilik)", "kalan": "20 adet", "bekleme_gun": 56, "karsilanabilir": "20 adet",
  "eksik": "0 adet", "depo": "Solhan Ara Depo", "yol_km": 47.5, "yol_sure_dk": 57.0,
  "rota_kaynagi": "tahmin (kuş uçuşu × 1,3)", "kural_puani": 85}, ...]
</talepler>
Bu talepleri dağıtım önceliğine göre sırala.
```

## 5. Model ve API ayarları

| Ayar | Değer | Neden |
|---|---|---|
| SDK | resmi `anthropic` (≥ 2.14) | Hata sınıfları, yeniden deneme, zaman aşımı hazır; HTTP'yi elle yazmak gerekmez |
| Model | `claude-opus-5-5` (`LLM_MODEL` ile değişir) | Gerekçeli sıralama bir akıl yürütme işi |
| Düşünme | her zaman açık (Opus 5.5); derinlik `effort: medium` (`LLM_EFOR`) | 7–20 talep için orta derinlik yeterli; `high` daha yavaş |
| Çıktı | `output_config.format` = JSON şeması | Yanıt şemaya uyar |
| Reddetme yedeği | `fallbacks: "default"` (beta `server-side-fallback-2026-07-01`) | Model reddederse API uygun bir modelle yeniden dener; zincir reddederse `refusal` |
| Zaman aşımı / yeniden deneme | 90 sn (`LLM_ZAMAN_ASIMI_SN`), `max_retries=1` | Kullanıcı en fazla bir buçuk dakika bekler, sonra kural tabanlı |
| `max_tokens` | 16 000 | Kesilme olursa `kesildi` hatası |
| Anahtar | `LLM_API_ANAHTARI` ya da `ANTHROPIC_API_KEY`; ortam değişkeni veya depo dışındaki `~/AfetLojistik/.env` | Kodda, depoda, logda yok (Hafta 9 ile aynı yol) |

## 6. Çıktı doğrulama — yapay zekâ çıktısı körlemesine kullanılmaz

JSON şeması biçimi garanti eder ama **anlamı** garanti etmez. `cikti_dogrula`:

| Kural | Denetim | İhlal |
|---|---|---|
| D1 | Her `talep_id` girdide var | Uydurma talep → **red** |
| D2 | Her talep tam bir kez | Eksik ya da çift → **red** |
| D3 | `sira` 1..N, benzersiz, ardışık | **red** |
| D4 | `puan` 0–100 tam sayı (`"90"`, `75.5`, `true` kabul edilmez) | **red** |
| D5 | `gerekce` boş değil, ≤ 300 karakter | **red** |
| D6 | Üst sıranın puanı alttakinden düşük değil | **red** |

**Red olursa:** kural tabanlı sıra gösterilir, ekranda "yapay zekâ çıktısı doğrulamadan geçmedi: D2: atlanan talep: 7" gibi neden yazar; hatalı ham çıktı da kayda geçer.

**Uyarılar (reddetmez, koordinatörün dikkatine):** Kritik öncelikli bir talep Düşük öncelikli bir talebin altında; 1. sıradaki talep için stok yok; yapay zekâ sırası kural sırasından çok farklı (en az 3 ya da talep sayısının yarısı kadar).

## 7. Hata yönetimi

| Durum | Tür | Sonuç |
|---|---|---|
| Anahtar yok | `anahtar_yok` | İstek gönderilmez; kural tabanlı ("anahtarı tanımlı değil") |
| `anthropic` paketi kurulu değil | `paket_yok` | Kural tabanlı |
| 401 / 403 | `anahtar_gecersiz` | Kural tabanlı |
| 429 | `hiz_siniri` | SDK bir kez yeniden dener; olmazsa kural tabanlı |
| Zaman aşımı / bağlantı yok | `zaman_asimi` / `baglanti` | Kural tabanlı |
| 400 / 404 / 422 | `istek_hatasi` | Kural tabanlı (model adı ya da istek hatalı) |
| 5xx | `servis_hatasi` | Kural tabanlı |
| `stop_reason: refusal` | `reddedildi` | Kural tabanlı (kategori kayda) |
| `stop_reason: max_tokens` | `kesildi` | Kural tabanlı |
| Metin yok / JSON değil | `yanit_bozuk` | Kural tabanlı |
| Tanımadığımız istisna | — | **Yutulmaz**, yükselir (programlama hatası gizlenmesin) |

**Arayüz donmaz:** yapay zekâ isteği ayrı bir iş parçacığında çalışır (yalnızca ağ). Veritabanı işleri (girdi hazırlama, doğrulama sonrası kayıt) ana iş parçacığında kalır, çünkü SQLite bağlantısı iş parçacıkları arasında paylaşılmaz.

## 8. Şeffaflık ve etik

- **Kayıt:** her istek `yapay_zeka_kaydi` tablosunda: tarih, kullanıcı, model, istem sürümü, talep sayısı, modele giden veri (JSON), ham yanıt, durum (`gecerli` / `gecersiz` / `hata` / `kural`), neden, süre, token sayıları. Arayüzde "Öneri Kayıtları (şeffaflık)" sekmesi.
- **İnsan karar verir:** "Dağıtımı Planla" onay ister ve güncel eşleştirme önerisini yeniden hesaplar (yapay zekâ yalnızca sırayı önerir; miktarı ve depoyu Hafta 7 kuralları belirler).
- **Kaynak her zaman görünür:** "Yapay zekâ (model, süre) — doğrulamadan geçti" ya da "Kural tabanlı öncelik — neden".
- **Kişisel veri gönderilmez**; veri sentetiktir (KVKK, risk analizi madde 6).

## 9. Test yaklaşımı

Testler gerçek modele gitmez (anahtar, internet, ücret gerekmez; sonuç her seferinde aynı). `ClaudeIstemcisi`'ne sahte bir SDK nesnesi verilir; SDK'nın **gerçek hata sınıfları** (`APITimeoutError`, `RateLimitError` …) `httpx2` istek/yanıt nesneleriyle üretilir. Geçerli çıktı, uydurma/eksik/çift talep, tutarsız puan, reddetme, kesilme, bozuk JSON ve her HTTP hatası ayrı testte.

Gerçek API ile elle: geçersiz anahtar → `401` → `anahtar_gecersiz` → kural tabanlı (Şekil 2); 1 ms zaman aşımı → `zaman_asimi`. **Geçerli anahtarla canlı deneme** anahtar tanımlanınca yapılacak.
