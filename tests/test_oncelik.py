"""Hafta 10 - Yapay zekâ bileşeni: dağıtım önceliği ve rota önerisi testleri.

Testler gerçek yapay zekâya GİTMEZ (anahtar, internet ve ücret gerekmez; her seferinde aynı
sonuç): `ClaudeIstemcisi`'ne sahte bir SDK nesnesi verilir. Bu nesne modelin döndürebileceği
her şeyi taklit eder: geçerli JSON, uydurma/eksik/çift talep, tutarsız puan, reddetme,
yarıda kesilme, zaman aşımı, 401/429/500 ... SDK'nın gerçek hata sınıfları kullanılır.
"""

import json
import unittest
from datetime import datetime
from types import SimpleNamespace

import anthropic
import httpx2

from backend import config
from backend.data.database import baglanti_ac, islem, migrasyonlari_uygula
from backend.data.ornek_veri import KULLANICILAR, ornek_kullanicilari_yukle, ornek_veri_yukle
from backend.data.repositories import RotaOnbellekRepository
from backend.entegrasyon import yapay_zeka as yz
from backend.entegrasyon.harita_api import OrsIstemcisi
from backend.entegrasyon.yapay_zeka import ClaudeIstemcisi, YapayZekaHatasi
from backend.services import oncelik_servisi as os_
from backend.services.envanter_servisi import EnvanterServisi
from backend.services.eslestirme_servisi import EslestirmeServisi
from backend.services.hatalar import DogrulamaHatasi, YetkisizErisim
from backend.services.kimlik_servisi import KimlikServisi
from backend.services.oncelik_servisi import GecersizCikti, OncelikServisi, cikti_dogrula, kural_puani
from backend.services.rota_servisi import RotaServisi

SIMDI = datetime(2026, 11, 27, 10, 0)


def metin_blogu(veri) -> SimpleNamespace:
    return SimpleNamespace(type="text", text=veri if isinstance(veri, str) else json.dumps(veri, ensure_ascii=False))


def sdk_yaniti(veri, stop_reason="end_turn", bloklar=None):
    icerik = bloklar if bloklar is not None else [SimpleNamespace(type="thinking", thinking=""), metin_blogu(veri)]
    return SimpleNamespace(stop_reason=stop_reason, content=icerik, model="claude-opus-5-5", stop_details=None,
                           usage=SimpleNamespace(input_tokens=1500, output_tokens=420))


class SahteSDK:
    """client.beta.messages.create(...) taklidi; gelen parametreleri saklar."""

    def __init__(self, *yanitlar):
        self.yanitlar = list(yanitlar)
        self.cagrilar = []
        self.beta = SimpleNamespace(messages=SimpleNamespace(create=self._olustur))

    def _olustur(self, **parametreler):
        self.cagrilar.append(parametreler)
        yanit = self.yanitlar.pop(0) if len(self.yanitlar) > 1 else self.yanitlar[0]
        if callable(yanit):
            yanit = yanit(parametreler)
        if isinstance(yanit, BaseException):
            raise yanit
        return yanit


def http_hatasi(sinif, kod):
    istek = httpx2.Request("POST", "https://api.anthropic.com/v1/messages")
    return sinif("deneme", response=httpx2.Response(kod, request=istek), body=None)


ISTEK = httpx2.Request("POST", "https://api.anthropic.com/v1/messages")


