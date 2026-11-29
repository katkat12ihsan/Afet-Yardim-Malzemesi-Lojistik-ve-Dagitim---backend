# 5. Öğrenci Öz Değerlendirme Formu

| Öğrenci | Numara | Proje (Kod/Ad) | Tarih |
|---|---|---|---|
| İhsan Katkat | 251161036 | P16 · Afet Yardım Malzemesi Lojistik ve Dağıtım | 09.10.2026 |

---

## Hafta 3

**Bu hafta tamamladığım işler:**
Projenin temelini attım. Python'u ve Git'i kurdum, projeyi backend ve frontend diye iki ana klasöre böldüm. ER diyagramını ve mimari şemayı çıkardım, GitHub'da depoyu açtım. Uygulama şu an boş da olsa açılıyor, menüden modüllere tıklanınca hangi hafta yapılacağı yazıyor.

**Yeni öğrendiğim kavram/teknoloji:**
Katmanlı mimariyi daha önce sadece adıyla biliyordum. Arayüzün veritabanını hiç bilmemesi gerektiğini ve her şeyin servis üzerinden gitmesinin nedenini bu hafta anladım. N-N ilişkinin neden ara tabloyla çözüldüğünü de bağış–malzeme örneğinde oturttum.

**Yapay zekâdan nerede ve nasıl yararlandım:**
Mimari, klasör yapısı ve ER diyagramı için Claude'dan öneri aldım; iskelet kodu da büyük ölçüde onunla yazıldı. Teknolojiyi (Python masaüstü) ve depoyu frontend/backend olarak ayırmayı ben istedim. Ayrıntılar AI günlüğünde (Kayıt 1–3).

**En çok zorlandığım nokta ve nasıl aştım:**
Bilgisayarımda hiçbir geliştirme aracı kurulu değildi, Git'i de ilk kez kurdum. GitHub'a yüklerken kullanıcı adını yanlış girdiğim için depo bulunamadı hatası aldım. Doğru kullanıcı adını yazınca sorun çözüldü.

**Kendi kodumu açıklama düzeyim (1–5) ve gerekçesi:** 3
Klasör yapısını ve ER'deki ilişkileri anlatabiliyorum. Tkinter tarafındaki bazı ayrıntıları (pack, Treeview ayarları) henüz tam oturtmadım.

**Bir sonraki adım için planım:**
ER diyagramını veritabanına dökmek, tabloları ve kısıtları kurmak.

---

## Hafta 4

**Bu hafta tamamladığım işler:**
Veritabanını kurdum: 11 tablo, yabancı anahtarlar, CHECK ve UNIQUE kısıtları, indeksler. Örnek verilerle doldurdum, her tablo için ekle/getir/güncelle/sil işlemlerini yazdım. Ana panelde artık veritabanından gelen sayılar görünüyor.

**Yeni öğrendiğim kavram/teknoloji:**
Migration mantığı, ON DELETE RESTRICT ile CASCADE farkı, transaction (ya hep ya hiç) ve parametreli sorgunun SQL injection'ı nasıl engellediği. SQLite'ta yabancı anahtar kontrolünün varsayılan olarak kapalı olması beni şaşırttı.

**Yapay zekâdan nerede ve nasıl yararlandım:**
Şema, repository sınıfları, örnek veri ve testler Claude ile yazıldı. Sonuçları demo komutunu çalıştırarak kontrol ettim; kısıtların gerçekten hata verdiğini gördüm. Ayrıntılar AI günlüğünde (Kayıt 4–6).

**En çok zorlandığım nokta ve nasıl aştım:**
Ortak repository sınıfının (TemelRepository) tüm tablolar için nasıl tek kodla çalıştığını anlamak biraz zaman aldı. Sözlü hazırlık notlarından ve kodu satır satır okuyarak çözmeye çalışıyorum.

**Kendi kodumu açıklama düzeyim (1–5) ve gerekçesi:** 3
SQL kısmını ve kısıtları rahat anlatıyorum. TemelRepository'deki tip dönüşümü kısmını daha çok çalışmam gerekiyor.

**Bir sonraki adım için planım:**
Kullanıcı kaydı, giriş ve rol bazlı yetkilendirme.

---

## Hafta 5

