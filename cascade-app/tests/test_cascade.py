import pandas as pd
import pytest
from pathlib import Path
from backend.analysis.cascade import CascadeResult, compute_cascade_year
from backend.analysis.nasdek import estimate_stage1

def make_bfc(tmp_path, n=1000):
    df = pd.DataFrame({
        "STD_YYYYMM": ["202201"] * n,
        "INDI_DSCM_NO": [str(i) for i in range(n)],
        "BYEAR": [str(1940 + (i % 20)) for i in range(n)],
        "SEX_TYPE": ["1" if i % 2 == 0 else "2" for i in range(n)],
        "CALC_CTRB_VTILE_FD": [str((i % 10) + 1) for i in range(n)],
    })
    path = tmp_path / "bfc" / "202201.parquet"
    path.parent.mkdir(parents=True)
    df.to_parquet(path)
    return df

def test_estimate_stage1_returns_positive():
    df = pd.DataFrame({
        "BYEAR": [1945, 1950, 1955, 1935, 1930],
        "SEX_TYPE": ["1", "2", "1", "2", "1"],
    })
    result = estimate_stage1(df, 2022)
    assert result >= 0

def test_cascade_result_fields():
    r = CascadeResult(stage=1, label="Stage 1", n=1000, pct_prev=100.0,
                      pct_ci_lo=98.0, pct_ci_hi=100.0, year=2022)
    assert r.stage == 1
    assert r.label == "Stage 1"

def test_compute_cascade_year_returns_list(tmp_path):
    make_bfc(tmp_path, n=500)
    # checkup: KDSQ-C column
    checkup = pd.DataFrame({
        "INDI_DSCM_NO": [str(i) for i in range(500)],
        "EXMD_BZ_YYYY": ["2022"] * 500,
        "KDSQC_TOT": [str(i % 10) for i in range(500)],
    })
    (tmp_path / "checkup").mkdir(exist_ok=True)
    checkup.to_parquet(tmp_path / "checkup" / "g1eq_2022.parquet")
    results = compute_cascade_year(tmp_path, year=2022, kdsq_cutoff=6)
    assert isinstance(results, list)
    assert len(results) >= 1
    assert all(isinstance(r, CascadeResult) for r in results)


def test_compute_cascade_year_stage4_diagnosed(tmp_path):
    make_bfc(tmp_path, n=500)
    checkup = pd.DataFrame({
        "INDI_DSCM_NO": [str(i) for i in range(500)],
        "EXMD_BZ_YYYY": ["2022"] * 500,
        "KDSQC_TOT": [str(i % 10) for i in range(500)],
    })
    (tmp_path / "checkup").mkdir(exist_ok=True)
    checkup.to_parquet(tmp_path / "checkup" / "g1eq_2022.parquet")

    # Claims: 50 individuals with dementia ICD in primary dx, 10 with a
    # non-dementia code. Each individual gets a single claim row.
    claim_ids = [str(i) for i in range(50)] + [str(500 + i) for i in range(10)]
    claims = pd.DataFrame({
        "INDI_DSCM_NO": claim_ids,
        "MDCARE_STRT_YYYYMM": ["202203"] * 60,
        "SICK_SYM1": ["F000"] * 50 + ["J00"] * 10,
        "SICK_SYM2": [""] * 60,
    })
    claims_dir = tmp_path / "claims" / "tbgjme20"
    claims_dir.mkdir(parents=True)
    claims.to_parquet(claims_dir / "202203.parquet")

    results = compute_cascade_year(tmp_path, year=2022, kdsq_cutoff=6)
    stage4 = [r for r in results if r.stage == 4]
    assert len(stage4) == 1
    # Only the 50 dementia-coded individuals also present in BFC count.
    assert stage4[0].n == 50
    assert stage4[0].label == "Diagnosed"
