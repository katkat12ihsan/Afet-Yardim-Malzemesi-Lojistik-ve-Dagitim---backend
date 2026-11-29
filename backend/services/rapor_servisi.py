"""İş katmanı - Şeffaflık Raporu: dağıtım istatistikleri ve israf göstergeleri (Hafta 12).

Metrikler (toplulaştırma kararları bilinçli; ayrıntı docs/Rapor-ve-Bildirim.md):

  * KARŞILANAN İHTİYAÇ ORANI  Bir talebin karşılanma yüzdesi = sağlam TESLİM EDİLEN / talep miktarı
    (en fazla %100). Yolda ve planlı miktar ayrı gösterilir; henüz ulaşmamış malzeme
    "karşılanmış" sayılmaz. Genel oran talepler üzerinden ORTALAMADIR (her talep eşit ağırlık):
    adet, koli, paket aynı toplamda birleştirilemez. Malzeme bazında oran ise aynı birimde
    olduğu için toplamlardan hesaplanır (Σ teslim / Σ talep).
  * TESLİM SÜRESİ  Yola çıkıştan (ilk çıkış hareketi) teslim onayına kadar saat; ortalama ve medyan.
  * TAM TESLİM ORANI  "Tam" sonuçlu teslim onayı / bütün teslim onayları (adet tabanlı, birim karışmaz).
  * İSRAF GÖSTERGELERİ  (1) Son kullanma tarihi SKT_UYARI_GUN içinde olan ya da geçmiş bağış
    partilerinin DEPODA KALAN kısmı (FIFO; tamamı dağıtılmış parti risk değildir).
    (2) Açık talebi olmayan malzemenin depodaki uygun stoğu (atıl stok).
    (3) Hasarlı/kayıp teslim (Hafta 11 şeffaflık özetinden).
  Eksik veri: talebi olmayan malzeme oran hesabına girmez (bölme sıfır yerine "-"); SKT'si girilmemiş
  bağış SKT riskine giremez ve raporda "SKT girilmemiş kalem" sayısı olarak gösterilir.

Dışa aktarma: CSV (UTF-8 BOM, noktalı virgül ayraç; Türkçe Excel doğrudan açar).
Yetki: "rapor" modülü (Yönetici, Kurum).
"""

import csv
import sqlite3
import statistics
from dataclasses import asdict, dataclass
from datetime import date
from pathlib import Path
from typing import Callable, Optional

from backend.models import TalepDurumu

from .eslestirme_servisi import EslestirmeServisi
from .hatalar import DogrulamaHatasi
from .kimlik_servisi import KimlikServisi
from .takip_servisi import TakipServisi, depoda_kalan_bagis_kalemleri, takip_kodu

MODUL_RAPOR = "rapor"
SKT_UYARI_GUN = 60


def yuzde(pay: float, payda: float) -> Optional[float]:
    return None if payda <= 0 else round(min(pay / payda, 1.0) * 100, 1)


@dataclass(frozen=True)
class RaporOzeti:
    talep_sayisi: int                    # iptal hariç
    tam_karsilanan: int                  # sağlam teslim >= talep
    kismen: int                          # 0 < teslim < talep
    hic_ulasmayan: int                   # teslim 0 (yolda/planlı olabilir)
    ortalama_karsilanma: Optional[float] # talep bazında ortalama %
    yolda_planli_talep: int              # henüz ulaşmamış ama yola çıkmış/planlanmış miktarı olan talep sayısı
    dagitim: dict                        # durum -> sayı
    teslim_suresi_ort_saat: Optional[float]
    teslim_suresi_medyan_saat: Optional[float]
    teslim_sayisi: int
    tam_teslim_orani: Optional[float]
    skt_riskli_kalem: int
    skt_girilmemis_kalem: int


@dataclass(frozen=True)
class MalzemeSatiri:
    malzeme: str
    birim: str
    talep: float
    teslim_edilen: float
    yolda_planli: float
    kalan: float

    @property
    def karsilanma(self) -> Optional[float]:
        return yuzde(self.teslim_edilen, self.talep)


@dataclass(frozen=True)
class NoktaSatiri:
    nokta: str
    oncelik: int
    talep_sayisi: int
    tam_karsilanan: int
    ortalama_karsilanma: Optional[float]
    son_teslim: Optional[str]


@dataclass(frozen=True)
class SktSatiri:
    kod: str
    malzeme: str
    birim: str
    depo: str
    skt: str
    kalan_gun: int
    depoda: float
    acik_talep: float                    # aynı malzemenin açık talebi (varsa önce bu parti gönderilmeli)

    @property
    def durum(self) -> str:
        return "Süresi geçmiş" if self.kalan_gun < 0 else "Yaklaşıyor"


@dataclass(frozen=True)
class AtilStokSatiri:
    malzeme: str
    birim: str
    uygun_stok: float