# ============================================================ Claude istemcisi
class IstemciTestleri(unittest.TestCase):
    SEMA = {"type": "object", "properties": {"a": {"type": "integer"}}, "required": ["a"],
            "additionalProperties": False}

    def sor(self, *yanitlar):
        sdk = SahteSDK(*yanitlar)
        ist = ClaudeIstemcisi("", model="claude-opus-5-5", efor="medium", sdk_istemcisi=sdk)
        return ist.yapilandirilmis_yanit("sistem istemi", "kullanıcı mesajı", self.SEMA), sdk

    def hata(self, *yanitlar) -> YapayZekaHatasi:
        with self.assertRaises(YapayZekaHatasi) as h:
            self.sor(*yanitlar)
        return h.exception

    def test_istek_bicimi(self):
        yanit, sdk = self.sor(sdk_yaniti({"a": 1}))
        p = sdk.cagrilar[0]
        self.assertEqual(p["model"], "claude-opus-5-5")
        self.assertEqual(p["system"], "sistem istemi")
        self.assertEqual(p["messages"], [{"role": "user", "content": "kullanıcı mesajı"}])
        self.assertEqual(p["output_config"], {"effort": "medium", "format": {"type": "json_schema", "schema": self.SEMA}})
        self.assertEqual((p["betas"], p["fallbacks"]), ([ClaudeIstemcisi.FALLBACK_BETA], "default"))
        self.assertNotIn("temperature", p)                 # Opus 5.5'te örnekleme parametresi yok
        self.assertNotIn("thinking", p)                    # düşünme hep açık; derinlik effort ile

    def test_yanit_dusunme_blogu_atlanip_json_okunur(self):
        yanit, _ = self.sor(sdk_yaniti({"a": 7}))
        self.assertEqual((yanit.veri, yanit.model, yanit.giris_token, yanit.cikis_token),
                         ({"a": 7}, "claude-opus-5-5", 1500, 420))

    def test_reddetme_kesilme_ve_bozuk_yanitlar(self):
        reddet = sdk_yaniti({"a": 1}, stop_reason="refusal")
        reddet.stop_details = SimpleNamespace(category="cyber")
        self.assertEqual((self.hata(reddet).tur, self.hata(reddet).ayrinti), (yz.REDDEDILDI, "cyber"))
        self.assertEqual(self.hata(sdk_yaniti({"a": 1}, stop_reason="max_tokens")).tur, yz.KESILDI)
        self.assertEqual(self.hata(sdk_yaniti(None, bloklar=[SimpleNamespace(type="thinking", thinking="")])).tur,
                         yz.YANIT_BOZUK)
        self.assertEqual(self.hata(sdk_yaniti("Tabii, işte sıralama: ...")).tur, yz.YANIT_BOZUK)
        self.assertEqual(self.hata(sdk_yaniti([1, 2, 3])).tur, yz.YANIT_BOZUK)

    def test_sdk_hatalari_turlerine_cevrilir(self):
        durumlar = [
            (anthropic.APITimeoutError(request=ISTEK), yz.ZAMAN_ASIMI),
            (anthropic.APIConnectionError(request=ISTEK), yz.BAGLANTI),
            (http_hatasi(anthropic.AuthenticationError, 401), yz.ANAHTAR_GECERSIZ),
            (http_hatasi(anthropic.PermissionDeniedError, 403), yz.ANAHTAR_GECERSIZ),
            (http_hatasi(anthropic.RateLimitError, 429), yz.HIZ_SINIRI),
            (http_hatasi(anthropic.BadRequestError, 400), yz.ISTEK_HATASI),
            (http_hatasi(anthropic.NotFoundError, 404), yz.ISTEK_HATASI),
            (http_hatasi(anthropic.InternalServerError, 500), yz.SERVIS_HATASI),
            (http_hatasi(anthropic.APIStatusError, 529), yz.SERVIS_HATASI),
        ]
        for istisna, tur in durumlar:
            with self.subTest(istisna=type(istisna).__name__):
                self.assertEqual(self.hata(istisna).tur, tur)

    def test_programlama_hatasi_yutulmaz(self):
        with self.assertRaises(ValueError):
            self.sor(ValueError("kodda hata"))

    def test_anahtar_yoksa_istek_gitmez_ve_anahtar_sizmaz(self):
        with self.assertRaises(YapayZekaHatasi) as h:
            ClaudeIstemcisi("  ").yapilandirilmis_yanit("s", "k", self.SEMA)
        self.assertEqual(h.exception.tur, yz.ANAHTAR_YOK)
        ist = ClaudeIstemcisi("sk-ant-gizli-123")
        self.assertNotIn("gizli", repr(ist))
        self.assertTrue(ist.anahtar_var)


