-- =====================================================================
-- Migration 010 - Bildirimler (Hafta 12)
--
-- Bildirimler veritabanında SAKLANMAZ: her açılışta güncel veriden hesaplanır
-- (kritik stok, son kullanma tarihi yaklaşan bağış, uzun bekleyen öncelikli talep,
-- uzun süredir yolda olan dağıtım, eksik/hasarlı teslim). Böylece bildirim veriyle
-- çelişemez: stok tamamlanınca "kritik stok" bildirimi kendiliğinden kalkar.
-- Saklanan tek şey kullanıcının hangi bildirimi OKUDUĞU: aynı uyarı her açılışta
-- yeniden "yeni" görünmesin. Anahtar bildirimi ve seviyesini içerir
-- (ör. "stok:1:5:kritik"); durum ağırlaşırsa yeni anahtar = yeniden okunmamış.
-- =====================================================================

CREATE TABLE bildirim_okundu (
    kullanici_id  INTEGER NOT NULL REFERENCES kullanici(id) ON DELETE CASCADE,
    anahtar       TEXT    NOT NULL CHECK (length(anahtar) BETWEEN 3 AND 120),
    tarih         TEXT    NOT NULL,
    PRIMARY KEY (kullanici_id, anahtar)
);
