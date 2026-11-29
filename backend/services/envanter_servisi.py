"""İş katmanı - Envanter Yönetimi (Hafta 6, Çekirdek Modül A).

Sorumluluklar:
  * Malzeme/kategori tanımları (yalnızca Yönetici)
  * Depoya giriş, depodan çıkış, sayım düzeltmesi, kritik seviye
  * Stok seviyesi ve kritik stok listesi

İş kuralları (her biri bir test ile doğrulanır, bkz. tests/test_envanter.py):
  K1  Stok hiçbir zaman eksiye düşemez (çıkış mevcut stoğu aşamaz).
  K2  adet/koli/paket birimli malzemede miktar tam sayı olmalı; kg/litre kesirli olabilir.
  K3  Tek harekette miktar 0'dan büyük ve en fazla MAKS_TEK_HAREKET olmalı.
  K4  Sayım düzeltmesinde açıklama zorunlu (neden fark oluştu?).
  K5  Depo görevlisi yalnızca kendi deposunun stoğunu görür/değiştirir (sahiplik).
  K6  Malzeme/kategori tanımlarını yalnızca Yönetici değiştirir (tutarlı katalog).
  K7  Stokta, hareket geçmişinde ya da bağış/talep/dağıtım kayıtlarında geçen malzemenin
      birimi değiştirilemez ve malzeme silinemez (Hafta 8: kayıt türleri genişletildi).
  K8  Stok güncellemesi ve hareket kaydı tek transaction'dadır; ikisi birlikte yazılır
      ya da hiçbiri yazılmaz. Böylece "stok = hareketlerin toplamı" her zaman doğrudur.
  K9  (Hafta 8) Planlanmış dağıtımlara ayrılan (rezerve) stok Envanter'den çıkarılamaz.
"""

import math
import re
import sqlite3
from dataclasses import dataclass
from typing import Optional, Union

from backend.data.database import islem
from backend.data.repositories import (
    DagitimKalemiRepository, DepoRepository, KategoriRepository, MalzemeRepository, StokHareketiRepository,
    StokRepository,
)
from backend.models import (
    Depo, HareketTuru, Kategori, Kullanici, Malzeme, Rol, Stok, StokHareketi,
)

from .hatalar import DogrulamaHatasi, YetkisizErisim
from .kimlik_servisi import KimlikServisi

GECERLI_BIRIMLER = ("adet", "koli", "paket", "kg", "litre")
TAMSAYI_BIRIMLER = frozenset({"adet", "koli", "paket"})
_SAYI_METNI = re.compile(r"-?[0-9]+(\.[0-9]+)?")
MAKS_TEK_HAREKET = 100_000
MODUL = "envanter"

Sayi = Union[int, float, str]


def tr_kucuk(metin: str) -> str:
    """Türkçe'ye uygun küçük harf: Python'un lower() fonksiyonu 'I' -> 'i' yapar,
    oysa Türkçede 'I' -> 'ı' ve 'İ' -> 'i' olmalı. Aksi halde 'GIDA' ile 'Gıda'
    farklı sayılır ve aynı kategori iki kez eklenebilirdi."""
    return metin.replace("I", "ı").replace("İ", "i").lower()


_AKSANSIZ = str.maketrans("çğıöşüâîû", "cgiosuaiu")


def tr_aksansiz(metin: str) -> str:
    """Arama için: Türkçe küçük harf + aksansız ('Çadır' -> 'cadir', 'GIDA' -> 'gida').

    Hafta 14 (Hata-Kaydi B-2): kullanıcı klavyesinde Türkçe karakter olmayabilir ya da
    aceleyle 'cadir' yazar; arama yine bulmalı. Fazla boşluk tek boşluğa iner.
    """
    return " ".join(tr_kucuk(metin).translate(_AKSANSIZ).split())


def arama_eslesir(sorgu: str, *alanlar: str) -> bool:
    """Sorgudaki HER kelime alanlardan en az birinde geçiyorsa True ('gida kon' -> Gıda / Konserve)."""
    kelimeler = tr_aksansiz(sorgu).split()
    metin = " ".join(tr_aksansiz(a) for a in alanlar)
    return all(k in metin for k in kelimeler)


_TR_ALFABE = "0123456789aâbcçdefgğhıiîjklmnoöprsştuüûvyz"
_TR_SIRA = {harf: sira for sira, harf in enumerate(_TR_ALFABE)}