**Bu hafta tamamladığım işler:**
Kayıt ve giriş ekranlarını ekledim. Parolalar tuzlanıp hash'lenerek saklanıyor; 5 yanlış denemede hesap 5 dakika kilitleniyor. Üç rol var: Yönetici, Kurum ve Depo. Her rol yalnızca kendi modüllerini açabiliyor. Yetki kontrolü sadece arayüzde değil, backend'de de yapılıyor.

**Yeni öğrendiğim kavram/teknoloji:**
Kimlik doğrulama ile yetkilendirmenin farkı, hash ile şifreleme arasındaki fark, salt'ın ne işe yaradığı, oturum token'ı ve neden token'ın veritabanında düz saklanmadığı.

**Yapay zekâdan nerede ve nasıl yararlandım:**
Güvenli parola saklama yöntemlerini (PBKDF2) ve yaygın güvenlik açıklarını Claude'a sordum; kimlik servisi ve giriş ekranı onunla birlikte yazıldı. Testlerle düz metin parola kalmadığını ve yetkisiz erişimin engellendiğini doğruladım. Ayrıntılar AI günlüğünde (Kayıt 7–9).

**En çok zorlandığım nokta ve nasıl aştım:**
Giriş penceresinden ana pencereye geçiş ve çıkış yapınca tekrar giriş ekranına dönme akışı. main.py'deki döngüyle çözüldü.

**Kendi kodumu açıklama düzeyim (1–5) ve gerekçesi:** 3
Hash, salt ve rol kontrolünü anlatabiliyorum. Hesap kilitleme ve oturum süresi kısmını tekrar etmem lazım.

**Bir sonraki adım için planım:**
Envanter modülü: malzeme ve kategori ekranları, depoya giriş-çıkış, stok seviyesi.

---

## Hafta 6

**Bu hafta tamamladığım işler:**
Envanter modülünü bitirdim. Depoya giriş, çıkış, sayım düzeltmesi ve kritik seviye artık ekrandan yapılabiliyor. Her işlem hareket geçmişine düşüyor; kim yaptı, ne zaman yaptı, neden yaptı görünüyor. Depo görevlisi sadece kendi deposunu görüyor. Malzeme ve kategori ekleme yalnızca yöneticide.

**Yeni öğrendiğim kavram/teknoloji:**
Anlık stok ile hareket geçmişini ayrı tutmanın mantığı, iki kaydı tek transaction'da yazmak, iş kuralı ile basit doğrulama arasındaki fark. Bir de Python'un Türkçe "I/ı" harfini yanlış küçülttüğünü öğrendim.

**Yapay zekâdan nerede ve nasıl yararlandım:**
Veri modeli, iş kuralları, testler ve ekran Claude ile yazıldı. Kuralları afet deposu senaryosuna göre birlikte seçtik (örneğin battaniye kesirli olamaz). Ekranı kendi hesaplarımla açıp denedim. Ayrıntılar AI günlüğünde (Kayıt 10–12).

**En çok zorlandığım nokta ve nasıl aştım:**
Eski veritabanındaki stokların hareket kaydı yoktu ve "stok = hareket toplamı" kuralı bozuluyordu. Migration'a açılış hareketi ekleyerek çözdük.

**Kendi kodumu açıklama düzeyim (1–5) ve gerekçesi:** 3
Stok çıkışının adım adım nasıl çalıştığını ve neden tek transaction olduğunu anlatabiliyorum. Ekran kodundaki pencere ve sekme ayrıntılarına daha çok çalışmam lazım.

**Bir sonraki adım için planım:**
Bağış girişi ve ihtiyaç eşleştirme. Bağışlar stoğa envanterin giriş yolundan girecek.

---

## Hafta 7

**Bu hafta tamamladığım işler:**
Bağış girişi ve ihtiyaç eşleştirmeyi bitirdim. Bağışçı ve kalemler girilince malzeme depoya stok olarak giriyor. İhtiyaç sayfasında talepler öncelik sırasıyla geliyor; seçince en yakın depodan başlayan bir öneri çıkıyor. Stok yetmezse ne kadar eksik kaldığını gösteriyor. Dağıtımlar Planlandı → Yolda → Teslim edildi diye ilerliyor, talebin durumu da kendiliğinden güncelleniyor.

**Yeni öğrendiğim kavram/teknoloji:**
Türetilmiş veri (talep durumunu saklamak yerine hesaplamak), rezerve stok, iki koordinat arası mesafe (Haversine) ve bir modülün başka bir modülün servisini kendi transaction'ı içinde kullanması.

