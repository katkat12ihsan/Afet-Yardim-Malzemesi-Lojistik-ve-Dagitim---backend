"""Hafta 13 - Sınır durumları, hata senaryoları ve regresyon testleri.

Kapsam ölçümünde (coverage) hiç çalışmayan doğrulama dallarını ve "kullanıcı
beklenmedik bir şey yazarsa ne olur?" sorusunu dener. Her testin üstündeki not,
hangi iş kuralını ya da hangi hata kaydını (docs/Hata-Kaydi.md) koruduğunu söyler.
"""

import unittest
from datetime import date, datetime, timedelta

from backend.data.database import islem
from backend.data.repositories import KategoriRepository, StokRepository
from backend.models import DagitimDurumu
from backend.services.bagis_servisi import MAKS_KALEM, KalemGirdisi, tarih_cevir
from backend.services.bildirim_servisi import BildirimServisi
from backend.services.envanter_servisi import MAKS_TEK_HAREKET
from backend.services.hatalar import DogrulamaHatasi, OturumGecersiz, YetkisizErisim
from backend.services.rapor_servisi import RaporServisi
from backend.services.takip_servisi import TakipServisi
from tests.test_entegrasyon import Sistem

GELECEK = (date.today() + timedelta(days=200)).isoformat()


class SinirTesti(Sistem):
    def setUp(self):
        super().setUp()
        self.yonetici, self.depocu, self.kurum = self.giris("yonetici"), self.giris("depo1"), self.giris("kurum1")
        self.depocu_depo = self.kimlik.oturum_dogrula(self.depocu).depo_id
        kategori = next(k.id for k in KategoriRepository(self.db).listele() if k.ad == "Gıda")
        self.un = self.env.malzeme_ekle(self.yonetici, kategori, "Un", "kg").id     # kesirli birim


# ================================================================ H13-1: sayı girişi
class SayiGirisiTestleri(SinirTesti):
    def test_H13_1_nan_inf_ve_bilimsel_gosterim_reddedilir(self):
        """Önce: 'nan' adet'te ValueError, kg'da IntegrityError (NaN -> NULL) ile çöküyordu; '1e3' 1000 sayılıyordu."""
        for malzeme in (self.un, self.m["Battaniye"]):
            for metin in ("nan", "NaN", "inf", "-inf", "1e3", "1_000", "12.5.1", "12,", ",5", "+5", "on iki"):
                with self.subTest(malzeme=malzeme, metin=metin):
                    with self.assertRaises(DogrulamaHatasi):
                        self.env.stok_girisi(self.depocu, self.depocu_depo, malzeme, metin)
        self.assertIsNone(StokRepository(self.db).getir(self.depocu_depo, self.un))   # hiçbir şey yazılmadı

    def test_sayi_olmayan_python_degerleri_reddedilir(self):
        for deger in (float("nan"), float("inf"), True, None, [5]):
            with self.subTest(deger=deger), self.assertRaises(DogrulamaHatasi):
                self.env.stok_girisi(self.depocu, self.depocu_depo, self.un, deger)

    def test_turkce_ondalik_ve_bosluk_kabul_edilir(self):
        h = self.env.stok_girisi(self.depocu, self.depocu_depo, self.un, " 12,5 ")
        self.assertEqual(h.degisim, 12.5)
        self.assertEqual(self.env.stok_girisi(self.depocu, self.depocu_depo, self.un, "0.25").degisim, 0.25)

    def test_ust_sinir_dahil_bir_fazlasi_reddedilir(self):
        self.assertEqual(self.env.stok_girisi(self.depocu, self.depocu_depo, self.un, MAKS_TEK_HAREKET).degisim,
                         MAKS_TEK_HAREKET)
        with self.assertRaises(DogrulamaHatasi):
            self.env.stok_girisi(self.depocu, self.depocu_depo, self.un, MAKS_TEK_HAREKET + 0.001)

    def test_uc_basamaktan_kucuk_miktar_sifira_yuvarlanir_ve_reddedilir(self):
        with self.assertRaises(DogrulamaHatasi):
            self.env.stok_girisi(self.depocu, self.depocu_depo, self.un, "0,0004")

    def test_sayimda_sifir_kabul_negatif_reddedilir(self):
        self.env.stok_girisi(self.depocu, self.depocu_depo, self.un, 10)
        self.env.sayim_duzeltmesi(self.depocu, self.depocu_depo, self.un, "0", "Islanma nedeniyle imha")
        self.assertEqual(StokRepository(self.db).getir(self.depocu_depo, self.un).miktar, 0)
        with self.assertRaises(DogrulamaHatasi):
            self.env.sayim_duzeltmesi(self.depocu, self.depocu_depo, self.un, "-1", "Yanlış sayım")

    def test_talep_ve_teslim_de_ayni_sayi_kuralini_kullanir(self):
        with self.assertRaises(DogrulamaHatasi):
            self.esl.talep_ekle(self.kurum, self.nokta["Yayladere"], self.un, "nan")


