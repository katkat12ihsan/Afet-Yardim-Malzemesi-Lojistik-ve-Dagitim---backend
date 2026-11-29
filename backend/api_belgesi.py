"""Servis API belgesini koddan üretir: docs/Servis-API.md (Hafta 14).

Neden elle değil de koddan? Elle yazılan API listesi kod değişince eskir. Bu betik her
servis sınıfının açık (alt çizgisiz) metotlarını, imzalarını, belge dizesinin ilk
paragrafını ve gövdesinde fırlattığı hata türlerini okur. `tests/test_belgeler.py`
belgenin güncel olduğunu denetler: kod değişip belge yenilenmezse test kırılır.

    python -m backend.api_belgesi            # docs/Servis-API.md dosyasını yeniden yazar
    python -m backend.api_belgesi --denetle  # güncel değilse çıkış kodu 1
"""

from __future__ import annotations

import importlib
import inspect
import re
import sys
import textwrap
from pathlib import Path

PROJE = Path(__file__).resolve().parent.parent
HEDEF = PROJE / "docs" / "Servis-API.md"

# (modül, sınıf, kısa açıklama) - main.py'deki kuruluş sırasıyla
SERVISLER = [
    ("kimlik_servisi", "KimlikServisi", "Kayıt, giriş/çıkış, oturum, rol düzenleme, parola sıfırlama (Hafta 5)"),
    ("ozet_servisi", "OzetServisi", "Ana panel özeti"),
    ("envanter_servisi", "EnvanterServisi", "Stok, hareket, malzeme/kategori tanımları; K1–K9 (Hafta 6)"),
    ("bagis_servisi", "BagisServisi", "Bağış girişi; B1–B8 (Hafta 7)"),
    ("eslestirme_servisi", "EslestirmeServisi", "Talep, eşleştirme önerisi, dağıtım planı ve durumu; E1–E9 (Hafta 7)"),
    ("rota_servisi", "RotaServisi", "Depo → nokta rotası: önbellek, harita API, kuş uçuşu yedek (Hafta 9)"),
    ("oncelik_servisi", "OncelikServisi", "Yapay zekâ önceliklendirme, D1–D6 doğrulama, kural tabanlı yedek (Hafta 10)"),
    ("takip_servisi", "TakipServisi", "Teslim onayı T1–T6, bağış izi (FIFO), şeffaflık özeti (Hafta 11)"),
    ("rapor_servisi", "RaporServisi", "Metrikler, israf göstergeleri, CSV (Hafta 12)"),
    ("bildirim_servisi", "BildirimServisi", "Hesaplanan bildirimler, okundu bilgisi (Hafta 12)"),
]
HATA_DESENI = re.compile(r"raise (DogrulamaHatasi|YetkisizErisim|OturumGecersiz|GecersizGiris|HesapKilitli|"
                         r"ParolaDegistirilmeli|YapayZekaHatasi|HaritaApiHatasi)\b")
MODUL_YOLU = re.compile(r"\bbackend(?:\.\w+)+\.(\w+)")     # backend.models.entities.Rol -> Rol


def _ilk_paragraf(nesne) -> str:
    belge = inspect.getdoc(nesne) or ""
    return " ".join(belge.split("\n\n")[0].split())


def _imza(ad: str, fonk) -> str:
    imza = str(inspect.signature(fonk)).replace("(self, ", "(").replace("(self)", "()")
    imza = MODUL_YOLU.sub(r"\1", imza)
    return f"{ad}{imza}"


def _hatalar(fonk) -> list[str]:
    try:
        kaynak = inspect.getsource(fonk)
    except (OSError, TypeError):
        return []
    return sorted(set(HATA_DESENI.findall(kaynak)))


def uret() -> str:
    satirlar = [
        "# Servis API başvurusu",
        "",
        "> **Bu dosya koddan üretilir; elle düzenlemeyin.** Yenilemek için: `python -m backend.api_belgesi`.",
        "> Güncelliğini `tests/test_belgeler.py` denetler. Mimari ve katmanlar: [Mimari.md](Mimari.md) · "
        "[Teknik dokümantasyon](Teknik-Dokumantasyon.md).",
        "",
        "Arayüz (frontend) yalnızca bu servisleri çağırır; SQL ve iş kuralı servislerin içindedir. "
        "Neredeyse her metodun ilk parametresi oturum `token`'ıdır: servis önce oturumu ve rol yetkisini "
        "denetler (`OturumGecersiz`, `YetkisizErisim`), sonra iş kuralını (`DogrulamaHatasi`). "
        "\"Fırlatabilir\" sütunu yalnızca metodun **kendi gövdesindeki** hataları gösterir; yetki "
        "denetimi ortak yardımcıdadır ve her token'lı metotta geçerlidir.",
        "",
        "## İçindekiler",
        "",
    ]
    for modul, sinif, aciklama in SERVISLER:
        satirlar.append(f"- [`{sinif}`](#{sinif.lower()}): {aciklama}")
    for modul, sinif, aciklama in SERVISLER:
        m = importlib.import_module(f"backend.services.{modul}")
        cls = getattr(m, sinif)
        satirlar += ["", f"## {sinif}", "", f"`backend/services/{modul}.py` · {aciklama}", ""]
        ozet = _ilk_paragraf(cls)
        if ozet:
            satirlar += [ozet, ""]
        satirlar += ["| Metot | Ne yapar | Fırlatabilir |", "|---|---|---|"]
        for ad, fonk in inspect.getmembers(cls, inspect.isfunction):
            if ad.startswith("_") or fonk.__qualname__.split(".")[0] != sinif:
                continue
            metin = _ilk_paragraf(fonk).replace("|", "\\|") or "-"
            hata = ", ".join(f"`{h}`" for h in _hatalar(fonk)) or "-"
            satirlar.append(f"| `{_imza(ad, fonk)}` | {metin} | {hata} |".replace("\n", " "))
    satirlar += ["", "## Hata türleri", "",
                 "`backend/services/hatalar.py`: tümü `IsKuraliHatasi`'ndan türer; arayüz bunları yakalayıp "
                 "mesajı gösterir. Beklenmeyen hatalar (`ValueError` vb.) arayüzde `hata_yakalayici` ile "
                 "`hata.log`'a yazılır (Hafta 13).", ""]
    h = importlib.import_module("backend.services.hatalar")
    for ad, cls in inspect.getmembers(h, inspect.isclass):
        if cls.__module__ == h.__name__:
            satirlar.append(f"- `{ad}`: {_ilk_paragraf(cls) or '-'}")
    return "\n".join(satirlar) + "\n"


def main(argv: list[str]) -> int:
    metin = uret()
    if "--denetle" in argv:
        guncel = HEDEF.exists() and HEDEF.read_text(encoding="utf-8") == metin
        print("Servis-API.md güncel." if guncel else "Servis-API.md güncel değil: python -m backend.api_belgesi")
        return 0 if guncel else 1
    HEDEF.write_text(metin, encoding="utf-8")
    print(f"yazıldı: {HEDEF.relative_to(PROJE)} ({metin.count(chr(10))} satır)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
