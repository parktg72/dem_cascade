import pandas as pd
from unittest.mock import MagicMock
from pathlib import Path
from backend.extractor.checkup_merge import extract_checkup_year

def make_client(return_df):
    client = MagicMock()
    client.query.return_value = return_df
    return client

def test_pre_2018_uses_g1eq(tmp_path):
    df = pd.DataFrame({"EXMD_BZ_YYYY": ["2015"], "INDI_DSCM_NO": [1]})
    client = make_client(df)
    result = extract_checkup_year(client, 2015, tmp_path)
    assert result == "ok"
    sql_called = client.query.call_args[0][0]
    assert "HMDT_G1EQ_RST" in sql_called
    assert "2015" in sql_called

def test_post_2017_joins_g1e_and_gq(tmp_path):
    df = pd.DataFrame({"EXMD_BZ_YYYY": ["2020"], "INDI_DSCM_NO": [1],
                       "G1E_BMI": [24.5], "GQ_SMK_FLAG": [0]})
    client = make_client(df)
    result = extract_checkup_year(client, 2020, tmp_path)
    assert result == "ok"
    sql_called = client.query.call_args[0][0]
    assert "HMDT_G1E_RST_2020" in sql_called
    assert "HMDT_GQ_RST_2020" in sql_called
    assert "LEFT JOIN" in sql_called

def test_skips_if_file_exists(tmp_path):
    out = tmp_path / "checkup" / "g1eq_2015.parquet"
    out.parent.mkdir(parents=True)
    pd.DataFrame({"x": [1]}).to_parquet(out)
    client = make_client(pd.DataFrame())
    result = extract_checkup_year(client, 2015, tmp_path)
    client.query.assert_not_called()
    assert result == "skipped"