# ======================================================= H13-2 ve bağış sınırları
class BagisSinirTestleri(SinirTesti):
    def kaydet(self, kalemler, **ek):
        ek.setdefault("yeni_bagisci", {"ad": "Sınır Testi Bağışçısı", "tur": "Bireysel"})
        return self.bagis.bagis_kaydet(self.depocu, self.depocu_depo, kalemler, **ek)

    def test_H13_2_son_kullanma_datetime_olarak_da_kabul_edilir(self):
        """Önce: datetime < date karşılaştırması TypeError veriyordu."""
        yarin = datetime.now() + timedelta(days=1)
        self.assertEqual(tarih_cevir(yarin), yarin.date())
        b = self.kaydet([KalemGirdisi(self.m["Konserve"], 5, yarin)])
        self.assertEqual(self.bagis.bagis_detayi(self.depocu, b.id)[0]["son_kullanma_tarihi"], yarin.date().isoformat())

    def test_son_kullanma_bugun_kabul_dun_red(self):
        self.kaydet([KalemGirdisi(self.m["Konserve"], 1, date.today())])
        with self.assertRaises(DogrulamaHatasi):
            self.kaydet([KalemGirdisi(self.m["Konserve"], 1, date.today() - timedelta(days=1))],
                        yeni_bagisci={"ad": "İkinci Bağışçı", "tur": "Bireysel"})

    def test_tarih_bicimleri(self):
        for metin in ("2027-06-30", "30.06.2027", "30/06/2027", " 30.06.2027 "):
            self.assertEqual(tarih_cevir(metin), date(2027, 6, 30))
        self.assertIsNone(tarih_cevir("  "))
        for metin in ("31.02.2027", "2027/06/30", "30-06-2027", "yarın"):
            with self.subTest(metin=metin), self.assertRaises(DogrulamaHatasi):
                tarih_cevir(metin)

    def test_gelecek_tarihli_bagis_reddedilir(self):
        with self.assertRaises(DogrulamaHatasi):
            self.kaydet([KalemGirdisi(self.m["Battaniye"], 1)], tarih=datetime.now() + timedelta(hours=1))

    def test_kalem_sayisi_siniri(self):
        kalemler = [KalemGirdisi(self.m["Konserve"], 1, date.today() + timedelta(days=i + 1))
                    for i in range(MAKS_KALEM + 1)]
        with self.assertRaises(DogrulamaHatasi) as h:
            self.kaydet(kalemler)
        self.assertIn(str(MAKS_KALEM), str(h.exception))
        self.kaydet(kalemler[:MAKS_KALEM])                                        # tam sınır geçer

    def test_bagisci_iletisim_dogrulamasi(self):
        for bilgi in ({"telefon": "0555-000-00-00"}, {"telefon": "12345"}, {"eposta": "a@b"},
                      {"eposta": "ad soyad@x.com"}, {"tur": "Anonim"}, {"ad": "A"}):
            with self.subTest(bilgi=bilgi), self.assertRaises(DogrulamaHatasi):
                self.kaydet([KalemGirdisi(self.m["Battaniye"], 1)],
                            yeni_bagisci={"ad": "Geçerli Ad", "tur": "Bireysel", **bilgi})

    def test_ayni_bagisci_buyuk_kucuk_harf_ve_turkce_i_ile(self):
        self.kaydet([KalemGirdisi(self.m["Battaniye"], 1)], yeni_bagisci={"ad": "İlkay Işık", "tur": "Bireysel"})
        with self.assertRaises(DogrulamaHatasi):
            self.kaydet([KalemGirdisi(self.m["Battaniye"], 1)], yeni_bagisci={"ad": "ilkay  ışık", "tur": "Bireysel"})

    def test_bagisci_secilmezse_ya_da_yoksa(self):
        with self.assertRaises(DogrulamaHatasi):
            self.bagis.bagis_kaydet(self.depocu, self.depocu_depo, [KalemGirdisi(self.m["Battaniye"], 1)])
        with self.assertRaises(DogrulamaHatasi):
            self.kaydet([KalemGirdisi(self.m["Battaniye"], 1)], bagisci_id=999_999, yeni_bagisci=None)

    def test_bagis_detayi_yok_ve_baska_depo(self):
        with self.assertRaises(DogrulamaHatasi):
            self.bagis.bagis_detayi(self.depocu, 999_999)
        baska = next(d for d in self.depo.values() if d != self.depocu_depo)
        b = self.bagis.bagis_kaydet(self.yonetici, baska, [KalemGirdisi(self.m["Battaniye"], 1)],
                                    yeni_bagisci={"ad": "Başka Depo Bağışçısı", "tur": "Kurumsal"})
        with self.assertRaises(YetkisizErisim):
            self.bagis.bagis_detayi(self.depocu, b.id)

    def test_hata_olunca_hicbir_kalem_yazilmaz(self):
        """B8: ikinci kalem geçersizse birinci de stoğa eklenmez."""
        once = self.stok("Bingöl", "Battaniye")
        with self.assertRaises(DogrulamaHatasi):
            self.kaydet([KalemGirdisi(self.m["Battaniye"], 5), KalemGirdisi(self.m["Battaniye"], "nan")])
        self.assertEqual(self.stok("Bingöl", "Battaniye"), once)


