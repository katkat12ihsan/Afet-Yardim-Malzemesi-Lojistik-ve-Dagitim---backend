"""İş katmanı - Yapay Zekâ Önerisi: dağıtım önceliği ve rota önerisi (Hafta 10).

Akış (oneri_uret = girdi_hazirla -> yapay_zekaya_sor -> sonuclandir):

  1. ÖNCELİK VERİSİ (girdi_hazirla): her açık talep için noktanın öncelik seviyesi, nüfusu,
     malzeme ve kalan miktar, bekleme süresi, eşleştirme önerisi (hangi depo, ne kadar
     karşılanabilir, eksik) ve o depodan noktaya ROTA (km, süre; Hafta 9 rota servisi).
     Her talebe ayrıca KURAL TABANLI bir puan verilir (aşağıdaki formül).
  2. ÖNERİ ÜRETİMİ (yapay_zekaya_sor): talepler JSON olarak Claude'a gönderilir; istem
     (SISTEM_ISTEMI) ölçütleri ve kuralları anlatır, yanıt bir JSON şemasıyla sınırlanır.
     Bu adım veritabanına dokunmaz: arayüz onu ayrı bir iş parçacığında çalıştırabilir.
  3. DOĞRULAMA (cikti_dogrula): yapay zekâ çıktısı körlemesine kullanılmaz.
       D1 her talep_id girdide var (uydurma yok)      D2 her talep tam bir kez (eksik/çift yok)
       D3 sira 1..N, benzersiz ve ardışık              D4 puan 0-100 tam sayı
       D5 gerekçe boş değil, en fazla 300 karakter     D6 sıra ile puan tutarlı (üstteki puan >= alttaki)
     Bunlardan biri bozuksa öneri REDDEDİLİR, kural tabanlı sıra kullanılır ve nedeni gösterilir.
     Ayrıca uyarılar (reddetmez): Kritik bir talep Düşük bir talebin altında; stoğu olmayan talep
     ilk sıraya konmuş; yapay zekâ sırası kural sırasından çok farklı.
  4. ROTA İLE BİRLEŞTİRME: sonuçtaki her satır öneri deposunu ve o depodan noktaya yol
     km/süresini taşır; "Dağıtımı Planla" seçili talep için eşleştirme önerisini planlar
     (karar ve onay her zaman insanda).
  5. ŞEFFAFLIK: her istek `yapay_zeka_kaydi` tablosuna yazılır (girdi, ham çıktı, durum, neden).

Kural tabanlı puan (0-100) - yapay zekâ yokken de, yapay zekâyla karşılaştırma için de:
    öncelik    Kritik 40 · Yüksek 30 · Orta 20 · Düşük 10
    nüfus      nüfus / 50, en fazla 20          (1000 kişi = 20)
    bekleme    gün x 2, en fazla 20             (10 gün = 20)
    karşılanabilirlik  karşılanabilir / kalan x 10  (stok yoksa 0)
    yol        - süre_dk / 12, en fazla -10     (2 saatlik yol = -10)
"""

import json
import logging
import sqlite3
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Callable, Optional

from backend import config
from backend.data.database import islem
from backend.data.repositories import IhtiyacNoktasiRepository, YapayZekaKaydiRepository
from backend.entegrasyon.yapay_zeka import ANAHTAR_YOK, ClaudeIstemcisi, LlmYaniti, YapayZekaHatasi
from backend.models import Dagitim, Kullanici

from .eslestirme_servisi import EslestirmeServisi
from .hatalar import DogrulamaHatasi
from .kimlik_servisi import KimlikServisi
from .rota_servisi import RotaServisi

MODUL_ONERI = "oneri"
ISTEM_SURUMU = "v1"
ONCELIK_ADI = {1: "Düşük", 2: "Orta", 3: "Yüksek", 4: "Kritik"}
ONCELIK_PUANI = {4: 40, 3: 30, 2: 20, 1: 10}
KAYNAK_AI, KAYNAK_KURAL = "yapay_zeka", "kural"
_log = logging.getLogger(__name__)

