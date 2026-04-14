"""
Integration smoke test — runs the full pipeline with mock HANA data.
Tests that all modules wire together correctly without a real DB.
"""
import pytest
import pandas as pd
import numpy as np
from pathlib import Path
from unittest.mock import MagicMock, patch
from backend.extractor.cohort import CohortCondition
from backend.extractor.monthly import extract_bfc_monthly
from backend.extractor.checkup_merge import extract_checkup_year
from backend.analysis.cascade import compute_cascade_year
from backend.analysis.regression import run_logistic
from backend.analysis.its import run_its
from backend.analysis.did import run_did
from backend.reporter.figures import fig_waterfall
from backend.reporter.exporter import build_output_package


def make_mock_bfc(data_dir: Path, n: int = 2000):
    """Create synthetic BFC Parquet files for 2022-01 and 2022-02."""
    for yyyymm in ["202201", "202202"]:
        df = pd.DataFrame({
            "STD_YYYYMM": [yyyymm] * n,
            "INDI_DSCM_NO": [str(i) for i in range(n)],
            "BYEAR": [str(1940 + (i % 25)) for i in range(n)],
            "SEX_TYPE": ["1" if i % 2 == 0 else "2" for i in range(n)],
            "GAIBJA_TYPE": ["1" if i % 3 == 0 else "2" for i in range(n)],
            "RVSN_ADDR_CD": ["11110"] * n,
            "CALC_CTRB_VTILE_FD": [str((i % 10) + 1) for i in range(n)],
        })
        path = data_dir / "bfc" / f"{yyyymm}.parquet"
        path.parent.mkdir(parents=True, exist_ok=True)
        df.to_parquet(path)
    return n


def make_mock_checkup(data_dir: Path, n: int = 2000):
    """Create synthetic checkup Parquet file for 2022."""
    df = pd.DataFrame({
        "INDI_DSCM_NO": [str(i) for i in range(n)],
        "EXMD_BZ_YYYY": ["2022"] * n,
        "KDSQC_TOT": [str(i % 10) for i in range(n)],  # scores 0-9
    })
    path = data_dir / "checkup" / "g1eq_2022.parquet"
    path.parent.mkdir(parents=True, exist_ok=True)
    df.to_parquet(path)


def test_full_pipeline_smoke(tmp_path):
    """
    End-to-end smoke test:
    1. Create synthetic BFC + checkup Parquet data
    2. Run cascade computation
    3. Run logistic regression on synthetic data
    4. Run ITS model
    5. Run DiD model
    6. Generate waterfall figure
    7. Build output package
    """
    # 1. Setup synthetic data
    n = make_mock_bfc(tmp_path)
    make_mock_checkup(tmp_path)

    # 2. Cascade
    cascade = compute_cascade_year(tmp_path, year=2022, kdsq_cutoff=6)
    assert len(cascade) >= 1, "Should have at least Stage 1"
    assert cascade[0].stage == 1
    assert cascade[0].n > 0

    # 3. Logistic regression
    np.random.seed(42)
    lr_df = pd.DataFrame({
        "dropout": np.random.binomial(1, 0.4, 500),
        "age_group": np.random.choice(["65-69", "70-74", "75+"], 500),
        "sex": np.random.choice(["1", "2"], 500),
    })
    reg_results = run_logistic(lr_df, outcome_col="dropout", stage=3)
    assert isinstance(reg_results, list)

    # 4. ITS
    np.random.seed(42)
    n_t = 60
    its_df = pd.DataFrame({
        "t": range(n_t),
        "D": [1 if t >= 36 else 0 for t in range(n_t)],
        "t_after": [max(0, t - 36) for t in range(n_t)],
        "y": [50 + 0.1*t + np.random.normal(0, 2) for t in range(n_t)],
    })
    its_result = run_its(its_df, y_col="y", breakpoint_label="2017-09", stage=3)
    assert its_result.breakpoint == "2017-09"

    # 5. DiD
    did_df = pd.DataFrame({
        "y": np.random.normal(50, 10, 300),
        "post": np.random.binomial(1, 0.5, 300),
        "treated": np.random.binomial(1, 0.5, 300),
    })
    did_result = run_did(did_df, y_col="y", stage=5)
    assert did_result is not None

    # 6. Figure generation
    if len(cascade) >= 1:
        fig_path = tmp_path / "waterfall_test.png"
        fig_waterfall(cascade, fig_path, journal="jama")
        assert fig_path.exists()
        assert fig_path.stat().st_size > 0

    # 7. Output package
    out_dir = build_output_package(tmp_path / "output",
                                    run_params={"year": 2022, "journal": "jama"})
    assert out_dir.exists()
    assert (out_dir / "figures").exists()
    assert (out_dir / "tables").exists()
    assert (out_dir / "analysis_log.txt").exists()
    log_content = (out_dir / "analysis_log.txt").read_text()
    assert "2022" in log_content