# ============================================================ eşleştirme sınırları
class EslestirmeSinirTestleri(SinirTesti):
    def acik_talep(self):
        return next(t for t in self.esl.talepler(self.kurum) if t.kalan > 0)

    def test_olmayan_kayitlar(self):
        for cagri in (lambda: self.esl.talep_iptal(self.kurum, 999_999),
                      lambda: self.esl.oneri(self.kurum, 999_999),
                      lambda: self.esl.talep_ekle(self.kurum, 999_999, self.un, 1),
                      lambda: self.esl.dagitim_durumu_degistir(self.kurum, 999_999, DagitimDurumu.YOLDA)):
            with self.assertRaises(DogrulamaHatasi):
                cagri()

    def test_iki_kez_iptal(self):
        t = self.esl.talep_ekle(self.kurum, self.nokta["Yayladere"], self.un, 10)
        self.esl.talep_iptal(self.kurum, t.id)
        with self.assertRaises(DogrulamaHatasi) as h:
            self.esl.talep_iptal(self.kurum, t.id)
        self.assertIn("zaten iptal", str(h.exception))

    def test_atama_hatalari_hicbir_dagitim_olusturmaz(self):
        t = self.acik_talep()
        sayi = len(self.esl.dagitim_listesi(self.kurum))
        d = self.depo["Bingöl"]
        for atamalar in ([], [(999_999, 1)], [(d, 1), (d, 1)], [(d, 0)], [(d, "nan")], [(d, t.kalan + 1)]):
            with self.subTest(atamalar=atamalar), self.assertRaises(DogrulamaHatasi):
                self.esl.eslestir(self.kurum, t.id, atamalar)
        self.assertEqual(len(self.esl.dagitim_listesi(self.kurum)), sayi)

    def test_iptal_edilmis_talep_eslestirilemez(self):
        t = self.esl.talep_ekle(self.kurum, self.nokta["Yayladere"], self.un, 1)
        self.esl.talep_iptal(self.kurum, t.id)
        with self.assertRaises(DogrulamaHatasi):
            self.esl.eslestir(self.kurum, t.id, [(self.depo["Bingöl"], 1)])


