from __future__ import annotations
from pathlib import Path
from backend.db.hana_client import HanaClient
from backend.db.table_registry import TABLES
from backend.extractor.storage import save_parquet, file_exists


def extract_yearly(client: HanaClient, table_key: str,
                   year: int, data_dir: Path) -> str:
    out = data_dir / table_key / f"{year}.parquet"
    if file_exists(out):
        return "skipped"
    meta = TABLES[table_key]
    hana_table = meta["hana"].replace("{yyyy}", str(year))
    part_key = meta["key"]
    sql = f"SELECT * FROM {hana_table} WHERE {part_key} = '{year}'"
    df = client.query(sql)
    save_parquet(df, out)
    return "ok"
