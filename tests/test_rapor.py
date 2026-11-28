"""Hafta 12 - Dağıtım raporu (metrikler, israf, CSV) ve bildirimler.

Beklenen değerler örnek veriden elle hesaplandı (docs/Rapor-ve-Bildirim.md §2):
9 aktif talep (1 iptal hariç): İçme suyu 400/400 tam; Çadır 40/60 ve Battaniye 150/500 kısmen; diğer 6 talep
henüz teslim almadı. Talep bazında ortalama = (1 + 40/60 + 150/500) / 9 = %21,9.
"""

import csv
import tempfile
import unittest
from datetime import date, datetime
from pathlib import Path

from backend import config
from backend.data.database import baglanti_ac, islem, migrasyonlari_uygula
from backend.data.ornek_veri import KULLANICILAR, ornek_kullanicilari_yukle, ornek_veri_yukle
from backend.services.bagis_servisi import BagisServisi, KalemGirdisi
from backend.services.bildirim_servisi import BILGI, KRITIK, UYARI, BildirimServisi
from backend.services.envanter_servisi import EnvanterServisi
from backend.services.eslestirme_servisi import EslestirmeServisi
from backend.services.hatalar import DogrulamaHatasi, YetkisizErisim
from backend.services.kimlik_servisi import KimlikServisi
from backend.services.rapor_servisi import RaporServisi
from backend.services.takip_servisi import TakipServisi

BUGUN = date(2026, 11, 28)
SIMDI = datetime(2026, 11, 28, 12, 0)


class RaporTesti(unittest.TestCase):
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
        self.rapor = RaporServisi(self.db, self.kimlik, self.esl, self.takip, bugun=lambda: BUGUN)
        self.bildirim = BildirimServisi(self.db, self.kimlik, saat=lambda: SIMDI)
        p = {k: s for k, _, s, _, _ in KULLANICILAR}
        self.kurum = self.kimlik.giris_yap("kurum1", p["kurum1"])
        self.depo = self.kimlik.giris_yap("depo1", p["depo1"])                # Bingöl Merkez
        self.yonetici = self.kimlik.giris_yap("yonetici", p["yonetici"])
        self.m = {m.ad: m.id for m in self.esl.malzemeler(self.kurum)}

    def tearDown(self):
        self.db.close()
        config.PAROLA_ITERASYON = self._eski

    def skt_bagisi(self, malzeme="Konserve", miktar=30, skt=date(2026, 12, 10)):
        """depo1'in deposuna (Bingöl, id 1) son kullanma tarihi yakın bir bağış."""
        return BagisServisi(self.db, self.kimlik, self.env).bagis_kaydet(
            self.depo, 1, [KalemGirdisi(self.m[malzeme], miktar, skt)], bagisci_id=1)

    def eksik_teslim(self):
        b = self.takip.teslim_bekleyenler(self.kurum)[0]          # Karlıova: Battaniye 200, Kuru gıda 120
        battaniye = next(k for k in b.kalemler if k.malzeme == "Battaniye")
        kalemler = {k.dagitim_kalemi_id: (k.gonderilen, 0) for k in b.kalemler}
        kalemler[battaniye.dagitim_kalemi_id] = (180, 0)
        self.takip.teslim_onayla(self.kurum, b.dagitim_id, "Kriz masası", kalemler, "20 adet eksik geldi")


