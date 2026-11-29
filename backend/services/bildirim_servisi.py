"""İş katmanı - Bildirimler (Hafta 12).

Bildirimler SAKLANMAZ, her istekte güncel veriden hesaplanır; böylece veriyle çelişemez
(stok tamamlanınca "kritik stok" bildirimi kendiliğinden kalkar). Saklanan tek şey kullanıcının
hangi bildirimi okuduğudur (migration 010). Arayüz bunu düzenli aralıkla sorar (zamanlama).

Kurallar (anahtar = bildirim türü + nesne + seviye; seviye ağırlaşırsa yeni anahtar -> yeniden okunmamış):
  BK  Kritik stok       stok <= kritik seviye (> 0)            uyarı; stok 0 ise kritik
  BS  Son kullanma      depoda kalan parti, SKT <= 30 gün        uyarı; SKT geçmişse kritik
  BT  Bekleyen talep    Yüksek/Kritik öncelikli, "Bekliyor", >= 3 gün   Kritik noktada kritik, Yüksek'te uyarı
  BY  Uzun yolda        yola çıkalı >= 24 saat, teslim onayı yok   uyarı
  BE  Sorunlu teslim    son 7 gün içinde "Eksik"/"Hasarlı" teslim   bilgi
Rol: Depo görevlisi kendi deposunun BK, BS ve BY bildirimlerini görür; Kurum BT, BY, BE ve BK;
Yönetici hepsini. Okundu bilgisi kullanıcıya özeldir.
"""

import sqlite3
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from typing import Callable, Iterable, Optional

from backend.data.database import islem
from backend.models import Kullanici, Rol, TalepDurumu

from .kimlik_servisi import KimlikServisi
from .yetki import erisebilir_mi
from .takip_servisi import depoda_kalan_bagis_kalemleri, takip_kodu

KRITIK, UYARI, BILGI = "kritik", "uyari", "bilgi"
SEVIYE_SIRASI = {KRITIK: 0, UYARI: 1, BILGI: 2}
SKT_BILDIRIM_GUN = 30
BEKLEME_GUN = 3
YOLDA_SAAT = 24
SORUNLU_TESLIM_GUN = 7
# Hafta 13 (Hata-Kaydi H13-5): bildirimin sayfasına rol giremiyorsa gidilecek yedek sayfa.
# Kurum kritik stok bildirimini görür ama Envanter'e giremez; stoğu İhtiyaç > Stok–Talep Dengesi'nde görür.
YEDEK_SAYFA = {"envanter": "ihtiyac"}


@dataclass(frozen=True)
class Bildirim:
    anahtar: str
    seviye: str
    baslik: str
    mesaj: str
    sayfa: str                 # tıklanınca açılacak menü (envanter, takip, ihtiyac, ...)
    okundu: bool = False

    @property
    def seviye_adi(self) -> str:
        return {KRITIK: "Kritik", UYARI: "Uyarı", BILGI: "Bilgi"}[self.seviye]


