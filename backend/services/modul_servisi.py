"""İş katmanı - modül planı ve durumu.

Arayüz, hangi modülün hangi haftada geliştirileceğini ve şu anki durumunu
doğrudan bilmez; bu bilgiyi iş katmanından ister. Böylece katmanlar arası
bağımlılık yönü (Arayüz -> İş -> Veri) korunur.

Hafta 8: her modülün durumu (Hazır / Kısmen / Planlandı) eklendi; ana panel
vize ara sürümünde hangi modülün kullanılabilir olduğunu gösterir.
Hafta 9: Rota / Dağıtım Planı "Hazır" (harita/rota API entegrasyonu).
Hafta 10: Yapay Zekâ Önerisi "Hazır" (Claude ile dağıtım önceliği; kural tabanlı yedek).
Hafta 11: Takip "Hazır" (takip kaydı, teslim onayı, bağış izi, şeffaflık özeti).
Hafta 12: Şeffaflık Raporu "Hazır" (dağıtım istatistikleri, grafikler, israf, CSV; bildirimler).
"""

from dataclasses import dataclass

HAZIR, KISMEN, PLANLANDI = "Hazır", "Kısmen", "Planlandı"
GUNCEL_HAFTA = 15                   # tamamlanan son hafta; "Hazır" modül bundan ileri olamaz


@dataclass(frozen=True)
class ModulBilgisi:
    anahtar: str
    ad: str
    hafta: int
    aciklama: str
    durum: str = PLANLANDI


_MODULLER = (
    ModulBilgisi("envanter", "Envanter Yönetimi", 6,
                 "Malzeme/kategori, depo giriş-çıkış, stok seviyesi ve rezerve.", HAZIR),
    ModulBilgisi("bagis", "Bağış Girişi", 7,
                 "Bağışçı ve bağış kalemlerinin kaydı, stoğa yansıtılması.", HAZIR),
    ModulBilgisi("ihtiyac", "İhtiyaç Eşleştirme", 7,
                 "Talepler ile stoğun eşleştirilmesi; fazla/eksik; dağıtım planı.", HAZIR),
    ModulBilgisi("dagitim", "Rota / Dağıtım Planı", 9,
                 "Dağıtımların karayolu mesafesi, süresi ve rota çizimi (OpenRouteService); "
                 "servis yoksa kuş uçuşu tahmin.", HAZIR),
    ModulBilgisi("oneri", "Yapay Zekâ Önerisi", 10,
                 "Claude ile gerekçeli dağıtım önceliği ve rota; çıktı doğrulanır, "
                 "yoksa kural tabanlı öncelik.", HAZIR),
    ModulBilgisi("takip", "Takip", 11,
                 "Teslim onayı (sağlam/hasarlı/eksik), bağış izi (takip kodu), şeffaflık özeti.", HAZIR),
    ModulBilgisi("rapor", "Şeffaflık Raporu", 12,
                 "Karşılanan ihtiyaç oranı, teslim süresi, grafikler, israf (SKT, atıl stok), CSV; bildirimler.", HAZIR),
    ModulBilgisi("kullanicilar", "Kullanıcılar", 5,
                 "Kullanıcı listesi, rol düzenleme ve rol geçmişi (yalnızca Yönetici).", HAZIR),
)


def modulleri_getir() -> tuple[ModulBilgisi, ...]:
    return _MODULLER


def modul_bul(anahtar: str) -> ModulBilgisi:
    for modul in _MODULLER:
        if modul.anahtar == anahtar:
            return modul
    raise KeyError(f"Tanımsız modül: {anahtar}")