class MetrikTestleri(RaporTesti):
    def test_ozet_ornek_veri(self):
        o = self.rapor.ozet(self.kurum)
        self.assertEqual((o.talep_sayisi, o.tam_karsilanan, o.kismen, o.hic_ulasmayan), (9, 1, 2, 6))
        self.assertEqual(o.ortalama_karsilanma, 21.9)
        self.assertEqual(o.yolda_planli_talep, 3)                 # battaniye, kuru gıda (yolda), ilk yardım (planlı)
        self.assertEqual(o.dagitim, {"Teslim edildi": 2, "Yolda": 1, "Planlandı": 1})
        self.assertEqual((o.teslim_sayisi, o.tam_teslim_orani), (2, 100.0))
        self.assertAlmostEqual(o.teslim_suresi_ort_saat, 4.0, delta=0.05)   # 4 sa 20 dk ve 3 sa 35 dk

    def test_malzeme_bazinda_ayni_birimde_toplar(self):
        battaniye = next(s for s in self.rapor.malzeme_bazinda(self.kurum) if s.malzeme == "Battaniye")
        self.assertEqual((battaniye.talep, battaniye.teslim_edilen, battaniye.yolda_planli, battaniye.kalan),
                         (500, 150, 200, 150))
        self.assertEqual(battaniye.karsilanma, 30.0)

    def test_nokta_bazinda(self):
        kigi = next(s for s in self.rapor.nokta_bazinda(self.kurum) if s.nokta.startswith("Kiğı"))
        self.assertEqual((kigi.talep_sayisi, kigi.tam_karsilanan, kigi.ortalama_karsilanma), (2, 1, 50.0))
        self.assertTrue(kigi.son_teslim.startswith("2026-10-04"))

    def test_eksik_teslim_oranlari_dusurur(self):
        self.eksik_teslim()
        battaniye = next(s for s in self.rapor.malzeme_bazinda(self.kurum) if s.malzeme == "Battaniye")
        self.assertEqual((battaniye.teslim_edilen, battaniye.yolda_planli, battaniye.karsilanma), (330, 0, 66.0))
        o = self.rapor.ozet(self.kurum)
        self.assertEqual((o.teslim_sayisi, o.tam_teslim_orani), (3, 66.7))

    def test_yetki(self):
        with self.assertRaises(YetkisizErisim):
            self.rapor.ozet(self.depo)


class IsrafTestleri(RaporTesti):
    def test_skt_riski_yalnizca_depoda_kalan_partiler(self):
        self.assertEqual(self.rapor.skt_riski(self.kurum), [])     # örnekte en yakın SKT 2027-03-01
        self.skt_bagisi()
        satir = self.rapor.skt_riski(self.kurum)[0]
        self.assertEqual((satir.malzeme, satir.kalan_gun, satir.depoda, satir.durum), ("Konserve", 12, 30, "Yaklaşıyor"))
        self.assertEqual(self.rapor.ozet(self.kurum).skt_riskli_kalem, 1)

    def test_atil_stok_ve_kayip(self):
        atil = {s.malzeme for s in self.rapor.atil_stok(self.kurum)}
        self.assertIn("Konserve", atil)                              # açık talebi yok
        self.assertNotIn("Battaniye", atil)
        self.assertEqual(self.rapor.kayip_hasar(self.kurum), [])
        self.eksik_teslim()
        self.assertEqual([(s.malzeme, s.hasarli_kayip) for s in self.rapor.kayip_hasar(self.kurum)], [("Battaniye", 20)])

    def test_csv_disari_aktarma(self):
        with tempfile.TemporaryDirectory() as d:
            yol = Path(d) / "malzeme.csv"
            n = self.rapor.csv_disari_aktar(self.kurum, "malzeme", yol)
            with yol.open(encoding="utf-8-sig", newline="") as f:
                satirlar = list(csv.reader(f, delimiter=";"))
            self.assertEqual(len(satirlar), n + 1)
            self.assertEqual(satirlar[0][:3], ["malzeme", "birim", "talep"])
            battaniye = next(s for s in satirlar if s[0] == "Battaniye")
            self.assertEqual(battaniye[-1], "30,0")                 # Türkçe ondalık virgül
            self.assertEqual(self.rapor.csv_disari_aktar(self.kurum, "skt", Path(d) / "skt.csv"), 0)
        with self.assertRaises(DogrulamaHatasi):
            self.rapor.csv_disari_aktar(self.kurum, "yok", "x.csv")


