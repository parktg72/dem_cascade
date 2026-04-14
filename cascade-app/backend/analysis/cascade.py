from __future__ import annotations
from dataclasses import dataclass, field
from pathlib import Path
from typing import List
import math
import duckdb
import pandas as pd
from backend.analysis.nasdek import estimate_stage1


@dataclass
class CascadeResult:
    stage: int
    label: str
    n: int
    pct_prev: float        # % of Stage 1
    pct_ci_lo: float       # Wilson CI lower
    pct_ci_hi: float       # Wilson CI upper
    year: int
    pct_of_prior: float = 0.0  # % of previous stage


def _wilson_ci(k: int, n: int, z: float = 1.96):
    """Wilson score interval for proportion k/n."""
    if n == 0:
        return 0.0, 0.0
    p = min(1.0, k / n)  # clamp: screened can exceed NaSDEK estimate
    denom = 1 + z**2 / n
    centre = (p + z**2 / (2 * n)) / denom
    margin = (z * math.sqrt(p * (1 - p) / n + z**2 / (4 * n**2))) / denom
    return max(0.0, (centre - margin) * 100), min(100.0, (centre + margin) * 100)


def compute_cascade_year(
    data_dir: Path,
    year: int,
    kdsq_cutoff: int = 6,
    mpr_threshold: float = 0.80,
    treatment_window_days: int = 180,
) -> List[CascadeResult]:
    """
    Compute the 8-stage Cascade for a given year using DuckDB over Parquet.
    Returns list of CascadeResult (stages 1-N, whichever data is available).
    """
    data_dir = Path(data_dir)
    results: List[CascadeResult] = []

    # Stage 1: Estimated Prevalent Population (NaSDEK)
    bfc_files = list(data_dir.glob(f"bfc/{year}*.parquet"))
    if not bfc_files:
        # Fallback: try any bfc file
        bfc_files = list(data_dir.glob("bfc/*.parquet"))

    if not bfc_files:
        return results

    con = duckdb.connect()
    bfc_df = con.execute(
        f"SELECT * FROM read_parquet('{str(data_dir / 'bfc' / '*.parquet')}')"
    ).df()
    stage1_n = estimate_stage1(bfc_df, year)

    if stage1_n == 0:
        con.close()
        return results

    r1 = CascadeResult(stage=1, label="Estimated Prevalent", n=stage1_n,
                       pct_prev=100.0, pct_ci_lo=100.0, pct_ci_hi=100.0,
                       year=year, pct_of_prior=100.0)
    results.append(r1)

    # Stage 2: Screened (KDSQ-C present in checkup)
    checkup_files = list(data_dir.glob(f"checkup/g1eq_{year}.parquet"))
    if not checkup_files:
        con.close()
        return results

    checkup_path = str(checkup_files[0])
    checkup_df = con.execute(f"SELECT * FROM read_parquet('{checkup_path}')").df()

    # Stage 2: has any KDSQ record
    screened_n = len(checkup_df[checkup_df["KDSQC_TOT"].notna()])
    if screened_n > 0:
        lo, hi = _wilson_ci(screened_n, stage1_n)
        results.append(CascadeResult(
            stage=2, label="Screened", n=screened_n,
            pct_prev=round(screened_n / stage1_n * 100, 1),
            pct_ci_lo=lo, pct_ci_hi=hi, year=year,
            pct_of_prior=round(screened_n / stage1_n * 100, 1)
        ))

        # Stage 3: Screen-Positive (KDSQ-C >= cutoff)
        kdsqc_numeric = pd.to_numeric(checkup_df["KDSQC_TOT"], errors="coerce")
        screen_pos_n = int((kdsqc_numeric >= kdsq_cutoff).sum())
        lo3, hi3 = _wilson_ci(screen_pos_n, stage1_n)
        results.append(CascadeResult(
            stage=3, label="Screen-Positive", n=screen_pos_n,
            pct_prev=round(screen_pos_n / stage1_n * 100, 1),
            pct_ci_lo=lo3, pct_ci_hi=hi3, year=year,
            pct_of_prior=round(screen_pos_n / screened_n * 100, 1) if screened_n else 0.0
        ))

    con.close()
    return results
