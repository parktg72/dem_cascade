from __future__ import annotations
import pandas as pd
from backend.db.table_registry import NASDEK_RATES


def estimate_stage1(pop_df: pd.DataFrame, year: int) -> int:
    """
    Apply NaSDEK age-sex specific prevalence rates to population.
    pop_df must have column BYEAR (birth year as int or str).
    Returns estimated prevalent dementia count.

    Rates by age group:
      65-69: 4.2%, 70-74: 8.0%, 75-79: 14.5%, 80-84: 24.0%, 85+: 41.5%
    """
    total = 0
    byear = pop_df["BYEAR"].astype(int)
    for (age_lo, age_hi), rate in NASDEK_RATES.items():
        age = year - byear
        mask = (age >= age_lo) & (age <= age_hi)
        total += int(mask.sum() * rate)
    return total