class RaporServisi:
    def __init__(self, baglanti: sqlite3.Connection, kimlik: KimlikServisi, eslestirme: EslestirmeServisi,
                 takip: Optional[TakipServisi] = None,
                 bugun: Callable[[], date] = date.today) -> None:
        self._baglanti = baglanti
        self._kimlik = kimlik
        self._eslestirme = eslestirme
        self._takip = takip or TakipServisi(baglanti, kimlik, eslestirme)
        self._bugun = bugun

    def _yetki(self, token: str) -> None:
        self._kimlik.modul_erisimi(token, MODUL_RAPOR)

    def _talep_teslimleri(self) -> list[sqlite3.Row]:
        """Her talep (iptal hariç): miktar, sağlam teslim edilen, yolda/planlı miktar."""
        return self._baglanti.execute(
            """
            SELECT t.id, t.miktar, t.ihtiyac_noktasi_id, n.ad AS nokta, n.oncelik, t.malzeme_id, m.ad AS malzeme, m.birim,
              COALESCE((SELECT SUM(tk.teslim_edilen) FROM dagitim_kalemi dk
                        JOIN teslim_kalemi tk ON tk.dagitim_kalemi_id = dk.id
                        WHERE dk.ihtiyac_talebi_id = t.id), 0) AS teslim,
              COALESCE((SELECT SUM(dk.miktar) FROM dagitim_kalemi dk JOIN dagitim g ON g.id = dk.dagitim_id
                        WHERE dk.ihtiyac_talebi_id = t.id AND g.durum IN ('Planlandı', 'Yolda')), 0) AS yolda
            FROM ihtiyac_talebi t JOIN ihtiyac_noktasi n ON n.id = t.ihtiyac_noktasi_id
            JOIN malzeme m ON m.id = t.malzeme_id
            WHERE t.durum <> ?""", (TalepDurumu.IPTAL.value,)).fetchall()

    # ------------------------------------------------------------------ özet
    def ozet(self, token: str) -> RaporOzeti:
        """Rapor özeti: talep bazında ortalama karşılanma, tam/kısmen/ulaşmadı, teslim süresi, tam teslim oranı, SKT riski."""
        self._yetki(token)
        talepler = self._talep_teslimleri()
        oranlar = [min(t["teslim"] / t["miktar"], 1.0) for t in talepler if t["miktar"] > 0]
        tam = sum(1 for t in talepler if t["teslim"] >= t["miktar"] - 1e-9)
        hic = sum(1 for t in talepler if t["teslim"] <= 0)
        dagitim = {r["durum"]: r["sayi"] for r in self._baglanti.execute(
            "SELECT durum, COUNT(*) AS sayi FROM dagitim GROUP BY durum")}
        sureler = [r["saat"] for r in self._baglanti.execute(
            """SELECT (julianday(o.teslim_tarihi) - julianday(MIN(h.tarih))) * 24 AS saat
               FROM teslim_onayi o JOIN stok_hareketi h ON h.dagitim_id = o.dagitim_id AND h.degisim < 0
               GROUP BY o.id""") if r["saat"] is not None and r["saat"] >= 0]
        onaylar = self._baglanti.execute("SELECT sonuc, COUNT(*) AS sayi FROM teslim_onayi GROUP BY sonuc").fetchall()
        onay_toplam = sum(r["sayi"] for r in onaylar)
        skt = self._skt_kalemleri()
        girilmemis = self._baglanti.execute(
            """SELECT COUNT(*) FROM bagis_kalemi k JOIN malzeme m ON m.id = k.malzeme_id
               JOIN kategori c ON c.id = m.kategori_id
               WHERE k.son_kullanma_tarihi IS NULL AND c.ad IN ('Gıda', 'Sağlık')""").fetchone()[0]
        return RaporOzeti(
            len(talepler), tam, len(talepler) - tam - hic, hic,
            round(statistics.mean(oranlar) * 100, 1) if oranlar else None,
            sum(1 for t in talepler if t["yolda"] > 0 and t["teslim"] < t["miktar"]),
            dagitim,
            round(statistics.mean(sureler), 1) if sureler else None,
            round(statistics.median(sureler), 1) if sureler else None,
            onay_toplam, yuzde(sum(r["sayi"] for r in onaylar if r["sonuc"] == "Tam"), onay_toplam),
            len(skt), girilmemis)

    # ------------------------------------------------------------ dökümler
    def malzeme_bazinda(self, token: str) -> list[MalzemeSatiri]:
        """Malzeme bazında karşılanma: Σ sağlam teslim / Σ talep (aynı birim)."""
        self._yetki(token)
        toplam: dict[tuple, list[float]] = {}
        for t in self._talep_teslimleri():
            a = toplam.setdefault((t["malzeme"], t["birim"]), [0.0, 0.0, 0.0])
            a[0] += t["miktar"]
            a[1] += min(t["teslim"], t["miktar"])
            a[2] += t["yolda"]
        return sorted((MalzemeSatiri(m, b, round(x[0], 3), round(x[1], 3), round(x[2], 3),
                                     round(max(x[0] - x[1] - x[2], 0), 3)) for (m, b), x in toplam.items()),
                      key=lambda s: (s.karsilanma if s.karsilanma is not None else -1, s.malzeme))

    def nokta_bazinda(self, token: str) -> list[NoktaSatiri]:
        """İhtiyaç noktası bazında talep sayısı, tam karşılanan, ortalama karşılanma, son teslim."""
        self._yetki(token)
        gruplar: dict[int, list] = {}
        for t in self._talep_teslimleri():
            gruplar.setdefault(t["ihtiyac_noktasi_id"], []).append(t)
        sonuc = []
        for nokta_id, liste in gruplar.items():
            son = self._baglanti.execute(
                "SELECT MAX(o.teslim_tarihi) FROM teslim_onayi o JOIN dagitim g ON g.id = o.dagitim_id "
                "WHERE g.ihtiyac_noktasi_id = ?", (nokta_id,)).fetchone()[0]
            oranlar = [min(t["teslim"] / t["miktar"], 1.0) for t in liste if t["miktar"] > 0]
            sonuc.append(NoktaSatiri(liste[0]["nokta"], liste[0]["oncelik"], len(liste),
                                     sum(1 for t in liste if t["teslim"] >= t["miktar"] - 1e-9),
                                     round(statistics.mean(oranlar) * 100, 1) if oranlar else None, son))
        return sorted(sonuc, key=lambda s: (-s.oncelik, s.nokta))

    # --------------------------------------------------------------- israf
    def _skt_kalemleri(self) -> list[SktSatiri]:
        bugun = self._bugun()
        acik: dict[int, float] = {}
        for t in self._eslestirme_acik_talepler():
            acik[t["malzeme_id"]] = acik.get(t["malzeme_id"], 0) + t["kalan"]
        sonuc = []
        for k in depoda_kalan_bagis_kalemleri(self._baglanti):
            if k["depoda"] <= 0:
                continue
            kalan_gun = (date.fromisoformat(k["skt"][:10]) - bugun).days
            if kalan_gun <= SKT_UYARI_GUN:
                sonuc.append(SktSatiri(takip_kodu(k["bagis_id"]), k["malzeme"], k["birim"], k["depo"], k["skt"][:10],
                                       kalan_gun, k["depoda"], round(acik.get(k["malzeme_id"], 0), 3)))
        return sorted(sonuc, key=lambda s: s.kalan_gun)

    def _eslestirme_acik_talepler(self) -> list[dict]:
        return [{"malzeme_id": t["malzeme_id"], "kalan": max(t["miktar"] - t["teslim"] - t["yolda"], 0)}
                for t in self._talep_teslimleri()]

    def skt_riski(self, token: str) -> list[SktSatiri]:
        """Son kullanma tarihi 60 gün içinde ya da geçmiş, depoda kalan partiler ve aynı malzemenin açık talebi."""
        self._yetki(token)
        return self._skt_kalemleri()

    def atil_stok(self, token: str) -> list[AtilStokSatiri]:
        """Açık talebi olmayan malzemenin depolardaki uygun stoğu."""
        self._yetki(token)
        return [AtilStokSatiri(s.malzeme, s.birim, s.uygun_stok)
                for s in self._eslestirme.stok_talep_dengesi(token) if s.acik_talep == 0 and s.uygun_stok > 0]

    def kayip_hasar(self, token: str) -> list:
        """Hasarlı ya da kayıp miktarı olan malzemeler (şeffaflık özetinden)."""
        self._yetki(token)
        return [s for s in self._takip.seffaflik_ozeti(token) if s.hasarli_kayip > 0]

    # --------------------------------------------------------- dışa aktarma
    def csv_disari_aktar(self, token: str, tur: str, yol: str | Path) -> int:
        """Bir raporu CSV'ye yazar. Döner: satır sayısı. tur: malzeme | nokta | skt | atil."""
        uretici = {"malzeme": self.malzeme_bazinda, "nokta": self.nokta_bazinda,
                   "skt": self.skt_riski, "atil": self.atil_stok}.get(tur)
        if uretici is None:
            raise DogrulamaHatasi(f"Bilinmeyen rapor türü: {tur}")
        satirlar = uretici(token)
        ek = {"malzeme": ["karsilanma_yuzde"], "skt": ["durum"]}.get(tur, [])
        yol = Path(yol)
        with yol.open("w", newline="", encoding="utf-8-sig") as f:
            yazici = csv.writer(f, delimiter=";")
            if not satirlar:
                yazici.writerow(["kayıt yok"])
                return 0
            alanlar = list(asdict(satirlar[0]))
            yazici.writerow(alanlar + ek)
            for s in satirlar:
                degerler = [str(v).replace(".", ",") if isinstance(v, float) else ("" if v is None else v)
                            for v in asdict(s).values()]
                if tur == "malzeme":
                    degerler.append("" if s.karsilanma is None else str(s.karsilanma).replace(".", ","))
                elif tur == "skt":
                    degerler.append(s.durum)
                yazici.writerow(degerler)
        return len(satirlar)