**Yapay zekâdan nerede ve nasıl yararlandım:**
Veri modeli, iş kuralları, testler ve ekranlar Claude ile yazıldı. "Stok ne zaman düşmeli?", "talep durumu elle mi tutulmalı?" gibi kararları birlikte tartışıp verdik. Ekranları gerçek verinin kopyasında denedim. Ayrıntılar AI günlüğünde (Kayıt 14–16).

**En çok zorlandığım nokta ve nasıl aştım:**
Bir bağışın birden çok kalemi stoğa eklerken Envanter her kalemi ayrı kaydediyordu; bir kalem hatalı olsa öncekiler kalırdı. Envanter'e transaction açmayan bir yol ekleyip bağışın tamamını tek transaction'da yaptık.

**Kendi kodumu açıklama düzeyim (1–5) ve gerekçesi:** 3
Eşleştirme önerisinin adımlarını, fazla/eksik kurallarını ve stoğun neden "Yolda"da düştüğünü anlatabiliyorum. Ekran kodundaki öneri tablosunun güncellenme ayrıntılarına daha çok çalışmam lazım.

**Bir sonraki adım için planım:**
Vize haftası: modülleri uçtan uca deneyip hataları gidermek, ara sürümü etiketlemek, demo senaryosunu hazırlamak.

---

## Hafta 8 (Vize)

**Bu hafta tamamladığım işler:**
Şimdiye kadarki modülleri baştan sona birlikte denedim: bağış girildi, talep eşleştirildi, dağıtım yola çıktı ve teslim edildi. Bu sırada iki hata çıktı, ikisini de düzelttim ve her birine test yazdım. Panelde hangi modülün hazır olduğu artık görünüyor; envanterde rezerve miktar da çıkıyor. Ara sürümü `v0.6.0` olarak etiketledim, değişiklik günlüğünü ve 7 dakikalık demo senaryosunu hazırladım.

**Yeni öğrendiğim kavram/teknoloji:**
Entegrasyon testi ile birim testi arasındaki fark. Bulduğum hata iki modülün arasındaydı; her modülün kendi testi geçiyordu ama birlikte çalışınca bozuluyordu. Bir de semantic versioning ve Git tag: bir sürüme kalıcı ad vermek ve frontend'i o sürüme sabitlemek.

**Yapay zekâdan nerede ve nasıl yararlandım:**
Entegrasyon testini, hata ayıklamayı ve küçük refaktörleri Claude ile yaptım. Hatayı kendim adım adım tekrar üretip nedenini anladıktan sonra düzeltmeye karar verdim. Ayrıntılar AI günlüğünde (Kayıt 17–18).

**En çok zorlandığım nokta ve nasıl aştım:**
Planlanmış bir dağıtımın malzemesi envanterden çıkarılabiliyordu, sonra dağıtım yola çıkamıyordu. Önce hatanın nerede olduğunu bulmak zor oldu, çünkü iki ekran da kendi içinde doğru çalışıyordu. Senaryoyu küçültüp (180 koli planla, 200 koli çıkar) tekrar ürettim. Çözüm, çıkışı "stok eksi rezerve" ile sınırlamak oldu.

**Kendi kodumu açıklama düzeyim (1–5) ve gerekçesi:** 4
Mimariyi, bir işlemin hangi modülden hangisine gittiğini ve bu haftaki düzeltmeyi satır satır anlatabiliyorum. "Bu satırı silsen ne olur" sorularına hazırlandım. Arayüz kodunun bazı ayrıntılarında (pencere yerleşimi, tablo renkleri) hâlâ eksiğim var.

**Bir sonraki adım için planım:**
Hafta 9: harita/rota API'si. Depodan ihtiyaç noktasına gerçek yol mesafesini almak, API çalışmazsa kuş uçuşu mesafeye geri dönmek.

---

## Hafta 9

**Bu hafta tamamladığım işler:**
Dağıtımların deposundan ihtiyaç noktasına karayolu mesafesini ve süresini OpenRouteService'ten alıyorum. Rota / Dağıtım Planı artık kendi sayfası: dağıtım seçilince mesafe, süre ve rota çizgisi görünüyor. Servis çalışmazsa (anahtar yok, internet yok, zaman aşımı, hız sınırı...) uygulama durmuyor, kuş uçuşu tahmin gösterip nedenini yazıyor. Aynı rota tekrar sorulmasın diye önbellek ekledim. API anahtarı kodda ve depoda yok.

