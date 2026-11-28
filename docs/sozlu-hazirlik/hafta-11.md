# Hafta 11 Sözlü Sınav Hazırlığı — Takip ve Şeffaflık Modülü

> Modül belgesi: [Takip-ve-Seffaflik.md](../Takip-ve-Seffaflik.md). Sıra: genel kavrayış → modül → satır.

---

## Haftanın 5 sorusu

### 1) Teslimi nasıl doğruladın?
Teslim artık bir **onay kaydıdır**, düğmeye basmak değil. `TakipServisi.teslim_onayla` altı kural uygular:
- **T1** yalnızca "Yolda" dağıtım (Planlandı önce yola çıkar; teslim edilmiş/iptal kapalı). Eski "Teslim Edildi" durum düğmesi artık hata veriyor, onay penceresini açıyor.
- **T2** teslim alan görev/birim adı (3–80 karakter).
- **T3** her kalem: sağlam ≥ 0, hasarlı ≥ 0, sağlam + hasarlı ≤ gönderilen; adet/koli/paket tam sayı; bütün kalemler bir kez.
- **T4** eksik ya da hasarlı ise açıklama zorunlu.
- **T5** teslim zamanı gelecekte değil, yola çıkıştan önce değil.
- **T6** yetki: Yönetici/Kurum; dağıtıma tek onay, değiştirilemez.

Ayrıca veritabanında: `UNIQUE(dagitim_id)`, `CHECK(sağlam + hasarlı <= gönderilen)`, `CHECK(sonuç = 'Tam' OR açıklama dolu)`. Hepsi tek transaction: onay, kalemler, dağıtım durumu ve talep durumları birlikte yazılır.

### 2) Şeffaflığı nasıl sağladın?
- **Takip kodu** (`BG-00012`): bağışçıya verilebilir; kodla bağış izi açılır.
- **Bağış izi:** her kalem hangi dağıtımla hangi noktaya gitti, teslim sonucu (Tam/Eksik/Hasarlı), ne kadarı depoda.
- **Şeffaflık özeti:** malzeme bazında giren → çıkan → sağlam teslim → hasarlı/kayıp → depoda; ulaşma oranı.
- **Dürüstlük:** stok karıştığı için dağılımın **tahmini** (FIFO) olduğu ekranda yazıyor.
- Teslim edilenler listesinde kim teslim aldı, kim onayladı, eksik/hasar açıklaması görünüyor.

### 3) Bu modülün verisini nasıl modelledin?
- `stok_hareketi`'ne iki yabancı anahtar: `bagis_id`, `dagitim_id` (takip kaydı). Eskiden kaynak yalnızca açıklama metnindeydi; metinden iz sürmek kırılgandı.
- `teslim_onayi` (dağıtım başına bir; teslim alan, zaman, sonuç, açıklama, onaylayan) 1–N `teslim_kalemi` (dağıtım kalemi başına bir; gönderilen, sağlam, hasarlı).
- Kayıp ayrı kolon değil: gönderilen − sağlam − hasarlı (türetilmiş veri saklanmaz, çelişemez).
- Migration eski veriyi taşıyor: açıklamadan kaynak doldurma ve eski teslimlere "Tam" aktarım onayı.

### 4) Bu modülde hangi iş kuralını neden koydun?
En önemlisi **T1**: "Teslim edildi" yalnızca onayla. Neden: önceden tek tıkla teslim ediliyordu; ne kadarının sağlam ulaştığı, kimin teslim aldığı bilinmiyordu, eksik gelen malzeme talepte "karşılandı" görünüyordu. İkincisi **T4**: eksik/hasarlı teslimde açıklama zorunlu, çünkü şeffaflık "ne oldu?" sorusunun cevabını ister.

### 5) Bu modülü diğer modüllerle nasıl entegre ettin?
- **Envanter:** stok hareketi kaynağını kolona yazıyor (`stok_hareketi_uygula(..., bagis_id=, dagitim_id=)`).
- **Bağış / Dağıtım:** kendi hareketlerine kaynağı veriyor.
- **Eşleştirme:** `teslimi_isle` dağıtımı "Teslim edildi" yapıp talepleri yeniden hesaplıyor; talebin karşılanan miktarı **sağlam teslim edilenle** hesaplanıyor. Eksik teslim talebi yeniden açıyor, eşleştirme ve yapay zekâ önerisi kalanı görüyor.
- **Rota sayfası:** "Teslim Edildi" düğmesi aynı onay penceresini açıyor.
- **Kimlik:** Depo rolü yalnızca kendi deposunun bağışlarını görüyor.

