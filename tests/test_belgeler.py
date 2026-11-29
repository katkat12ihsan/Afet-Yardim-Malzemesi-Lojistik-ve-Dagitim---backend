"""Hafta 14 - Belgeler güncel mi, depoda gizli anahtar var mı?

Ders ölçütleri: "Dokümantasyon güncel" ve "Gizli anahtar depoda yok". Bunları elle
kontrol etmek yerine test ediyoruz: belge kodla çelişirse ya da biri yanlışlıkla bir
API anahtarı commit'lerse test kırılır.
"""

import os
import re
import subprocess
import sys
import unittest
from pathlib import Path
from unittest import mock

from backend import api_belgesi, config

PROJE = Path(__file__).resolve().parent.parent
BAGLANTI = re.compile(r"\]\(([^)#\s]+)(?:#[^)]*)?\)")          # [metin](yol) ve [metin](yol#bölüm)
GIZLI_DESENLER = [
    re.compile(r"sk-ant-[A-Za-z0-9_\-]{20,}"),                  # Anthropic API anahtarı
    re.compile(r"5b3ce3597851110001cf6248[0-9a-f]{16,}"),       # OpenRouteService anahtar öneki
    re.compile(r"(?:API_ANAHTARI|API_KEY)\s*=\s*['\"]?[A-Za-z0-9_\-]{20,}"),
]


def depo_dosyalari() -> list[Path]:
    try:
        cikti = subprocess.run(["git", "ls-files"], cwd=PROJE, capture_output=True, text=True, check=True).stdout
    except (OSError, subprocess.CalledProcessError):
        return []
    return [PROJE / satir for satir in cikti.splitlines() if satir]


class BelgeTestleri(unittest.TestCase):
    def test_servis_api_belgesi_kodla_guncel(self):
        mevcut = (PROJE / "docs" / "Servis-API.md").read_text(encoding="utf-8")
        self.assertEqual(mevcut, api_belgesi.uret(),
                         "docs/Servis-API.md eski: python -m backend.api_belgesi ile yenileyin")

    def test_her_acik_servis_metodu_belgelenmis(self):
        import importlib
        import inspect
        eksik = []
        for modul, sinif, _ in api_belgesi.SERVISLER:
            cls = getattr(importlib.import_module(f"backend.services.{modul}"), sinif)
            eksik += [f"{sinif}.{ad}" for ad, f in inspect.getmembers(cls, inspect.isfunction)
                      if not ad.startswith("_") and f.__qualname__.startswith(sinif + ".") and not inspect.getdoc(f)]
        self.assertEqual(eksik, [])

    def test_env_ornegindeki_her_ayar_okunuyor(self):
        """H14-1: .env.example'daki her anahtar config.ayar() ile okunmalı (yoksa .env'deki değer yok sayılır)."""
        ornek = set(re.findall(r"^([A-Z_]+)=", (PROJE / ".env.example").read_text(encoding="utf-8"), re.M))
        kaynak = (PROJE / "backend" / "config.py").read_text(encoding="utf-8")
        okunan = set(re.findall(r'(?:ayar|sayi_ayari|secenek_ayari)\("([A-Z_]+)"', kaynak))
        self.assertEqual(ornek - okunan, set(), ".env.example'da olup okunmayan ayar")
        self.assertEqual(okunan - ornek - {"ANTHROPIC_API_KEY"}, set(), "okunup .env.example'da anlatılmayan ayar")

    def test_belgelerdeki_goreli_baglantilar_var(self):
        kirik = []
        for md in [PROJE / "README.md", PROJE / "CHANGELOG.md", *sorted((PROJE / "docs").glob("*.md"))]:
            for hedef in BAGLANTI.findall(md.read_text(encoding="utf-8")):
                if hedef.startswith(("http://", "https://", "mailto:")):
                    continue
                if not (md.parent / hedef).resolve().exists():
                    kirik.append(f"{md.relative_to(PROJE)} -> {hedef}")
        self.assertEqual(kirik, [])

    def test_surum_changelogda(self):
        surum = config.SURUM.split()[0]
        self.assertTrue(f"## [{surum}]" in (PROJE / "CHANGELOG.md").read_text(encoding="utf-8"), f"CHANGELOG.md: {surum} girdisi yok")

    def test_paket_surumu_uygulama_surumuyle_ayni(self):
        """H15-1: v0.12.0'da pyproject.toml 0.11.0'da kalmıştı (pip show yanlış sürüm gösteriyordu)."""
        paket = re.search(r'^version = "([^"]+)"', (PROJE / "pyproject.toml").read_text(encoding="utf-8"), re.M).group(1)
        self.assertEqual(paket, config.SURUM.split()[0])

    def test_depoda_gizli_anahtar_yok(self):
        dosyalar = depo_dosyalari()
        if not dosyalar:
            self.skipTest("git yok ya da depo dışında (pip ile kurulmuş paket)")
        self.assertNotIn(".env", [d.name for d in dosyalar])
        bulunan = []
        for d in dosyalar:
            if d.suffix.lower() in {".png", ".jpg", ".svg", ".docx", ".pdf", ".ico", ".db"} or not d.is_file():
                continue
            metin = d.read_text(encoding="utf-8", errors="ignore")
            bulunan += [f"{d.relative_to(PROJE)}: {desen.pattern[:20]}" for desen in GIZLI_DESENLER if desen.search(metin)]
        self.assertEqual(bulunan, [])


