"""Uygulama ayarları.

Gizli bilgiler (API anahtarları vb.) asla koda yazılmaz; ortam değişkeninden
ya da depoya yüklenmeyen .env dosyasından okunur (bkz. .env.example).

Öncelik sırası (Hafta 9):  1) ortam değişkeni   2) .env dosyası   3) varsayılan
.env dosyası proje klasöründe değil, veri klasöründe aranır:
    C:\\Users\\<kullanıcı>\\AfetLojistik\\.env
Böylece anahtar hiçbir depo klasörüne girmez; yanlışlıkla commit'lenemez
(.gitignore'daki .env satırı ikinci güvencedir).
"""

import os
from pathlib import Path
from typing import Optional


def env_dosyasi_oku(yol: Path) -> dict[str, str]:
    """Basit .env okuyucu (ek paket gerekmez): ANAHTAR=değer satırları.

    Boş satır ve # ile başlayan satır atlanır; değerin etrafındaki tırnaklar
    kaldırılır. Dosya yoksa ya da okunamıyorsa boş sözlük döner (uygulama
    anahtarsız da çalışır).
    """
    degerler: dict[str, str] = {}
    try:
        satirlar = yol.read_text(encoding="utf-8-sig").splitlines()
    except OSError:
        return degerler
    for satir in satirlar:
        satir = satir.strip()
        if not satir or satir.startswith("#") or "=" not in satir:
            continue
        anahtar, deger = satir.split("=", 1)
        deger = deger.strip()
        if len(deger) >= 2 and deger[0] == deger[-1] and deger[0] in "\"'":
            deger = deger[1:-1]
        degerler[anahtar.strip()] = deger
    return degerler


UYGULAMA_ADI = "Afet Yardım Malzemesi Lojistik ve Dağıtım"
SURUM = "0.12.0 (Hafta 14 - dokümantasyon ve dağıtım)"

# Backend ayrı bir paket olarak (pip ile) kurulabildiği için veritabanı proje
# klasöründe değil, kullanıcının ev klasöründe tutulur. Böylece frontend hangi
# klasörden çalıştırılırsa çalıştırılsın aynı veritabanını kullanır.
#   Windows: C:\Users\<kullanıcı>\AfetLojistik     Linux/macOS: ~/AfetLojistik
# AppData kullanılmaz: Windows, paket olarak kurulmuş uygulamaların (ör. Microsoft
# Store uygulamaları) içinden çalışan programların AppData'ya yazdıklarını gizlice
# paketin kendi klasörüne yönlendirir; aynı bilgisayarda iki farklı veritabanı oluşur.
# AFET_VERI_KLASORU veya AFET_DB_YOLU ortam değişkeniyle değiştirilebilir.
_VARSAYILAN_VERI_KLASORU = Path.home() / "AfetLojistik"
VERI_KLASORU = Path(os.getenv("AFET_VERI_KLASORU") or _VARSAYILAN_VERI_KLASORU)
ENV_DOSYASI = VERI_KLASORU / ".env"
_ENV = env_dosyasi_oku(ENV_DOSYASI)


def ayar(ad: str, varsayilan: str = "") -> str:
    """Önce ortam değişkeni, sonra veri klasöründeki .env, sonra varsayılan."""
    deger: Optional[str] = os.getenv(ad)
    if not deger:
        deger = _ENV.get(ad, "")
    return deger or varsayilan


# Hafta 14 (Hata-Kaydi H14-2): geçersiz ayar değeri uygulamayı açılışta düşürmemeli.
# Önce float("altı") içe aktarma sırasında ValueError veriyordu; konsolsuz exe hiç açılmıyor,
# kullanıcı nedenini göremiyordu. Artık varsayılan kullanılır ve uyarı giriş ekranında görünür.
AYAR_UYARILARI: list[str] = []


