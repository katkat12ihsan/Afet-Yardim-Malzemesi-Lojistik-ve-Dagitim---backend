"""Hafta 11 - Takip ve Şeffaflık: takip kaydı, teslim onayı (T1-T6), bağış izi (FIFO), şeffaflık özeti."""

import shutil
import tempfile
import unittest
from datetime import datetime, timedelta
from pathlib import Path

from backend import config
from backend.data import database
from backend.data.database import baglanti_ac, islem, migrasyonlari_uygula
from backend.data.ornek_veri import KULLANICILAR, ornek_kullanicilari_yukle, ornek_veri_yukle
from backend.data.repositories import DagitimRepository, StokRepository
from backend.models import DagitimDurumu
from backend.services.envanter_servisi import EnvanterServisi
from backend.services.eslestirme_servisi import EslestirmeServisi
from backend.services.hatalar import DogrulamaHatasi, YetkisizErisim
from backend.services.kimlik_servisi import KimlikServisi
from backend.services.takip_servisi import TakipServisi, fifo_dagilimi, koddan_bagis_id, takip_kodu

SIMDI = datetime(2026, 11, 28, 12, 0)


class TakipTesti(unittest.TestCase):
    def setUp(self):
        self._eski = config.PAROLA_ITERASYON
        config.PAROLA_ITERASYON = 1_000
        self.db = baglanti_ac(":memory:")
        migrasyonlari_uygula(self.db)
        with islem(self.db):
            ornek_veri_yukle(self.db)
            ornek_kullanicilari_yukle(self.db)
        self.kimlik = KimlikServisi(self.db)
        self.env = EnvanterServisi(self.db, self.kimlik)
        self.esl = EslestirmeServisi(self.db, self.kimlik, self.env)
        self.takip = TakipServisi(self.db, self.kimlik, self.esl, saat=lambda: SIMDI)
        p = {k: s for k, _, s, _, _ in KULLANICILAR}
        self.kurum = self.kimlik.giris_yap("kurum1", p["kurum1"])
        self.depo = self.kimlik.giris_yap("depo1", p["depo1"])           # Bingöl Merkez deposu
        self.yonetici = self.kimlik.giris_yap("yonetici", p["yonetici"])

    def tearDown(self):
        self.db.close()
        config.PAROLA_ITERASYON = self._eski

    def yoldaki(self):
        return self.takip.teslim_bekleyenler(self.kurum)[0]

    def tam(self, bekleyen):
        return {k.dagitim_kalemi_id: (k.gonderilen, 0) for k in bekleyen.kalemler}

    def talep(self, malzeme):
        return next(t for t in self.esl.talepler(self.kurum, sadece_acik=False)
                    if t.malzeme == malzeme and t.nokta.startswith("Karlıova"))


