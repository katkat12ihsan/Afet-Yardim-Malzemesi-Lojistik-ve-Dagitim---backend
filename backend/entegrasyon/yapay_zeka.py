"""Claude (Anthropic) istemcisi — yapılandırılmış JSON yanıt (Hafta 10).

Bu dosya yalnızca modelle konuşur: sistem istemi + kullanıcı mesajı + JSON şeması gönderir,
yanıtı JSON olarak döndürür ve her türlü hatayı `YapayZekaHatasi(tur)`'na çevirir.
Ne sorulacağı (istem), yanıtın anlamca doğru olup olmadığı ve hata olunca ne yapılacağı
iş katmanındadır: backend/services/oncelik_servisi.py

Kullanılan özellikler (resmi `anthropic` Python SDK):
  * Yapılandırılmış çıktı: `output_config.format` = JSON şeması. Model yanıtı şemaya uyan
    tek bir JSON metni olarak döner; serbest metin ayrıştırmak gerekmez.
  * Düşünme derinliği: `output_config.effort` (low/medium/high). Claude Opus 5.5'te düşünme
    her zaman açıktır; derinlik yalnızca effort ile ayarlanır.
  * Reddetme yedeği: `fallbacks="default"` (beta `server-side-fallback-2026-07-01`). Model
    güvenlik nedeniyle reddederse API aynı isteği uygun bir modelle yeniden çalıştırır.
    Zincirin tamamı reddederse `stop_reason == "refusal"` gelir: `reddedildi` hatası.
  * Zaman aşımı ve yeniden deneme: SDK istemcisinde `timeout` ve `max_retries`.

Anahtar: `config.LLM_API_ANAHTARI` (ortam değişkeni ya da depo dışındaki .env). Koda, loga
ve hata mesajlarına girmez.
"""

import json
import time
from dataclasses import dataclass, field
from typing import Any, Optional

# Hata türleri (YapayZekaHatasi.tur)
ANAHTAR_YOK = "anahtar_yok"
PAKET_YOK = "paket_yok"
ANAHTAR_GECERSIZ = "anahtar_gecersiz"
HIZ_SINIRI = "hiz_siniri"
ZAMAN_ASIMI = "zaman_asimi"
BAGLANTI = "baglanti"
ISTEK_HATASI = "istek_hatasi"
SERVIS_HATASI = "servis_hatasi"
REDDEDILDI = "reddedildi"
KESILDI = "kesildi"
YANIT_BOZUK = "yanit_bozuk"

_MESAJLAR = {
    ANAHTAR_YOK: "Yapay zekâ API anahtarı tanımlı değil.",
    PAKET_YOK: "Yapay zekâ paketi (anthropic) kurulu değil.",
    ANAHTAR_GECERSIZ: "Yapay zekâ API anahtarı geçersiz ya da yetkisiz.",
    HIZ_SINIRI: "Yapay zekâ servisinin istek sınırına ulaşıldı; biraz sonra yeniden deneyin.",
    ZAMAN_ASIMI: "Yapay zekâ zamanında yanıt vermedi.",
    BAGLANTI: "Yapay zekâ servisine bağlanılamadı (internet bağlantısı?).",
    ISTEK_HATASI: "Yapay zekâ isteği reddetti (istek ya da model adı hatalı).",
    SERVIS_HATASI: "Yapay zekâ servisinde geçici bir hata oluştu.",
    REDDEDILDI: "Yapay zekâ bu isteği yanıtlamayı reddetti.",
    KESILDI: "Yapay zekâ yanıtı yarıda kesildi (çok uzun).",
    YANIT_BOZUK: "Yapay zekâ yanıtı JSON olarak okunamadı.",
}


class YapayZekaHatasi(Exception):
    """Yanıt alınamadı. `tur`: yukarıdaki sabitlerden biri; `ayrinti`: teknik açıklama (log için)."""

    def __init__(self, tur: str, ayrinti: str = "") -> None:
        self.tur, self.ayrinti = tur, ayrinti
        super().__init__(_MESAJLAR.get(tur, tur))


@dataclass(frozen=True)
class LlmYaniti:
    veri: dict[str, Any]                       # şemaya göre ayrıştırılmış JSON
    ham: str = field(repr=False)               # modelin döndürdüğü JSON metni (kayıt için)
    model: str = ""                            # yanıtı gerçekten üreten model
    sure_ms: int = 0
    giris_token: int = 0
    cikis_token: int = 0


