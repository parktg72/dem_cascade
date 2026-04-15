from __future__ import annotations
import re
from pathlib import Path
from backend.db.hana_client import HanaClient
from backend.extractor.storage import save_parquet, file_exists

_GQ_JOIN_KEYS = {"INDI_DSCM_NO", "EXMD_BZ_YYYY", "EXMDM_NO", "EXMDM_SEQ"}
_IDENT_RE = re.compile(r"^[A-Z][A-Z0-9_]{0,63}$")
_ALLOWED_SCHEMAS = {"NHISBDA"}


def _validate_identifier(name: str, kind: str) -> str:
    """Defensive check for SQL identifiers before string interpolation."""
    if not _IDENT_RE.match(name):
        raise ValueError(f"Invalid {kind} identifier: {name!r}")
    return name


def _validate_year(year: int) -> int:
    y = int(year)
    if not (1990 <= y <= 2100):
        raise ValueError(f"year out of range: {year!r}")
    return y


def _gq_non_key_columns(client: HanaClient, schema: str, table: str) -> list[str]:
    if schema not in _ALLOWED_SCHEMAS:
        raise ValueError(f"Schema not allowed: {schema!r}")
    _validate_identifier(table, "table")
    df = client.query(
        f"""
        SELECT COLUMN_NAME, POSITION
        FROM SYS.TABLE_COLUMNS
        WHERE SCHEMA_NAME = '{schema}' AND TABLE_NAME = '{table}'
        ORDER BY POSITION
        """
    )
    cols = [c for c in df["COLUMN_NAME"].tolist() if c not in _GQ_JOIN_KEYS]
    for c in cols:
        _validate_identifier(c, "column")
    return cols


def extract_checkup_year(client: HanaClient, year: int, data_dir: Path) -> str:
    year = _validate_year(year)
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
        gq_table = f"HMDT_GQ_RST_{year}"
        gq_cols = _gq_non_key_columns(client, "NHISBDA", gq_table)
        gq_projection = ", ".join(f"GQ.{c}" for c in gq_cols)
        sql = f"""
            SELECT G1E.*, {gq_projection}
            FROM NHISBDA.HMDT_G1E_RST_{year} AS G1E
            LEFT JOIN NHISBDA.{gq_table} AS GQ
                ON  G1E.INDI_DSCM_NO = GQ.INDI_DSCM_NO
                AND G1E.EXMD_BZ_YYYY = GQ.EXMD_BZ_YYYY
                AND G1E.EXMDM_NO     = GQ.EXMDM_NO
        """

    df = client.query(sql)
    save_parquet(df, out)
    return "ok"
