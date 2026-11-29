"""İş katmanı - kayıt, giriş, oturum ve çıkış (Hafta 5).

Akış:
  kayit_ol  -> kurallar kontrol edilir, parola hash'lenir, kullanıcı kaydedilir
  giris_yap -> kilit kontrolü, parola doğrulama, oturum açılır, token döner
  oturum_dogrula(token) -> her korumalı işlemden önce: token geçerli mi?
  cikis_yap(token) -> oturum kapatılır, token bir daha kullanılamaz
  rol_degistir(token, kullanici_id, yeni_rol, depo_id) -> yalnızca Yönetici; geçmişe yazılır
  parola_sifirla(token, kullanici_id) -> yalnızca Yönetici; geçici parola döner
  parola_yenile(kullanici_adi, gecici, yeni, tekrar) -> sıfırlanan kullanıcı kendi parolasını belirler

Frontend token'ı yalnızca bellekte tutar (dosyaya yazmaz); her istekte
servise verir. Servis token'ın özetini veritabanında arar.
"""

import sqlite3
from datetime import datetime, timedelta
from typing import Optional

from backend import config, guvenlik
from backend.data.database import islem
from backend.data.repositories import (
    DepoRepository, KullaniciRepository, OturumRepository, ParolaSifirlamaRepository, RolDegisikligiRepository,
)
from backend.models import Kullanici, Oturum, ParolaSifirlama, Rol, RolDegisikligi

from .hatalar import (
    DogrulamaHatasi, GecersizGiris, HesapKilitli, OturumGecersiz, ParolaDegistirilmeli, YetkisizErisim,
)
from .yetki import yetki_gerekli

# Var olmayan kullanıcı adında da parola doğrulaması yapılsın diye sahte hash.
# Böylece "kullanıcı yok" cevabı "parola yanlış" cevabından daha hızlı dönmez
# ve yanıt süresinden geçerli kullanıcı adları tahmin edilemez.
_SAHTE_HASH = None


def _simdi() -> datetime:
    return datetime.now().replace(microsecond=0)