**Yeni öğrendiğim kavram/teknoloji:**
REST isteği (başlık, gövde, HTTP kodları), API anahtarıyla kimlik doğrulama, hız sınırı (429) ve zaman aşımı. Bir de testte gerçek servis yerine sahte bir gönderici kullanmak: böylece 403, 429, 500 ve zaman aşımı gibi durumları istediğim an deneyebiliyorum.

**Yapay zekâdan nerede ve nasıl yararlandım:**
Claude ile OpenRouteService belgesindeki istek/yanıt biçimini çözümledim, örnek yanıtı inceledim ve hata türlerini çıkardım. İstemciyi, servisi ve testleri birlikte yazdık; hangi hatada ne yapılacağına ve anahtarın nerede saklanacağına ben karar verdim. Ayrıntılar AI günlüğünde (Kayıt 20–21).

**En çok zorlandığım nokta ve nasıl aştım:**
Koordinat sırası: ORS önce boylamı istiyor, bizim uygulamada her yerde önce enlem var. Ters gönderilince nokta Bingöl yerine Giresun civarına düşüyor. Çeviriyi tek bir yerde (istemcide) yaptım ve testle sabitledim. İkinci zorluk zaman aşımını gerçekten test etmekti: bilgisayarın içinde yanıt vermeyen küçük bir sunucu açarak denedim.

**Kendi kodumu açıklama düzeyim (1–5) ve gerekçesi:** 4
İsteğin yolculuğunu, her hata türünde ne olduğunu, önbelleği ve anahtarın nerede durduğunu anlatabiliyorum; `rota()` metodunu satır satır hazırladım. Canvas'ta koordinatı piksele çeviren kısmı daha az iyi biliyorum.

**Bir sonraki adım için planım:**
Hafta 10: yapay zekâ bileşeni. İhtiyaç önceliği, nüfus ve stok verisine göre dağıtım önceliği ve rota önerisi; yapay zekâ çıktısını doğrulamak ve kural tabanlı öneriyle karşılaştırmak.

---

## Hafta 10

**Bu hafta tamamladığım işler:**
Yapay Zekâ Önerisi modülünü yaptım. Açık talepler (öncelik, nüfus, bekleme, stok, rota) Claude'a gönderiliyor; model talepleri öncelik sırasına koyup her birine kısa gerekçe yazıyor. Çıktıyı kendi kurallarımla (D1–D6) denetliyorum: uydurma, eksik ya da çift talep, tutarsız puan varsa öneriyi reddedip kural tabanlı sırayı gösteriyorum. Anahtar yoksa ya da servis hata verirse de kural tabanlı sıra çıkıyor. Her istek bir kayıt tablosuna yazılıyor. Seçilen talep için dağıtımı onayla planlayabiliyorum.

**Yeni öğrendiğim kavram/teknoloji:**
LLM API'si (sistem istemi, mesaj, token, düşünme derinliği), yapılandırılmış çıktı (JSON şeması), istem tasarımı ve istemin sürümlenmesi. Yapay zekâ çıktısının biçimini şemanın, anlamını ise benim kodumun denetlemesi gerektiği. Bir de arayüzün donmaması için uzun işi ayrı bir iş parçacığında çalıştırmak.

**Yapay zekâdan nerede ve nasıl yararlandım:**
Claude ile istemi ve çıktı şemasını tasarladık, SDK'nın hata türlerini çıkardık, doğrulama kurallarını ve testleri yazdık. Hangi ölçütlerin hangi sırayla önemli olduğuna, kural tabanlı yöntemin her zaman açık kalmasına ve planlamanın insan onayıyla olmasına ben karar verdim. Ayrıntılar AI günlüğünde (Kayıt 22–23; ürünün istemi Kayıt 23'te).

**En çok zorlandığım nokta ve nasıl aştım:**
Yapay zekâ yanıtını beklerken pencere donuyordu riski: Claude bir dakikaya kadar düşünebiliyor. İsteği ayrı iş parçacığına aldım; ama SQLite bağlantısı iş parçacıkları arasında paylaşılamıyor. Servisi üç adıma böldüm: veritabanı işleri ana iş parçacığında, yalnızca ağ isteği ayrı iş parçacığında. Bir de testte sıra–puan tutarlılığı kuralı (D6) kendi test verimi reddetti; kod değil test yanlıştı.