SISTEM_ISTEMI = """Sen bir afet lojistik koordinasyon asistanısın. Görevin, açık yardım taleplerini dağıtım \
önceliğine göre sıralamak ve her sıra için kısa bir gerekçe yazmak. Kararı insan koordinatör verir; \
sen gerekçeli bir öneri sunarsın.

Değerlendirme ölçütleri (önem sırasıyla):
1. Hayati risk: noktanın öncelik seviyesi (Kritik > Yüksek > Orta > Düşük) ve malzemenin türü. \
İçme suyu, bebek maması, ilk yardım, çadır, battaniye ve uyku tulumu gibi hayati ve barınma \
malzemeleri, giysi gibi diğer malzemelerden önce gelir.
2. Etkilenen kişi sayısı (nufus).
3. Bekleme süresi (bekleme_gun): uzun bekleyen talep öne çıkar.
4. Karşılanabilirlik: karsilanabilir 0 ise stok yoktur ve gönderim şimdi yapılamaz. Böyle bir \
talebi listede tut ama hayati değilse üst sıralara koyma ve gerekçede stok eksiğini belirt.
5. Rota: yol_sure_dk uzunsa aracın erken çıkması gerekir. Benzer durumdaki taleplerde süreyi \
gerekçede kullan; süre tek başına önceliği belirlemez.

Kurallar:
- Yalnızca verilen talepleri kullan. talep_id uydurma, hiçbirini atlama, hiçbirini iki kez yazma.
- sira 1'den başlar ve ardışıktır. puan 0 ile 100 arasında bir tam sayıdır ve sıra ile tutarlıdır: \
üst sıradaki talebin puanı alttakinden düşük olamaz.
- gerekce Türkçe, en fazla iki kısa cümle ve 250 karakteri geçmez. Yalnızca verideki bilgilere dayan; \
veri uydurma.
- kural_puani, sistemin kural tabanlı puanıdır. Ondan farklı sıralayabilirsin; fark büyükse nedenini \
gerekçede söyle.
- genel_degerlendirme: koordinatör için en fazla üç cümlelik özet (ör. stok eksikleri, ilk çıkması \
gereken araç).
Veride kişisel bilgi yoktur."""

CIKTI_SEMASI: dict[str, Any] = {
    "type": "object",
    "properties": {
        "siralama": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "talep_id": {"type": "integer"},
                    "sira": {"type": "integer"},
                    "puan": {"type": "integer"},
                    "gerekce": {"type": "string"},
                },
                "required": ["talep_id", "sira", "puan", "gerekce"],
                "additionalProperties": False,
            },
        },
        "genel_degerlendirme": {"type": "string"},
    },
    "required": ["siralama", "genel_degerlendirme"],
    "additionalProperties": False,
}


# ======================================================================== veri
@dataclass(frozen=True)
class TalepGirdisi:
    """Bir açık talebin öncelik verisi (modele gönderilen alanlar + planlama için iç alanlar)."""
    talep_id: int
    nokta_id: int
    nokta: str
    oncelik: int                                     # 1 Düşük .. 4 Kritik
    nufus: int
    malzeme: str
    birim: str
    kalan: float
    bekleme_gun: int
    karsilanabilir: float                            # eşleştirme önerisinin toplamı
    eksik: float
    depo_id: Optional[int]                           # önerinin ilk (en yakın) deposu
    depo: str
    yol_km: Optional[float]
    yol_sure_dk: Optional[float]
    rota_kaynagi: str
    kural_puani: int
    atamalar: tuple[tuple[int, float], ...] = field(default=(), repr=False)   # (depo_id, miktar)

    @property
    def oncelik_adi(self) -> str:
        return ONCELIK_ADI.get(self.oncelik, str(self.oncelik))

    def model_icin(self) -> dict[str, Any]:
        """Modele giden alanlar: yalnızca karar için gerekenler, kişisel veri yok."""
        return {
            "talep_id": self.talep_id, "nokta": self.nokta, "oncelik": self.oncelik_adi,
            "nufus": self.nufus, "malzeme": self.malzeme, "kalan": f"{self.kalan:g} {self.birim}",
            "bekleme_gun": self.bekleme_gun, "karsilanabilir": f"{self.karsilanabilir:g} {self.birim}",
            "eksik": f"{self.eksik:g} {self.birim}", "depo": self.depo or "stok yok",
            "yol_km": self.yol_km, "yol_sure_dk": self.yol_sure_dk,
            "rota_kaynagi": self.rota_kaynagi, "kural_puani": self.kural_puani,
        }