# ================================================================ takip kaydı
class TakipKaydiTestleri(TakipTesti):
    def test_ornek_veride_her_bagis_girisi_ve_dagitim_cikisi_kaynagiyla(self):
        girisler = self.db.execute("SELECT COUNT(*) FROM stok_hareketi WHERE bagis_id IS NOT NULL").fetchone()[0]
        kalemler = self.db.execute("SELECT COUNT(*) FROM bagis_kalemi").fetchone()[0]
        self.assertEqual(girisler, kalemler)
        cikis = self.db.execute("SELECT COUNT(*) FROM stok_hareketi WHERE dagitim_id IS NOT NULL").fetchone()[0]
        yolda_teslim = self.db.execute("""SELECT COUNT(*) FROM dagitim_kalemi dk JOIN dagitim d ON d.id = dk.dagitim_id
                                          WHERE d.durum IN ('Yolda', 'Teslim edildi')""").fetchone()[0]
        self.assertEqual(cikis, yolda_teslim)
        for s in StokRepository(self.db).listele():                     # stok = hareketlerin toplamı
            toplam = self.db.execute("SELECT COALESCE(SUM(degisim), 0) FROM stok_hareketi WHERE depo_id = ? "
                                     "AND malzeme_id = ?", (s.depo_id, s.malzeme_id)).fetchone()[0]
            self.assertAlmostEqual(toplam, s.miktar)

    def test_yeni_bagis_ve_dagitim_hareketi_kaynagini_yazar(self):
        from backend.services.bagis_servisi import BagisServisi, KalemGirdisi
        malzeme = next(m for m in self.esl.malzemeler(self.kurum) if m.ad == "Hijyen kiti")
        b = BagisServisi(self.db, self.kimlik, self.env).bagis_kaydet(
            self.depo, 1, [KalemGirdisi(malzeme.id, 15)], bagisci_id=1)
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM stok_hareketi WHERE bagis_id = ?", (b.id,)).fetchone()[0], 1)

    def test_migration_009_eski_veriyi_doldurur(self):
        db = baglanti_ac(":memory:")
        asil = database.MIGRASYON_KLASORU
        with tempfile.TemporaryDirectory() as gecici:
            for dosya in asil.glob("00[1-8]_*.sql"):
                shutil.copy(dosya, gecici)
            database.MIGRASYON_KLASORU = Path(gecici)
            try:
                migrasyonlari_uygula(db)
            finally:
                database.MIGRASYON_KLASORU = asil
        db.executescript("""
            INSERT INTO kategori (ad) VALUES ('Gıda');
            INSERT INTO malzeme (kategori_id, ad, birim) VALUES (1, 'Su', 'adet');
            INSERT INTO depo (ad, il, ilce) VALUES ('D', 'Bingöl', 'Merkez');
            INSERT INTO ihtiyac_noktasi (ad, il, ilce) VALUES ('N', 'Bingöl', 'Kiğı');
            INSERT INTO bagisci (ad) VALUES ('B');
            INSERT INTO bagis (bagisci_id, depo_id, tarih) VALUES (1, 1, '2026-10-01T10:00');
            INSERT INTO dagitim (depo_id, ihtiyac_noktasi_id, planlanan_tarih, teslim_tarihi, durum)
                 VALUES (1, 1, '2026-10-02T08:00', '2026-10-02T12:00', 'Teslim edildi');
            INSERT INTO dagitim_kalemi (dagitim_id, malzeme_id, miktar) VALUES (1, 1, 30);
            INSERT INTO stok_hareketi (depo_id, malzeme_id, tur, degisim, onceki_miktar, sonraki_miktar, aciklama, tarih)
                 VALUES (1, 1, 'Giriş', 100, 0, 100, 'Bağış #1 - B', '2026-10-01T10:00'),
                        (1, 1, 'Çıkış', -30, 100, 70, 'Dağıtım #1 -> N', '2026-10-02T08:00'),
                        (1, 1, 'Giriş', 5, 70, 75, 'Bağış #99 - yok', '2026-10-03T08:00');
        """)
        db.commit()
        self.assertEqual(migrasyonlari_uygula(db)[0], "009_takip.sql")
        h = db.execute("SELECT bagis_id, dagitim_id FROM stok_hareketi ORDER BY id").fetchall()
        self.assertEqual([tuple(r) for r in h], [(1, None), (None, 1), (None, None)])   # olmayan bağış bağlanmaz
        onay = db.execute("SELECT sonuc, onaylayan_id FROM teslim_onayi WHERE dagitim_id = 1").fetchone()
        self.assertEqual(tuple(onay), ("Tam", None))
        self.assertEqual(db.execute("SELECT teslim_edilen FROM teslim_kalemi").fetchone()[0], 30)
        db.close()


