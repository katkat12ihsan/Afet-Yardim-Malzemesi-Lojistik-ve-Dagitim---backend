"""Yapay zekâ öneri kayıtları repository'si (Hafta 10). Kayıtlar yalnızca eklenir."""

import sqlite3


class YapayZekaKaydiRepository:
    def __init__(self, baglanti: sqlite3.Connection) -> None:
        self.baglanti = baglanti

    def ekle(self, tarih: str, kullanici_id: int, model: str, istem_surumu: str, talep_sayisi: int,
             girdi: str, cikti, durum: str, aciklama: str, sure_ms: int,
             giris_token: int = 0, cikis_token: int = 0) -> int:
        imlec = self.baglanti.execute(
            """INSERT INTO yapay_zeka_kaydi (tarih, kullanici_id, model, istem_surumu, talep_sayisi, girdi,
                   cikti, durum, aciklama, sure_ms, giris_token, cikis_token)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (tarih, kullanici_id, model, istem_surumu, talep_sayisi, girdi, cikti, durum, aciklama,
             sure_ms, giris_token, cikis_token),
        )
        return imlec.lastrowid

    def getir(self, kayit_id: int):
        return self.baglanti.execute("SELECT * FROM yapay_zeka_kaydi WHERE id = ?", (kayit_id,)).fetchone()

    def gecmis(self, limit: int = 50) -> list[sqlite3.Row]:
        return self.baglanti.execute(
            """SELECT y.id, y.tarih, k.kullanici_adi, y.model, y.istem_surumu, y.talep_sayisi, y.durum,
                      y.aciklama, y.sure_ms, y.giris_token, y.cikis_token
               FROM yapay_zeka_kaydi y JOIN kullanici k ON k.id = y.kullanici_id
               ORDER BY y.tarih DESC, y.id DESC LIMIT ?""",
            (limit,),
        ).fetchall()