**Kendi kodumu açıklama düzeyim (1–5) ve gerekçesi:** 4
İstemi, şemayı, doğrulama kurallarını ve hata durumlarını satır satır anlatabiliyorum; kural tabanlı puan formülünü kendim hesaplayabiliyorum. İş parçacığı ile kuyruk arasındaki bekleme döngüsünü daha az iyi biliyorum.

**Bir sonraki adım için planım:**
Hafta 11: Takip ve Şeffaflık modülü. Bağışın hangi depoya girip hangi dağıtımla nereye ulaştığını izlemek, teslim onayı ve şeffaf görünüm.

---

## Hafta 11

**Bu hafta tamamladığım işler:**
Takip ve Şeffaflık modülü: stok hareketleri artık hangi bağıştan ya da dağıtımdan geldiğini kolon olarak tutuyor. Dağıtım ancak teslim onayıyla "Teslim edildi" oluyor: kim teslim aldı, kalem kalem sağlam/hasarlı miktar, eksikse açıklama. Eksik teslim edilen miktar talebe geri dönüyor. Her bağışın bir takip kodu var; kodla bağışın hangi noktaya ulaştığı görülüyor. Malzeme bazında bir şeffaflık özeti hazırladım. Ayrıca öneri sayfasının boş açılması sorununu düzelttim.

**Yeni öğrendiğim kavram/teknoloji:**
Veri modelinde türetilebilen değeri saklamamak (kayıp = gönderilen − sağlam − hasarlı), migration ile eski veriyi yeni yapıya taşımak ve FIFO (ilk giren ilk çıkar) ile karışan stokta iz sürmek.

**Yapay zekâdan nerede ve nasıl yararlandım:**
Veri modeli ve doğrulama örnekleri, eski veriyi taşıyan SQL ve FIFO algoritması için Claude kullandım; testlerle doğruladım. Teslimin yalnızca onayla olması, karşılanan miktarın sağlam teslim edilenle hesaplanması ve "tahmini" notu benim kararlarım. Ayrıntılar AI günlüğünde (Kayıt 24–25).

**En çok zorlandığım nokta ve nasıl aştım:**
Örnek veri stoğu tek bir "açılış devri"yle kuruyordu; bağışın izi sürülemiyordu. Örnek veriyi gerçek hareket zinciriyle (bağış girişi, dağıtım çıkışı, teslim onayı) yeniden kurdum. Bu değişiklik stoğa girmiş bir bağışın silinmesini de engelledi; eski bir test bunu deniyordu, testi yeni kurala göre düzelttim.

**Kendi kodumu açıklama düzeyim (1–5) ve gerekçesi:** 4
Teslim kurallarını, veri modelini ve FIFO'yu satır satır anlatabiliyorum. Şeffaflık özetindeki uzun SQL'in her alt sorgusunu daha çok çalışmam gerekiyor.

**Bir sonraki adım için planım:**
Hafta 12: dağıtım istatistikleri, grafikler ve bildirimler (kritik stok, son kullanma tarihi yaklaşan bağış, uzun bekleyen kritik talep).

---

## Hafta 12

**Bu hafta tamamladığım işler:**
Şeffaflık Raporu sayfası: karşılanan ihtiyaç oranı, tam/kısmen/ulaşmayan talepler, teslim süresi, tam teslim oranı; malzeme ve ihtiyaç noktası dökümleri; iki grafik; israf göstergeleri (son kullanma tarihi yaklaşan ve depoda duran partiler, atıl stok, hasarlı/kayıp); CSV dışa aktarma. Üst banda bildirimler: kritik stok, son kullanma, uzun bekleyen öncelikli talep, uzun süredir yolda olan dağıtım, sorunlu teslim; dakikada bir güncelleniyor.

**Yeni öğrendiğim kavram/teknoloji:**
Toplulaştırmada birim tutarlılığı (farklı birimler toplanmaz, talep bazında ortalama), medyanın ortalamadan farkı, yanıltıcı görselden kaçınma (sıfırdan başlayan ölçek, renk + etiket), Tkinter'da `after` ile zamanlama.