def sayi_ayari(ad: str, varsayilan: float, tam_sayi: bool = False) -> float:
    """Sayısal ayar: boşsa varsayılan; sayı değilse ya da 0'dan büyük değilse varsayılan + uyarı."""
    metin = ayar(ad).strip()
    if not metin:
        return varsayilan
    try:
        deger = int(metin) if tam_sayi else float(metin.replace(",", "."))
    except ValueError:
        deger = None
    if deger is None or not 0 < deger < float("inf"):
        AYAR_UYARILARI.append(f"{ad}='{metin}' geçerli bir pozitif sayı değil; varsayılan {varsayilan:g} kullanılıyor.")
        return varsayilan
    return deger


def secenek_ayari(ad: str, varsayilan: str, secenekler: tuple[str, ...]) -> str:
    """Seçenekli ayar: listede yoksa varsayılan + uyarı (ör. LLM_EFOR=yuksek)."""
    metin = ayar(ad).strip().lower()
    if not metin:
        return varsayilan
    if metin not in secenekler:
        AYAR_UYARILARI.append(f"{ad}='{metin}' geçersiz ({' | '.join(secenekler)}); '{varsayilan}' kullanılıyor.")
        return varsayilan
    return metin


# Hafta 14 düzeltmesi (Hata-Kaydi H14-1): önceden yalnızca ortam değişkeni okunuyordu;
# .env.example "AFET_DB_YOLU=" satırını gösterdiği hâlde .env'deki değer sessizce yok sayılıyordu.
# (AFET_VERI_KLASORU .env'den okunamaz: .env dosyası o klasörün içindedir.)
VERITABANI_YOLU = Path(ayar("AFET_DB_YOLU") or VERI_KLASORU / "afet_lojistik.db")

# Kimlik doğrulama (Hafta 5)
PAROLA_ITERASYON = 600_000          # PBKDF2 tur sayısı (OWASP 2023 önerisi); testlerde düşürülür
PAROLA_MIN_UZUNLUK = 8
OTURUM_SURESI_SAAT = 8              # bir vardiya; süre dolunca yeniden giriş gerekir
MAKS_BASARISIZ_GIRIS = 5
KILIT_SURESI_DAKIKA = 5

# Hafta 9 - Harita/rota servisi: OpenRouteService (https://openrouteservice.org)
# Anahtar ücretsiz hesapla alınır; yoksa uygulama kuş uçuşu tahminle çalışır.
HARITA_API_ANAHTARI = ayar("HARITA_API_ANAHTARI")
HARITA_ZAMAN_ASIMI_SN = sayi_ayari("HARITA_ZAMAN_ASIMI_SN", 6.0)              # yanıt gelmezse en fazla bu kadar beklenir
HARITA_DAKIKALIK_ISTEK = int(sayi_ayari("HARITA_DAKIKALIK_ISTEK", 30, True))  # istemci tarafı hız sınırı (servis: 40/dk)
ROTA_ONBELLEK_GUN = 7               # aynı depo-nokta rotası bu kadar gün yeniden sorulmaz

# Hafta 10 - Yapay zekâ bileşeni: Claude (Anthropic) ile dağıtım önceliği önerisi.
# Anahtar yoksa ya da yapay zekâ hata verirse kural tabanlı öncelik sıralaması kullanılır.
# LLM_API_ANAHTARI boşsa Anthropic SDK'sının standart değişkeni ANTHROPIC_API_KEY de okunur.
LLM_API_ANAHTARI = ayar("LLM_API_ANAHTARI") or ayar("ANTHROPIC_API_KEY")
LLM_MODEL = ayar("LLM_MODEL", "claude-opus-5-5")
LLM_EFOR = secenek_ayari("LLM_EFOR", "medium", ("low", "medium", "high"))   # düşünme derinliği
LLM_ZAMAN_ASIMI_SN = sayi_ayari("LLM_ZAMAN_ASIMI_SN", 90.0)                  # yanıt gelmezse en fazla bu kadar beklenir
