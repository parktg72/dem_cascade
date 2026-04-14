from __future__ import annotations
from pathlib import Path
from backend.db.hana_client import HanaClient
from backend.extractor.storage import save_parquet, file_exists


def extract_checkup_year(client: HanaClient, year: int, data_dir: Path) -> str:
    fname = f"g1eq_{year}"
    out = data_dir / "checkup" / f"{fname}.parquet"
    if file_exists(out):
        return "skipped"

    if year <= 2017:
        sql = f"""
            SELECT *
            FROM NHISBDA.HMDT_G1EQ_RST
            WHERE EXMD_BZ_YYYY = '{year}'
        """
    else:
        sql = f"""
            SELECT G1E.*, GQ.* EXCEPT (GQ.INDI_DSCM_NO, GQ.EXMD_BZ_YYYY,
                                        GQ.EXMDM_NO, GQ.EXMDM_SEQ)
            FROM NHISBDA.HMDT_G1E_RST_{year} AS G1E
            LEFT JOIN NHISBDA.HMDT_GQ_RST_{year} AS GQ
                ON  G1E.INDI_DSCM_NO = GQ.INDI_DSCM_NO
                AND G1E.EXMD_BZ_YYYY = GQ.EXMD_BZ_YYYY
                AND G1E.EXMDM_NO     = GQ.EXMDM_NO
        """

    df = client.query(sql)
    save_parquet(df, out)
    return "ok"