# ============================================================= tanım (Yönetici) sınırları
class TanimSinirTestleri(SinirTesti):
    def test_kategori_ve_malzeme_alan_hatalari(self):
        for cagri in (lambda: self.env.kategori_ekle(self.yonetici, "x"),
                      lambda: self.env.kategori_ekle(self.yonetici, "  gıda "),            # var olan, boşluklu
                      lambda: self.env.malzeme_ekle(self.yonetici, 999_999, "Mercimek", "kg"),
                      lambda: self.env.malzeme_ekle(self.yonetici, self.kategori_un(), "M", "kg"),
                      lambda: self.env.malzeme_ekle(self.yonetici, self.kategori_un(), "Mercimek", "ton"),
                      lambda: self.env.malzeme_ekle(self.yonetici, self.kategori_un(), "UN", "kg")):  # aynı ad
            with self.assertRaises(DogrulamaHatasi):
                cagri()

    def kategori_un(self):
        return next(m.kategori_id for m in self.env.malzemeler(self.yonetici) if m.id == self.un)

    def test_dolu_ve_olmayan_kategori_silinemez(self):
        with self.assertRaises(DogrulamaHatasi):
            self.env.kategori_sil(self.yonetici, self.kategori_un())
        k = self.env.kategori_ekle(self.yonetici, "Geçici Kategori")
        self.env.kategori_sil(self.yonetici, k.id)
        with self.assertRaises(DogrulamaHatasi):
            self.env.kategori_sil(self.yonetici, k.id)

    def test_kullanilmayan_malzemenin_birimi_degisir_kullanilanin_degismez(self):
        self.env.malzeme_guncelle(self.yonetici, self.un, self.kategori_un(), "Un", "koli")      # henüz hareket yok
        self.env.stok_girisi(self.depocu, self.depocu_depo, self.un, 3)
        with self.assertRaises(DogrulamaHatasi):
            self.env.malzeme_guncelle(self.yonetici, self.un, self.kategori_un(), "Un", "kg")
        with self.assertRaises(DogrulamaHatasi):
            self.env.malzeme_sil(self.yonetici, self.un)

    def test_sayimda_fark_yoksa_kayit_yazilmaz(self):
        self.env.stok_girisi(self.depocu, self.depocu_depo, self.un, 4)
        with self.assertRaises(DogrulamaHatasi) as h:
            self.env.sayim_duzeltmesi(self.depocu, self.depocu_depo, self.un, "4,0", "Haftalık sayım")
        self.assertIn("aynı", str(h.exception))