# =============================================================== teslim onayı
class TeslimOnayiTestleri(TakipTesti):
    def hata(self, *arg, **kw) -> str:
        with self.assertRaises(DogrulamaHatasi) as h:
            self.takip.teslim_onayla(self.kurum, *arg, **kw)
        return str(h.exception)

    def test_tam_teslim(self):
        b = self.yoldaki()
        o = self.takip.teslim_onayla(self.kurum, b.dagitim_id, "Kriz masası sorumlusu", self.tam(b))
        self.assertEqual((o.sonuc, o.teslim_alan, o.onaylayan, o.kayip), ("Tam", "Kriz masası sorumlusu", "kurum1", 0))
        self.assertEqual(DagitimRepository(self.db).getir(b.dagitim_id).durum, DagitimDurumu.TESLIM_EDILDI)
        self.assertEqual(self.takip.teslim_bekleyenler(self.kurum), [])

    def test_t1_yalnizca_yoldaki_dagitim(self):
        planli = next(d for d in self.esl.dagitim_listesi(self.kurum) if d["durum"] == "Planlandı")
        self.assertIn("önce yola çıkarılmalı", self.hata(planli["id"], "Kriz masası", {}))
        teslim = next(d for d in self.esl.dagitim_listesi(self.kurum) if d["durum"] == "Teslim edildi")
        self.assertIn("değiştirilemez", self.hata(teslim["id"], "Kriz masası", {}))
        with self.assertRaises(DogrulamaHatasi):                         # durum düğmesiyle teslim yok
            self.esl.dagitim_durumu_degistir(self.kurum, self.yoldaki().dagitim_id, DagitimDurumu.TESLIM_EDILDI)

    def test_t2_teslim_alan(self):
        b = self.yoldaki()
        self.assertIn("3-80 karakter", self.hata(b.dagitim_id, " a ", self.tam(b)))

    def test_t3_kalem_miktarlari(self):
        b = self.yoldaki()
        ilk, ikinci = b.kalemler[0], b.kalemler[1]
        durumlar = [
            ({ilk.dagitim_kalemi_id: (ilk.gonderilen + 1, 0), ikinci.dagitim_kalemi_id: (ikinci.gonderilen, 0)}, "aşamaz"),
            ({ilk.dagitim_kalemi_id: (-1, 0), ikinci.dagitim_kalemi_id: (ikinci.gonderilen, 0)}, "eksi"),
            ({ilk.dagitim_kalemi_id: ("abc", 0), ikinci.dagitim_kalemi_id: (ikinci.gonderilen, 0)}, "sayı değil"),
            ({ilk.dagitim_kalemi_id: ("2,5", 0), ikinci.dagitim_kalemi_id: (ikinci.gonderilen, 0)}, "tam sayı"),
            ({ilk.dagitim_kalemi_id: (ilk.gonderilen, 0)}, "Her kalem için"),
            ({**self.tam(b), 9999: (1, 0)}, "ait olmayan"),
            ({ilk.dagitim_kalemi_id: (ilk.gonderilen - 5, 6), ikinci.dagitim_kalemi_id: (ikinci.gonderilen, 0)}, "aşamaz"),
        ]
        for kalemler, mesaj in durumlar:
            with self.subTest(mesaj=mesaj):
                self.assertIn(mesaj, self.hata(b.dagitim_id, "Kriz masası", kalemler, aciklama="açıklama metni"))

    def test_t4_eksik_hasarli_aciklama_zorunlu_ve_talep_yeniden_acilir(self):
        b = self.yoldaki()                       # Karlıova: Battaniye 200, Kuru gıda 120
        battaniye = next(k for k in b.kalemler if k.malzeme == "Battaniye")
        kalemler = {**self.tam(b), battaniye.dagitim_kalemi_id: (180, 5)}
        self.assertIn("açıklayın", self.hata(b.dagitim_id, "Kriz masası", kalemler))
        once = self.talep("Battaniye")
        o = self.takip.teslim_onayla(self.kurum, b.dagitim_id, "Kriz masası", kalemler, "5 adet ıslak, 15 adet eksik")
        self.assertEqual((o.sonuc, o.teslim_edilen, o.hasarli, o.kayip), ("Hasarlı", 180 + 120, 5, 15))
        sonra = self.talep("Battaniye")
        self.assertEqual(round(sonra.kalan - once.kalan), 20)            # gelmeyen 20 talebe geri döndü
        self.assertEqual(sonra.durum, "Kısmen karşılandı")

    def test_t5_teslim_zamani(self):
        b = self.yoldaki()
        self.assertIn("gelecekte", self.hata(b.dagitim_id, "Kriz masası", self.tam(b),
                                             teslim_tarihi=SIMDI + timedelta(hours=1)))
        self.assertIn("yola çıkıştan", self.hata(b.dagitim_id, "Kriz masası", self.tam(b),
                                                 teslim_tarihi=datetime(2026, 10, 1)))

    def test_t6_yetki(self):
        with self.assertRaises(YetkisizErisim):
            self.takip.teslim_onayla(self.depo, self.yoldaki().dagitim_id, "Kriz masası", {})

    def test_tek_onay_veritabaninda_da_korunur(self):
        b = self.yoldaki()
        self.takip.teslim_onayla(self.kurum, b.dagitim_id, "Kriz masası", self.tam(b))
        with self.assertRaises(Exception):
            self.db.execute("INSERT INTO teslim_onayi (dagitim_id, teslim_alan, teslim_tarihi, sonuc, kayit_tarihi)"
                            " VALUES (?, 'x yz', '2026-11-28', 'Tam', '2026-11-28')", (b.dagitim_id,))