# ============================================================= ortak kurulum
class OncelikTesti(unittest.TestCase):
    def setUp(self):
        self._eski = config.PAROLA_ITERASYON
        config.PAROLA_ITERASYON = 1_000
        self.db = baglanti_ac(":memory:")
        migrasyonlari_uygula(self.db)
        with islem(self.db):
            ornek_veri_yukle(self.db)
            ornek_kullanicilari_yukle(self.db)
        self.kimlik = KimlikServisi(self.db)
        env = EnvanterServisi(self.db, self.kimlik)
        self.eslestirme = EslestirmeServisi(self.db, self.kimlik, env)
        self.rota = RotaServisi(self.db, self.kimlik, OrsIstemcisi(""), saat=lambda: SIMDI)
        parola = {k: p for k, _, p, _, _ in KULLANICILAR}
        self.token = self.kimlik.giris_yap("kurum1", parola["kurum1"])
        self.depo_token = self.kimlik.giris_yap("depo1", parola["depo1"])

    def tearDown(self):
        self.db.close()
        config.PAROLA_ITERASYON = self._eski

    def servis(self, *yanitlar, anahtar=True):
        self.sdk = SahteSDK(*yanitlar) if yanitlar else None
        ist = ClaudeIstemcisi("sk-test" if anahtar else "", sdk_istemcisi=self.sdk)
        return OncelikServisi(self.db, self.kimlik, self.eslestirme, self.rota, ist, saat=lambda: SIMDI)

    def girdi(self):
        return self.servis(anahtar=False).girdi_hazirla(self.token)

    @staticmethod
    def gecerli_cikti(girdi, ters=True):
        """Kural sırasının tersini veren ama yapıca geçerli bir yapay zekâ çıktısı."""
        sira = os_.kural_sirasi(girdi.talepler)
        if ters:
            sira = list(reversed(sira))
        n = len(sira)
        return {"siralama": [{"talep_id": t.talep_id, "sira": i, "puan": 100 - i * (90 // n),
                              "gerekce": f"{t.nokta} için gerekçe."} for i, t in enumerate(sira, 1)],
                "genel_degerlendirme": "Önce Karlıova'ya araç çıkmalı."}

    def kayit(self, kayit_id):
        return self.db.execute("SELECT * FROM yapay_zeka_kaydi WHERE id = ?", (kayit_id,)).fetchone()


# ========================================================== öncelik verisi
class OncelikVerisiTestleri(OncelikTesti):
    def test_kural_puani_formulu(self):
        self.assertEqual(kural_puani(4, 1000, 10, 100, 100, 0), 90)       # 40 + 20 + 20 + 10 - 0
        self.assertEqual(kural_puani(1, 0, 0, 100, 0, 0), 10)              # stok yok: karşılanabilirlik 0
        self.assertEqual(kural_puani(2, 5000, 99, 10, 5, 240), 20 + 20 + 20 + 5 - 10)   # tavanlar
        self.assertEqual(kural_puani(3, 100, 1, 0, 0, None), 30 + 2 + 2)  # kalan 0, rota yok

    def test_girdi_acik_talepler_ve_alanlar(self):
        g = self.girdi()
        acik = {t.id for t in self.eslestirme.talepler(self.token, sadece_acik=True)}
        self.assertEqual({t.talep_id for t in g.talepler}, acik)
        t = next(x for x in g.talepler if x.malzeme == "Hijyen kiti")
        self.assertEqual((t.nokta, t.oncelik_adi, t.nufus, t.kalan), ("Kiğı Okul Toplanma Alanı", "Yüksek", 450, 100))
        self.assertEqual((t.karsilanabilir, t.eksik, t.depo), (90, 10, "Genç Ara Depo"))
        self.assertEqual(t.rota_kaynagi, "tahmin (kuş uçuşu × 1,3)")      # önbellek boş, servise gidilmedi
        self.assertGreater(t.bekleme_gun, 0)
        self.assertEqual(set(t.model_icin()), {"talep_id", "nokta", "oncelik", "nufus", "malzeme", "kalan",
                                               "bekleme_gun", "karsilanabilir", "eksik", "depo", "yol_km",
                                               "yol_sure_dk", "rota_kaynagi", "kural_puani"})

    def test_rota_onbellekte_varsa_harita_servisinden_gelir(self):
        t = next(x for x in self.girdi().talepler if x.malzeme == "Hijyen kiti")
        with islem(self.db):
            RotaOnbellekRepository(self.db).kaydet(
                t.depo_id, t.nokta_id, self._anahtar(t), 91.4, 104.0, "[[38.75, 40.56], [39.31, 40.35]]",
                SIMDI.isoformat())
        t2 = next(x for x in self.girdi().talepler if x.malzeme == "Hijyen kiti")
        self.assertEqual((t2.yol_km, t2.yol_sure_dk, t2.rota_kaynagi), (91.4, 104.0, "harita servisi"))

    def _anahtar(self, t):
        from backend.data.repositories import DepoRepository, IhtiyacNoktasiRepository
        d = DepoRepository(self.db).getir(t.depo_id)
        n = IhtiyacNoktasiRepository(self.db).getir(t.nokta_id)
        return f"{d.enlem:.5f},{d.boylam:.5f};{n.enlem:.5f},{n.boylam:.5f}"

    def test_istem_belirlenimci_ve_eksiksiz(self):
        g = self.girdi()
        self.assertEqual(g.istem_metni(), self.girdi().istem_metni())   # aynı veri = aynı istem
        veri = json.loads(g.istem_metni().split("<talepler>\n")[1].split("\n</talepler>")[0])
        self.assertEqual(sorted(x["talep_id"] for x in veri), sorted(t.talep_id for t in g.talepler))
        for ifade in ("talep_id uydurma", "hiçbirini atlama", "Kritik > Yüksek", "karsilanabilir 0",
                      "yol_sure_dk", "kişisel bilgi"):
            self.assertIn(ifade, os_.SISTEM_ISTEMI)
        self.assertFalse(os_.CIKTI_SEMASI["additionalProperties"])
        self.assertFalse(os_.CIKTI_SEMASI["properties"]["siralama"]["items"]["additionalProperties"])


# ============================================================= doğrulama
class DogrulamaTestleri(OncelikTesti):
    def bulgular(self, veri):
        with self.assertRaises(GecersizCikti) as h:
            cikti_dogrula(self.g, veri)
        return " ".join(h.exception.bulgular)

    def setUp(self):
        super().setUp()
        self.g = self.girdi()
        self.cikti = self.gecerli_cikti(self.g)

    def test_gecerli_cikti_kabul_edilir(self):
        satirlar, _ = cikti_dogrula(self.g, self.cikti)
        self.assertEqual([s["sira"] for s in satirlar], list(range(1, len(self.g.talepler) + 1)))

    def test_d1_uydurma_talep(self):
        self.cikti["siralama"][0]["talep_id"] = 999
        self.assertIn("D1", self.bulgular(self.cikti))

    def test_d2_eksik_ve_cift_talep(self):
        eksik = dict(self.cikti, siralama=self.cikti["siralama"][:-1])
        self.assertIn("D2: atlanan", self.bulgular(eksik))
        self.cikti["siralama"][1]["talep_id"] = self.cikti["siralama"][0]["talep_id"]
        self.assertIn("D2: iki kez", self.bulgular(self.cikti))

    def test_d3_sira_numaralari(self):
        self.cikti["siralama"][1]["sira"] = 1
        self.assertIn("D3", self.bulgular(self.cikti))

    def test_d4_puan(self):
        for kotu in (150, -1, "90", 75.5, True):
            with self.subTest(puan=kotu):
                c = json.loads(json.dumps(self.cikti))
                c["siralama"][0]["puan"] = kotu
                self.assertIn("D4", self.bulgular(c))

    def test_d5_gerekce(self):
        self.cikti["siralama"][0]["gerekce"] = "  "
        self.assertIn("D5", self.bulgular(self.cikti))
        self.cikti["siralama"][0]["gerekce"] = "x" * 301
        self.assertIn("çok uzun", self.bulgular(self.cikti))

    def test_d6_sira_puan_tutarli(self):
        self.cikti["siralama"][0]["puan"] = 1
        self.assertIn("D6", self.bulgular(self.cikti))

    def test_yapi_bozuk(self):
        self.assertIn("liste değil", self.bulgular({"siralama": "yok", "genel_degerlendirme": ""}))

    def test_uyarilar_reddetmez(self):
        # Kural sırasının tersi: Kritik talepler en alta indi -> büyük sapma uyarıları
        _, uyarilar = cikti_dogrula(self.g, self.cikti)
        self.assertTrue(any("kural tabanlı" in u for u in uyarilar))
        # Düşük öncelikli bir talep ekle; yapay zekâ onu Kritiklerin üstüne koysun
        nokta = next(n for n in self.eslestirme.ihtiyac_noktalari(self.token) if n.oncelik.value == 1)
        malzeme = next(m for m in self.eslestirme.malzemeler(self.token) if m.ad == "Battaniye")
        self.eslestirme.talep_ekle(self.token, nokta.id, malzeme.id, 10)
        g = self.girdi()
        dusuk = next(t for t in g.talepler if t.oncelik == 1)
        sira = [dusuk] + [t for t in os_.kural_sirasi(g.talepler) if t is not dusuk]
        c = {"siralama": [{"talep_id": t.talep_id, "sira": i, "puan": 100 - i, "gerekce": "g"}
                          for i, t in enumerate(sira, 1)], "genel_degerlendirme": ""}
        _, uyarilar = cikti_dogrula(g, c)
        self.assertTrue(any("Düşük öncelikli" in u for u in uyarilar))


# ================================================================ servis
class OncelikServisiTestleri(OncelikTesti):
    def test_gecerli_yapay_zeka_onerisi(self):
        g = self.girdi()
        cikti = self.gecerli_cikti(g, ters=False)
        ilk, ikinci = cikti["siralama"][0], cikti["siralama"][1]      # yapay zekâ ilk ikiyi yer değiştirdi
        ilk["talep_id"], ikinci["talep_id"] = ikinci["talep_id"], ilk["talep_id"]
        o = self.servis(sdk_yaniti(cikti)).oneri_uret(self.token)
        self.assertTrue(o.yapay_zeka_mi)
        self.assertEqual([s.talep.talep_id for s in o.satirlar][:2],
                         [cikti["siralama"][0]["talep_id"], cikti["siralama"][1]["talep_id"]])
        self.assertEqual((o.satirlar[0].kural_sira, o.satirlar[0].sira_farki), (2, 1))   # bir sıra yukarı
        self.assertEqual(o.genel_degerlendirme, "Önce Karlıova'ya araç çıkmalı.")
        self.assertIn("Kritik", self.sdk.cagrilar[0]["system"])
        self.assertIn("<talepler>", self.sdk.cagrilar[0]["messages"][0]["content"])
        k = self.kayit(o.kayit_id)
        self.assertEqual((k["durum"], k["istem_surumu"], k["talep_sayisi"], k["giris_token"]),
                         ("gecerli", os_.ISTEM_SURUMU, len(g.talepler), 1500))
        self.assertEqual(json.loads(k["cikti"]), cikti)

    def test_gecersiz_cikti_kural_tabanliya_doner_ve_kaydedilir(self):
        cikti = self.gecerli_cikti(self.girdi())
        cikti["siralama"].pop()
        o = self.servis(sdk_yaniti(cikti)).oneri_uret(self.token)
        self.assertFalse(o.yapay_zeka_mi)
        self.assertIn("D2", o.neden)
        self.assertEqual([s.sira for s in o.satirlar], list(range(1, len(o.satirlar) + 1)))
        self.assertEqual(o.satirlar[0].puan, max(s.puan for s in o.satirlar))
        k = self.kayit(o.kayit_id)
        self.assertEqual(k["durum"], "gecersiz")
        self.assertIsNotNone(k["cikti"])                    # hatalı çıktı da saklanır (şeffaflık)

    def test_servis_hatasinda_kural_tabanli(self):
        with self.assertLogs("backend.services.oncelik_servisi", "WARNING"):
            o = self.servis(anthropic.APITimeoutError(request=ISTEK)).oneri_uret(self.token)
        self.assertFalse(o.yapay_zeka_mi)
        self.assertIn("zamanında yanıt vermedi", o.neden)
        self.assertEqual(self.kayit(o.kayit_id)["durum"], "hata")

    def test_anahtar_yoksa_istek_gitmez(self):
        o = self.servis(anahtar=False).oneri_uret(self.token)
        self.assertFalse(o.yapay_zeka_mi)
        self.assertIn("anahtarı tanımlı değil", o.neden)
        self.assertEqual(self.kayit(o.kayit_id)["durum"], "kural")
        self.assertIn("tanımlı değil", self.servis(anahtar=False).servis_durumu())

    def test_acik_talep_yoksa_yapay_zekaya_sorulmaz(self):
        self.db.execute("UPDATE ihtiyac_talebi SET durum = 'İptal'")
        self.db.commit()
        o = self.servis(sdk_yaniti({"siralama": [], "genel_degerlendirme": ""})).oneri_uret(self.token)
        self.assertEqual((o.satirlar, o.neden, self.sdk.cagrilar), ((), "açık talep yok", []))

    def test_kayitlar_ve_yetki(self):
        s = self.servis(anahtar=False)
        s.oneri_uret(self.token)
        self.assertEqual(s.kayitlar(self.token)[0]["kullanici_adi"], "kurum1")
        for islev in (s.girdi_hazirla, s.oneri_uret, s.kayitlar):
            with self.subTest(islev=islev.__name__), self.assertRaises(YetkisizErisim):
                islev(self.depo_token)                     # Depo rolü öneri modülüne giremez

    def test_dagitimi_planla_insan_onayiyla(self):
        s = self.servis(anahtar=False)
        t = next(x for x in s.girdi_hazirla(self.token).talepler if x.malzeme == "Hijyen kiti")
        dagitimlar = s.dagitimi_planla(self.token, t.talep_id, "12 ABC 123")
        self.assertEqual(sum(1 for _ in dagitimlar), 1)
        sonra = next(x for x in self.eslestirme.talepler(self.token, sadece_acik=False) if x.id == t.talep_id)
        self.assertEqual(sonra.durum, "Kısmen karşılandı")   # 90 / 100 paket
        # Stoğu olmayan malzeme için planlama reddedilir
        stoksuz = next(m for m in self.eslestirme.malzemeler(self.token)
                       if all(self.eslestirme.uygun_stok(d, m.id) == 0 for d in (1, 2, 3)))
        nokta = self.eslestirme.ihtiyac_noktalari(self.token)[-1]
        yeni = self.eslestirme.talep_ekle(self.token, nokta.id, stoksuz.id, 5)
        with self.assertRaises(DogrulamaHatasi):
            s.dagitimi_planla(self.token, yeni.id)

    def test_onizleme_yapay_zekaya_sormaz_kayit_yazmaz(self):
        s = self.servis(sdk_yaniti({"siralama": [], "genel_degerlendirme": ""}))
        o = s.onizleme(self.token)
        self.assertFalse(o.yapay_zeka_mi)
        self.assertIn("ön izleme", o.neden)
        self.assertEqual(len(o.satirlar), len(s.girdi_hazirla(self.token).talepler))
        self.assertEqual((self.sdk.cagrilar, self.db.execute("SELECT COUNT(*) FROM yapay_zeka_kaydi").fetchone()[0]), ([], 0))

    def test_son_oneri_oturumda_saklanir(self):
        s = self.servis(anahtar=False)
        self.assertIsNone(s.son_oneri(self.token))
        o = s.oneri_uret(self.token)
        self.assertIs(s.son_oneri(self.token), o)

    def test_kayit_tablosu_kisitlari(self):
        with self.assertRaises(Exception):
            self.db.execute("INSERT INTO yapay_zeka_kaydi (tarih, kullanici_id, istem_surumu, talep_sayisi, girdi,"
                            " durum) VALUES ('2026-11-27', 1, 'v1', 1, '[]', 'bilinmiyor')")


if __name__ == "__main__":
    unittest.main()