# ====================================================== H12-1 regresyonu: bildirim yönlendirmesi
class BildirimYonlendirmeTesti(SinirTesti):
    def test_her_rol_bildiriminin_sayfasina_girebilir(self):
        """H12-1 ve H13-5: bildirim, rolün giremediği sayfaya götürmemeli.

        H12-1: SKT bildirimi depo görevlisini Rapor'a; H13-5: kritik stok bildirimi Kurum'u Envanter'e götürüyordu.
        """
        from backend.services.yetki import erisebilir_mi
        self.env.kritik_seviye_ayarla(self.depocu, self.depocu_depo, self.m["Battaniye"], 100_000)
        ileride = BildirimServisi(self.db, self.kimlik, saat=lambda: datetime.now() + timedelta(days=400))
        gorulen = set()
        for token in (self.yonetici, self.kurum, self.depocu):
            kullanici = self.kimlik.oturum_dogrula(token)
            for b in ileride.bildirimler(token):
                gorulen.add(b.anahtar.split(":")[0])
                self.assertTrue(erisebilir_mi(kullanici, b.sayfa), (kullanici.rol, b.anahtar, b.sayfa))
        self.assertGreaterEqual(len(gorulen), 3, gorulen)          # en az 3 bildirim türü denendi
        kurum_stok = [b for b in ileride.bildirimler(self.kurum) if b.anahtar.startswith("stok:")]
        self.assertTrue(kurum_stok)
        self.assertEqual({b.sayfa for b in kurum_stok}, {"ihtiyac"})   # Stok–Talep Dengesi


# ================================================================== kimlik sınırları
class KimlikSinirTestleri(SinirTesti):
    def test_bos_ve_uydurma_token(self):
        for token in (None, "", "uydurma-token"):
            with self.subTest(token=token), self.assertRaises(OturumGecersiz):
                self.kimlik.oturum_dogrula(token)

    def test_suresi_dolan_oturum(self):
        with islem(self.db):
            self.db.execute("UPDATE oturum SET olusturma = ?, son_kullanma = ?",
                            ((datetime.now() - timedelta(hours=9)).isoformat(),
                             (datetime.now() - timedelta(minutes=1)).isoformat()))
        with self.assertRaises(OturumGecersiz) as h:
            self.env.erisilebilir_depolar(self.depocu)
        self.assertIn("süresi doldu", str(h.exception))

    def test_pasif_hesabin_acik_oturumu_kapanir_ve_parolasi_sifirlanamaz(self):
        kullanici = self.kimlik.oturum_dogrula(self.depocu)
        with islem(self.db):
            self.db.execute("UPDATE kullanici SET aktif = 0 WHERE id = ?", (kullanici.id,))
        with self.assertRaises(OturumGecersiz):
            self.kimlik.oturum_dogrula(self.depocu)
        with self.assertRaises(DogrulamaHatasi):
            self.kimlik.parola_sifirla(self.yonetici, kullanici.id)

    def test_cikis_iki_kez_hata_vermez(self):
        self.kimlik.cikis_yap(self.kurum)
        self.kimlik.cikis_yap(self.kurum)
        with self.assertRaises(OturumGecersiz):
            self.kimlik.oturum_dogrula(self.kurum)

    def test_kayit_alan_sinirlari(self):
        for kadi, ad in (("ab", "Ad Soyad"), ("a" * 31, "Ad Soyad"), ("ad soyad", "Ad Soyad"),
                         ("ali;drop", "Ad Soyad"), ("gecerli_ad", "   ")):
            with self.subTest(kadi=kadi), self.assertRaises(DogrulamaHatasi):
                self.kimlik.kayit_ol(kadi, ad, "Guvenli123", "Guvenli123", self.kimlik.oturum_dogrula(self.kurum).rol)

    def test_sql_enjeksiyonu_denemesi_giris_yapamaz(self):
        with self.assertRaises(Exception):
            self.kimlik.giris_yap("yonetici' --", "x")
        with self.assertRaises(Exception):
            self.kimlik.giris_yap("' OR '1'='1", "' OR '1'='1")
        self.assertEqual(len(self.kimlik.kullanicilari_listele(self.yonetici)), 3)   # tablo yerinde


