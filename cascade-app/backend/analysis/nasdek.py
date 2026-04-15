from __future__ import annotations
import logging
from typing import Mapping
import pandas as pd
from backend.db.table_registry import NASDEK_RATES

logger = logging.getLogger(__name__)


def estimate_stage1(
    pop_df: pd.DataFrame,
    year: int,
    rates: Mapping[tuple, float] | None = None,
) -> int:
    """
    Apply NaSDEK prevalence rates to a population snapshot.

    pop_df must have column BYEAR (birth year as int or str). When the rate
    table is keyed by (age_lo, age_hi, sex) (NaSDEK 2016 default), pop_df
    must additionally have SEX_TYPE ("1"=male, "2"=female, NHIS convention).
    Age-only tables (e.g. NaSDEK 2008 vintage) keyed by (age_lo, age_hi)
    are still accepted for sensitivity runs.

    Returns estimated prevalent dementia count, rounded once at the end so
    per-bin truncation doesn't accumulate a systematic downward bias.
    """
    active_rates = rates if rates is not None else NASDEK_RATES
    if not active_rates:
        return 0

    byear = pop_df["BYEAR"].astype(int)
    age = year - byear

    sample_key = next(iter(active_rates.keys()))
    sex_specific = len(sample_key) == 3

    total = 0.0
    if sex_specific:
        sex = pop_df["SEX_TYPE"].astype(str)
        known_sex = sex.isin({k[2] for k in active_rates.keys()})
        # BFC population should be exclusively male/female per NHIS schema.
        # Anything else (NULL, corrupted row, unexpected code) would be
        # silently dropped by the per-cell masks below, producing a low
        # stage1_n without any signal — warn so operators can investigate.
        unknown_in_range = int(
            ((age >= 65) & (age <= 120) & ~known_sex).sum()
        )
        if unknown_in_range:
            logger.warning(
                "estimate_stage1: %d individuals aged 65-120 have SEX_TYPE "
                "outside the rate table and are excluded from stage 1.",
                unknown_in_range,
            )
        for (age_lo, age_hi, sex_code), rate in active_rates.items():
            mask = (age >= age_lo) & (age <= age_hi) & (sex == sex_code)
            total += int(mask.sum()) * rate
    else:
        for (age_lo, age_hi), rate in active_rates.items():
            mask = (age >= age_lo) & (age <= age_hi)
            total += int(mask.sum()) * rate
    return int(round(total))
