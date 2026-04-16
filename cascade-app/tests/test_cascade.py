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
    df = pd.DataFrame({"BYEAR": [1945, 1950, 1955, 1935, 1930]})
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


def test_stage2_counts_kdsqp_only_participants(tmp_path):
    """Protocol: Stage 2 = took KDSQ-P OR KDSQ-C. KDSQ-P-only (score < 4,
    so KDSQ-C not triggered) must still count as screened."""
    make_bfc(tmp_path, n=500)
    n = 500
    checkup = pd.DataFrame({
        "INDI_DSCM_NO": [str(i) for i in range(n)],
        "EXMD_BZ_YYYY": ["2022"] * n,
        # Everyone has KDSQ-P; only half progressed to KDSQ-C
        "KDSQP_TOT": [str(i % 10) for i in range(n)],
        "KDSQC_TOT": [str(i % 10) if i % 2 == 0 else None for i in range(n)],
    })
    (tmp_path / "checkup").mkdir(exist_ok=True)
    checkup.to_parquet(tmp_path / "checkup" / "g1eq_2022.parquet")
    results = compute_cascade_year(tmp_path, year=2022, kdsq_cutoff=6)
    stage2 = next((r for r in results if r.stage == 2), None)
    assert stage2 is not None
    assert stage2.n == n, f"expected all {n} KDSQ-P takers screened, got {stage2.n}"


def test_stage2_kdsqp_only_without_kdsqc_column(tmp_path):
    """KDSQ-C column absent entirely: Stage 2 still computed from KDSQ-P."""
    make_bfc(tmp_path, n=300)
    checkup = pd.DataFrame({
        "INDI_DSCM_NO": [str(i) for i in range(300)],
        "EXMD_BZ_YYYY": ["2022"] * 300,
        "KDSQP_TOT": [str(i % 5) for i in range(300)],
    })
    (tmp_path / "checkup").mkdir(exist_ok=True)
    checkup.to_parquet(tmp_path / "checkup" / "g1eq_2022.parquet")
    results = compute_cascade_year(tmp_path, year=2022, kdsq_cutoff=6)
    stages = {r.stage for r in results}
    assert 2 in stages
    assert 3 not in stages  # no KDSQ-C column → no Stage 3
