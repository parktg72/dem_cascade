from __future__ import annotations
from pathlib import Path
from backend.db.hana_client import HanaClient
from backend.db.table_registry import TABLES
from backend.extractor.storage import save_parquet, file_exists

FULL_DEST = {
    "death": "death/death",
    "ltc_billing": "ltc/ltc_billing",
    "ltc_institution": "ltc/ltc_institution",
    "ltc_assessment": "ltc/ltc_assessment",
    "ltc_needs": "ltc/ltc_needs",
}


def extract_full(client: HanaClient, table_key: str, data_dir: Path) -> str:
    dest = FULL_DEST[table_key]
    out = data_dir / f"{dest}.parquet"
    if file_exists(out):
        return "skipped"
    hana_table = TABLES[table_key]["hana"]
    df = client.query(f"SELECT * FROM {hana_table}")
    save_parquet(df, out)
    return "ok"