# ================================================================ şeffaf görünüm
class SeffafGorunumTestleri(TakipTesti):
    def test_fifo_dagilimi(self):
        h = lambda i, d: {"id": i, "degisim": d}
        sonuc = fifo_dagilimi([h(1, 100), h(2, 50), h(3, -120), h(4, -10)])
        self.assertEqual([(m, c["id"]) for m, c in sonuc[1]], [(100, 3)])       # ilk giren önce tükenir
        self.assertEqual([(m, c["id"] if c else None) for m, c in sonuc[2]], [(20, 3), (10, 4), (20, None)])

    def test_takip_kodu(self):
        self.assertEqual(takip_kodu(12), "BG-00012")
        self.assertEqual([koddan_bagis_id(k) for k in ("BG-00012", "bg-12", "12", "BG-x", "")], [12, 12, 12, None, None])

    def test_bagis_izi_ornek_veri(self):
        iz = self.takip.bagis_izi(self.kurum, "BG-00001")          # Örnek Gıda -> Bingöl Merkez
        su = next(k for k in iz.kalemler if k.malzeme.startswith("İçme suyu"))
        dagitim = [s for s in su.dagilim if s.tur == "dagitim"]
        self.assertEqual([(s.miktar, s.durum, s.teslim_sonucu) for s in dagitim], [(400, "Teslim edildi", "Tam")])
        self.assertEqual(sum(s.miktar for s in su.dagilim if s.tur == "depoda"), 800)
        self.assertEqual(su.teslim_noktasina_ulasan, 400)
        gida = next(k for k in iz.kalemler if k.malzeme == "Kuru gıda kolisi")
        self.assertEqual([(s.miktar, s.durum) for s in gida.dagilim if s.tur == "dagitim"], [(120, "Yolda")])
        for k in iz.kalemler:                                       # her bağış kalemi eksiksiz paylaştırılır
            self.assertAlmostEqual(sum(s.miktar for s in k.dagilim), k.miktar)

    def test_bagis_izi_sahiplik_ve_hatali_kod(self):
        self.assertTrue(self.takip.bagis_izi(self.depo, 1).kalemler)         # kendi deposu (Bingöl)
        genc_bagisi = next(b for b in self.takip.bagislar(self.kurum) if b["depo"].startswith("Genç"))
        with self.assertRaises(YetkisizErisim):
            self.takip.bagis_izi(self.depo, genc_bagisi["id"])
        self.assertTrue(all(b["depo"].startswith("Bingöl") for b in self.takip.bagislar(self.depo)))
        with self.assertRaises(DogrulamaHatasi):
            self.takip.bagis_izi(self.kurum, "BG-99999")

    def test_seffaflik_ozeti_tutarli(self):
        for s in self.takip.seffaflik_ozeti(self.yonetici):
            with self.subTest(malzeme=s.malzeme):
                self.assertAlmostEqual(s.bagis_giren - s.dagitima_cikan, s.depoda)     # örnek veride el çıkışı yok
        su = next(s for s in self.takip.seffaflik_ozeti(self.yonetici) if s.malzeme.startswith("İçme suyu"))
        self.assertEqual((su.teslim_edilen, su.ulasma_orani), (400, 100.0))

    def test_uctan_uca_bagistan_eksik_teslime(self):
        b = self.yoldaki()
        gida = next(k for k in b.kalemler if k.malzeme == "Kuru gıda kolisi")
        self.takip.teslim_onayla(self.kurum, b.dagitim_id, "Çadır kent yönetimi",
                                 {**self.tam(b), gida.dagitim_kalemi_id: (110, 0)}, "10 koli araçta kaldı")
        iz = self.takip.bagis_izi(self.kurum, 1)
        satir = next(s for s in next(k for k in iz.kalemler if k.malzeme == "Kuru gıda kolisi").dagilim
                     if s.tur == "dagitim")
        self.assertEqual((satir.durum, satir.teslim_sonucu), ("Teslim edildi", "Eksik"))
        ozet = next(s for s in self.takip.seffaflik_ozeti(self.yonetici) if s.malzeme == "Kuru gıda kolisi")
        self.assertEqual((ozet.teslim_edilen, ozet.hasarli_kayip), (110, 10))


if __name__ == "__main__":
    unittest.main()
