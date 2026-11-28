-- =====================================================================
-- Migration 009 - Takip ve Şeffaflık (Hafta 11)
--
-- 1) TAKİP KAYDI: stok hareketi artık hangi bağıştan / hangi dağıtımdan geldiğini
--    bir kolonda tutar (önceden yalnızca açıklama metninde "Bağış #12", "Dağıtım #4").
--    Eski kayıtlar açıklamadan doldurulur: SQLite, '12 - Örnek...' metnini tam sayıya
--    çevirirken baştaki sayıyı alır.
-- 2) TESLİM ONAYI: dağıtım "Teslim edildi" ancak teslim onayıyla olur. Kim teslim aldı,
--    ne zaman, kalem kalem sağlam / hasarlı teslim edilen miktar, açıklama.
--    Bir dağıtıma tek onay; onay değiştirilemez (denetim izi).
-- 3) Bu migration'dan önce "Teslim edildi" olmuş dağıtımlar için "Tam" sayılan bir aktarım
--    onayı oluşturulur (onaylayan_id NULL = sistem), böylece eski veri tutarlı kalır.
-- =====================================================================

ALTER TABLE stok_hareketi ADD COLUMN bagis_id INTEGER REFERENCES bagis(id) ON DELETE RESTRICT;
ALTER TABLE stok_hareketi ADD COLUMN dagitim_id INTEGER REFERENCES dagitim(id) ON DELETE RESTRICT;

UPDATE stok_hareketi SET bagis_id = CAST(substr(aciklama, instr(aciklama, '#') + 1) AS INTEGER)
 WHERE aciklama LIKE 'Bağış #%'
   AND CAST(substr(aciklama, instr(aciklama, '#') + 1) AS INTEGER) IN (SELECT id FROM bagis);
UPDATE stok_hareketi SET dagitim_id = CAST(substr(aciklama, instr(aciklama, '#') + 1) AS INTEGER)
 WHERE aciklama LIKE 'Dağıtım #%'
   AND CAST(substr(aciklama, instr(aciklama, '#') + 1) AS INTEGER) IN (SELECT id FROM dagitim);

CREATE INDEX idx_stok_hareketi_bagis   ON stok_hareketi(bagis_id);
CREATE INDEX idx_stok_hareketi_dagitim ON stok_hareketi(dagitim_id);

CREATE TABLE teslim_onayi (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    dagitim_id      INTEGER NOT NULL UNIQUE REFERENCES dagitim(id) ON DELETE RESTRICT,   -- tek onay
    teslim_alan     TEXT    NOT NULL CHECK (length(trim(teslim_alan)) >= 3),               -- görev/birim
    teslim_tarihi   TEXT    NOT NULL,
    sonuc           TEXT    NOT NULL CHECK (sonuc IN ('Tam', 'Eksik', 'Hasarlı')),
    aciklama        TEXT    NOT NULL DEFAULT '',
    onaylayan_id    INTEGER REFERENCES kullanici(id) ON DELETE RESTRICT,                   -- NULL = sistem
    kayit_tarihi    TEXT    NOT NULL,
    -- eksik ya da hasarlı teslimin nedeni yazılmalı
    CHECK (sonuc = 'Tam' OR length(trim(aciklama)) >= 5)
);

CREATE TABLE teslim_kalemi (
    id                  INTEGER PRIMARY KEY AUTOINCREMENT,
    teslim_onayi_id     INTEGER NOT NULL REFERENCES teslim_onayi(id) ON DELETE CASCADE,
    dagitim_kalemi_id   INTEGER NOT NULL UNIQUE REFERENCES dagitim_kalemi(id) ON DELETE RESTRICT,
    gonderilen          REAL    NOT NULL CHECK (gonderilen > 0),
    teslim_edilen       REAL    NOT NULL CHECK (teslim_edilen >= 0),   -- sağlam teslim alınan
    hasarli             REAL    NOT NULL DEFAULT 0 CHECK (hasarli >= 0),
    -- kayıp = gonderilen - teslim_edilen - hasarli (eksiye düşemez)
    CHECK (teslim_edilen + hasarli <= gonderilen + 0.000001)
);

CREATE INDEX idx_teslim_kalemi_onay ON teslim_kalemi(teslim_onayi_id);

-- 3) Eski teslimler: tam teslim sayılır
INSERT INTO teslim_onayi (dagitim_id, teslim_alan, teslim_tarihi, sonuc, aciklama, onaylayan_id, kayit_tarihi)
SELECT id, 'Aktarım (Hafta 11 öncesi teslim)', COALESCE(teslim_tarihi, planlanan_tarih), 'Tam',
       'Teslim onayı kaydı yokken teslim edilmiş; tam teslim kabul edildi.', NULL,
       COALESCE(teslim_tarihi, planlanan_tarih)
  FROM dagitim WHERE durum = 'Teslim edildi';

INSERT INTO teslim_kalemi (teslim_onayi_id, dagitim_kalemi_id, gonderilen, teslim_edilen, hasarli)
SELECT o.id, dk.id, dk.miktar, dk.miktar, 0
  FROM teslim_onayi o JOIN dagitim_kalemi dk ON dk.dagitim_id = o.dagitim_id;