def tr_sirala(metin: str) -> tuple:
    """Türkçe alfabe sırası anahtarı: SQLite ve Python varsayılan olarak Ç, İ, Ö, Ş, Ü'yü
    Z'den sonraya koyar ('Çadır' listenin sonuna düşer). Bu anahtar doğru sıralar."""
    return tuple(_TR_SIRA.get(harf, 100 + ord(harf)) for harf in tr_kucuk(metin))


@dataclass(frozen=True)
class StokSatiri:
    malzeme_id: int
    malzeme: str
    kategori_id: int
    kategori: str
    birim: str
    miktar: float
    kritik_seviye: float
    rezerve: float = 0          # Hafta 8: planlanmış dağıtımlara ayrılan (henüz depoda)

    @property
    def serbest(self) -> float:
        """Envanter'den çıkış yapılabilecek miktar (stok - rezerve)."""
        return max(round(self.miktar - self.rezerve, 3), 0)

    @property
    def durum(self) -> str:
        if self.miktar == 0:
            return "Tükendi"
        if self.miktar < self.kritik_seviye:
            return "Kritik"
        return "Normal"


class EnvanterServisi:
    def __init__(self, baglanti: sqlite3.Connection, kimlik: KimlikServisi) -> None:
        self._baglanti = baglanti
        self._kimlik = kimlik
        self._depolar = DepoRepository(baglanti)
        self._kategoriler = KategoriRepository(baglanti)
        self._malzemeler = MalzemeRepository(baglanti)
        self._stoklar = StokRepository(baglanti)
        self._hareketler = StokHareketiRepository(baglanti)

    # ===================================================== erişim kontrolü
    def _kullanici(self, token: str) -> Kullanici:
        """Oturum geçerli mi + rol envanter modülüne yetkili mi? (Kurum rolü değil)"""
        return self._kimlik.modul_erisimi(token, MODUL)

    def _depo_kontrol(self, kullanici: Kullanici, depo_id: int) -> Depo:
        depo = self._depolar.getir(depo_id)
        if depo is None:
            raise DogrulamaHatasi("Depo bulunamadı.")
        if kullanici.rol is Rol.DEPO and kullanici.depo_id != depo_id:      # K5
            raise YetkisizErisim("Yalnızca kendi deponuzun stoğunu görebilir ve değiştirebilirsiniz.")
        return depo

    @staticmethod
    def _tanim_yetkisi(kullanici: Kullanici) -> None:
        if kullanici.rol is not Rol.YONETICI:                                # K6
            raise YetkisizErisim("Malzeme ve kategori tanımlarını yalnızca Yönetici değiştirebilir.")

    def _malzeme(self, malzeme_id: int) -> Malzeme:
        malzeme = self._malzemeler.getir(malzeme_id)
        if malzeme is None:
            raise DogrulamaHatasi("Malzeme bulunamadı.")
        return malzeme

    # ========================================================= doğrulama
    @staticmethod
    def _sayi(deger: Sayi, alan: str) -> float:
        """Arayüzden gelen '12,5' gibi metinleri de kabul eder (Türkçe ondalık virgül).

        Hafta 13 düzeltmesi (Hata-Kaydi H13-1): float() 'nan', 'inf', '1e3', '1_000'
        metinlerini de sayı sayıyordu. 'nan' adet/koli/paket biriminde tam sayı denetiminde
        ValueError ile, kg/litre biriminde ise veritabanında (SQLite NaN'ı NULL saklar,
        stok.miktar NOT NULL) IntegrityError ile çöküyordu; '1e3' ve '1_000' sessizce 1000
        kabul ediliyordu. Metin artık yalnızca rakam + isteğe bağlı tek ondalık ayraç olabilir;
        sayı her durumda sonlu olmalı.
        """
        if isinstance(deger, bool):
            raise DogrulamaHatasi(f"{alan} sayı olmalı.")
        if isinstance(deger, str):
            deger = deger.strip().replace(",", ".")
            if not deger:
                raise DogrulamaHatasi(f"{alan} boş olamaz.")
            if not _SAYI_METNI.fullmatch(deger):
                raise DogrulamaHatasi(f"{alan} sayı olmalı (ör. 25 ya da 12,5).")
        try:
            sayi = float(deger)
        except (TypeError, ValueError):
            raise DogrulamaHatasi(f"{alan} sayı olmalı.") from None
        if not math.isfinite(sayi):
            raise DogrulamaHatasi(f"{alan} sayı olmalı.")
        return round(sayi, 3)

    def _miktar(self, deger: Sayi, malzeme: Malzeme, alan: str = "Miktar",
                sifir_olabilir: bool = False) -> float:
        miktar = self._sayi(deger, alan)
        if miktar < 0 or (miktar == 0 and not sifir_olabilir):                   # K3
            raise DogrulamaHatasi(f"{alan} 0'dan büyük olmalı." if not sifir_olabilir
                                  else f"{alan} negatif olamaz.")
        if miktar > MAKS_TEK_HAREKET:
            raise DogrulamaHatasi(f"{alan} en fazla {MAKS_TEK_HAREKET:,} olabilir.".replace(",", "."))
        if malzeme.birim in TAMSAYI_BIRIMLER and miktar != int(miktar):          # K2
            raise DogrulamaHatasi(f"'{malzeme.birim}' birimli malzemede {alan.lower()} tam sayı olmalı.")
        return miktar

    # ============================ diğer modüller için (Hafta 7: bağış, eşleştirme)
    # Aynı kurallar her modülde aynı kalsın diye doğrulama burada tek yerde durur.
    def malzeme_getir(self, malzeme_id: int) -> Malzeme:
        """Malzemeyi id ile getirir; yoksa DogrulamaHatasi (diğer servisler de kullanır)."""
        return self._malzeme(malzeme_id)

    def miktari_dogrula(self, deger: Sayi, malzeme: Malzeme, alan: str = "Miktar") -> float:
        """K2 (birime göre tam sayı) ve K3 (0 < miktar <= 100.000, virgüllü giriş)."""
        return self._miktar(deger, malzeme, alan)

    def depo_sahipligi(self, kullanici: Kullanici, depo_id: int) -> Depo:
        """K5: Depo görevlisi yalnızca kendi deposunda işlem yapar."""
        return self._depo_kontrol(kullanici, depo_id)

    # ============================================================ okuma
    def erisilebilir_depolar(self, token: str) -> list[Depo]:
        """Kullanıcının görebildiği depolar (Depo görevlisi yalnızca kendi deposu)."""
        kullanici = self._kullanici(token)
        if kullanici.rol is Rol.DEPO:
            return [self._depolar.getir(kullanici.depo_id)]
        return self._depolar.listele()

    def kategoriler(self, token: str) -> list[Kategori]:
        """Kategoriler, Türkçe alfabe sırasıyla."""
        self._kullanici(token)
        return sorted(self._kategoriler.listele(), key=lambda k: tr_sirala(k.ad))

    def malzemeler(self, token: str, kategori_id: Optional[int] = None) -> list[Malzeme]:
        """Malzemeler (isteğe bağlı kategoriye göre), Türkçe alfabe sırasıyla."""
        self._kullanici(token)
        liste = (self._malzemeler.listele() if kategori_id is None
                 else self._malzemeler.kategoriye_gore(kategori_id))
        return sorted(liste, key=lambda m: tr_sirala(m.ad))

    def stok_listesi(self, token: str, depo_id: int, kategori_id: Optional[int] = None,
                     arama: str = "", sadece_kritik: bool = False) -> list[StokSatiri]:
        """Deponun stok satırları; kategori, arama (aksansız, malzeme ya da kategori adı) ve kritik süzgeci."""
        self._depo_kontrol(self._kullanici(token), depo_id)
        satirlar = [StokSatiri(s["malzeme_id"], s["malzeme"], s["kategori_id"], s["kategori"],
                               s["birim"], s["miktar"], s["kritik_seviye"], s["rezerve"])
                    for s in self._stoklar.depo_envanteri(depo_id)]
        satirlar.sort(key=lambda s: (tr_sirala(s.kategori), tr_sirala(s.malzeme)))
        return [s for s in satirlar
                if (kategori_id is None or s.kategori_id == kategori_id)
                and arama_eslesir(arama, s.malzeme, s.kategori)          # B-2: aksansız, kategoriyle
                and (not sadece_kritik or s.durum != "Normal")]

    def hareket_gecmisi(self, token: str, depo_id: int, malzeme_id: Optional[int] = None,
                        limit: int = 100) -> list[sqlite3.Row]:
        """Deponun (isteğe bağlı tek malzemenin) son stok hareketleri, yeniden eskiye."""
        self._depo_kontrol(self._kullanici(token), depo_id)
        return self._hareketler.gecmis(depo_id, malzeme_id, limit)

    def kritik_stoklar(self, token: str) -> list[sqlite3.Row]:
        """Kritik seviyenin altındaki stoklar (Depo görevlisi yalnızca kendi deposu)."""
        kullanici = self._kullanici(token)
        satirlar = self._stoklar.kritik_stoklar()
        if kullanici.rol is Rol.DEPO:
            satirlar = [s for s in satirlar if s["depo_id"] == kullanici.depo_id]
        return satirlar

    # =========================================== tanımlar (Yönetici, K6)
    def kategori_ekle(self, token: str, ad: str) -> Kategori:
        """Yeni kategori (yalnızca Yönetici; ad 2-40 karakter, Türkçe büyük/küçük harf duyarsız tekil)."""
        self._tanim_yetkisi(self._kullanici(token))
        ad = " ".join(ad.split())
        if not 2 <= len(ad) <= 40:
            raise DogrulamaHatasi("Kategori adı 2-40 karakter olmalı.")
        if any(tr_kucuk(k.ad) == tr_kucuk(ad) for k in self._kategoriler.listele()):
            raise DogrulamaHatasi(f"'{ad}' kategorisi zaten var.")
        with islem(self._baglanti):
            return self._kategoriler.ekle(Kategori(ad))

    def kategori_sil(self, token: str, kategori_id: int) -> None:
        """Boş kategoriyi siler (yalnızca Yönetici; içinde malzeme varsa reddedilir)."""
        self._tanim_yetkisi(self._kullanici(token))
        if self._malzemeler.kategoriye_gore(kategori_id):
            raise DogrulamaHatasi("Bu kategoride malzeme var; önce malzemeleri taşıyın veya silin.")
        with islem(self._baglanti):
            if not self._kategoriler.sil(kategori_id):
                raise DogrulamaHatasi("Kategori bulunamadı.")

    def _malzeme_alanlari(self, kategori_id: int, ad: str, birim: str,
                          haric_id: Optional[int] = None) -> str:
        ad = " ".join(ad.split())
        if not 2 <= len(ad) <= 60:
            raise DogrulamaHatasi("Malzeme adı 2-60 karakter olmalı.")
        if self._kategoriler.getir(kategori_id) is None:
            raise DogrulamaHatasi("Geçerli bir kategori seçin.")
        if birim not in GECERLI_BIRIMLER:
            raise DogrulamaHatasi("Birim şunlardan biri olmalı: " + ", ".join(GECERLI_BIRIMLER))
        if any(tr_kucuk(m.ad) == tr_kucuk(ad) and m.id != haric_id
               for m in self._malzemeler.listele()):
            raise DogrulamaHatasi(f"'{ad}' adlı malzeme zaten var.")
        return ad

    def malzeme_ekle(self, token: str, kategori_id: int, ad: str, birim: str,
                     aciklama: str = "") -> Malzeme:
        """Yeni malzeme tanımı (yalnızca Yönetici; geçerli kategori ve birim, tekil ad)."""
        self._tanim_yetkisi(self._kullanici(token))
        ad = self._malzeme_alanlari(kategori_id, ad, birim)
        with islem(self._baglanti):
            return self._malzemeler.ekle(Malzeme(kategori_id, ad, birim, aciklama.strip()))

    def _malzeme_kullanimda_mi(self, malzeme_id: int) -> bool:
        """K7: stokta, hareket geçmişinde, bağış/talep/dağıtım kayıtlarında geçen malzeme.

        Hafta 8 düzeltmesi: önceden yalnızca stok ve hareket bakılıyordu; bir talepte ya
        da bağışta geçen malzemenin birimi değişirse eski miktarların anlamı bozulurdu.
        """
        return self._baglanti.execute(
            "SELECT EXISTS(SELECT 1 FROM stok_hareketi WHERE malzeme_id = :m)"
            " OR EXISTS(SELECT 1 FROM stok WHERE malzeme_id = :m AND miktar > 0)"
            " OR EXISTS(SELECT 1 FROM bagis_kalemi WHERE malzeme_id = :m)"
            " OR EXISTS(SELECT 1 FROM ihtiyac_talebi WHERE malzeme_id = :m)"
            " OR EXISTS(SELECT 1 FROM dagitim_kalemi WHERE malzeme_id = :m)",
            {"m": malzeme_id},
        ).fetchone()[0] == 1

    def malzeme_guncelle(self, token: str, malzeme_id: int, kategori_id: int, ad: str,
                         birim: str, aciklama: str = "") -> Malzeme:
        """Malzeme tanımını günceller; kullanımdaki malzemenin birimi değişmez (K7)."""
        self._tanim_yetkisi(self._kullanici(token))
        malzeme = self._malzeme(malzeme_id)
        ad = self._malzeme_alanlari(kategori_id, ad, birim, haric_id=malzeme_id)
        if birim != malzeme.birim and self._malzeme_kullanimda_mi(malzeme_id):    # K7
            raise DogrulamaHatasi("Stokta, hareket geçmişinde ya da bağış/talep/dağıtım kayıtlarında geçen "
                                  "malzemenin birimi değiştirilemez; eski miktarların anlamı bozulur.")
        malzeme.kategori_id, malzeme.ad, malzeme.birim, malzeme.aciklama = (
            kategori_id, ad, birim, aciklama.strip())
        with islem(self._baglanti):
            self._malzemeler.guncelle(malzeme)
        return malzeme

    def malzeme_sil(self, token: str, malzeme_id: int) -> None:
        """Hiçbir kayıtta geçmeyen malzemeyi siler (K7)."""
        self._tanim_yetkisi(self._kullanici(token))
        self._malzeme(malzeme_id)
        if self._malzeme_kullanimda_mi(malzeme_id):                               # K7
            raise DogrulamaHatasi("Stokta, hareket geçmişinde ya da bağış/talep/dağıtım kayıtlarında geçen "
                                  "malzeme silinemez.")
        try:
            with islem(self._baglanti):
                self._baglanti.execute(
                    "DELETE FROM stok WHERE malzeme_id = ? AND miktar = 0", (malzeme_id,))
                self._malzemeler.sil(malzeme_id)
        except sqlite3.IntegrityError:
            # Bağış/talep/dağıtım kalemlerinde kullanılıyorsa veritabanı RESTRICT ile engeller
            raise DogrulamaHatasi("Malzeme bağış, talep veya dağıtım kayıtlarında kullanılıyor; "
                                  "silinemez.") from None

    # ============================================ stok hareketleri (K1-K5, K8)
    def _hareket_yaz(self, kullanici: Kullanici, depo_id: int, malzeme: Malzeme,
                     tur: HareketTuru, degisim: float, aciklama: str) -> StokHareketi:
        with islem(self._baglanti):                                               # K8
            return self.stok_hareketi_uygula(kullanici, depo_id, malzeme, tur, degisim, aciklama)

    def stok_hareketi_uygula(self, kullanici: Kullanici, depo_id: int, malzeme: Malzeme,
                             tur: HareketTuru, degisim: float, aciklama: str,
                             bagis_id: Optional[int] = None, dagitim_id: Optional[int] = None) -> StokHareketi:
        """Stok satırını günceller ve hareket kaydını yazar - transaction AÇMADAN.

        Hafta 7 entegrasyonu: Bağış ve Dağıtım modülleri stoğu kendi SQL'leriyle
        değiştirmez; bu metodu kendi transaction'larının içinden çağırır. Böylece
        stok her kaynaktan aynı kurallarla (K1: eksiye düşmez) ve aynı hareket
        kaydıyla değişir; bağışın tamamı ya da hiçbiri yazılır.
        Yetki ve miktar doğrulaması çağıran servisin sorumluluğundadır.
        Hafta 11: bagis_id / dagitim_id hareketin kaynağını kolon olarak saklar (takip kaydı).
        """
        stok = self._stoklar.getir(depo_id, malzeme.id) or Stok(depo_id, malzeme.id, 0, 0)
        onceki = stok.miktar
        sonraki = round(onceki + degisim, 3)
        if sonraki < 0:                                                           # K1
            raise DogrulamaHatasi(
                f"Yetersiz stok: depoda {onceki:g} {malzeme.birim} {malzeme.ad} var, "
                f"{-degisim:g} {malzeme.birim} çıkış istendi.")
        stok.miktar = sonraki
        self._stoklar.kaydet(stok)
        return self._hareketler.ekle(StokHareketi(
            depo_id, malzeme.id, tur, degisim, onceki, sonraki, aciklama.strip(), kullanici.id,
            bagis_id=bagis_id, dagitim_id=dagitim_id))

    def stok_girisi(self, token: str, depo_id: int, malzeme_id: int, miktar: Sayi,
                    aciklama: str = "") -> StokHareketi:
        """Elle stok girişi; miktar birimine uygun ve 0 < miktar <= 100.000 olmalı (K2, K3)."""
        kullanici = self._kullanici(token)
        self._depo_kontrol(kullanici, depo_id)
        malzeme = self._malzeme(malzeme_id)
        return self._hareket_yaz(kullanici, depo_id, malzeme, HareketTuru.GIRIS,
                                 self._miktar(miktar, malzeme), aciklama)

    def stok_cikisi(self, token: str, depo_id: int, malzeme_id: int, miktar: Sayi,
                    aciklama: str = "") -> StokHareketi:
        """Elle stok çıkışı; stok eksiye düşmez (K1), planlı dağıtıma ayrılan miktar çıkarılamaz (K9)."""
        kullanici = self._kullanici(token)
        self._depo_kontrol(kullanici, depo_id)
        malzeme = self._malzeme(malzeme_id)
        miktar = self._miktar(miktar, malzeme)
        # K9 (Hafta 8 entegrasyon düzeltmesi): planlanmış dağıtımlara ayrılan (rezerve) stok
        # Envanter'den çıkarılamaz; yoksa planlanan dağıtım yola çıkarken "yetersiz stok" olurdu.
        stok = self._stoklar.getir(depo_id, malzeme_id)
        rezerve = DagitimKalemiRepository(self._baglanti).rezerve(depo_id, malzeme_id)
        serbest = max(round((stok.miktar if stok else 0) - rezerve, 3), 0)
        if rezerve and miktar > serbest:
            raise DogrulamaHatasi(
                f"{rezerve:g} {malzeme.birim} {malzeme.ad} planlanmış dağıtımlara ayrılmış (rezerve); "
                f"en fazla {serbest:g} {malzeme.birim} çıkış yapılabilir. Önce dağıtımı yola çıkarın ya da iptal edin.")
        return self._hareket_yaz(kullanici, depo_id, malzeme, HareketTuru.CIKIS, -miktar, aciklama)

    def sayim_duzeltmesi(self, token: str, depo_id: int, malzeme_id: int, sayilan: Sayi,
                         aciklama: str) -> StokHareketi:
        """Sayılan miktarı stoğa yazar ve farkı 'Sayım' hareketi olarak kaydeder (K4: açıklama zorunlu)."""
        kullanici = self._kullanici(token)
        self._depo_kontrol(kullanici, depo_id)
        malzeme = self._malzeme(malzeme_id)
        sayilan_miktar = self._miktar(sayilan, malzeme, "Sayılan miktar", sifir_olabilir=True)
        if len(aciklama.strip()) < 5:                                             # K4
            raise DogrulamaHatasi("Sayım düzeltmesinde farkın nedenini açıklayın (en az 5 karakter).")
        mevcut = (self._stoklar.getir(depo_id, malzeme_id) or Stok(depo_id, malzeme_id, 0)).miktar
        fark = round(sayilan_miktar - mevcut, 3)
        if fark == 0:
            raise DogrulamaHatasi("Sayılan miktar sistemdeki miktarla aynı; düzeltme gerekmiyor.")
        return self._hareket_yaz(kullanici, depo_id, malzeme, HareketTuru.SAYIM, fark, aciklama)

    def kritik_seviye_ayarla(self, token: str, depo_id: int, malzeme_id: int,
                             seviye: Sayi) -> None:
        """Bir depodaki malzemenin kritik stok seviyesini ayarlar (0 = izlenmez)."""
        kullanici = self._kullanici(token)
        self._depo_kontrol(kullanici, depo_id)
        malzeme = self._malzeme(malzeme_id)
        seviye = self._miktar(seviye, malzeme, "Kritik seviye", sifir_olabilir=True)
        with islem(self._baglanti):
            stok = self._stoklar.getir(depo_id, malzeme_id) or Stok(depo_id, malzeme_id, 0, 0)
            stok.kritik_seviye = seviye
            self._stoklar.kaydet(stok)
