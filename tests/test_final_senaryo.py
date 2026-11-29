"""Hafta 15 - Final savunma demosu, test olarak (docs/Savunma-Demo-Senaryosu.md).

Demoda ekranda söylenecek her sayı burada denetlenir: demo verisi ya da kod değişip
bir sayı kayarsa sunumdan önce bu test kırılır ("demoyu prova etmemek" hatasına karşı).
Veri: exe --demo ve demo.bat'ın kurduğu örnek verinin aynısı (ornek_veri + test kullanıcıları).
Gerçek servislere gidilmez: harita ve yapay zekâ anahtarsız (tahmin ve kural tabanlı), demoyla aynı.
"""

import csv
import tempfile
import unittest
from pathlib import Path

from backend.entegrasyon.harita_api import OrsIstemcisi
from backend.entegrasyon.yapay_zeka import ClaudeIstemcisi
from backend.models import DagitimDurumu
from backend.services.bagis_servisi import KalemGirdisi
from backend.services.bildirim_servisi import BildirimServisi
from backend.services.hatalar import DogrulamaHatasi, GecersizGiris, YetkisizErisim
from backend.services.oncelik_servisi import OncelikServisi
from backend.services.rapor_servisi import RaporServisi
from backend.services.rota_servisi import RotaServisi
from backend.services.takip_servisi import TakipServisi
from tests.test_entegrasyon import Sistem