class BildirimTestleri(RaporTesti):
    def anahtarlar(self, token, on_ek):
        return [b for b in self.bildirim.bildirimler(token) if b.anahtar.startswith(on_ek)]

    def test_bekleyen_talep_ve_uzun_yolda(self):
        talepler = self.anahtarlar(self.kurum, "talep:")
        self.assertTrue(any(b.seviye == KRITIK and "Karlıova" in b.baslik for b in talepler))
        self.assertTrue(any(b.seviye == UYARI and "Kiğı" in b.baslik for b in talepler))
        self.assertEqual(len(self.anahtarlar(self.kurum, "yolda:")), 1)          # #3, Ekim'den beri yolda
        self.assertEqual(self.anahtarlar(self.depo, "talep:"), [])               # depo görevlisi talep görmez

    def test_kritik_stok_rol_ve_depo_filtresi(self):
        self.assertEqual(self.anahtarlar(self.depo, "stok:"), [])                 # örnekte yalnızca Solhan'da kritik
        self.env.kritik_seviye_ayarla(self.depo, 1, self.m["Battaniye"], 1000)    # Bingöl'de 400 < 1000
        depo_stok = self.anahtarlar(self.depo, "stok:")
        self.assertEqual([b.seviye for b in depo_stok], [UYARI])
        self.assertTrue(depo_stok)
        self.assertTrue(all(b.anahtar.split(":")[1] == "1" for b in depo_stok))  # yalnızca kendi deposu
        self.assertGreaterEqual(len(self.anahtarlar(self.yonetici, "stok:")), len(depo_stok))

    def test_son_kullanma_bildirimi(self):
        self.assertEqual(self.anahtarlar(self.depo, "skt:"), [])
        self.skt_bagisi(skt=date(2026, 12, 10))                                  # 12 gün kaldı
        b = self.anahtarlar(self.depo, "skt:")[0]
        self.assertEqual(b.seviye, UYARI)
        self.assertIn("12 gün var", b.mesaj)
        ileride = BildirimServisi(self.db, self.kimlik, saat=lambda: datetime(2026, 12, 18, 12, 0))
        b = next(x for x in ileride.bildirimler(self.depo) if x.anahtar.startswith("skt:"))
        self.assertEqual(b.seviye, KRITIK)                                         # süresi geçti: yeni anahtar
        self.assertIn("8 gün önce geçti", b.mesaj)
        self.assertEqual(self.anahtarlar(self.kurum, "skt:"), [])

    def test_sorunlu_teslim_bilgi(self):
        self.eksik_teslim()
        b = self.anahtarlar(self.kurum, "teslim:")[0]
        self.assertEqual((b.seviye, b.baslik), (BILGI, "Eksik teslim: Karlıova Çadır Kent"))
        self.assertEqual(self.anahtarlar(self.kurum, "yolda:"), [])               # teslim edildi: bildirim kalktı

    def test_okundu_kullaniciya_ozel_ve_yalnizca_guncel_anahtar(self):
        ilk = self.bildirim.bildirimler(self.kurum)[0]
        once = self.bildirim.okunmamis_sayisi(self.kurum)
        self.assertEqual(self.bildirim.okundu_isaretle(self.kurum, [ilk.anahtar, "uydurma:1"]), 1)
        self.assertEqual(self.bildirim.okunmamis_sayisi(self.kurum), once - 1)
        self.assertTrue(next(b for b in self.bildirim.bildirimler(self.kurum) if b.anahtar == ilk.anahtar).okundu)
        self.assertFalse(self.bildirim.bildirimler(self.kurum)[0].okundu)          # okunmamışlar önce
        self.assertFalse(next(b for b in self.bildirim.bildirimler(self.yonetici) if b.anahtar == ilk.anahtar).okundu)


if __name__ == "__main__":
    unittest.main()
