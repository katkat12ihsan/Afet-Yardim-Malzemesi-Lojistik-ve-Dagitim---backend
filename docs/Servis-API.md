# Servis API başvurusu

> **Bu dosya koddan üretilir; elle düzenlemeyin.** Yenilemek için: `python -m backend.api_belgesi`.
> Güncelliğini `tests/test_belgeler.py` denetler. Mimari ve katmanlar: [Mimari.md](Mimari.md) · [Teknik dokümantasyon](Teknik-Dokumantasyon.md).

Arayüz (frontend) yalnızca bu servisleri çağırır; SQL ve iş kuralı servislerin içindedir. Neredeyse her metodun ilk parametresi oturum `token`'ıdır: servis önce oturumu ve rol yetkisini denetler (`OturumGecersiz`, `YetkisizErisim`), sonra iş kuralını (`DogrulamaHatasi`). "Fırlatabilir" sütunu yalnızca metodun **kendi gövdesindeki** hataları gösterir; yetki denetimi ortak yardımcıdadır ve her token'lı metotta geçerlidir.

## İçindekiler

- [`KimlikServisi`](#kimlikservisi): Kayıt, giriş/çıkış, oturum, rol düzenleme, parola sıfırlama (Hafta 5)
- [`OzetServisi`](#ozetservisi): Ana panel özeti
- [`EnvanterServisi`](#envanterservisi): Stok, hareket, malzeme/kategori tanımları; K1–K9 (Hafta 6)
- [`BagisServisi`](#bagisservisi): Bağış girişi; B1–B8 (Hafta 7)
- [`EslestirmeServisi`](#eslestirmeservisi): Talep, eşleştirme önerisi, dağıtım planı ve durumu; E1–E9 (Hafta 7)
- [`RotaServisi`](#rotaservisi): Depo → nokta rotası: önbellek, harita API, kuş uçuşu yedek (Hafta 9)
- [`OncelikServisi`](#oncelikservisi): Yapay zekâ önceliklendirme, D1–D6 doğrulama, kural tabanlı yedek (Hafta 10)
- [`TakipServisi`](#takipservisi): Teslim onayı T1–T6, bağış izi (FIFO), şeffaflık özeti (Hafta 11)
- [`RaporServisi`](#raporservisi): Metrikler, israf göstergeleri, CSV (Hafta 12)
- [`BildirimServisi`](#bildirimservisi): Hesaplanan bildirimler, okundu bilgisi (Hafta 12)

## KimlikServisi

`backend/services/kimlik_servisi.py` · Kayıt, giriş/çıkış, oturum, rol düzenleme, parola sıfırlama (Hafta 5)

| Metot | Ne yapar | Fırlatabilir |
|---|---|---|
| `cikis_yap(token: str) -> None` | Oturumu kapatır (çıkış zamanı yazılır); zaten kapalıysa bir şey yapmaz. | - |
| `depo_secenekleri() -> list[tuple[int, str]]` | Kayıt formundaki depo listesi (id, ad). Giriş gerektirmez; gizli bilgi içermez. | - |
| `giris_yap(kullanici_adi: str, parola: str) -> str` | Başarılıysa oturum token'ını döndürür (token yalnızca bu an düz görülür). | `ParolaDegistirilmeli` |
| `ilk_kurulum_mu() -> bool` | Hiç kullanıcı yoksa ilk kaydolan kişi Yönetici olabilir. | - |
| `kayit_ol(kullanici_adi: str, ad_soyad: str, parola: str, parola_tekrar: str, rol: Rol, depo_id: Optional[int] = None) -> Kullanici` | Yeni kullanıcı kaydı: kullanıcı adı, ad soyad, parola gücü ve tekrarı, rol/depo doğrulanır; parola hash'lenir. | `DogrulamaHatasi` |
| `kullanicilari_listele(token: str) -> list[Kullanici]` | Yalnızca Yönetici. Rol kontrolü backend'de yapılır, arayüze güvenilmez. | - |
| `modul_erisimi(token: str, modul: str) -> Kullanici` | Bir sayfayı/modülü açmadan önce: oturum geçerli mi + rol yetkili mi? | - |
| `oturum_dogrula(token: Optional[str]) -> Kullanici` | Token geçerliyse oturum sahibini döndürür; değilse OturumGecersiz. | `OturumGecersiz` |
| `parola_sifirla(token: str, kullanici_id: int) -> str` | Parolasını unutan kullanıcı için geçici parola üretir ve DÖNDÜRÜR. | `DogrulamaHatasi`, `YetkisizErisim` |
| `parola_sifirlama_gecmisi(token: str, limit: int = 50) -> list[sqlite3.Row]` | Son parola sıfırlamaları (yalnızca Yönetici). | - |
| `parola_yenile(kullanici_adi: str, gecici_parola: str, yeni_parola: str, yeni_parola_tekrar: str) -> str` | Parolası sıfırlanan kullanıcı kendi parolasını belirler; oturum açar, token döner. | `DogrulamaHatasi` |
| `rol_degistir(token: str, kullanici_id: int, yeni_rol: Rol, depo_id: Optional[int] = None) -> Kullanici` | Bir kullanıcının rolünü (Depo rolünde bağlı deposunu da) değiştirir. | `DogrulamaHatasi`, `YetkisizErisim` |
| `rol_gecmisi(token: str, limit: int = 50) -> list[sqlite3.Row]` | Son rol değişiklikleri (yalnızca Yönetici). | - |

## OzetServisi

`backend/services/ozet_servisi.py` · Ana panel özeti

| Metot | Ne yapar | Fırlatabilir |
|---|---|---|
| `panel_ozeti(token: str) -> PanelOzeti` | Ana panel kartları: malzeme çeşidi, depo ve ihtiyaç noktası sayısı, bekleyen talep, kritik stok. | - |

## EnvanterServisi

`backend/services/envanter_servisi.py` · Stok, hareket, malzeme/kategori tanımları; K1–K9 (Hafta 6)

| Metot | Ne yapar | Fırlatabilir |
|---|---|---|
| `depo_sahipligi(kullanici: Kullanici, depo_id: int) -> Depo` | K5: Depo görevlisi yalnızca kendi deposunda işlem yapar. | - |
| `erisilebilir_depolar(token: str) -> list[Depo]` | Kullanıcının görebildiği depolar (Depo görevlisi yalnızca kendi deposu). | - |
| `hareket_gecmisi(token: str, depo_id: int, malzeme_id: Optional[int] = None, limit: int = 100) -> list[sqlite3.Row]` | Deponun (isteğe bağlı tek malzemenin) son stok hareketleri, yeniden eskiye. | - |
| `kategori_ekle(token: str, ad: str) -> Kategori` | Yeni kategori (yalnızca Yönetici; ad 2-40 karakter, Türkçe büyük/küçük harf duyarsız tekil). | `DogrulamaHatasi` |
| `kategori_sil(token: str, kategori_id: int) -> None` | Boş kategoriyi siler (yalnızca Yönetici; içinde malzeme varsa reddedilir). | `DogrulamaHatasi` |
| `kategoriler(token: str) -> list[Kategori]` | Kategoriler, Türkçe alfabe sırasıyla. | - |
| `kritik_seviye_ayarla(token: str, depo_id: int, malzeme_id: int, seviye: Union[int, float, str]) -> None` | Bir depodaki malzemenin kritik stok seviyesini ayarlar (0 = izlenmez). | - |
| `kritik_stoklar(token: str) -> list[sqlite3.Row]` | Kritik seviyenin altındaki stoklar (Depo görevlisi yalnızca kendi deposu). | - |
| `malzeme_ekle(token: str, kategori_id: int, ad: str, birim: str, aciklama: str = '') -> Malzeme` | Yeni malzeme tanımı (yalnızca Yönetici; geçerli kategori ve birim, tekil ad). | - |
| `malzeme_getir(malzeme_id: int) -> Malzeme` | Malzemeyi id ile getirir; yoksa DogrulamaHatasi (diğer servisler de kullanır). | - |
| `malzeme_guncelle(token: str, malzeme_id: int, kategori_id: int, ad: str, birim: str, aciklama: str = '') -> Malzeme` | Malzeme tanımını günceller; kullanımdaki malzemenin birimi değişmez (K7). | `DogrulamaHatasi` |
| `malzeme_sil(token: str, malzeme_id: int) -> None` | Hiçbir kayıtta geçmeyen malzemeyi siler (K7). | `DogrulamaHatasi` |
| `malzemeler(token: str, kategori_id: Optional[int] = None) -> list[Malzeme]` | Malzemeler (isteğe bağlı kategoriye göre), Türkçe alfabe sırasıyla. | - |
| `miktari_dogrula(deger: Union[int, float, str], malzeme: Malzeme, alan: str = 'Miktar') -> float` | K2 (birime göre tam sayı) ve K3 (0 < miktar <= 100.000, virgüllü giriş). | - |
| `sayim_duzeltmesi(token: str, depo_id: int, malzeme_id: int, sayilan: Union[int, float, str], aciklama: str) -> StokHareketi` | Sayılan miktarı stoğa yazar ve farkı 'Sayım' hareketi olarak kaydeder (K4: açıklama zorunlu). | `DogrulamaHatasi` |
| `stok_cikisi(token: str, depo_id: int, malzeme_id: int, miktar: Union[int, float, str], aciklama: str = '') -> StokHareketi` | Elle stok çıkışı; stok eksiye düşmez (K1), planlı dağıtıma ayrılan miktar çıkarılamaz (K9). | `DogrulamaHatasi` |
| `stok_girisi(token: str, depo_id: int, malzeme_id: int, miktar: Union[int, float, str], aciklama: str = '') -> StokHareketi` | Elle stok girişi; miktar birimine uygun ve 0 < miktar <= 100.000 olmalı (K2, K3). | - |
| `stok_hareketi_uygula(kullanici: Kullanici, depo_id: int, malzeme: Malzeme, tur: HareketTuru, degisim: float, aciklama: str, bagis_id: Optional[int] = None, dagitim_id: Optional[int] = None) -> StokHareketi` | Stok satırını günceller ve hareket kaydını yazar - transaction AÇMADAN. | `DogrulamaHatasi` |
| `stok_listesi(token: str, depo_id: int, kategori_id: Optional[int] = None, arama: str = '', sadece_kritik: bool = False) -> list[StokSatiri]` | Deponun stok satırları; kategori, arama (aksansız, malzeme ya da kategori adı) ve kritik süzgeci. | - |

## BagisServisi

`backend/services/bagis_servisi.py` · Bağış girişi; B1–B8 (Hafta 7)

| Metot | Ne yapar | Fırlatabilir |
|---|---|---|
| `bagis_detayi(token: str, bagis_id: int) -> list[sqlite3.Row]` | Bir bağışın kalemleri (Depo görevlisi yalnızca kendi deposunun bağışı, B5). | `DogrulamaHatasi`, `YetkisizErisim` |
| `bagis_kaydet(token: str, depo_id: int, kalemler: list[KalemGirdisi], bagisci_id: Optional[int] = None, yeni_bagisci: Optional[dict] = None, aciklama: str = '', tarih: Optional[datetime.datetime] = None) -> Bagis` | Bağışı kaydeder ve kalemleri stoğa ekler. Hepsi ya da hiçbiri (B8). | `DogrulamaHatasi` |
| `bagis_listesi(token: str, limit: int = 200) -> list[sqlite3.Row]` | Son bağışlar (Depo görevlisi yalnızca kendi deposu). | - |
| `bagiscilar(token: str) -> list[Bagisci]` | Kayıtlı bağışçılar, Türkçe alfabe sırasıyla. | - |
| `depolar(token: str) -> list[Depo]` | Bağış girilebilecek depolar (Depo görevlisi yalnızca kendi deposu). | - |
| `malzemeler(token: str) -> list[Malzeme]` | Bağış formundaki malzeme listesi. | - |

## EslestirmeServisi

`backend/services/eslestirme_servisi.py` · Talep, eşleştirme önerisi, dağıtım planı ve durumu; E1–E9 (Hafta 7)

| Metot | Ne yapar | Fırlatabilir |
|---|---|---|
| `dagitim_durumu_degistir(token: str, dagitim_id: int, yeni: DagitimDurumu) -> Dagitim` | Dağıtım durumu (E7): Planlandı -> Yolda/İptal, Yolda -> İptal (iade). Yolda'da stok düşer; teslim yalnızca teslim onayıyla. | `DogrulamaHatasi` |
| `dagitim_listesi(token: str) -> list[sqlite3.Row]` | Dağıtımlar (depo, nokta, durum, kalemler), yeniden eskiye. | - |
| `eslestir(token: str, talep_id: int, atamalar: list[tuple[int, typing.Union[int, float, str]]], arac_plaka: str = '', planlanan_tarih: Optional[datetime.datetime] = None) -> list[Dagitim]` | Talebi depolardan karşılayan dağıtım(lar)ı planlar: her depo için bir dağıtım. | `DogrulamaHatasi` |
| `ihtiyac_noktalari(token: str) -> list[IhtiyacNoktasi]` | İhtiyaç noktaları (öncelik ve konumla). | - |
| `malzemeler(token: str) -> list[Malzeme]` | Talep formundaki malzeme listesi. | - |
| `oneri(token: str, talep_id: int) -> EslestirmeOnerisi` | Kalan miktar için en yakın depodan başlayarak öneri (fazla gönderim yok). | - |
| `stok_talep_dengesi(token: str) -> list[DengeSatiri]` | Fazla/eksik görünümü: her malzeme için toplam uygun stok ile açık taleplerin kalanı. | - |
| `talep_ekle(token: str, nokta_id: int, malzeme_id: int, miktar: Union[int, float, str]) -> IhtiyacTalebi` | Yeni ihtiyaç talebi; aynı nokta ve malzeme için açık talep varsa reddedilir (E5). | `DogrulamaHatasi` |
| `talep_iptal(token: str, talep_id: int) -> None` | Talebi iptal eder; bağlı dağıtım varsa reddedilir (E6). | `DogrulamaHatasi` |
| `talepler(token: str, sadece_acik: bool = True) -> list[TalepBilgisi]` | Talepler (varsayılan: yalnızca açık olanlar), karşılanan (planlı + yolda + sağlam teslim) ve kalan miktarlarıyla. | - |
| `teslimi_isle(dagitim: Dagitim, teslim_tarihi: datetime.datetime) -> None` | Hafta 11: teslim onayı kaydedilirken çağrılır (TakipServisi, onun transaction'ı içinde). Dağıtım "Teslim edildi" olur; bağlı taleplerin durumu teslim edilen miktara göre yeniden hesaplanır (E8): eksik teslim talebi yeniden "Kısmen karşılandı" yapabilir. | - |
| `uygun_stok(depo_id: int, malzeme_id: int) -> float` | Depodaki stoktan planlı dağıtımlara ayrılmış (rezerve) miktar düşülmüş hâli. | - |

## RotaServisi

`backend/services/rota_servisi.py` · Depo → nokta rotası: önbellek, harita API, kuş uçuşu yedek (Hafta 9)

| Metot | Ne yapar | Fırlatabilir |
|---|---|---|
| `dagitim_rotasi(token: str, dagitim_id: int, yeniden_sor: bool = False) -> RotaBilgisi` | Dağıtımın deposundan ihtiyaç noktasına rota. Servis hatasında tahmini rota döner. | `DogrulamaHatasi` |
| `depo_nokta_rotasi(token: str, depo_id: int, nokta_id: int, servise_sor: bool = True) -> RotaBilgisi` | Bir depodan bir ihtiyaç noktasına rota (dağıtım olmadan; Hafta 10 öncelik önerisi). | - |
| `rota_listesi(token: str) -> list[RotaSatiri]` | Dağıtımlar + önbellekteki mesafe/süre. Servise istek GÖNDERMEZ (liste hızlı açılsın). | - |
| `servis_durumu() -> str` | Ekranın üstünde gösterilen tek satır (anahtarın kendisi hiçbir zaman gösterilmez). | - |

## OncelikServisi

`backend/services/oncelik_servisi.py` · Yapay zekâ önceliklendirme, D1–D6 doğrulama, kural tabanlı yedek (Hafta 10)

| Metot | Ne yapar | Fırlatabilir |
|---|---|---|
| `dagitimi_planla(token: str, talep_id: int, arac_plaka: str = '') -> list[Dagitim]` | Seçilen talep için güncel eşleştirme önerisini planlar. Öneri veri değişmiş olabileceği için yeniden hesaplanır; kurallar (E1-E9) EslestirmeServisi'nde. | `DogrulamaHatasi` |
| `girdi_hazirla(token: str) -> OncelikGirdisi` | Açık taleplerin öncelik verisi + eşleştirme önerisi + rota (önbellek ya da tahmin). | - |
| `kayitlar(token: str, limit: int = 50) -> list[sqlite3.Row]` | Yapay zekâ istek kayıtları (şeffaflık): kim, ne zaman, kaynak, sonuç, hata. | - |
| `oneri_uret(token: str) -> OncelikOnerisi` | Üç adımı tek çağrıda yapar (testler ve basit kullanım için). | - |
| `onizleme(token: str) -> OncelikOnerisi` | Sayfa açılışı için kural tabanlı sıra: yapay zekâya SORULMAZ, kayıt YAZILMAZ (ücretsiz, anında). | - |
| `servis_durumu() -> str` | Ekranda gösterilecek yapay zekâ durumu (anahtar tanımlı mı, hangi model). | - |
| `son_oneri(token: str) -> Optional[OncelikOnerisi]` | Bu oturumda üretilen son öneri (sayfadan çıkıp dönünce kaybolmasın). | - |
| `sonuclandir(token: str, girdi: OncelikGirdisi, yanit: Optional[LlmYaniti] = None, hata: Optional[YapayZekaHatasi] = None) -> OncelikOnerisi` | Doğrulama, kural tabanlı yedek, kayıt; sonucu oturumun "son önerisi" olarak saklar. | - |
| `yapay_zekaya_sor(girdi: OncelikGirdisi) -> LlmYaniti` | Veritabanına dokunmaz (ayrı iş parçacığında çalışabilir). Hata: YapayZekaHatasi. | `YapayZekaHatasi` |

## TakipServisi

`backend/services/takip_servisi.py` · Teslim onayı T1–T6, bağış izi (FIFO), şeffaflık özeti (Hafta 11)

| Metot | Ne yapar | Fırlatabilir |
|---|---|---|
| `bagis_izi(token: str, bagis: int | str) -> BagisIzi` | Bağış numarası ya da takip kodu (BG-00012) -> kalemlerin tahmini (FIFO) dağılımı. | `DogrulamaHatasi`, `YetkisizErisim` |
| `bagislar(token: str) -> list[sqlite3.Row]` | Bağış listesi (takip kodu için). Depo görevlisi yalnızca kendi deposunu görür. | - |
| `seffaflik_ozeti(token: str) -> list[SeffaflikSatiri]` | Malzeme bazında bağıştan teslime özet. Depo görevlisi kendi deposunu görür. | - |
| `teslim_bekleyenler(token: str) -> list[TeslimBekleyen]` | Yoldaki dağıtımlar ve kalemleri (teslim onayı bekleyen). | - |
| `teslim_edilenler(token: str, limit: int = 100) -> list[TeslimOzeti]` | Son teslim onayları (sonuç, sağlam/hasarlı/kayıp miktar). | - |
| `teslim_formu(token: str, dagitim_id: int) -> TeslimBekleyen` | Yoldaki tek bir dağıtımın teslim onayı formu (kalemler ve gönderilen miktarlar). | `DogrulamaHatasi` |
| `teslim_onayi(token: str, dagitim_id: int) -> Optional[TeslimOzeti]` | Bir dağıtımın teslim onayı özeti; onay yoksa None. | - |
| `teslim_onayla(token: str, dagitim_id: int, teslim_alan: str, kalemler: dict[int, tuple[typing.Union[int, float, str], typing.Union[int, float, str]]], aciklama: str = '', teslim_tarihi: Optional[datetime.datetime] = None) -> TeslimOzeti` | Teslim onayı (T1-T6). kalemler: {dagitim_kalemi_id: (sağlam teslim, hasarlı)}. | `DogrulamaHatasi` |

## RaporServisi

`backend/services/rapor_servisi.py` · Metrikler, israf göstergeleri, CSV (Hafta 12)

| Metot | Ne yapar | Fırlatabilir |
|---|---|---|
| `atil_stok(token: str) -> list[AtilStokSatiri]` | Açık talebi olmayan malzemenin depolardaki uygun stoğu. | - |
| `csv_disari_aktar(token: str, tur: str, yol: str | pathlib.Path) -> int` | Bir raporu CSV'ye yazar. Döner: satır sayısı. tur: malzeme \| nokta \| skt \| atil. | `DogrulamaHatasi` |
| `kayip_hasar(token: str) -> list` | Hasarlı ya da kayıp miktarı olan malzemeler (şeffaflık özetinden). | - |
| `malzeme_bazinda(token: str) -> list[MalzemeSatiri]` | Malzeme bazında karşılanma: Σ sağlam teslim / Σ talep (aynı birim). | - |
| `nokta_bazinda(token: str) -> list[NoktaSatiri]` | İhtiyaç noktası bazında talep sayısı, tam karşılanan, ortalama karşılanma, son teslim. | - |
| `ozet(token: str) -> RaporOzeti` | Rapor özeti: talep bazında ortalama karşılanma, tam/kısmen/ulaşmadı, teslim süresi, tam teslim oranı, SKT riski. | - |
| `skt_riski(token: str) -> list[SktSatiri]` | Son kullanma tarihi 60 gün içinde ya da geçmiş, depoda kalan partiler ve aynı malzemenin açık talebi. | - |

## BildirimServisi

`backend/services/bildirim_servisi.py` · Hesaplanan bildirimler, okundu bilgisi (Hafta 12)

| Metot | Ne yapar | Fırlatabilir |
|---|---|---|
| `bildirimler(token: str) -> list[Bildirim]` | Kullanıcının rolüne göre güncel bildirimler; okunmamışlar ve kritikler önce. | - |
| `okundu_isaretle(token: str, anahtarlar: Iterable[str]) -> int` | Verilen bildirimleri bu kullanıcı için okundu yapar. Yalnızca GÜNCEL bildirim anahtarları kabul edilir. | - |
| `okunmamis_sayisi(token: str) -> int` | Üst banttaki sayı: kullanıcının okunmamış bildirim sayısı. | - |

## Hata türleri

`backend/services/hatalar.py`: tümü `IsKuraliHatasi`'ndan türer; arayüz bunları yakalayıp mesajı gösterir. Beklenmeyen hatalar (`ValueError` vb.) arayüzde `hata_yakalayici` ile `hata.log`'a yazılır (Hafta 13).

- `DogrulamaHatasi`: Girilen veri kurallara uymuyor (zayıf parola, boş alan, alınmış kullanıcı adı...).
- `GecersizGiris`: Kullanıcı adı veya parola hatalı.
- `HesapKilitli`: Çok sayıda başarısız denemeden sonra hesap geçici olarak kilitlendi.
- `IsKuraliHatasi`: Tüm iş katmanı hatalarının temel sınıfı.
- `OturumGecersiz`: Oturum yok, süresi dolmuş ya da çıkış yapılmış -> yeniden giriş gerekir.
- `ParolaDegistirilmeli`: Parola Yönetici tarafından sıfırlandı: oturum açılmadan önce yeni parola belirlenmeli.
- `YetkisizErisim`: Kullanıcının rolü bu işlem için yetkili değil.