# ========================================== uçtan uca: kısmi ve hasarlı teslim zinciri
class KismiTeslimSenaryosu(SinirTesti):
    def test_hasarli_teslim_rapora_bildirime_ve_bagis_izine_yansir(self):
        """Bağış -> talep -> eşleştirme -> yola çıkış -> eksik/hasarlı teslim -> rapor, bildirim, iz."""
        takip = TakipServisi(self.db, self.kimlik, self.esl)
        rapor = RaporServisi(self.db, self.kimlik, self.esl, takip)
        bildirim = BildirimServisi(self.db, self.kimlik)
        ozet_once = rapor.ozet(self.yonetici)

        b = self.bagis.bagis_kaydet(self.depocu, self.depocu_depo, [KalemGirdisi(self.un, "50,5", GELECEK)],
                                    yeni_bagisci={"ad": "Değirmen Kooperatifi", "tur": "Kurumsal"})
        t = self.esl.talep_ekle(self.kurum, self.nokta["Yayladere"], self.un, 40)
        [d] = self.esl.eslestir(self.kurum, t.id, [(self.depocu_depo, 40)], "12 ABC 13")
        self.esl.dagitim_durumu_degistir(self.kurum, d.id, DagitimDurumu.YOLDA)
        self.assertAlmostEqual(StokRepository(self.db).getir(self.depocu_depo, self.un).miktar, 10.5)

        form = takip.teslim_formu(self.kurum, d.id)
        [kalem] = form.kalemler
        with self.assertRaises(DogrulamaHatasi):                                  # T3: 35 + 6 > 40
            takip.teslim_onayla(self.kurum, d.id, "Muhtar", {kalem.dagitim_kalemi_id: (35, 6)})
        takip.teslim_onayla(self.kurum, d.id, "Muhtar", {kalem.dagitim_kalemi_id: ("35", "2,5")}, "Çuval yırtık")

        ozet = rapor.ozet(self.yonetici)
        self.assertEqual(ozet.talep_sayisi, ozet_once.talep_sayisi + 1)
        self.assertEqual(ozet.kismen, ozet_once.kismen + 1)                       # 35/40: kısmen
        self.assertEqual(ozet.teslim_sayisi, ozet_once.teslim_sayisi + 1)
        un = next(s for s in rapor.malzeme_bazinda(self.yonetici) if s.malzeme == "Un")
        self.assertAlmostEqual(un.karsilanma, 87.5)                               # 35 / 40
        self.assertTrue(any(k.malzeme == "Un" for k in rapor.kayip_hasar(self.yonetici)))
        self.assertTrue(any(x.anahtar == f"teslim:{d.id}" and "Yayladere" in x.baslik
                            for x in bildirim.bildirimler(self.kurum)))
        iz = takip.bagis_izi(self.yonetici, b.id)
        [kalem_izi] = iz.kalemler                                                  # FIFO: tek Un kaynağı bu bağış
        self.assertEqual({(x.tur, x.miktar, x.teslim_sonucu, x.saglam) for x in kalem_izi.dagilim},
                         {("dagitim", 40, "Hasarlı", 35), ("depoda", 10.5, "", None)})
        # H13-3: önce 40 (gönderilenin tamamı) dönüyordu; bağışçıya yalnızca sağlam ulaşan gösterilir
        self.assertEqual(kalem_izi.teslim_noktasina_ulasan, 35)
        with self.assertRaises(DogrulamaHatasi):                                  # tek, değiştirilemez onay
            takip.teslim_onayla(self.kurum, d.id, "Muhtar", {kalem.dagitim_kalemi_id: (40, 0)})
        self.assertTrue(self.stok_hareketle_tutarli())