class AyarTestleri(unittest.TestCase):
    """H14-2: .env'deki yanlış bir değer uygulamayı açılışta düşürmemeli."""

    def setUp(self):
        self.addCleanup(setattr, config, "AYAR_UYARILARI", list(config.AYAR_UYARILARI))
        config.AYAR_UYARILARI.clear()

    def test_gecersiz_sayi_varsayilana_doner_ve_uyarir(self):
        for metin in ("alti", "-5", "0", "inf", "nan"):
            with self.subTest(metin=metin), mock.patch.dict(os.environ, {"DENEME_SN": metin}):
                self.assertEqual(config.sayi_ayari("DENEME_SN", 6.0), 6.0)
        self.assertEqual(len(config.AYAR_UYARILARI), 5)
        self.assertIn("DENEME_SN='alti'", config.AYAR_UYARILARI[0])

    def test_gecerli_sayi_ve_turkce_virgul(self):
        with mock.patch.dict(os.environ, {"DENEME_SN": "7,5", "DENEME_ADET": "12"}):
            self.assertEqual(config.sayi_ayari("DENEME_SN", 6.0), 7.5)
            self.assertEqual(config.sayi_ayari("DENEME_ADET", 30, tam_sayi=True), 12)
        self.assertEqual(config.AYAR_UYARILARI, [])

    def test_secenek_ayari(self):
        with mock.patch.dict(os.environ, {"DENEME_EFOR": "HIGH"}):
            self.assertEqual(config.secenek_ayari("DENEME_EFOR", "medium", ("low", "medium", "high")), "high")
        with mock.patch.dict(os.environ, {"DENEME_EFOR": "yuksek"}):
            self.assertEqual(config.secenek_ayari("DENEME_EFOR", "medium", ("low", "medium", "high")), "medium")
        self.assertEqual(len(config.AYAR_UYARILARI), 1)

    def test_yanlis_ayarla_uygulama_ice_aktarilabilir(self):
        ortam = dict(os.environ, HARITA_ZAMAN_ASIMI_SN="alti", LLM_EFOR="yuksek", PYTHONIOENCODING="utf-8")
        sonuc = subprocess.run([sys.executable, "-c", "import backend.config as c; print(len(c.AYAR_UYARILARI), c.HARITA_ZAMAN_ASIMI_SN, c.LLM_EFOR)"],
                               cwd=PROJE, env=ortam, capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(sonuc.returncode, 0, sonuc.stderr)
        self.assertEqual(sonuc.stdout.split(), ["2", "6.0", "medium"])


if __name__ == "__main__":
    unittest.main()