---

## Aşama 1 — Bir teslim onayının yolculuğu
1. `takip_sayfasi.py` → "Teslim Onayı Ver" → `TeslimPenceresi` → `teslim_formu` (yoldaki dağıtımın kalemleri).
2. Kullanıcı teslim alan, zaman, sağlam/hasarlı girer → `teslim_onayla(token, id, alan, {kalem: (sağlam, hasarlı)}, açıklama, zaman)`.
3. `modul_erisimi(token, "dagitim")` → T1 → T2 → T3 (bütün hatalar toplanıp birlikte) → sonuç → T4 → T5.
4. `with islem(...)`: `teslim_onayi` INSERT → `teslim_kalemi` INSERT'ler → `EslestirmeServisi.teslimi_isle` (durum, teslim tarihi, talep durumları).
5. Pencere kapanır; liste yenilenir; panelde bekleyen talep sayısı değişebilir.

## Aşama 2 — Kararlar
| Karar | Neden | Alternatif |
|---|---|---|
| Kaynak kolonda (`bagis_id`) | Yabancı anahtar, indeks, metne bağımlılık yok | Açıklama metnini aramak: "Bağış #1" ile "Bağış #12" karışır |
| Teslim ayrı tablo, tek onay | Denetim izi; değiştirilemez | Dağıtım tablosuna kolon eklemek: kalem kalem miktar tutulamaz |
| Karşılanan = sağlam teslim | Talep gerçekte ne geldiyse ona göre | Gönderileni saymak: eksik gelen talep kapalı kalırdı |
| FIFO tahmini, ekranda yazılı | Stok fiziksel olarak karışır; en anlaşılır kabul | Kesin iz için parti/lot takibi: her koliye etiket gerekir (bu ölçekte fazla) |
| Kayıp türetilmiş | Çelişemez | Kolon olarak saklamak |
| Teslim alan = görev/birim | Kişisel veri azaltma | Kişi adı + T.C. no: gereksiz kişisel veri |

## Aşama 3 — Satır düzeyi: `fifo_dagilimi`
```python
kuyruk = deque()                                   # [giris_id, kalan]
for h in hareketler:                               # tarih, id sırasıyla
    if h["degisim"] > 0:
        kuyruk.append([h["id"], h["degisim"]]); continue      # giriş: kuyruğun sonuna
    gereken = -h["degisim"]
    while gereken > 1e-9 and kuyruk:
        bas = kuyruk[0]
        al = min(bas[1], gereken)                  # baştaki girişten alınabilecek
        sonuc[bas[0]].append((al, h))              # bu girişin 'al' kadarı bu çıkışa gitti
        bas[1] -= al; gereken -= al
        if bas[1] <= 1e-9: kuyruk.popleft()        # giriş tükendi
for giris_id, kalan in kuyruk:                     # tükenmeyen: hâlâ depoda
    if kalan > 1e-9: sonuc[giris_id].append((kalan, None))
```
**İzini sür:** giriş 100, giriş 50, çıkış 120, çıkış 10 → ilk giriş 100'ün tamamı 1. çıkışa; ikinci girişin 20'si 1. çıkışa, 10'u 2. çıkışa, 20'si depoda (`test_fifo_dagilimi`).
**`1e-9` neden?** Kesirli kg/litrede kayan nokta artığı (0.000000001) yüzünden döngü boşa dönmesin.
**`deque` neden?** Baştan silme (`popleft`) liste `pop(0)` gibi her seferinde kaydırma yapmaz.

## Teorik kavramlar
- **Veri modeli:** varlıklar, ilişkiler, kısıtlar; türetilebilen veriyi saklamamak.
- **İş kuralı / doğrulama:** iki katman: serviste anlamlı mesajlı kurallar, veritabanında son güvence (CHECK, UNIQUE, FK).
- **Modülerlik:** Takip başka modülün tablosunu SQL ile değiştirmiyor; dağıtım durumu `EslestirmeServisi.teslimi_isle` ile değişiyor.

## Sık yapılan hatalar (bende olmamalı)
| Hata | Önlem |
|---|---|
| Doğrulamayı atlamak | T1–T6 serviste + CHECK/UNIQUE veritabanında; 9 kural testi |
| Erişim/sahiplik kontrolünü unutmak | Teslim için dağıtım yetkisi; Depo yalnızca kendi deposunun bağışı (test) |
| İlişkili kayıtları yönetmemek | Teslim → dağıtım → talep durumu tek transaction; stoğa girmiş bağış silinemez (RESTRICT) |