class BildirimServisi:
    def __init__(self, baglanti: sqlite3.Connection, kimlik: KimlikServisi,
                 saat: Callable[[], datetime] = lambda: datetime.now().replace(microsecond=0)) -> None:
        self._baglanti = baglanti
        self._kimlik = kimlik
        self._saat = saat

    def _kullanici(self, token: str) -> Kullanici:
        return self._kimlik.modul_erisimi(token, "panel")       # her rol panele girer

    def _sorgu(self, sql: str, p: tuple = ()) -> list[sqlite3.Row]:
        return self._baglanti.execute(sql, p).fetchall()

    # ------------------------------------------------------------ kurallar
    def _kritik_stok(self, depo: Optional[int]) -> Iterable[Bildirim]:
        for r in self._sorgu("""SELECT s.depo_id, d.ad AS depo, s.malzeme_id, m.ad AS malzeme, m.birim, s.miktar,
                                       s.kritik_seviye
                                FROM stok s JOIN depo d ON d.id = s.depo_id JOIN malzeme m ON m.id = s.malzeme_id
                                WHERE s.kritik_seviye > 0 AND s.miktar <= s.kritik_seviye AND (? IS NULL OR s.depo_id = ?)
                                ORDER BY s.miktar""", (depo, depo)):
            seviye = KRITIK if r["miktar"] <= 0 else UYARI
            yield Bildirim(f"stok:{r['depo_id']}:{r['malzeme_id']}:{seviye}", seviye,
                           f"{'Tükendi' if seviye == KRITIK else 'Kritik stok'}: {r['malzeme']}",
                           f"{r['depo']}: {r['miktar']:g} {r['birim']} (kritik seviye {r['kritik_seviye']:g}).", "envanter")

    def _son_kullanma(self, depo: Optional[int]) -> Iterable[Bildirim]:
        bugun = self._saat().date()
        for k in depoda_kalan_bagis_kalemleri(self._baglanti, depo):
            if k["depoda"] <= 0:
                continue
            gun = (date.fromisoformat(k["skt"][:10]) - bugun).days
            if gun > SKT_BILDIRIM_GUN:
                continue
            seviye = KRITIK if gun < 0 else UYARI
            ne = f"son kullanma tarihi {-gun} gün önce geçti" if gun < 0 else f"son kullanma tarihine {gun} gün var"
            yield Bildirim(f"skt:{k['bagis_id']}:{k['malzeme_id']}:{seviye}", seviye,
                           f"Son kullanma: {k['malzeme']} ({takip_kodu(k['bagis_id'])})",
                           f"{k['depo']}: {k['depoda']:g} {k['birim']} depoda, {ne}. "
                           + ("Kullanılmamalı; kayıt düşülmeli." if gun < 0 else "Önce bu parti gönderilmeli."), "envanter")

    def _bekleyen_talep(self) -> Iterable[Bildirim]:
        sinir = (self._saat() - timedelta(days=BEKLEME_GUN)).isoformat()
        for r in self._sorgu("""SELECT t.id, n.ad AS nokta, n.oncelik, m.ad AS malzeme, t.talep_tarihi
                                FROM ihtiyac_talebi t JOIN ihtiyac_noktasi n ON n.id = t.ihtiyac_noktasi_id
                                JOIN malzeme m ON m.id = t.malzeme_id
                                WHERE t.durum = ? AND n.oncelik >= 3 AND t.talep_tarihi <= ?
                                ORDER BY n.oncelik DESC, t.talep_tarihi""", (TalepDurumu.BEKLIYOR.value, sinir)):
            gun = (self._saat() - datetime.fromisoformat(r["talep_tarihi"])).days
            seviye = KRITIK if r["oncelik"] == 4 else UYARI
            yield Bildirim(f"talep:{r['id']}:{seviye}", seviye, f"Bekleyen talep: {r['nokta']}",
                           f"{r['malzeme']} talebi {gun} gündür hiç karşılanmadı "
                           f"({'Kritik' if r['oncelik'] == 4 else 'Yüksek'} öncelikli nokta).", "oneri")

    def _uzun_yolda(self, depo: Optional[int]) -> Iterable[Bildirim]:
        sinir = (self._saat() - timedelta(hours=YOLDA_SAAT)).isoformat()
        for r in self._sorgu("""SELECT g.id, d.ad AS depo, n.ad AS nokta, MIN(h.tarih) AS cikis
                                FROM dagitim g JOIN depo d ON d.id = g.depo_id JOIN ihtiyac_noktasi n ON n.id = g.ihtiyac_noktasi_id
                                JOIN stok_hareketi h ON h.dagitim_id = g.id AND h.degisim < 0
                                WHERE g.durum = 'Yolda' AND (? IS NULL OR g.depo_id = ?)
                                GROUP BY g.id HAVING MIN(h.tarih) <= ?""", (depo, depo, sinir)):
            saat = int((self._saat() - datetime.fromisoformat(r["cikis"])).total_seconds() // 3600)
            sure = f"{saat // 24} gündür" if saat >= 48 else f"{saat} saattir"
            yield Bildirim(f"yolda:{r['id']}", UYARI, f"Teslim onayı bekleniyor: Dağıtım #{r['id']}",
                           f"{r['depo']} → {r['nokta']}: {sure} yolda, teslim onayı yok.", "takip")

    def _sorunlu_teslim(self) -> Iterable[Bildirim]:
        sinir = (self._saat() - timedelta(days=SORUNLU_TESLIM_GUN)).isoformat()
        for r in self._sorgu("""SELECT o.dagitim_id, o.sonuc, o.aciklama, n.ad AS nokta FROM teslim_onayi o
                                JOIN dagitim g ON g.id = o.dagitim_id JOIN ihtiyac_noktasi n ON n.id = g.ihtiyac_noktasi_id
                                WHERE o.sonuc <> 'Tam' AND o.teslim_tarihi >= ? ORDER BY o.teslim_tarihi DESC""", (sinir,)):
            yield Bildirim(f"teslim:{r['dagitim_id']}", BILGI, f"{r['sonuc']} teslim: {r['nokta']}",
                           f"Dağıtım #{r['dagitim_id']}: {r['aciklama']}", "takip")

    # ---------------------------------------------------------------- arayüz
    def bildirimler(self, token: str) -> list[Bildirim]:
        """Kullanıcının rolüne göre güncel bildirimler; okunmamışlar ve kritikler önce."""
        kullanici = self._kullanici(token)
        depo = kullanici.depo_id if kullanici.rol is Rol.DEPO else None
        liste: list[Bildirim] = [*self._kritik_stok(depo)]
        if kullanici.rol in (Rol.DEPO, Rol.YONETICI):
            liste += self._son_kullanma(depo)
        if kullanici.rol in (Rol.KURUM, Rol.YONETICI):
            liste += self._bekleyen_talep()
            liste += self._sorunlu_teslim()
        liste += self._uzun_yolda(depo)
        okunan = {r["anahtar"] for r in self._sorgu("SELECT anahtar FROM bildirim_okundu WHERE kullanici_id = ?",
                                                    (kullanici.id,))}
        liste = [Bildirim(b.anahtar, b.seviye, b.baslik, b.mesaj, self._sayfa(kullanici, b.sayfa), b.anahtar in okunan)
                 for b in liste]
        return sorted(liste, key=lambda b: (b.okundu, SEVIYE_SIRASI[b.seviye]))

    @staticmethod
    def _sayfa(kullanici: Kullanici, sayfa: str) -> str:
        """Bildirim, kullanıcının girebildiği bir sayfaya götürmeli (yoksa 'erişim engellendi' açılırdı)."""
        if erisebilir_mi(kullanici, sayfa):
            return sayfa
        yedek = YEDEK_SAYFA.get(sayfa)
        return yedek if yedek and erisebilir_mi(kullanici, yedek) else "panel"

    def okunmamis_sayisi(self, token: str) -> int:
        """Üst banttaki sayı: kullanıcının okunmamış bildirim sayısı."""
        return sum(1 for b in self.bildirimler(token) if not b.okundu)

    def okundu_isaretle(self, token: str, anahtarlar: Iterable[str]) -> int:
        """Verilen bildirimleri bu kullanıcı için okundu yapar. Yalnızca GÜNCEL bildirim anahtarları kabul edilir."""
        kullanici = self._kullanici(token)
        gecerli = {b.anahtar for b in self.bildirimler(token)}
        secilen = [a for a in anahtarlar if a in gecerli]
        with islem(self._baglanti):
            for a in secilen:
                self._baglanti.execute("INSERT OR IGNORE INTO bildirim_okundu (kullanici_id, anahtar, tarih) VALUES (?, ?, ?)",
                                       (kullanici.id, a, self._saat().isoformat()))
        return len(secilen)