class ClaudeIstemcisi:
    """Claude'a yapılandırılmış (JSON şemalı) soru soran istemci.

    `sdk_istemcisi` testlerde sahte bir nesne olarak verilir; gerçek uygulamada
    `anthropic.Anthropic(api_key=..., timeout=..., max_retries=1)` kurulur.
    """

    FALLBACK_BETA = "server-side-fallback-2026-07-01"

    def __init__(self, anahtar: str, model: str = "claude-opus-5-5", efor: str = "medium",
                 zaman_asimi: float = 90.0, sdk_istemcisi: Any = None) -> None:
        self._anahtar = (anahtar or "").strip()
        self.model = model
        self._efor = efor
        self._zaman_asimi = zaman_asimi
        self._sdk = sdk_istemcisi

    @property
    def anahtar_var(self) -> bool:
        return bool(self._anahtar) or self._sdk is not None

    def __repr__(self) -> str:                  # anahtar loglara/hata ekranına sızmasın
        return f"ClaudeIstemcisi(model={self.model!r}, anahtar={'***' if self._anahtar else 'yok'})"

    def _istemci(self):
        if self._sdk is not None:
            return self._sdk
        if not self._anahtar:
            raise YapayZekaHatasi(ANAHTAR_YOK)
        try:
            import anthropic
        except ImportError:
            raise YapayZekaHatasi(PAKET_YOK) from None
        # max_retries=1: 429/5xx/bağlantı hatasında SDK bir kez daha dener; daha fazlası
        # kullanıcıyı ekranda gereksiz bekletir (sonra kural tabanlı öneriye geçilir).
        self._sdk = anthropic.Anthropic(api_key=self._anahtar, timeout=self._zaman_asimi, max_retries=1)
        return self._sdk

    def yapilandirilmis_yanit(self, sistem: str, kullanici: str, sema: dict[str, Any],
                              max_tokens: int = 16000) -> LlmYaniti:
        """Sistem istemi + kullanıcı mesajı gönderir, şemaya uyan JSON'u döndürür."""
        istemci = self._istemci()
        try:
            import anthropic
            hatalar = anthropic
        except ImportError:                       # yalnızca sahte istemciyle (test) mümkün
            hatalar = None

        baslangic = time.monotonic()
        try:
            yanit = istemci.beta.messages.create(
                model=self.model,
                max_tokens=max_tokens,
                system=sistem,
                messages=[{"role": "user", "content": kullanici}],
                output_config={"effort": self._efor, "format": {"type": "json_schema", "schema": sema}},
                betas=[self.FALLBACK_BETA],
                fallbacks="default",
            )
        except Exception as hata:                  # SDK hatalarını türlerine çevir (sıra önemli)
            cevrilen = self._cevir(hata, hatalar)
            if cevrilen is None:                   # tanımadığımız hata: programlama hatası yutulmaz
                raise
            raise cevrilen from None
        sure_ms = int((time.monotonic() - baslangic) * 1000)

        if yanit.stop_reason == "refusal":
            ayrinti = getattr(getattr(yanit, "stop_details", None), "category", None) or ""
            raise YapayZekaHatasi(REDDEDILDI, str(ayrinti))
        if yanit.stop_reason == "max_tokens":
            raise YapayZekaHatasi(KESILDI, f"max_tokens={max_tokens}")
        metin = next((b.text for b in yanit.content if getattr(b, "type", "") == "text"), None)
        if not metin:
            raise YapayZekaHatasi(YANIT_BOZUK, "yanıtta metin bloğu yok")
        try:
            veri = json.loads(metin)
        except json.JSONDecodeError as hata:
            raise YapayZekaHatasi(YANIT_BOZUK, f"JSON: {hata.msg}") from None
        if not isinstance(veri, dict):
            raise YapayZekaHatasi(YANIT_BOZUK, "JSON nesne değil")
        kullanim = getattr(yanit, "usage", None)
        return LlmYaniti(veri, metin, getattr(yanit, "model", self.model) or self.model, sure_ms,
                         getattr(kullanim, "input_tokens", 0) or 0, getattr(kullanim, "output_tokens", 0) or 0)

    @staticmethod
    def _cevir(hata: Exception, a) -> Optional[YapayZekaHatasi]:
        """SDK istisnası -> YapayZekaHatasi. Özelden genele: APITimeoutError, APIConnectionError'ın
        alt sınıfı; AuthenticationError vb. APIStatusError'ın alt sınıfı."""
        if isinstance(hata, YapayZekaHatasi):
            return hata
        if a is None:
            return None
        if isinstance(hata, a.APITimeoutError):
            return YapayZekaHatasi(ZAMAN_ASIMI)
        if isinstance(hata, a.APIConnectionError):
            return YapayZekaHatasi(BAGLANTI, type(hata).__name__)
        if isinstance(hata, (a.AuthenticationError, a.PermissionDeniedError)):
            return YapayZekaHatasi(ANAHTAR_GECERSIZ, str(hata.status_code))
        if isinstance(hata, a.RateLimitError):
            return YapayZekaHatasi(HIZ_SINIRI, "429")
        if isinstance(hata, (a.BadRequestError, a.NotFoundError, a.UnprocessableEntityError)):
            return YapayZekaHatasi(ISTEK_HATASI, f"{hata.status_code}: {str(getattr(hata, 'message', ''))[:200]}")
        if isinstance(hata, a.APIStatusError):
            return YapayZekaHatasi(SERVIS_HATASI, str(hata.status_code))
        return None