# ============================== Test-Raporu §6: önerilen üç test (Claude ile yazıldı, AI günlüğü Kayıt 34)
class OnerilenTestler(SinirTesti):
    """Test-Raporu §6'da önerilen üç senaryo. Beklenen değerler önce elle hesaplandı (her testin notunda)."""

    def test_sayim_rezervenin_altina_inebilir_ama_dagitim_yola_cikamaz(self):
        """Bilinen B-1: 50 kg stok, 30 kg planlı dağıtım (rezerve); sayımda 20 kg bulunur.

        Beklenen: sayım kabul edilir (fiziksel gerçek), dağıtım yola çıkarken "Yetersiz stok" verir
        ve hiçbir şey değişmez: stok 20, dağıtım hâlâ "Planlandı".
        """
        self.env.stok_girisi(self.depocu, self.depocu_depo, self.un, 50)
        t = self.esl.talep_ekle(self.kurum, self.nokta["Yayladere"], self.un, 30)
        [d] = self.esl.eslestir(self.kurum, t.id, [(self.depocu_depo, 30)])
        with self.assertRaises(DogrulamaHatasi):                         # K9: serbest 20, 25 çıkamaz
            self.env.stok_cikisi(self.depocu, self.depocu_depo, self.un, 25)
        self.env.sayim_duzeltmesi(self.depocu, self.depocu_depo, self.un, 20, "Sayımda 30 kg eksik çıktı")
        with self.assertRaises(DogrulamaHatasi) as h:
            self.esl.dagitim_durumu_degistir(self.kurum, d.id, DagitimDurumu.YOLDA)
        self.assertIn("Yetersiz stok", str(h.exception))
        self.assertEqual(StokRepository(self.db).getir(self.depocu_depo, self.un).miktar, 20)
        self.assertEqual(next(x for x in self.esl.dagitim_listesi(self.kurum) if x["id"] == d.id)["durum"], "Planlandı")
        self.assertTrue(self.stok_hareketle_tutarli())

    def test_kismi_teslimde_kalan_talebe_doner_ve_fazlasi_eslestirilemez(self):
        """60 kg talep, 40 kg gönderilir, 35 kg sağlam teslim edilir (5 kg eksik).

        Beklenen: karşılanan = sağlam teslim = 35, kalan = 60 - 35 = 25; ikinci eşleştirmede
        26 kg reddedilir (E2: fazla gönderim), 25 kg kabul edilir ve talep kapanır.
        """
        takip = TakipServisi(self.db, self.kimlik, self.esl)
        self.env.stok_girisi(self.depocu, self.depocu_depo, self.un, 100)
        t = self.esl.talep_ekle(self.kurum, self.nokta["Yayladere"], self.un, 60)
        [d] = self.esl.eslestir(self.kurum, t.id, [(self.depocu_depo, 40)])
        self.esl.dagitim_durumu_degistir(self.kurum, d.id, DagitimDurumu.YOLDA)
        [k] = takip.teslim_formu(self.kurum, d.id).kalemler
        takip.teslim_onayla(self.kurum, d.id, "Muhtar", {k.dagitim_kalemi_id: (35, 0)}, "5 kg eksik geldi")
        talep = next(x for x in self.esl.talepler(self.kurum) if x.id == t.id)
        self.assertEqual((talep.karsilanan, talep.kalan), (35, 25))
        with self.assertRaises(DogrulamaHatasi):
            self.esl.eslestir(self.kurum, t.id, [(self.depocu_depo, 26)])
        self.esl.eslestir(self.kurum, t.id, [(self.depocu_depo, 25)])
        talep = next(x for x in self.esl.talepler(self.kurum, sadece_acik=False) if x.id == t.id)
        self.assertEqual(talep.kalan, 0)

    def test_son_kullanma_gecince_okunmus_bildirim_yeniden_okunmamis_olur(self):
        """Konserve bağışı, son kullanma 20 gün sonra. Depo görevlisi bildirimi okundu işaretler.

        Beklenen: 21 gün sonra aynı parti "geçti" (Kritik) olur; bildirim anahtarı seviyeyi
        içerdiği için yeni bir bildirimdir ve yeniden okunmamış görünür.
        """
        simdi = datetime.now()
        skt = (simdi + timedelta(days=20)).date()
        b = self.bagis.bagis_kaydet(self.depocu, self.depocu_depo, [KalemGirdisi(self.m["Konserve"], 10, skt)],
                                    yeni_bagisci={"ad": "Son Kullanma Testi", "tur": "Bireysel"})
        bugun = BildirimServisi(self.db, self.kimlik, saat=lambda: simdi)
        [uyari] = [x for x in bugun.bildirimler(self.depocu) if x.anahtar.startswith(f"skt:{b.id}:")]
        self.assertIn("20 gün var", uyari.mesaj)
        self.assertEqual(bugun.okundu_isaretle(self.depocu, [uyari.anahtar]), 1)
        self.assertTrue(next(x for x in bugun.bildirimler(self.depocu) if x.anahtar == uyari.anahtar).okundu)

        ileride = BildirimServisi(self.db, self.kimlik, saat=lambda: simdi + timedelta(days=21))
        [kritik] = [x for x in ileride.bildirimler(self.depocu) if x.anahtar.startswith(f"skt:{b.id}:")]
        self.assertNotEqual(kritik.anahtar, uyari.anahtar)               # seviye değişti: yeni anahtar
        self.assertIn("1 gün önce geçti", kritik.mesaj)
        self.assertFalse(kritik.okundu)                                  # yeniden dikkat çekiyor