class FinalSavunmaDemosu(Sistem):
    def setUp(self):
        super().setUp()
        self.rota = RotaServisi(self.db, self.kimlik, OrsIstemcisi(""))
        self.oncelik = OncelikServisi(self.db, self.kimlik, self.esl, self.rota, ClaudeIstemcisi(""))
        self.takip = TakipServisi(self.db, self.kimlik, self.esl)
        self.rapor = RaporServisi(self.db, self.kimlik, self.esl, self.takip)
        self.bildirim = BildirimServisi(self.db, self.kimlik)

    def test_savunma_demosu_adim_adim(self):
        # 1) Giriş ve güvenlik (H5): yanlış parola genel mesaj; kilitli menü backend'de de kilitli
        with self.assertRaises(GecersizGiris):
            self.kimlik.giris_yap("kurum1", "yanlis-parola")
        yonetici, kurum, depocu = self.giris("yonetici"), self.giris("kurum1"), self.giris("depo1")
        with self.assertRaises(YetkisizErisim):
            self.esl.talepler(depocu)                                   # Depo, İhtiyaç modülüne giremez

        # 2) Ana panel ve bildirimler (H3-H12)
        panel = self.ozet.panel_ozeti(yonetici)
        self.assertEqual((panel.bekleyen_talep, panel.kritik_stok), (7, 1))
        self.assertEqual(self.bildirim.okunmamis_sayisi(yonetici), 5)
        ozet_once = self.rapor.ozet(yonetici)
        self.assertEqual((ozet_once.ortalama_karsilanma, ozet_once.tam_karsilanan, ozet_once.talep_sayisi), (21.9, 1, 9))

        # 3) Depo: aksansız/kategori araması (H14), bağış girişi (H7) -> takip kodu (H11)
        bingol = self.depo["Bingöl"]
        self.assertEqual([s.malzeme for s in self.env.stok_listesi(depocu, bingol, arama="hijyen")],
                         ["Bebek bezi", "Hijyen kiti"])                 # "Hijyen" kategorisi + adı
        self.assertEqual(self.stok("Bingöl", "Hijyen kiti"), 0)
        b = self.bagis.bagis_kaydet(depocu, bingol, [KalemGirdisi(self.m["Hijyen kiti"], 40)],
                                    yeni_bagisci={"ad": "Bingöl Eczacılar Odası", "tur": "Kurumsal"})
        self.assertEqual(b.id, 7)                                       # takip kodu BG-00007
        self.assertEqual(self.stok("Bingöl", "Hijyen kiti"), 40)

        # 4) Yapay zekâ önerisi (H10): anahtar yok -> kural tabanlı ön izleme, Kiğı hijyen kiti listede
        onizleme = self.oncelik.onizleme(kurum)
        self.assertFalse(onizleme.yapay_zeka_mi)
        talep = next(t for t in self.esl.talepler(kurum) if t.malzeme == "Hijyen kiti")
        self.assertIn(talep.id, [s.talep.talep_id for s in onizleme.satirlar])
        self.assertEqual((talep.nokta, talep.miktar), ("Kiğı Okul Toplanma Alanı", 100))

        # 5) Eşleştirme (H7): bağış sayesinde eksik kalmadı, en yakın depo önce
        oneri = self.esl.oneri(kurum, talep.id)
        self.assertEqual([(s.depo, s.miktar, s.mesafe_km) for s in oneri.satirlar],
                         [("Bingöl Merkez Lojistik Deposu", 40, 48.9), ("Genç Ara Depo", 60, 64.7)])
        self.assertEqual(oneri.karsilanamayan, 0)
        dagitimlar = self.esl.eslestir(kurum, talep.id, [(s.depo_id, s.miktar) for s in oneri.satirlar], "12 AFT 15")
        bingol_dagitim, genc_dagitim = dagitimlar

        # 6) Rota (H9): anahtar yok -> kuş uçuşu × 1,3 tahmin ve nedeni; yola çıkış stoğu düşürür
        r = self.rota.dagitim_rotasi(kurum, bingol_dagitim.id)
        self.assertEqual(r.mesafe_km, 63.6)                             # 48,9 × 1,3
        self.assertIn("Tahmini", r.kaynak)
        with self.assertRaises(DogrulamaHatasi):                         # rezerve (K9): çıkarılamaz
            self.env.stok_cikisi(depocu, bingol, self.m["Hijyen kiti"], 10)
        for d in dagitimlar:
            self.esl.dagitim_durumu_degistir(kurum, d.id, DagitimDurumu.YOLDA)
        self.assertEqual(self.stok("Bingöl", "Hijyen kiti"), 0)

        # 7) Teslim onayı (H11): Bingöl'den 35 sağlam + 3 hasarlı (2 kayıp), Genç'ten tam
        [k1] = self.takip.teslim_formu(kurum, bingol_dagitim.id).kalemler
        self.takip.teslim_onayla(kurum, bingol_dagitim.id, "Okul müdürü",
                                 {k1.dagitim_kalemi_id: (35, 3)}, "3 paket ıslanmış, 2 paket eksik")
        [k2] = self.takip.teslim_formu(kurum, genc_dagitim.id).kalemler
        self.takip.teslim_onayla(kurum, genc_dagitim.id, "Okul müdürü", {k2.dagitim_kalemi_id: (60, 0)})
        talep_sonra = next(t for t in self.esl.talepler(kurum, False) if t.id == talep.id)
        self.assertEqual(talep_sonra.kalan, 5)                           # eksik gelen talebe geri döndü

        # 8) Bağış izi (H11 + H13-3): BG-00007'nin 40 paketi -> sağlam ulaşan 35
        [iz] = self.takip.bagis_izi(kurum, "BG-00007").kalemler
        self.assertEqual(iz.teslim_noktasina_ulasan, 35)

        # 9) Rapor ve bildirim (H12): oran yükseldi, sorunlu teslim bildirimi, CSV
        ozet = self.rapor.ozet(yonetici)
        self.assertEqual((ozet.kismen, ozet.teslim_sayisi), (ozet_once.kismen + 1, ozet_once.teslim_sayisi + 2))
        self.assertAlmostEqual(ozet.ortalama_karsilanma, 32.4)          # (1 + 0,667 + 0,3 + 0,95) / 9
        self.assertTrue(any(x.anahtar == f"teslim:{bingol_dagitim.id}" for x in self.bildirim.bildirimler(kurum)))
        with tempfile.TemporaryDirectory() as klasor:
            yol = Path(klasor) / "malzeme.csv"
            self.rapor.csv_disari_aktar(yonetici, "malzeme", yol)
            satirlar = list(csv.reader(yol.open(encoding="utf-8-sig"), delimiter=";"))
            self.assertTrue(any(s[0] == "Hijyen kiti" for s in satirlar[1:]))

        # 10) Bütünlük: stok her zaman hareketlerin toplamı
        self.assertTrue(self.stok_hareketle_tutarli())


if __name__ == "__main__":
    unittest.main()