**Yapay zekâdan nerede ve nasıl yararlandım:**
Özet metinleri, metrik seçenekleri ve görselleştirme kuralları için Claude kullandım; hangi metriğin hangi karar sorusuna cevap verdiğini, birimlerin toplanmamasını ve bildirimlerin saklanmayıp hesaplanmasını ben belirledim. Beklenen değerleri elle hesaplayıp testlere yazdım. Ayrıntılar AI günlüğünde (Kayıt 26–27).

**En çok zorlandığım nokta ve nasıl aştım:**
"Karşılanan ihtiyaç oranı" için tek bir toplam istedim ama talepler farklı birimlerdeydi; toplamak anlamsız sonuç veriyordu. Oranı talep bazında hesaplayıp ortalamasını aldım, dağılımı (tam/kısmen/ulaşmadı) da yanına koydum. Grafikte de ilk sürümde sayım ekseninde "4,5 talep" yazıyordu; ara çizgiyi tam sayıya yuvarladım.

**Kendi kodumu açıklama düzeyim (1–5) ve gerekçesi:** 4
Metriklerin tanımını ve örnek veriyle hesabını, bildirim kurallarını anlatabiliyorum. Canvas'ta koordinat hesaplarını daha az iyi biliyorum.

**Bir sonraki adım için planım:**
Hafta 13: test ve hata ayıklama. Test kapsamını ölçmek, sınır ve hata senaryoları eklemek, bir hatayı adım adım ayıklayıp raporlamak.

---

## Hafta 13

**Bu hafta tamamladığım işler:**
Test kapsamını ölçtüm (%91), kapsamın düşük olduğu servisler için sınır ve hata senaryosu testleri yazdım (33 test). Testler beş gerçek hata buldu: `nan` miktarıyla çökme, `datetime` tarihle çökme, bağış izinde yanlış "ulaşan" miktarı, beklenmeyen hatanın exe'de görünmemesi ve Kurum'u giremediği sayfaya götüren bildirim. Hepsini düzelttim, her birine regresyon testi koydum. Test raporu ve hata kaydını yazdım; bilinen hataları (sayım rezervenin altına inebilir, arama aksan duyarlı, canlı API denenmedi) kayda geçirdim.

**Yeni öğrendiğim kavram/teknoloji:**
Test piramidi, dal kapsamı (`coverage --branch`), NaN'ın her karşılaştırmada `False` vermesi, SQLite'ın NaN'ı NULL saklaması, Tkinter'da `report_callback_exception`, `git worktree` ile eski sürümü ayrı klasörde çalıştırmak.

**Yapay zekâdan nerede ve nasıl yararlandım:**
Sınır durumu önerileri ve test iskeletleri için Claude kullandım. Hangi senaryonun önemli olduğunu, beklenen değerleri (ör. %87,5 = 35/40) ve hatanın kök nedenini ben doğruladım; yapay zekânın ilk tahmini ("kg'da stoğa NaN yazılıyor") eski sürümde denenince yanlış çıktı ve düzeltildi. Ayrıntılar AI günlüğünde (Kayıt 28–29).

**En çok zorlandığım nokta ve nasıl aştım:**
Kırmızı bir testin kodda mı testte mi hata olduğunu ayırmak. Bu hafta sekiz test benim yanlış varsayımım yüzünden kırmızıydı (nokta adı, sütun adı, veritabanı kısıtı, bildirim anahtarı), beş gerçek hata ise ayrıca bulundu. Her kırmızıda önce beklenen değeri elle yeniden hesapladım.

**Kendi kodumu açıklama düzeyim (1–5) ve gerekçesi:** 4
Her hatanın belirtisini, kök nedenini ve düzeltmesini anlatabiliyorum. Kapsam aracının alt süreçleri neden görmediğini daha az iyi biliyorum.

**Bir sonraki adım için planım:**
Hafta 14: README ve kurulum yönergesini temiz bir ortamda denemek, envanter aramasını iyileştirmek (B-2), exe derleme betiğini depoya almak. Ayrıca Test-Raporu §6'daki üç testi kendim yazmak.

---

## Hafta 14

