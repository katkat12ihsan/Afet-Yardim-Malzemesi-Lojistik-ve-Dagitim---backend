"""İş katmanı - Takip ve Şeffaflık (Hafta 11).

Soru: "Bağışım nereye ulaştı?"  Üç parça:

1. TAKİP KAYDI  Her stok hareketi kaynağını kolonda tutar (migration 009): bağışın girişi
   `bagis_id`, dağıtımın çıkışı/iadesi `dagitim_id`. Böylece bir bağıştan teslime zincir kurulur.
2. TESLİM ONAYI (teslim_onayla)  "Yolda" dağıtım ancak onayla "Teslim edildi" olur.
       T1 Yalnızca "Yolda" dağıtım onaylanır (Planlandı önce yola çıkar; teslim/iptal kapalı).
       T2 Teslim alan (görev/birim) en az 3 karakter. Kişisel veri değil, görev adı istenir.
       T3 Her kalem için 0 <= sağlam, 0 <= hasarlı, sağlam + hasarlı <= gönderilen; adet/koli/paket
          tam sayı; dağıtımın bütün kalemleri bir kez verilmeli (eksik/yabancı kalem yok).
       T4 Eksik ya da hasarlı teslimde açıklama zorunlu (en az 5 karakter).
       T5 Teslim zamanı gelecekte olamaz, yola çıkıştan önce olamaz.
       T6 Yetki: dağıtım modülü (Yönetici, Kurum). Bir dağıtıma tek onay; onay değiştirilemez.
   Talep durumu teslim edilen SAĞLAM miktardan hesaplanır: eksik teslim talebi yeniden açar,
   eşleştirme kalan miktarı yeniden önerir.
3. ŞEFFAF GÖRÜNÜM
   * bagis_izi: bir bağışın her kalemi hangi dağıtımla hangi noktaya gitti, ne kadarı depoda.
     Stok "karışır" (aynı depoda aynı malzemenin bağışları ayırt edilemez); bu yüzden dağılım
     İLK GİREN İLK ÇIKAR (FIFO) kabulüyle hesaplanır ve ekranda "tahmini" diye yazılır.
   * seffaflik_ozeti: malzeme bazında bağışla giren, dağıtıma çıkan, sağlam teslim edilen,
     hasarlı/kayıp, depoda kalan; açık talep.
   Erişim/sahiplik: Depo görevlisi yalnızca kendi deposunun bağışlarını görür.
"""

import math
import sqlite3
from collections import defaultdict, deque
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Callable, Optional

from backend.data.database import islem
from backend.data.repositories import DagitimRepository
from backend.models import DagitimDurumu, Kullanici, Rol

from .envanter_servisi import TAMSAYI_BIRIMLER, Sayi
from .eslestirme_servisi import MODUL_DAGITIM, EslestirmeServisi
from .hatalar import DogrulamaHatasi, YetkisizErisim
from .kimlik_servisi import KimlikServisi

MODUL_TAKIP = "takip"
TAM, EKSIK, HASARLI = "Tam", "Eksik", "Hasarlı"
GELECEK_TOLERANSI = timedelta(minutes=5)


def takip_kodu(bagis_id: int) -> str:
    """Bağışçıya verilebilecek kısa kod: 12 -> BG-00012."""
    return f"BG-{bagis_id:05d}"


def koddan_bagis_id(kod: str) -> Optional[int]:
    """'BG-00012', 'bg-12', '12' -> 12. Hafta 15 sonrası (v1.0.2): 'BG00012', 'BG 00012', 'BG_00012',
    Word'den kopyalanan uzun tire ('BG–00012') ve '#12' de tanınır; kullanıcı kodu nasıl yazarsa yazsın."""
    kod = (kod or "").strip().upper()
    for ayrac in (" ", "-", "–", "—", "_", "#", "."):
        kod = kod.replace(ayrac, "")
    if kod.startswith("BG"):
        kod = kod[2:]
    return int(kod) if kod.isdigit() else None


