from __future__ import annotations
import logging
import math
import warnings
from dataclasses import dataclass, field
from pathlib import Path
from typing import List

import duckdb
import pandas as pd

from backend.analysis.nasdek import estimate_stage1
from backend.db.table_registry import (
    DEMENTIA_ICD,
    NASDEK_RATES,
    NASDEK_RATES_2008,
)

logger = logging.getLogger(__name__)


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
    require_drug: bool = True,
    nasdek_year: int | None = None,
    death_exclusion: bool = False,
) -> List[CascadeResult]:
    """
    Compute the 8-stage Cascade for a given year using DuckDB over Parquet.
    Returns list of CascadeResult (stages 1-N, whichever data is available).

    require_drug: if True, dementia definition requires anti-dementia Rx in
        addition to ICD code (affects stage 5+). Currently not implemented —
        a False value is accepted but emits a warning so sensitivity runs
        don't silently report identical results.
    nasdek_year: which NaSDEK vintage rate table to use. None -> latest.
        2008 selects the 2008 survey rates.
    death_exclusion: if True, exclude individuals who died before each stage's
        reference date (competing-risk sensitivity). Requires stages 4+ to be
        implemented before it becomes meaningful — emits a warning otherwise.
    """
    if not require_drug:
        warnings.warn(
            "require_drug=False has no effect: stage 5+ drug requirement "
            "is not yet implemented. Sensitivity variants toggling this "
            "will produce identical results until the logic lands.",
            stacklevel=2,
        )
    if death_exclusion:
        warnings.warn(
            "death_exclusion=True has no effect: stage 1-3 use point-in-time "
            "BFC and checkup data where decedents are already absent. Death "
            "join will land with stages 4+ (diagnosed/treated).",
            stacklevel=2,
        )

    data_dir = Path(data_dir)
    results: List[CascadeResult] = []

    bfc_files = sorted(data_dir.glob(f"bfc/{year}*.parquet"))
    if not bfc_files:
        logger.warning("No BFC parquet files for year=%s under %s", year, data_dir)
        return results

    con = duckdb.connect()
    # Dedup by individual: one row per INDI_DSCM_NO for the reference year.
    # MIN(BYEAR) is deterministic — BYEAR is static per individual, but we
    # pick a specific aggregate rather than ANY_VALUE() for reproducibility.
    bfc_glob = str(data_dir / "bfc" / f"{year}*.parquet")
    bfc_df = con.execute(
        """
        SELECT INDI_DSCM_NO,
               MIN(BYEAR)    AS BYEAR,
               MIN(SEX_TYPE) AS SEX_TYPE
        FROM read_parquet(?)
        GROUP BY INDI_DSCM_NO
        """,
        [bfc_glob],
    ).df()

    nasdek_rates = NASDEK_RATES_2008 if nasdek_year == 2008 else NASDEK_RATES
    stage1_n = estimate_stage1(bfc_df, year, rates=nasdek_rates)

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
    checkup_df = con.execute(
        "SELECT * FROM read_parquet(?)", [checkup_path]
    ).df()

    # Stage 2: unique individuals with any KDSQ record.
    # Count distinct INDI_DSCM_NO, not rows — an individual with multiple
    # checkup years would otherwise be double-counted.
    kdsqc_numeric = pd.to_numeric(checkup_df["KDSQC_TOT"], errors="coerce")
    screened_mask = kdsqc_numeric.notna()
    screened_n = int(checkup_df.loc[screened_mask, "INDI_DSCM_NO"].nunique())
    if screened_n > 0:
        lo, hi = _wilson_ci(screened_n, stage1_n)
        results.append(CascadeResult(
            stage=2, label="Screened", n=screened_n,
            pct_prev=round(screened_n / stage1_n * 100, 1),
            pct_ci_lo=lo, pct_ci_hi=hi, year=year,
            pct_of_prior=round(screened_n / stage1_n * 100, 1)
        ))

        # Stage 3: unique individuals with any Screen-Positive KDSQ-C record.
        pos_mask = kdsqc_numeric >= kdsq_cutoff
        screen_pos_n = int(checkup_df.loc[pos_mask, "INDI_DSCM_NO"].nunique())
        lo3, hi3 = _wilson_ci(screen_pos_n, stage1_n)
        results.append(CascadeResult(
            stage=3, label="Screen-Positive", n=screen_pos_n,
            pct_prev=round(screen_pos_n / stage1_n * 100, 1),
            pct_ci_lo=lo3, pct_ci_hi=hi3, year=year,
            pct_of_prior=round(screen_pos_n / screened_n * 100, 1) if screened_n else 0.0
        ))

    # Stage 4: Diagnosed — any claim in reference year with a dementia ICD
    # in primary or first-secondary diagnosis position (SICK_SYM1/SICK_SYM2).
    # Intersected with the BFC denominator so only individuals in the source
    # population are counted, matching the stage 1-3 base.
    claims_glob = str(data_dir / "claims" / "tbgjme20" / f"{year}*.parquet")
    claims_files = sorted(
        (data_dir / "claims" / "tbgjme20").glob(f"{year}*.parquet")
    ) if (data_dir / "claims" / "tbgjme20").exists() else []
    if claims_files:
        icd_list = ", ".join(f"'{c}'" for c in DEMENTIA_ICD)
        try:
            diagnosed_df = con.execute(
                f"""
                SELECT DISTINCT INDI_DSCM_NO
                FROM read_parquet(?)
                WHERE SICK_SYM1 IN ({icd_list})
                   OR SICK_SYM2 IN ({icd_list})
                """,
                [claims_glob],
            ).df()
            bfc_ids = set(bfc_df["INDI_DSCM_NO"].astype(str))
            diagnosed_ids = set(diagnosed_df["INDI_DSCM_NO"].astype(str))
            diagnosed_n = len(diagnosed_ids & bfc_ids)
        except duckdb.Error as exc:
            logger.warning("Stage 4 diagnosed query failed: %s", exc)
            diagnosed_n = 0

        if diagnosed_n > 0:
            lo4, hi4 = _wilson_ci(diagnosed_n, stage1_n)
            prior_n = results[-1].n if results else stage1_n
            results.append(CascadeResult(
                stage=4, label="Diagnosed", n=diagnosed_n,
                pct_prev=round(diagnosed_n / stage1_n * 100, 1),
                pct_ci_lo=lo4, pct_ci_hi=hi4, year=year,
                pct_of_prior=round(diagnosed_n / prior_n * 100, 1) if prior_n else 0.0,
            ))

    con.close()
    return results