**Bu hafta tamamladığım işler:**
Projeye giriş noktası olan teknik dokümantasyonu yazdım; servis API başvurusunu koddan üreten bir araç ve belgenin güncel kaldığını denetleyen testler ekledim. README'leri tamamladım (hızlı başlangıç, ayarlar, erişilebilirlik, sorun giderme) ve kurulum adımlarını temiz bir klasörde GitHub'dan sıfırdan denedim. Envanter aramasını Türkçe karakter gözetmez hâle getirdim, her pencereye Enter/Esc ekledim. Exe derleme betiğini depoya aldım.

**Yeni öğrendiğim kavram/teknoloji:**
Okuyucuya göre dokümantasyon, belgeyi koddan üretmek (`inspect`), ortam değişkeni ile `.env` önceliği, PyInstaller'ın ayrı sanal ortamda ve sabit sürümle çalıştırılması, Tkinter'da klavye olaylarını test etmek (`focus_force` + `event_generate`).

**Yapay zekâdan nerede ve nasıl yararlandım:**
README ve teknik belge taslakları, API belgesi üreticisi ve derleme betiği için Claude kullandım. Belgelerdeki sayıları (tablo sayısı 22, test sayıları) kodla karşılaştırdım; temiz ortam denemesi yapay zekâyla yaptığım bir düzenlemenin `main.py`'yi bozduğunu gösterdi (H14-3). Ayrıntılar AI günlüğünde (Kayıt 30–31).

**En çok zorlandığım nokta ve nasıl aştım:**
"Belge güncel mi?" sorusunu elle cevaplamak. Belgeyi koddan ürettim ve testlere bağladım: `.env.example` ile kodun uyuşmadığı (H14-1) ve kırık bağlantılar artık test kırmızısı.

**Kendi kodumu açıklama düzeyim (1–5) ve gerekçesi:** 4
Ayar okuma sırasını, derleme adımlarını ve kurulum yollarını anlatabiliyorum. Mimari ve modül açıklamalarını sözlüden önce kendi cümlelerimle yeniden yazmam gerekiyor (Teknik dokümantasyon §4'teki not).

**Bir sonraki adım için planım:**
Hafta 15: final sürüm `v1.0.0`, uçtan uca son doğrulama, savunma demosu ve sunum, jüri soruları.

---

## Hafta 15 (final)

**Bu hafta tamamladığım işler:**
Final sürüm `v1.0.0`. Savunma demosunu otomatik teste çevirdim (ekranda söyleyeceğim her sayı denetleniyor), GUI üzerinden baştan sona prova edip ekran görüntülerini aldım, etiketli sürümü temiz bir klasörde GitHub'dan kurup denedim. Sunum (14 slayt), konuşma notları ve jüri soruları hazır; teknik dokümantasyona ölçeklendirme ve "yeniden yapsam" bölümlerini ekledim.

**Yeni öğrendiğim kavram/teknoloji:**
Sürüm yönetimi (1.0.0'ın anlamı, sürüm numarasının tek kaynaktan gelmesi), demo senaryosunun test olarak yazılması, teknik sunumun bir mesaj / bir slayt kuralıyla kurulması.

**Yapay zekâdan nerede ve nasıl yararlandım:**
Sunum taslağı, jüri soruları ve final belgeleri için Claude kullandım. Demodaki sayıları test çalıştırarak doğruladım; sürüm tutarsızlığını (H15-1) ve panel metnindeki kesilmeyi (H15-2) final kontrolünde buldum. Ayrıntılar AI günlüğünde (Kayıt 32–33).

**En çok zorlandığım nokta ve nasıl aştım:**
Projenin tamamını 10 dakikada anlatılabilir hâle getirmek. Bir bağışın yolculuğunu hikâye olarak seçtim; her adım bir modülü gösteriyor.

**Kendi kodumu açıklama düzeyim (1–5) ve gerekçesi:** 4
Uçtan uca akışı, kuralları ve kararların gerekçesini anlatabiliyorum. Sunumdan önce modül açıklamalarını kendi cümlelerimle yeniden yazıp demoyu en az iki kez kendim prova etmeliyim.

**Projenin genel değerlendirmesi:**
Planlanan 13 başlığın hepsi tamamlandı; 245 + 15 test, 15 kayıtlı ve testli hata düzeltmesi, 33 AI günlüğü kaydı. Eksikler: canlı harita/yapay zekâ servisleri gerçek anahtarla denenmedi; tek bilgisayarda çalışıyor.