# ======================================================================== veri
@dataclass(frozen=True)
class TeslimKalemGirdisi:
    dagitim_kalemi_id: int
    malzeme: str
    birim: str
    gonderilen: float


@dataclass(frozen=True)
class TeslimBekleyen:
    dagitim_id: int
    depo: str
    nokta: str
    yola_cikis: Optional[str]
    arac_plaka: str
    kalemler: tuple[TeslimKalemGirdisi, ...]


@dataclass(frozen=True)
class TeslimOzeti:
    dagitim_id: int
    nokta: str
    teslim_alan: str
    teslim_tarihi: str
    sonuc: str
    aciklama: str
    onaylayan: str
    gonderilen: float
    teslim_edilen: float
    hasarli: float

    @property
    def kayip(self) -> float:
        return round(self.gonderilen - self.teslim_edilen - self.hasarli, 3)


@dataclass(frozen=True)
class IzSatiri:
    """Bir bağış kaleminin bir parçasının nereye gittiği."""
    tur: str                       # "dagitim" | "depoda" | "diger_cikis"
    miktar: float
    dagitim_id: Optional[int] = None
    nokta: str = ""
    durum: str = ""                # dağıtım durumu
    teslim_sonucu: str = ""        # teslim onayı sonucu (Tam/Eksik/Hasarlı) ya da ""
    tarih: str = ""
    aciklama: str = ""
    saglam: Optional[float] = None # teslim onayında bu parçanın sağlam ulaşan kısmı (Hafta 13, H13-3)


@dataclass(frozen=True)
class KalemIzi:
    malzeme: str
    birim: str
    miktar: float
    dagilim: tuple[IzSatiri, ...]

    @property
    def teslim_noktasina_ulasan(self) -> float:
        """Sağlam teslim edilen miktar.

        Hafta 13 düzeltmesi (Hata-Kaydi H13-3): önceden teslim edilen dağıtıma çıkan miktarın
        tamamı sayılıyordu; eksik/hasarlı teslimde bağışçıya "40 ulaştı" gösteriliyor, oysa
        sağlam 35'ti. Şeffaflık özeti ve rapor da yalnızca sağlam teslimi sayar.
        """
        return round(sum(s.miktar if s.saglam is None else s.saglam
                         for s in self.dagilim if s.tur == "dagitim" and s.durum == "Teslim edildi"), 3)


@dataclass(frozen=True)
class BagisIzi:
    bagis_id: int
    kod: str
    bagisci: str
    depo: str
    tarih: str
    kalemler: tuple[KalemIzi, ...] = field(default=())
    not_: str = ("Dağılım tahminidir: aynı depodaki aynı malzemenin bağışları karışır, "
                 "ilk giren ilk çıkar (FIFO) kabul edilir.")
    uyari: str = ""                # v1.0.2: iz çıkarılamıyorsa nedeni (ekranda boş tablo yerine)

    @property
    def izlenebilir(self) -> bool:
        return any(k.dagilim for k in self.kalemler)


@dataclass(frozen=True)
class SeffaflikSatiri:
    malzeme: str
    birim: str
    bagis_giren: float
    dagitima_cikan: float
    teslim_edilen: float
    hasarli_kayip: float
    depoda: float
    acik_talep: float

    @property
    def ulasma_orani(self) -> Optional[float]:
        """Dağıtıma çıkanın yüzde kaçı sağlam teslim edildi (teslimi biten dağıtımlarda)."""
        return None if self.dagitima_cikan <= 0 else round(100 * self.teslim_edilen / self.dagitima_cikan, 1)