class KimlikServisi:
    def __init__(self, baglanti: sqlite3.Connection) -> None:
        self._baglanti = baglanti
        self._kullanicilar = KullaniciRepository(baglanti)
        self._oturumlar = OturumRepository(baglanti)

    # ---------------------------------------------------------------- KAYIT
    def ilk_kurulum_mu(self) -> bool:
        """Hiç kullanıcı yoksa ilk kaydolan kişi Yönetici olabilir."""
        return self._kullanicilar.sayi() == 0

    def depo_secenekleri(self) -> list[tuple[int, str]]:
        """Kayıt formundaki depo listesi (id, ad). Giriş gerektirmez; gizli bilgi içermez."""
        return [(d.id, d.ad) for d in DepoRepository(self._baglanti).listele()]

    def kayit_ol(self, kullanici_adi: str, ad_soyad: str, parola: str, parola_tekrar: str,
                 rol: Rol, depo_id: Optional[int] = None) -> Kullanici:
        """Yeni kullanıcı kaydı: kullanıcı adı, ad soyad, parola gücü ve tekrarı, rol/depo doğrulanır; parola hash'lenir."""
        kullanici_adi, ad_soyad = kullanici_adi.strip(), ad_soyad.strip()
        hatalar = []
        if not (3 <= len(kullanici_adi) <= 30) or not kullanici_adi.replace("_", "").replace(".", "").isalnum():
            hatalar.append("Kullanıcı adı 3-30 karakter olmalı; yalnızca harf, rakam, '.' ve '_' içerebilir.")
        if not ad_soyad:
            hatalar.append("Ad soyad boş olamaz.")
        hatalar += self._parola_hatalari(parola, parola_tekrar)
        if rol is Rol.YONETICI and not self.ilk_kurulum_mu():
            hatalar.append("Yönetici hesabı kayıt ekranından açılamaz.")
        if rol is Rol.DEPO:
            if depo_id is None or DepoRepository(self._baglanti).getir(depo_id) is None:
                hatalar.append("Depo görevlisi için geçerli bir depo seçilmeli.")
        else:
            depo_id = None
        if self._kullanicilar.kullanici_adi_ile_getir(kullanici_adi):
            hatalar.append("Bu kullanıcı adı alınmış.")
        if hatalar:
            raise DogrulamaHatasi("\n".join(hatalar))

        kullanici = Kullanici(kullanici_adi, ad_soyad, guvenlik.parola_hashle(parola), rol, depo_id)
        with islem(self._baglanti):
            return self._kullanicilar.ekle(kullanici)

    # ---------------------------------------------------------------- GİRİŞ
    def giris_yap(self, kullanici_adi: str, parola: str) -> str:
        """Başarılıysa oturum token'ını döndürür (token yalnızca bu an düz görülür).

        Parola Yönetici tarafından sıfırlandıysa oturum AÇILMAZ, ParolaDegistirilmeli
        fırlatılır: geçici parolayla hiçbir sayfaya girilemez, önce parola_yenile.
        """
        kullanici = self._kimlik_dogrula(kullanici_adi, parola)
        if kullanici.parola_degistirmeli:
            raise ParolaDegistirilmeli(
                "Parolanız Yönetici tarafından sıfırlandı. Devam etmek için kendi parolanızı belirleyin.")
        return self._oturum_ac(kullanici)

    def _kimlik_dogrula(self, kullanici_adi: str, parola: str) -> Kullanici:
        """Kullanıcı adı + parola doğru mu? Kilit ve hatalı deneme sayacı burada.

        Hem giriş hem parola yenileme bu yoldan geçer: geçici parolaya da kaba
        kuvvet denemesi yapılamaz (5 hatalı denemede kilit).
        """
        simdi = _simdi()
        kullanici = self._kullanicilar.kullanici_adi_ile_getir(kullanici_adi.strip())

        if kullanici is None or not kullanici.aktif:
            guvenlik.parola_dogrula(parola, self._sahte_hash())  # süre eşitleme
            raise GecersizGiris()

        if kullanici.kilitli_bitis and kullanici.kilitli_bitis > simdi:
            kalan = int((kullanici.kilitli_bitis - simdi).total_seconds() // 60) + 1
            raise HesapKilitli(f"Çok fazla hatalı deneme. Hesap yaklaşık {kalan} dakika kilitli.")

        if not guvenlik.parola_dogrula(parola, kullanici.parola_hash):
            kullanici.basarisiz_giris += 1
            kilitlendi = kullanici.basarisiz_giris >= config.MAKS_BASARISIZ_GIRIS
            if kilitlendi:
                kullanici.kilitli_bitis = simdi + timedelta(minutes=config.KILIT_SURESI_DAKIKA)
                kullanici.basarisiz_giris = 0
            with islem(self._baglanti):
                self._kullanicilar.guncelle(kullanici)
            if kilitlendi:
                raise HesapKilitli(f"Çok fazla hatalı deneme. Hesap {config.KILIT_SURESI_DAKIKA} dakika kilitlendi.")
            raise GecersizGiris()
        return kullanici

    def _oturum_ac(self, kullanici: Kullanici) -> str:
        """Kullanıcıyı (ve üzerindeki değişiklikleri) kaydeder, yeni oturum açar."""
        simdi = _simdi()
        token = guvenlik.token_uret()
        kullanici.basarisiz_giris, kullanici.kilitli_bitis, kullanici.son_giris = 0, None, simdi
        oturum = Oturum(kullanici.id, guvenlik.token_ozeti(token), simdi,
                        simdi + timedelta(hours=config.OTURUM_SURESI_SAAT))
        with islem(self._baglanti):
            self._kullanicilar.guncelle(kullanici)
            self._oturumlar.ekle(oturum)
        return token

    # --------------------------------------------------------------- OTURUM
    def oturum_dogrula(self, token: Optional[str]) -> Kullanici:
        """Token geçerliyse oturum sahibini döndürür; değilse OturumGecersiz."""
        if not token:
            raise OturumGecersiz("Giriş yapılmamış.")
        oturum = self._oturumlar.token_hash_ile_getir(guvenlik.token_ozeti(token))
        if oturum is None or oturum.cikis_zamani is not None:
            raise OturumGecersiz("Oturum kapalı. Lütfen yeniden giriş yapın.")
        if oturum.son_kullanma <= _simdi():
            raise OturumGecersiz("Oturum süresi doldu. Lütfen yeniden giriş yapın.")
        kullanici = self._kullanicilar.getir(oturum.kullanici_id)
        if kullanici is None or not kullanici.aktif:
            raise OturumGecersiz("Hesap devre dışı.")
        return kullanici

    def cikis_yap(self, token: str) -> None:
        """Oturumu kapatır (çıkış zamanı yazılır); zaten kapalıysa bir şey yapmaz."""
        oturum = self._oturumlar.token_hash_ile_getir(guvenlik.token_ozeti(token))
        if oturum and oturum.cikis_zamani is None:
            oturum.cikis_zamani = _simdi()
            with islem(self._baglanti):
                self._oturumlar.guncelle(oturum)

    def modul_erisimi(self, token: str, modul: str) -> Kullanici:
        """Bir sayfayı/modülü açmadan önce: oturum geçerli mi + rol yetkili mi?"""
        kullanici = self.oturum_dogrula(token)
        yetki_gerekli(kullanici, modul)
        return kullanici

    # ------------------------------------------------- KORUMALI UÇ (Yönetici)
    def kullanicilari_listele(self, token: str) -> list[Kullanici]:
        """Yalnızca Yönetici. Rol kontrolü backend'de yapılır, arayüze güvenilmez."""
        yetki_gerekli(self.oturum_dogrula(token), "kullanicilar")
        return self._kullanicilar.listele()

    def rol_degistir(self, token: str, kullanici_id: int, yeni_rol: Rol,
                     depo_id: Optional[int] = None) -> Kullanici:
        """Bir kullanıcının rolünü (Depo rolünde bağlı deposunu da) değiştirir.

        Kurallar:
          * Yalnızca Yönetici (rol kontrolü backend'de).
          * Kişi kendi rolünü değiştiremez: son Yönetici kendini düşürüp sistemi
            yöneticisiz bırakamasın; rol değişikliğini her zaman başka biri yapar.
          * Depo rolü için geçerli bir depo seçilmeli; diğer rollerde depo boş olur.
          * Hiçbir şey değişmiyorsa kayıt yazılmaz.
          * Rolü değişen kişinin açık oturumları kapatılır: yetkisi düşen biri eski
            menüyle çalışmaya devam edemez, yeni rol bir sonraki girişte geçerli olur.
          * Değişiklik ve geçmiş kaydı tek transaction'da yazılır.
        """
        yonetici = self.oturum_dogrula(token)
        yetki_gerekli(yonetici, "kullanicilar")
        hedef = self._kullanicilar.getir(kullanici_id)
        if hedef is None:
            raise DogrulamaHatasi("Kullanıcı bulunamadı.")
        if hedef.id == yonetici.id:
            raise YetkisizErisim("Kendi rolünüzü değiştiremezsiniz; bunu başka bir Yönetici yapmalı.")
        if yeni_rol is Rol.DEPO:
            if depo_id is None or DepoRepository(self._baglanti).getir(depo_id) is None:
                raise DogrulamaHatasi("Depo görevlisi için geçerli bir depo seçilmeli.")
        else:
            depo_id = None
        if hedef.rol is yeni_rol and hedef.depo_id == depo_id:
            raise DogrulamaHatasi(f"{hedef.kullanici_adi} zaten bu rolde; değişiklik yapılmadı.")

        kayit = RolDegisikligi(hedef.id, hedef.rol, yeni_rol, hedef.depo_id, depo_id, yonetici.id)
        hedef.rol, hedef.depo_id = yeni_rol, depo_id
        with islem(self._baglanti):
            self._kullanicilar.guncelle(hedef)
            RolDegisikligiRepository(self._baglanti).ekle(kayit)
            self._oturumlar.kullanicinin_acik_oturumlarini_kapat(hedef.id, _simdi().isoformat())
        return hedef

    def rol_gecmisi(self, token: str, limit: int = 50) -> list[sqlite3.Row]:
        """Son rol değişiklikleri (yalnızca Yönetici)."""
        yetki_gerekli(self.oturum_dogrula(token), "kullanicilar")
        return RolDegisikligiRepository(self._baglanti).gecmis(limit)

    # ------------------------------------------------------ PAROLA SIFIRLAMA
    def parola_sifirla(self, token: str, kullanici_id: int) -> str:
        """Parolasını unutan kullanıcı için geçici parola üretir ve DÖNDÜRÜR.

        Uygulama internetsiz çalıştığı için "şifremi unuttum" e-posta/SMS ile
        yapılamaz; kimliği Yönetici doğrular (yüz yüze/telefon) ve parolayı sıfırlar.

        Kurallar:
          * Yalnızca Yönetici; kendi parolasını bu yolla sıfırlayamaz.
          * Geçici parola rastgele üretilir, yalnızca hash'i saklanır. Düz hali
            yalnızca bu dönüş değerinde görülür: Yönetici kullanıcıya iletir.
          * Kullanıcı geçici parolayla oturum AÇAMAZ, önce kendi parolasını
            belirler (parola_degistirmeli = 1).
          * Kullanıcının açık oturumları kapanır, hesap kilidi ve hatalı deneme
            sayacı sıfırlanır (kilitli kalan kullanıcı da böylece girebilir).
          * Parola, oturumlar ve denetim kaydı tek transaction'da yazılır.
        """
        yonetici = self.oturum_dogrula(token)
        yetki_gerekli(yonetici, "kullanicilar")
        hedef = self._kullanicilar.getir(kullanici_id)
        if hedef is None:
            raise DogrulamaHatasi("Kullanıcı bulunamadı.")
        if hedef.id == yonetici.id:
            raise YetkisizErisim("Kendi parolanızı sıfırlayamazsınız; bunu başka bir Yönetici yapmalı.")
        if not hedef.aktif:
            raise DogrulamaHatasi(f"{hedef.kullanici_adi} hesabı pasif; parolası sıfırlanamaz.")

        gecici = guvenlik.gecici_parola_uret()
        hedef.parola_hash = guvenlik.parola_hashle(gecici)
        hedef.parola_degistirmeli = True
        hedef.basarisiz_giris, hedef.kilitli_bitis = 0, None
        with islem(self._baglanti):
            self._kullanicilar.guncelle(hedef)
            self._oturumlar.kullanicinin_acik_oturumlarini_kapat(hedef.id, _simdi().isoformat())
            ParolaSifirlamaRepository(self._baglanti).ekle(ParolaSifirlama(hedef.id, yonetici.id))
        return gecici

    def parola_yenile(self, kullanici_adi: str, gecici_parola: str, yeni_parola: str,
                      yeni_parola_tekrar: str) -> str:
        """Parolası sıfırlanan kullanıcı kendi parolasını belirler; oturum açar, token döner.

        Token yok (henüz giriş yapılmadı); kimlik geçici parolayla doğrulanır ve
        bu doğrulama girişteki kilit/sayaç kurallarına tabidir.
        """
        kullanici = self._kimlik_dogrula(kullanici_adi, gecici_parola)
        if not kullanici.parola_degistirmeli:
            raise DogrulamaHatasi("Bu hesabın parolası sıfırlanmamış; normal giriş yapın.")
        hatalar = self._parola_hatalari(yeni_parola, yeni_parola_tekrar)
        if yeni_parola == gecici_parola:
            hatalar.append("Yeni parola geçici paroladan farklı olmalı.")
        if hatalar:
            raise DogrulamaHatasi("\n".join(hatalar))
        kullanici.parola_hash = guvenlik.parola_hashle(yeni_parola)
        kullanici.parola_degistirmeli = False
        return self._oturum_ac(kullanici)          # yeni parola ve oturum tek transaction'da

    def parola_sifirlama_gecmisi(self, token: str, limit: int = 50) -> list[sqlite3.Row]:
        """Son parola sıfırlamaları (yalnızca Yönetici)."""
        yetki_gerekli(self.oturum_dogrula(token), "kullanicilar")
        return ParolaSifirlamaRepository(self._baglanti).gecmis(limit)

    # ------------------------------------------------------------- yardımcı
    @staticmethod
    def _parola_hatalari(parola: str, parola_tekrar: str) -> list[str]:
        """Kayıt ve parola yenilemede ortak parola kuralları."""
        hatalar = []
        if parola != parola_tekrar:
            hatalar.append("Parolalar eşleşmiyor.")
        kural_hatalari = guvenlik.parola_kurallarini_kontrol_et(parola)
        if kural_hatalari:
            hatalar.append("Parola " + ", ".join(kural_hatalari) + ".")
        return hatalar

    @staticmethod
    def _sahte_hash() -> str:
        global _SAHTE_HASH
        if _SAHTE_HASH is None or f"${config.PAROLA_ITERASYON}$" not in _SAHTE_HASH:
            _SAHTE_HASH = guvenlik.parola_hashle(guvenlik.token_uret())
        return _SAHTE_HASH
