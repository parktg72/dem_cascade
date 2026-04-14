from pathlib import Path
import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq


def save_parquet(df: pd.DataFrame, path: Path) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    table = pa.Table.from_pandas(df)
    pq.write_table(table, path, compression="snappy")


def load_parquet(path: Path) -> pd.DataFrame:
    return pq.read_table(path).to_pandas()


def file_exists(path: Path) -> bool:
    return Path(path).exists()


def parquet_path(data_dir: Path, category: str, name: str) -> Path:
    """Returns canonical Parquet path. E.g. cohort/202201.parquet"""
    return Path(data_dir) / category / f"{name}.parquet"