# ========================================== v1.0.2: takip kodu yazılışları ve izlenemeyen eski bağış
class TakipKoduTestleri(SinirTesti):
    def setUp(self):
        super().setUp()
        self.takip = TakipServisi(self.db, self.kimlik, self.esl)

    def test_kod_yazilislari(self):
        from backend.services.takip_servisi import koddan_bagis_id
        for metin in ("BG-00007", "bg-7", "7", "BG00007", "BG 00007", "BG_00007", "BG–00007", "#7", " bg-00007 "):
            with self.subTest(metin=metin):
                self.assertEqual(koddan_bagis_id(metin), 7)
        for metin in ("", "BG-", "abc", "BG-7a"):
            with self.subTest(metin=metin):
                self.assertIsNone(koddan_bagis_id(metin))

    def test_bos_kod_anlasilir_mesaj(self):
        with self.assertRaises(DogrulamaHatasi) as h:
            self.takip.bagis_izi(self.yonetici, "   ")
        self.assertIn("Takip kodu yazın", str(h.exception))

    def test_giris_hareketi_olmayan_eski_bagis_nedenini_soyler(self):
        """Gerçek veritabanında Hafta 6 döneminden kalan bağışlar: kayıt var, stoğa giriş hareketi yok."""
        with islem(self.db):
            bagis_id = self.db.execute("INSERT INTO bagis (bagisci_id, depo_id, tarih, aciklama) VALUES (1, ?, ?, '')",
                                       (self.depocu_depo, "2026-10-01T10:00:00")).lastrowid
            self.db.execute("INSERT INTO bagis_kalemi (bagis_id, malzeme_id, miktar) VALUES (?, ?, 100)",
                            (bagis_id, self.m["Battaniye"]))
        iz = self.takip.bagis_izi(self.yonetici, f"BG{bagis_id:05d}")
        self.assertFalse(iz.izlenebilir)
        self.assertIn("giriş hareketi kayıtlı değil", iz.uyari)
        self.assertEqual([k.malzeme for k in iz.kalemler], ["Battaniye"])

    def test_yeni_bagis_izlenebilir_uyari_yok(self):
        b = self.bagis.bagis_kaydet(self.depocu, self.depocu_depo, [KalemGirdisi(self.m["Battaniye"], 5)],
                                    yeni_bagisci={"ad": "İz Testi", "tur": "Bireysel"})
        iz = self.takip.bagis_izi(self.yonetici, f"BG {b.id:05d}")
        self.assertTrue(iz.izlenebilir)
        self.assertEqual(iz.uyari, "")


if __name__ == "__main__":
    unittest.main()
