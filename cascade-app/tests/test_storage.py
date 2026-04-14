import pandas as pd
import pytest
from pathlib import Path
from backend.extractor.storage import save_parquet, load_parquet, file_exists, parquet_path

def test_save_and_load_roundtrip(tmp_path):
    df = pd.DataFrame({"id": [1, 2], "name": ["alice", "bob"]})
    path = tmp_path / "test.parquet"
    save_parquet(df, path)
    loaded = load_parquet(path)
    pd.testing.assert_frame_equal(df, loaded)

def test_file_exists_false_when_missing(tmp_path):
    assert not file_exists(tmp_path / "missing.parquet")

def test_file_exists_true_after_save(tmp_path):
    df = pd.DataFrame({"x": [1]})
    path = tmp_path / "exists.parquet"
    save_parquet(df, path)
    assert file_exists(path)

def test_parquet_path_returns_correct_path(tmp_path):
    p = parquet_path(tmp_path, "cohort", "202201")
    assert str(p) == str(tmp_path / "cohort" / "202201.parquet")