# ===================================================================== FIFO
def fifo_dagilimi(hareketler: list[sqlite3.Row]) -> dict[int, list[tuple[float, Optional[sqlite3.Row]]]]:
    """Bir depo+malzemenin hareketleri (tarih, id sırasıyla) -> her GİRİŞ hareketinin
    parçalarının hangi ÇIKIŞ hareketine gittiği.

    Döner: {giris_hareket_id: [(miktar, cikis_hareketi | None), ...]}; None = hâlâ depoda.
    Girişler kuyruğa eklenir; her çıkış kuyruğun başından tüketir (ilk giren ilk çıkar).
    """
    kuyruk: deque[list] = deque()                 # [giris_id, kalan]
    sonuc: dict[int, list] = defaultdict(list)
    for h in hareketler:
        if h["degisim"] > 0:
            kuyruk.append([h["id"], h["degisim"]])
            continue
        gereken = -h["degisim"]
        while gereken > 1e-9 and kuyruk:
            bas = kuyruk[0]
            al = min(bas[1], gereken)
            sonuc[bas[0]].append((round(al, 3), h))
            bas[1] = round(bas[1] - al, 6)
            gereken = round(gereken - al, 6)
            if bas[1] <= 1e-9:
                kuyruk.popleft()
    for giris_id, kalan in kuyruk:
        if kalan > 1e-9:
            sonuc[giris_id].append((round(kalan, 3), None))
    return sonuc


