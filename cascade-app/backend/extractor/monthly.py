from __future__ import annotations
import re
from pathlib import Path
from backend.db.hana_client import HanaClient
from backend.db.table_registry import TABLES
from backend.extractor.cohort import CohortCondition
from backend.extractor.storage import save_parquet, file_exists, parquet_path

_YYYYMM_RE = re.compile(r"^(19|20)\d{2}(0[1-9]|1[0-2])$")
_SALT_RE = re.compile(r"^[A-Za-z0-9_\-]{4,64}$")


def _validate_yyyymm(yyyymm: str) -> str:
    if not _YYYYMM_RE.match(yyyymm):
        raise ValueError(f"Invalid yyyymm: {yyyymm!r}")
    return yyyymm


def _validate_salt(salt: str) -> str:
    if not _SALT_RE.match(salt):
        raise ValueError("Invalid salt: must be 4-64 chars [A-Za-z0-9_-]")
    return salt


def extract_claims_monthly(
    client: HanaClient,
    table_key: str,
    yyyymm: str,
    condition: CohortCondition,
    data_dir: Path,
) -> str:
    _validate_yyyymm(yyyymm)
    if table_key not in TABLES:
        raise ValueError(f"Unknown table_key: {table_key!r}")
    out = parquet_path(data_dir, f"claims/{table_key}", yyyymm)
    if file_exists(out):
        return "skipped"

    hana_table = TABLES[table_key]["hana"]
    part_key = TABLES[table_key]["key"]
    sql = f"""
        SELECT *
        FROM {hana_table}
        WHERE {part_key} = '{yyyymm}'
          AND INDI_DSCM_NO <> 0
          AND INDI_DSCM_NO IS NOT NULL
    """
    if condition.icd_codes:
        icd_filter = condition.icd_where()
        sql += f" AND {icd_filter}"

    df = client.query(sql)
    save_parquet(df, out)
    return "ok"


def extract_bfc_monthly(
    client: HanaClient,
    yyyymm: str,
    condition: CohortCondition,
    salt: str,
    data_dir: Path,
) -> str:
    _validate_yyyymm(yyyymm)
    _validate_salt(salt)
    out = parquet_path(data_dir, "bfc", yyyymm)
    if file_exists(out):
        return "skipped"

    yyyy = yyyymm[:4]
    age_filter = ""
    if condition.age_min > 0 or condition.age_max < 120:
        age_filter = (f"AND ({yyyy} - B.BYEAR >= {condition.age_min} "
                      f"AND {yyyy} - B.BYEAR <= {condition.age_max})")

    sql = f"""
        SELECT
            B.STD_YYYYMM,
            HASH_MD5(TO_BINARY(A.INDI_DSCM_NO),
                     TO_BINARY('{salt}')) AS INDI_DSCM_NO,
            B.SEX_TYPE, B.BYEAR, B.GAIBJA_TYPE,
            SUBSTR(B.RVSN_ADDR_CD, 1, 5) AS RVSN_ADDR_CD,
            C.CALC_CTRB_FD, C.CALC_CTRB_VTILE_FD,
            C.CNT_ID_HHHI_FD, C.CMPR_DSB_GRADE,
            C.MAIN_DSB_TYPE, C.INDTP_CD
        FROM NHISBDA.HHDT_POPULATION_MM AS B
        INNER JOIN NHISBDA.HHDV_DSES_YY AS C
            ON B.INDI_DSCM_NO = C.INDI_DSCM_NO
           AND C.STD_YYYY = '{yyyy}'
        WHERE B.STD_YYYYMM = '{yyyymm}'
          AND B.INDI_DSCM_NO <> 0
          AND B.INDI_DSCM_NO IS NOT NULL
          AND B.INDI_DSCM_NO < 90000000
          {age_filter}
    """
    df = client.query(sql)
    save_parquet(df, out)
    return "ok"