@dataclass(frozen=True)
class OncelikGirdisi:
    talepler: tuple[TalepGirdisi, ...]
    kullanici_id: int
    tarih: str

    def istem_metni(self) -> str:
        """Kullanıcı mesajı. Talepler id sırasıyla ve sabit anahtar sırasıyla: aynı veri = aynı istem."""
        veri = json.dumps([t.model_icin() for t in sorted(self.talepler, key=lambda t: t.talep_id)],
                          ensure_ascii=False, indent=1)
        return (f"Açık talepler ({len(self.talepler)} adet, JSON):\n<talepler>\n{veri}\n</talepler>\n"
                "Bu talepleri dağıtım önceliğine göre sırala.")


@dataclass(frozen=True)
class OncelikSatiri:
    sira: int
    talep: TalepGirdisi
    puan: int
    gerekce: str
    kural_sira: int

    @property
    def sira_farki(self) -> int:
        """Kural sırasına göre fark: + yukarı çıktı, - aşağı indi."""
        return self.kural_sira - self.sira


@dataclass(frozen=True)
class OncelikOnerisi:
    kaynak: str                                      # yapay_zeka | kural
    satirlar: tuple[OncelikSatiri, ...]
    genel_degerlendirme: str = ""
    uyarilar: tuple[str, ...] = ()
    neden: str = ""                                  # kural tabanlıya neden geçildi
    model: str = ""
    sure_ms: int = 0
    kayit_id: Optional[int] = None

    @property
    def yapay_zeka_mi(self) -> bool:
        return self.kaynak == KAYNAK_AI

    @property
    def kaynak_metni(self) -> str:
        if self.yapay_zeka_mi:
            return f"Yapay zekâ ({self.model}, {self.sure_ms / 1000:.1f} sn) — doğrulamadan geçti"
        return "Kural tabanlı öncelik" + (f" — {self.neden}" if self.neden else "")


class GecersizCikti(Exception):
    """Yapay zekâ yanıtı doğrulamadan geçmedi. `bulgular`: kural kural hatalar."""

    def __init__(self, bulgular: list[str]) -> None:
        self.bulgular = bulgular
        super().__init__("; ".join(bulgular))


# ================================================================= kural tabanlı
def kural_puani(oncelik: int, nufus: int, bekleme_gun: int, kalan: float, karsilanabilir: float,
                yol_sure_dk: Optional[float]) -> int:
    puan = ONCELIK_PUANI.get(oncelik, 10)
    puan += min(nufus / 50, 20)
    puan += min(max(bekleme_gun, 0) * 2, 20)
    puan += (min(karsilanabilir / kalan, 1) * 10) if kalan > 0 else 0
    puan -= min((yol_sure_dk or 0) / 12, 10)
    return int(round(max(0, min(puan, 100))))


def kural_sirasi(talepler: tuple[TalepGirdisi, ...]) -> list[TalepGirdisi]:
    """Puana göre büyükten küçüğe; eşitlikte uzun bekleyen, sonra küçük talep_id önce."""
    return sorted(talepler, key=lambda t: (-t.kural_puani, -t.bekleme_gun, t.talep_id))


def kural_gerekcesi(t: TalepGirdisi) -> str:
    parcalar = [f"{t.oncelik_adi} öncelik", f"{t.nufus} kişi", f"{t.bekleme_gun} gündür bekliyor"]
    if t.karsilanabilir <= 0:
        parcalar.append("stok yok")
    elif t.eksik > 0:
        parcalar.append(f"{t.eksik:g} {t.birim} eksik")
    if t.yol_sure_dk is not None:
        parcalar.append(f"yol {t.yol_km:g} km".replace(".", ","))
    return " · ".join(parcalar)