# ===================================================================== servis
class TakipServisi:
    def __init__(self, baglanti: sqlite3.Connection, kimlik: KimlikServisi, eslestirme: EslestirmeServisi,
                 saat: Callable[[], datetime] = lambda: datetime.now().replace(microsecond=0)) -> None:
        self._baglanti = baglanti
        self._kimlik = kimlik
        self._eslestirme = eslestirme
        self._saat = saat

    # ------------------------------------------------------------ yardımcı
    def _yetki(self, token: str, modul: str = MODUL_TAKIP) -> Kullanici:
        return self._kimlik.modul_erisimi(token, modul)

    @staticmethod
    def _depo_filtresi(kullanici: Kullanici) -> Optional[int]:
        return kullanici.depo_id if kullanici.rol is Rol.DEPO else None

    def _sorgu(self, sql: str, parametreler: tuple = ()) -> list[sqlite3.Row]:
        return self._baglanti.execute(sql, parametreler).fetchall()

    # -------------------------------------------------------- teslim onayı
    def teslim_bekleyenler(self, token: str) -> list[TeslimBekleyen]:
        """Yoldaki dağıtımlar ve kalemleri (teslim onayı bekleyen)."""
        self._yetki(token, MODUL_DAGITIM)
        sonuc = []
        for d in self._sorgu(
                """SELECT g.id, d.ad AS depo, n.ad AS nokta, g.arac_plaka,
                          (SELECT MIN(h.tarih) FROM stok_hareketi h WHERE h.dagitim_id = g.id AND h.degisim < 0) AS yola_cikis
                   FROM dagitim g JOIN depo d ON d.id = g.depo_id JOIN ihtiyac_noktasi n ON n.id = g.ihtiyac_noktasi_id
                   WHERE g.durum = ? ORDER BY g.id""", (DagitimDurumu.YOLDA.value,)):
            sonuc.append(TeslimBekleyen(d["id"], d["depo"], d["nokta"], d["yola_cikis"], d["arac_plaka"] or "",
                                        tuple(self._kalemler(d["id"]))))
        return sonuc

    def _kalemler(self, dagitim_id: int) -> list[TeslimKalemGirdisi]:
        return [TeslimKalemGirdisi(r["id"], r["malzeme"], r["birim"], r["miktar"]) for r in self._sorgu(
            """SELECT dk.id, m.ad AS malzeme, m.birim, dk.miktar FROM dagitim_kalemi dk
               JOIN malzeme m ON m.id = dk.malzeme_id WHERE dk.dagitim_id = ? ORDER BY dk.id""", (dagitim_id,))]

    def teslim_formu(self, token: str, dagitim_id: int) -> TeslimBekleyen:
        """Yoldaki tek bir dağıtımın teslim onayı formu (kalemler ve gönderilen miktarlar)."""
        bekleyen = next((b for b in self.teslim_bekleyenler(token) if b.dagitim_id == dagitim_id), None)
        if bekleyen is None:
            raise DogrulamaHatasi("Bu dağıtım teslim onayı bekleyenler arasında değil (yalnızca 'Yolda' dağıtım).")
        return bekleyen

    def teslim_onayla(self, token: str, dagitim_id: int, teslim_alan: str,
                      kalemler: dict[int, tuple[Sayi, Sayi]], aciklama: str = "",
                      teslim_tarihi: Optional[datetime] = None) -> TeslimOzeti:
        """Teslim onayı (T1-T6). kalemler: {dagitim_kalemi_id: (sağlam teslim, hasarlı)}."""
        kullanici = self._yetki(token, MODUL_DAGITIM)                                   # T6
        dagitim = DagitimRepository(self._baglanti).getir(dagitim_id)
        if dagitim is None:
            raise DogrulamaHatasi("Dağıtım bulunamadı.")
        if dagitim.durum is not DagitimDurumu.YOLDA:                                      # T1
            neden = {DagitimDurumu.PLANLANDI: "önce yola çıkarılmalı",
                     DagitimDurumu.TESLIM_EDILDI: "zaten teslim edilmiş; onay değiştirilemez",
                     DagitimDurumu.IPTAL: "iptal edilmiş"}[dagitim.durum]
            raise DogrulamaHatasi(f"Dağıtım #{dagitim_id} '{dagitim.durum.value}': {neden}.")
        teslim_alan = " ".join((teslim_alan or "").split())
        if len(teslim_alan) < 3 or len(teslim_alan) > 80:                                  # T2
            raise DogrulamaHatasi("Teslim alan görev/birim adı 3-80 karakter olmalı (ör. 'Kriz masası sorumlusu').")

        hatalar, satirlar = [], []
        beklenen = {k.dagitim_kalemi_id: k for k in self._kalemler(dagitim_id)}
        yabanci = sorted(set(kalemler) - set(beklenen))
        eksik_kalem = sorted(set(beklenen) - set(kalemler))
        if yabanci:
            hatalar.append(f"Bu dağıtıma ait olmayan kalem: {', '.join(map(str, yabanci))}.")
        if eksik_kalem:
            hatalar.append("Her kalem için teslim miktarı girilmeli: "
                           + ", ".join(beklenen[k].malzeme for k in eksik_kalem) + ".")
        for kid, k in beklenen.items():                                                    # T3
            if kid not in kalemler:
                continue
            saglam, hasarli = (self._sayi(v, f"{k.malzeme} {ad}", hatalar)
                               for v, ad in zip(kalemler[kid], ("sağlam miktarı", "hasarlı miktarı")))
            if saglam is None or hasarli is None:
                continue
            if k.birim in TAMSAYI_BIRIMLER and (saglam != math.floor(saglam) or hasarli != math.floor(hasarli)):
                hatalar.append(f"{k.malzeme}: '{k.birim}' biriminde miktar tam sayı olmalı.")
            if saglam + hasarli > k.gonderilen + 1e-9:
                hatalar.append(f"{k.malzeme}: sağlam + hasarlı ({saglam + hasarli:g}) gönderilen "
                               f"{k.gonderilen:g} {k.birim} miktarını aşamaz.")
            satirlar.append((k, saglam, hasarli))
        if hatalar:
            raise DogrulamaHatasi("\n".join(hatalar))

        toplam_saglam = sum(s for _, s, _ in satirlar)
        toplam_hasarli = sum(h for _, _, h in satirlar)
        toplam_gonderilen = sum(k.gonderilen for k, _, _ in satirlar)
        sonuc = HASARLI if toplam_hasarli > 0 else (EKSIK if toplam_saglam < toplam_gonderilen - 1e-9 else TAM)
        aciklama = (aciklama or "").strip()
        if sonuc != TAM and len(aciklama) < 5:                                             # T4
            raise DogrulamaHatasi(f"Teslim '{sonuc}': ne olduğunu açıklayın (en az 5 karakter; ör. "
                                  "'2 koli yolda ıslandı').")

        simdi = self._saat()
        tarih = (teslim_tarihi or simdi).replace(microsecond=0)
        if tarih > simdi + GELECEK_TOLERANSI:                                              # T5
            raise DogrulamaHatasi("Teslim zamanı gelecekte olamaz.")
        yola_cikis = self._sorgu("SELECT MIN(tarih) AS t FROM stok_hareketi WHERE dagitim_id = ? AND degisim < 0",
                                 (dagitim_id,))[0]["t"]
        if yola_cikis and tarih < datetime.fromisoformat(yola_cikis):
            raise DogrulamaHatasi(f"Teslim zamanı yola çıkıştan ({yola_cikis.replace('T', ' ')[:16]}) önce olamaz.")

        with islem(self._baglanti):
            onay_id = self._baglanti.execute(
                """INSERT INTO teslim_onayi (dagitim_id, teslim_alan, teslim_tarihi, sonuc, aciklama, onaylayan_id,
                   kayit_tarihi) VALUES (?, ?, ?, ?, ?, ?, ?)""",
                (dagitim_id, teslim_alan, tarih.isoformat(), sonuc, aciklama, kullanici.id, simdi.isoformat())).lastrowid
            for k, saglam, hasarli in satirlar:
                self._baglanti.execute(
                    """INSERT INTO teslim_kalemi (teslim_onayi_id, dagitim_kalemi_id, gonderilen, teslim_edilen, hasarli)
                       VALUES (?, ?, ?, ?, ?)""", (onay_id, k.dagitim_kalemi_id, k.gonderilen, saglam, hasarli))
            self._eslestirme.teslimi_isle(dagitim, tarih)          # durum + talep durumları (E8)
        return self.teslim_onayi(token, dagitim_id)

    @staticmethod
    def _sayi(deger: Sayi, ad: str, hatalar: list[str]) -> Optional[float]:
        try:
            sayi = float(str(deger).strip().replace(",", ".")) if str(deger).strip() else 0.0
        except ValueError:
            hatalar.append(f"{ad} sayı değil: '{deger}'.")
            return None
        if sayi < 0 or math.isnan(sayi) or math.isinf(sayi):
            hatalar.append(f"{ad} eksi ya da geçersiz olamaz.")
            return None
        return round(sayi, 3)

    def teslim_onayi(self, token: str, dagitim_id: int) -> Optional[TeslimOzeti]:
        """Bir dağıtımın teslim onayı özeti; onay yoksa None."""
        self._yetki(token)
        r = self._sorgu(
            """SELECT o.dagitim_id, n.ad AS nokta, o.teslim_alan, o.teslim_tarihi, o.sonuc, o.aciklama,
                      COALESCE(k.kullanici_adi, 'sistem') AS onaylayan,
                      SUM(tk.gonderilen) AS gonderilen, SUM(tk.teslim_edilen) AS teslim_edilen, SUM(tk.hasarli) AS hasarli
               FROM teslim_onayi o JOIN dagitim g ON g.id = o.dagitim_id
               JOIN ihtiyac_noktasi n ON n.id = g.ihtiyac_noktasi_id
               LEFT JOIN kullanici k ON k.id = o.onaylayan_id
               JOIN teslim_kalemi tk ON tk.teslim_onayi_id = o.id
               WHERE o.dagitim_id = ? GROUP BY o.id""", (dagitim_id,))
        if not r:
            return None
        r = r[0]
        return TeslimOzeti(r["dagitim_id"], r["nokta"], r["teslim_alan"], r["teslim_tarihi"], r["sonuc"], r["aciklama"],
                           r["onaylayan"], r["gonderilen"], r["teslim_edilen"], r["hasarli"])

    def teslim_edilenler(self, token: str, limit: int = 100) -> list[TeslimOzeti]:
        """Son teslim onayları (sonuç, sağlam/hasarlı/kayıp miktar)."""
        self._yetki(token)
        idler = [r["dagitim_id"] for r in self._sorgu(
            "SELECT dagitim_id FROM teslim_onayi ORDER BY teslim_tarihi DESC, id DESC LIMIT ?", (limit,))]
        return [self.teslim_onayi(token, i) for i in idler]

    # ------------------------------------------------------- şeffaf görünüm
    def bagislar(self, token: str) -> list[sqlite3.Row]:
        """Bağış listesi (takip kodu için). Depo görevlisi yalnızca kendi deposunu görür."""
        kullanici = self._yetki(token)
        depo = self._depo_filtresi(kullanici)
        return self._sorgu(
            """SELECT b.id, b.tarih, bc.ad AS bagisci, d.ad AS depo, b.depo_id,
                      (SELECT COUNT(*) FROM bagis_kalemi k WHERE k.bagis_id = b.id) AS kalem_sayisi
               FROM bagis b JOIN bagisci bc ON bc.id = b.bagisci_id JOIN depo d ON d.id = b.depo_id
               WHERE (? IS NULL OR b.depo_id = ?) ORDER BY b.tarih DESC, b.id DESC""", (depo, depo))

    def bagis_izi(self, token: str, bagis: int | str) -> BagisIzi:
        """Bağış numarası ya da takip kodu (BG-00012) -> kalemlerin tahmini (FIFO) dağılımı."""
        kullanici = self._yetki(token)
        if not isinstance(bagis, int) and not (bagis or "").strip():
            raise DogrulamaHatasi("Takip kodu yazın (ör. BG-00001) ya da soldaki listeden bir bağış seçin.")
        bagis_id = bagis if isinstance(bagis, int) else koddan_bagis_id(bagis)
        b = self._sorgu("""SELECT b.id, b.tarih, b.depo_id, bc.ad AS bagisci, d.ad AS depo FROM bagis b
                           JOIN bagisci bc ON bc.id = b.bagisci_id JOIN depo d ON d.id = b.depo_id WHERE b.id = ?""",
                        (bagis_id,)) if bagis_id else []
        if not b:
            raise DogrulamaHatasi(f"'{bagis}' takip koduyla bağış bulunamadı.")
        b = b[0]
        depo = self._depo_filtresi(kullanici)
        if depo is not None and b["depo_id"] != depo:                                     # sahiplik
            raise YetkisizErisim("Yalnızca kendi deponuza gelen bağışları izleyebilirsiniz.")

        dagitim_bilgisi = {r["id"]: r for r in self._sorgu(
            """SELECT g.id, g.durum, n.ad AS nokta, o.sonuc FROM dagitim g
               JOIN ihtiyac_noktasi n ON n.id = g.ihtiyac_noktasi_id
               LEFT JOIN teslim_onayi o ON o.dagitim_id = g.id""")}
        saglam_orani = {(r["dagitim_id"], r["malzeme_id"]): r["oran"] for r in self._sorgu(
            """SELECT dk.dagitim_id, dk.malzeme_id,
                      SUM(tk.teslim_edilen) / NULLIF(SUM(tk.gonderilen), 0) AS oran
               FROM teslim_kalemi tk JOIN dagitim_kalemi dk ON dk.id = tk.dagitim_kalemi_id
               GROUP BY dk.dagitim_id, dk.malzeme_id""")}
        kalem_izleri = []
        for k in self._sorgu("""SELECT k.malzeme_id, m.ad AS malzeme, m.birim, k.miktar FROM bagis_kalemi k
                                JOIN malzeme m ON m.id = k.malzeme_id WHERE k.bagis_id = ? ORDER BY k.id""", (b["id"],)):
            hareketler = self._sorgu("""SELECT * FROM stok_hareketi WHERE depo_id = ? AND malzeme_id = ?
                                        ORDER BY tarih, id""", (b["depo_id"], k["malzeme_id"]))
            dagilim = fifo_dagilimi(hareketler)
            satirlar: list[IzSatiri] = []
            for giris in (h for h in hareketler if h["bagis_id"] == b["id"] and h["degisim"] > 0):
                for miktar, cikis in dagilim.get(giris["id"], []):
                    if cikis is None:
                        satirlar.append(IzSatiri("depoda", miktar, aciklama=f"{b['depo']} deposunda"))
                    elif cikis["dagitim_id"] and cikis["dagitim_id"] in dagitim_bilgisi:
                        d = dagitim_bilgisi[cikis["dagitim_id"]]
                        oran = saglam_orani.get((d["id"], k["malzeme_id"]))
                        satirlar.append(IzSatiri("dagitim", miktar, d["id"], d["nokta"], d["durum"], d["sonuc"] or "",
                                                 cikis["tarih"], f"Dağıtım #{d['id']}",
                                                 None if oran is None else round(miktar * oran, 3)))
                    else:
                        satirlar.append(IzSatiri("diger_cikis", miktar, tarih=cikis["tarih"],
                                                 aciklama=cikis["aciklama"] or cikis["tur"]))
            kalem_izleri.append(KalemIzi(k["malzeme"], k["birim"], k["miktar"], tuple(self._birlestir(satirlar))))
        uyari = "" if any(k.dagilim for k in kalem_izleri) else (
            "Bu bağışın stoğa giriş hareketi kayıtlı değil: bağış, takip kaydı başlamadan önce (stoğun 'Açılış' "
            "devriyle girildiği dönemde) oluşturulmuş eski bir kayıt. Kalemleri görünür ama nereye gittiği "
            "izlenemez. Bağış Girişi'nden girilen her yeni bağış izlenir.")
        return BagisIzi(b["id"], takip_kodu(b["id"]), b["bagisci"], b["depo"], b["tarih"], tuple(kalem_izleri),
                        uyari=uyari)

    @staticmethod
    def _birlestir(satirlar: list[IzSatiri]) -> list[IzSatiri]:
        """Aynı dağıtıma / depoya giden parçaları tek satırda topla."""
        toplam: dict[tuple, IzSatiri] = {}
        for s in satirlar:
            anahtar = (s.tur, s.dagitim_id, s.aciklama if s.tur == "diger_cikis" else "")
            if anahtar in toplam:
                eski = toplam[anahtar]
                saglam = None if eski.saglam is None and s.saglam is None else                     round((eski.saglam or 0) + (s.saglam or 0), 3)
                toplam[anahtar] = IzSatiri(eski.tur, round(eski.miktar + s.miktar, 3), eski.dagitim_id, eski.nokta,
                                           eski.durum, eski.teslim_sonucu, eski.tarih, eski.aciklama, saglam)
            else:
                toplam[anahtar] = s
        return sorted(toplam.values(), key=lambda s: ({"dagitim": 0, "diger_cikis": 1, "depoda": 2}[s.tur], s.tarih))

    def seffaflik_ozeti(self, token: str) -> list[SeffaflikSatiri]:
        """Malzeme bazında bağıştan teslime özet. Depo görevlisi kendi deposunu görür."""
        kullanici = self._yetki(token)
        depo = self._depo_filtresi(kullanici)
        satirlar = self._sorgu(
            """
            SELECT m.id, m.ad, m.birim,
              COALESCE((SELECT SUM(h.degisim) FROM stok_hareketi h
                        WHERE h.malzeme_id = m.id AND h.bagis_id IS NOT NULL AND (? IS NULL OR h.depo_id = ?)), 0) AS giren,
              COALESCE((SELECT SUM(dk.miktar) FROM dagitim_kalemi dk JOIN dagitim g ON g.id = dk.dagitim_id
                        WHERE dk.malzeme_id = m.id AND g.durum IN ('Yolda', 'Teslim edildi')
                          AND (? IS NULL OR g.depo_id = ?)), 0) AS cikan,
              COALESCE((SELECT SUM(tk.teslim_edilen) FROM teslim_kalemi tk JOIN dagitim_kalemi dk ON dk.id = tk.dagitim_kalemi_id
                        JOIN dagitim g ON g.id = dk.dagitim_id
                        WHERE dk.malzeme_id = m.id AND (? IS NULL OR g.depo_id = ?)), 0) AS teslim,
              COALESCE((SELECT SUM(tk.gonderilen - tk.teslim_edilen) FROM teslim_kalemi tk
                        JOIN dagitim_kalemi dk ON dk.id = tk.dagitim_kalemi_id JOIN dagitim g ON g.id = dk.dagitim_id
                        WHERE dk.malzeme_id = m.id AND (? IS NULL OR g.depo_id = ?)), 0) AS kayip,
              COALESCE((SELECT SUM(s.miktar) FROM stok s WHERE s.malzeme_id = m.id AND (? IS NULL OR s.depo_id = ?)), 0) AS depoda
            FROM malzeme m ORDER BY m.ad
            """, (depo, depo) * 5)
        acik = defaultdict(float)
        for t in self._eslestirme.talepler(token, sadece_acik=True) if kullanici.rol is not Rol.DEPO else []:
            acik[t.malzeme_id] += t.kalan
        return [SeffaflikSatiri(r["ad"], r["birim"], round(r["giren"], 3), round(r["cikan"], 3), round(r["teslim"], 3),
                                round(r["kayip"], 3), round(r["depoda"], 3), round(acik.get(r["id"], 0), 3))
                for r in satirlar if r["giren"] or r["cikan"] or r["depoda"] or acik.get(r["id"])]


