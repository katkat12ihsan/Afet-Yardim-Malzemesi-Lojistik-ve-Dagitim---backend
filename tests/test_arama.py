"""Hafta 14 - Envanter araması (Hata-Kaydi B-2): aksansız, büyük/küçük harf duyarsız, kategoriyle."""

import unittest

from backend.services.envanter_servisi import arama_eslesir, tr_aksansiz
from tests.test_envanter import EnvanterTesti


class AramaYardimcisiTestleri(unittest.TestCase):
    def test_aksansiz_ve_turkce_buyuk_harf(self):
        self.assertEqual(tr_aksansiz("ÇADIR (4 Kişilik)"), "cadir (4 kisilik)")
        self.assertEqual(tr_aksansiz("  İLK   yardım  "), "ilk yardim")
        self.assertEqual(tr_aksansiz("Şişe Ğ Ü Ö"), "sise g u o")

    def test_her_kelime_bir_alanda_gecmeli(self):
        self.assertTrue(arama_eslesir("gida kon", "Konserve", "Gıda"))
        self.assertFalse(arama_eslesir("gida bat", "Konserve", "Gıda"))
        self.assertTrue(arama_eslesir("", "Konserve", "Gıda"))            # boş arama: hepsi
        self.assertTrue(arama_eslesir("   ", "Konserve", "Gıda"))


class EnvanterAramaTestleri(EnvanterTesti):
    def ara(self, metin):
        return [s.malzeme for s in self.env.stok_listesi(self.yonetici, self.merkez, arama=metin)]

    def test_turkce_karakter_yazmadan_bulur(self):
        self.assertEqual(self.ara("cadir"), ["Çadır (4 kişilik)"])
        self.assertEqual(self.ara("ILK YARDIM"), ["İlk yardım çantası"])
        self.assertEqual(self.ara("ılk yardım"), ["İlk yardım çantası"])

    def test_kategori_adiyla_bulur(self):
        gida = self.ara("gida")
        self.assertIn("Konserve", gida)
        self.assertIn("Bebek maması", gida)                                  # adında "gıda" geçmiyor
        self.assertNotIn("Battaniye", gida)

    def test_birden_cok_kelime_daraltir(self):
        self.assertEqual(self.ara("gida konserve"), ["Konserve"])
        self.assertEqual(self.ara("battaniye cadir"), [])                    # iki ayrı malzeme: VE

    def test_bos_arama_hepsini_getirir(self):
        self.assertEqual(len(self.ara("")), len(self.ara("   ")))
        self.assertGreater(len(self.ara("")), 5)


if __name__ == "__main__":
    unittest.main()