# ================================================================== doğrulama
def cikti_dogrula(girdi: OncelikGirdisi, veri: dict[str, Any]) -> tuple[list[dict[str, Any]], list[str]]:
    """Yapay zekâ çıktısını denetler. Döner: (sıraya göre satırlar, uyarılar). Bozuksa GecersizCikti."""
    bulgular: list[str] = []
    siralama = veri.get("siralama")
    if not isinstance(siralama, list) or not all(isinstance(s, dict) for s in siralama):
        raise GecersizCikti(["'siralama' bir liste değil"])
    beklenen = {t.talep_id for t in girdi.talepler}
    gorulen: list[int] = []
    for i, s in enumerate(siralama, 1):
        tid, sira, puan, gerekce = s.get("talep_id"), s.get("sira"), s.get("puan"), s.get("gerekce")
        if not isinstance(tid, int) or isinstance(tid, bool):
            bulgular.append(f"{i}. satırda talep_id tam sayı değil")
            continue
        if tid not in beklenen:
            bulgular.append(f"D1: girdide olmayan talep_id {tid} (uydurma)")
        gorulen.append(tid)
        if not isinstance(puan, int) or isinstance(puan, bool) or not 0 <= puan <= 100:
            bulgular.append(f"D4: talep {tid} puanı 0-100 tam sayı değil ({puan!r})")
        if not isinstance(gerekce, str) or not gerekce.strip():
            bulgular.append(f"D5: talep {tid} gerekçesi boş")
        elif len(gerekce) > 300:
            bulgular.append(f"D5: talep {tid} gerekçesi çok uzun ({len(gerekce)} karakter)")
        if not isinstance(sira, int) or isinstance(sira, bool):
            bulgular.append(f"D3: talep {tid} sırası tam sayı değil")
    ciftler = sorted({t for t in gorulen if gorulen.count(t) > 1})
    if ciftler:
        bulgular.append(f"D2: iki kez yazılan talep: {', '.join(map(str, ciftler))}")
    eksikler = sorted(beklenen - set(gorulen))
    if eksikler:
        bulgular.append(f"D2: atlanan talep: {', '.join(map(str, eksikler))}")
    siralar = [s.get("sira") for s in siralama if isinstance(s.get("sira"), int)]
    if sorted(siralar) != list(range(1, len(siralama) + 1)):
        bulgular.append("D3: sıra numaraları 1'den başlayıp ardışık ve benzersiz değil")
    if bulgular:
        raise GecersizCikti(bulgular)

    satirlar = sorted(siralama, key=lambda s: s["sira"])
    for ust, alt in zip(satirlar, satirlar[1:]):
        if ust["puan"] < alt["puan"]:
            raise GecersizCikti([f"D6: {ust['sira']}. sıranın puanı ({ust['puan']}) "
                                 f"{alt['sira']}. sıradan ({alt['puan']}) düşük"])

    # Uyarılar: öneriyi reddetmez, koordinatörün dikkatine sunar
    uyarilar: list[str] = []
    talep = {t.talep_id: t for t in girdi.talepler}
    sira = {s["talep_id"]: s["sira"] for s in satirlar}
    dusukler = [t for t in girdi.talepler if t.oncelik == 1]
    for a in (t for t in girdi.talepler if t.oncelik == 4):
        ustundekiler = [b.nokta for b in dusukler if sira[b.talep_id] < sira[a.talep_id]]
        if ustundekiler:
            uyarilar.append(f"Kritik öncelikli {a.nokta} ({a.malzeme}), Düşük öncelikli "
                            f"{', '.join(sorted(set(ustundekiler)))} talebinin altında sıralandı.")
    ilk = talep[satirlar[0]["talep_id"]]
    if ilk.karsilanabilir <= 0:
        uyarilar.append(f"1. sıradaki {ilk.nokta} ({ilk.malzeme}) için depolarda stok yok; önce bağış/stok gerekir.")
    kural = {t.talep_id: i for i, t in enumerate(kural_sirasi(girdi.talepler), 1)}
    esik = max(3, len(satirlar) // 2)
    for s in satirlar:
        fark = abs(kural[s["talep_id"]] - s["sira"])
        if fark >= esik:
            t = talep[s["talep_id"]]
            uyarilar.append(f"{t.nokta} ({t.malzeme}): yapay zekâ {s['sira']}. sıraya koydu, kural tabanlı "
                            f"{kural[s['talep_id']]}. sıra; gerekçeyi kontrol edin.")
    return satirlar, uyarilar


# ===================================================================== servis
class OncelikServisi:
    def __init__(self, baglanti: sqlite3.Connection, kimlik: KimlikServisi, eslestirme: EslestirmeServisi,
                 rota: RotaServisi, istemci: Optional[ClaudeIstemcisi] = None,
                 saat: Callable[[], datetime] = lambda: datetime.now().replace(microsecond=0)) -> None:
        self._baglanti = baglanti
        self._kimlik = kimlik
        self._eslestirme = eslestirme
        self._rota = rota
        self._istemci = istemci or ClaudeIstemcisi(
            config.LLM_API_ANAHTARI, config.LLM_MODEL, config.LLM_EFOR, config.LLM_ZAMAN_ASIMI_SN)
        self._saat = saat
        self._kayitlar = YapayZekaKaydiRepository(baglanti)
        self._son: dict[int, OncelikOnerisi] = {}        # kullanıcı -> oturumdaki son öneri (Hafta 11)

    def _yetki(self, token: str) -> Kullanici:
        return self._kimlik.modul_erisimi(token, MODUL_ONERI)

    def servis_durumu(self) -> str:
        """Ekranda gösterilecek yapay zekâ durumu (anahtar tanımlı mı, hangi model)."""
        if self._istemci.anahtar_var:
            return f"Yapay zekâ: Claude ({self._istemci.model}) · API anahtarı tanımlı"
        return ("Yapay zekâ: API anahtarı tanımlı değil — kural tabanlı öncelik kullanılır "
                f"(anahtar: LLM_API_ANAHTARI ortam değişkeni ya da {config.ENV_DOSYASI}).")

    # ------------------------------------------------------- 1) öncelik verisi
    def girdi_hazirla(self, token: str) -> OncelikGirdisi:
        """Açık taleplerin öncelik verisi + eşleştirme önerisi + rota (önbellek ya da tahmin)."""
        kullanici = self._yetki(token)
        simdi = self._saat()
        noktalar = {n.id: n for n in IhtiyacNoktasiRepository(self._baglanti).listele()}
        talepler = []
        for t in self._eslestirme.talepler(token, sadece_acik=True):
            oneri = self._eslestirme.oneri(token, t.id)
            karsilanabilir = round(sum(s.miktar for s in oneri.satirlar), 3)
            ilk = oneri.satirlar[0] if oneri.satirlar else (oneri.adaylar[0] if oneri.adaylar else None)
            km = dk = None
            rota_kaynagi = "depo yok"
            if ilk is not None:
                try:
                    r = self._rota.depo_nokta_rotasi(token, ilk.depo_id, t.nokta_id, servise_sor=False)
                    km, dk = r.mesafe_km, r.sure_dk
                    rota_kaynagi = "tahmin (kuş uçuşu × 1,3)" if r.tahmini else "harita servisi"
                except DogrulamaHatasi:
                    rota_kaynagi = "koordinat yok"
            bekleme = max((simdi - datetime.fromisoformat(t.talep_tarihi)).days, 0)
            nufus = noktalar[t.nokta_id].nufus_tahmini if t.nokta_id in noktalar else 0
            talepler.append(TalepGirdisi(
                t.id, t.nokta_id, t.nokta, t.oncelik, nufus, t.malzeme, t.birim, t.kalan, bekleme,
                karsilanabilir, oneri.karsilanamayan, ilk.depo_id if ilk else None, ilk.depo if ilk else "",
                km, dk, rota_kaynagi,
                kural_puani(t.oncelik, nufus, bekleme, t.kalan, karsilanabilir, dk),
                tuple((s.depo_id, s.miktar) for s in oneri.satirlar)))
        return OncelikGirdisi(tuple(talepler), kullanici.id, simdi.isoformat())

    # ------------------------------------------------------- 2) öneri üretimi
    def yapay_zekaya_sor(self, girdi: OncelikGirdisi) -> LlmYaniti:
        """Veritabanına dokunmaz (ayrı iş parçacığında çalışabilir). Hata: YapayZekaHatasi."""
        if not girdi.talepler:
            raise YapayZekaHatasi(ANAHTAR_YOK, "açık talep yok")      # sorulacak bir şey yok
        return self._istemci.yapilandirilmis_yanit(SISTEM_ISTEMI, girdi.istem_metni(), CIKTI_SEMASI)

    # ------------------------------------------------ 3-5) doğrula, birleştir, kaydet
    def _sonuclandir(self, token: str, girdi: OncelikGirdisi, yanit: Optional[LlmYaniti] = None,
                    hata: Optional[YapayZekaHatasi] = None) -> OncelikOnerisi:
        kullanici = self._yetki(token)
        kural = kural_sirasi(girdi.talepler)
        kural_no = {t.talep_id: i for i, t in enumerate(kural, 1)}
        kural_satirlari = self._kural_satirlari(girdi)
        girdi_json = json.dumps([t.model_icin() for t in girdi.talepler], ensure_ascii=False)
        model = yanit.model if yanit else self._istemci.model

        if yanit is not None:
            try:
                satirlar, uyarilar = cikti_dogrula(girdi, yanit.veri)
            except GecersizCikti as g:
                neden = "yapay zekâ çıktısı doğrulamadan geçmedi: " + "; ".join(g.bulgular)
                kayit = self._kaydet(kullanici, girdi, model, girdi_json, yanit.ham, "gecersiz", neden,
                                     yanit.sure_ms, yanit.giris_token, yanit.cikis_token)
                return OncelikOnerisi(KAYNAK_KURAL, kural_satirlari, neden=neden, model=model,
                                      sure_ms=yanit.sure_ms, kayit_id=kayit)
            talep = {t.talep_id: t for t in girdi.talepler}
            ai = tuple(OncelikSatiri(s["sira"], talep[s["talep_id"]], s["puan"], s["gerekce"].strip(),
                                     kural_no[s["talep_id"]]) for s in satirlar)
            ozet = str(yanit.veri.get("genel_degerlendirme", "")).strip()[:600]
            kayit = self._kaydet(kullanici, girdi, model, girdi_json, yanit.ham, "gecerli",
                                 "; ".join(uyarilar), yanit.sure_ms, yanit.giris_token, yanit.cikis_token)
            return OncelikOnerisi(KAYNAK_AI, ai, ozet, tuple(uyarilar), model=model,
                                  sure_ms=yanit.sure_ms, kayit_id=kayit)

        if not girdi.talepler:
            neden = "açık talep yok"
        elif hata is None or hata.tur == ANAHTAR_YOK:
            neden = "yapay zekâ API anahtarı tanımlı değil"
        else:
            neden = str(hata)
            _log.warning("Yapay zekâ önerisi alınamadı: %s %s", hata.tur, hata.ayrinti)
        durum = "hata" if hata is not None and hata.tur != ANAHTAR_YOK else "kural"
        kayit = self._kaydet(kullanici, girdi, model, girdi_json, None, durum,
                             neden + (f" ({hata.ayrinti})" if hata is not None and hata.ayrinti else ""), 0)
        return OncelikOnerisi(KAYNAK_KURAL, kural_satirlari, neden=neden, model=model, kayit_id=kayit)

    def sonuclandir(self, token: str, girdi: OncelikGirdisi, yanit: Optional[LlmYaniti] = None,
                    hata: Optional[YapayZekaHatasi] = None) -> OncelikOnerisi:
        """Doğrulama, kural tabanlı yedek, kayıt; sonucu oturumun "son önerisi" olarak saklar."""
        oneri = self._sonuclandir(token, girdi, yanit, hata)
        self._son[girdi.kullanici_id] = oneri
        return oneri

    def onizleme(self, token: str) -> OncelikOnerisi:
        """Sayfa açılışı için kural tabanlı sıra: yapay zekâya SORULMAZ, kayıt YAZILMAZ (ücretsiz, anında)."""
        girdi = self.girdi_hazirla(token)
        return OncelikOnerisi(KAYNAK_KURAL, self._kural_satirlari(girdi),
                              neden="ön izleme; yapay zekâ önerisi için \"Öneri Üret\"" if girdi.talepler else "açık talep yok")

    def son_oneri(self, token: str) -> Optional[OncelikOnerisi]:
        """Bu oturumda üretilen son öneri (sayfadan çıkıp dönünce kaybolmasın)."""
        return self._son.get(self._yetki(token).id)

    @staticmethod
    def _kural_satirlari(girdi: OncelikGirdisi) -> tuple[OncelikSatiri, ...]:
        return tuple(OncelikSatiri(i, t, t.kural_puani, kural_gerekcesi(t), i)
                     for i, t in enumerate(kural_sirasi(girdi.talepler), 1))

    def oneri_uret(self, token: str) -> OncelikOnerisi:
        """Üç adımı tek çağrıda yapar (testler ve basit kullanım için)."""
        girdi = self.girdi_hazirla(token)
        try:
            return self.sonuclandir(token, girdi, yanit=self.yapay_zekaya_sor(girdi))
        except YapayZekaHatasi as hata:
            return self.sonuclandir(token, girdi, hata=hata)

    def _kaydet(self, kullanici: Kullanici, girdi: OncelikGirdisi, model: str, girdi_json: str, cikti,
                durum: str, aciklama: str, sure_ms: int, giris: int = 0, cikis: int = 0) -> int:
        with islem(self._baglanti):
            return self._kayitlar.ekle(self._saat().isoformat(), kullanici.id, model, ISTEM_SURUMU,
                                       len(girdi.talepler), girdi_json, cikti, durum, aciklama[:1000],
                                       sure_ms, giris, cikis)

    def kayitlar(self, token: str, limit: int = 50) -> list[sqlite3.Row]:
        """Yapay zekâ istek kayıtları (şeffaflık): kim, ne zaman, kaynak, sonuç, hata."""
        self._yetki(token)
        return self._kayitlar.gecmis(limit)

    # -------------------------------------------------------- planlama (insan onayı)
    def dagitimi_planla(self, token: str, talep_id: int, arac_plaka: str = "") -> list[Dagitim]:
        """Seçilen talep için güncel eşleştirme önerisini planlar. Öneri veri değişmiş olabileceği
        için yeniden hesaplanır; kurallar (E1-E9) EslestirmeServisi'nde."""
        self._yetki(token)
        oneri = self._eslestirme.oneri(token, talep_id)
        if not oneri.satirlar:
            raise DogrulamaHatasi(f"{oneri.talep.nokta} ({oneri.talep.malzeme}) için uygun stok yok; "
                                  "dağıtım planlanamaz.")
        return self._eslestirme.eslestir(token, talep_id, [(s.depo_id, s.miktar) for s in oneri.satirlar],
                                         arac_plaka)


__all__ = ["OncelikServisi", "OncelikOnerisi", "OncelikSatiri", "TalepGirdisi", "OncelikGirdisi",
           "GecersizCikti", "cikti_dogrula", "kural_puani", "kural_sirasi", "SISTEM_ISTEMI", "CIKTI_SEMASI",
           "ISTEM_SURUMU", "KAYNAK_AI", "KAYNAK_KURAL"]