# ================================================== ortak: depoda kalan bağışlar
def depoda_kalan_bagis_kalemleri(baglanti: sqlite3.Connection, depo_id: Optional[int] = None,
                                 sadece_skt: bool = True) -> list[dict]:
    """Hafta 12 (rapor/bildirim): her bağış kaleminden FIFO kabulüyle hâlâ depoda kalan miktar.

    Son kullanma tarihi (SKT) yaklaşan bağışın gerçekten rafta durup durmadığını söyler:
    tamamı dağıtılmış bir partinin SKT'si israf riski değildir.
    Döner: [{bagis_id, depo_id, depo, malzeme_id, malzeme, birim, skt, miktar, depoda}]
    """
    kalemler = baglanti.execute(
        """SELECT k.bagis_id, b.depo_id, d.ad AS depo, k.malzeme_id, m.ad AS malzeme, m.birim,
                  k.son_kullanma_tarihi AS skt, k.miktar
           FROM bagis_kalemi k JOIN bagis b ON b.id = k.bagis_id JOIN depo d ON d.id = b.depo_id
           JOIN malzeme m ON m.id = k.malzeme_id
           WHERE (? IS NULL OR b.depo_id = ?) AND (? = 0 OR k.son_kullanma_tarihi IS NOT NULL)""",
        (depo_id, depo_id, 1 if sadece_skt else 0)).fetchall()
    kalan_cache: dict[tuple[int, int], dict[int, float]] = {}
    sonuc = []
    for k in kalemler:
        anahtar = (k["depo_id"], k["malzeme_id"])
        if anahtar not in kalan_cache:
            hareketler = baglanti.execute("SELECT * FROM stok_hareketi WHERE depo_id = ? AND malzeme_id = ? "
                                          "ORDER BY tarih, id", anahtar).fetchall()
            dagilim = fifo_dagilimi(hareketler)
            kalan_cache[anahtar] = {}
            for h in hareketler:
                if h["bagis_id"] and h["degisim"] > 0:
                    kalan = sum(m for m, cikis in dagilim.get(h["id"], []) if cikis is None)
                    kalan_cache[anahtar][h["bagis_id"]] = kalan_cache[anahtar].get(h["bagis_id"], 0) + kalan
        sonuc.append({**dict(k), "depoda": round(kalan_cache[anahtar].get(k["bagis_id"], 0), 3)})
    return sonuc
