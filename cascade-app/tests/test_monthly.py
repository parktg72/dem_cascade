import pandas as pd
import pytest
from unittest.mock import MagicMock
from pathlib import Path
from backend.extractor.cohort import CohortCondition
from backend.extractor.monthly import extract_claims_monthly, extract_bfc_monthly

def make_client(rows, cols):
    client = MagicMock()
    client.query.return_value = pd.DataFrame(rows, columns=cols)
    return client

def test_extract_claims_monthly_skips_existing(tmp_path):
    path = tmp_path / "claims" / "tbgjme20" / "202201.parquet"
    path.parent.mkdir(parents=True)
    pd.DataFrame({"x": [1]}).to_parquet(path)
    client = make_client([], [])
    result = extract_claims_monthly(client, "tbgjme20", "202201",
                                    CohortCondition(), tmp_path)
    client.query.assert_not_called()
    assert result == "skipped"

def test_extract_claims_monthly_saves_parquet(tmp_path):
    client = make_client(
        [("202201", 1, "F00")],
        ["MDCARE_STRT_YYYYMM", "INDI_DSCM_NO", "SICK_SYM1"]
    )
    result = extract_claims_monthly(client, "tbgjme20", "202201",
                                    CohortCondition(age_min=65), tmp_path)
    assert result == "ok"
    out = tmp_path / "claims" / "tbgjme20" / "202201.parquet"
    assert out.exists()

def test_extract_bfc_monthly_saves_parquet(tmp_path):
    client = make_client(
        [("202201", "abc123", "1", "1956", "1", "11110")],
        ["STD_YYYYMM", "INDI_DSCM_NO", "SEX_TYPE", "BYEAR",
         "GAIBJA_TYPE", "RVSN_ADDR_CD"]
    )
    result = extract_bfc_monthly(client, "202201", CohortCondition(age_min=65),
                                  salt="test_salt", data_dir=tmp_path)
    assert result == "ok"
    out = tmp_path / "bfc" / "202201.parquet"
    assert out.exists()
