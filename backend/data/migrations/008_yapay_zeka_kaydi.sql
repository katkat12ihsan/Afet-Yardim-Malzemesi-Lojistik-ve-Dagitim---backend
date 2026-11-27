-- =====================================================================
-- Migration 008 - Yapay zekâ öneri kayıtları (Hafta 10: şeffaflık)
--
-- Her öneri isteği silinmeyen bir satır olarak tutulur: kim, ne zaman, hangi model ve
-- istem sürümüyle, modele ne gönderildi, ne geldi, yanıt doğrulamadan geçti mi?
-- Böylece "yapay zekâ neden bunu önerdi?" sorusu sonradan da cevaplanabilir ve
-- hatalı çıktılar görülebilir. Kişisel veri yoktur (yalnızca nokta, malzeme, sayılar).
--
--   durum: gecerli  - yapay zekâ yanıtı doğrulamadan geçti, öneri ondan
--          gecersiz - yanıt geldi ama doğrulamadan geçmedi -> kural tabanlı öneri
--          hata     - yanıt alınamadı (zaman aşımı, bağlantı, reddetme...) -> kural tabanlı
--          kural    - yapay zekâ kullanılmadı (anahtar yok / açık talep yok)
-- =====================================================================

CREATE TABLE yapay_zeka_kaydi (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    tarih           TEXT    NOT NULL,
    kullanici_id    INTEGER NOT NULL REFERENCES kullanici(id) ON DELETE RESTRICT,
    model           TEXT    NOT NULL DEFAULT '',
    istem_surumu    TEXT    NOT NULL,
    talep_sayisi    INTEGER NOT NULL CHECK (talep_sayisi >= 0),
    girdi           TEXT    NOT NULL,                 -- modele gönderilen talepler (JSON)
    cikti           TEXT,                             -- modelin ham JSON yanıtı (yoksa NULL)
    durum           TEXT    NOT NULL CHECK (durum IN ('gecerli', 'gecersiz', 'hata', 'kural')),
    aciklama        TEXT    NOT NULL DEFAULT '',      -- hata nedeni / doğrulama bulguları
    sure_ms         INTEGER NOT NULL DEFAULT 0 CHECK (sure_ms >= 0),
    giris_token     INTEGER NOT NULL DEFAULT 0,
    cikis_token     INTEGER NOT NULL DEFAULT 0
);

CREATE INDEX idx_yapay_zeka_kaydi_tarih ON yapay_zeka_kaydi(tarih);
