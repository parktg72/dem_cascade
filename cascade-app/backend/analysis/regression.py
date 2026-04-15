from __future__ import annotations
from dataclasses import dataclass
from typing import List
import numpy as np
import pandas as pd
import statsmodels.formula.api as smf


# Columns never usable as covariates: identifiers, join keys, timestamps.
_ID_COLUMN_BLOCKLIST = {
    "INDI_DSCM_NO", "EXMDM_NO", "EXMDM_SEQ", "HMC_NO",
    "STD_YYYYMM", "STD_YYYY", "EXMD_BZ_YYYY",
    "MDCARE_STRT_YYYYMM", "MDCARE_STRT_DT", "LAST_LDN_DTTM",
    "HME_DT", "EXMDRST_JUDG_DT", "EXMDRST_NTC_DT",
}


@dataclass
class RegressionResult:
    covariate: str
    or_val: float      # Odds Ratio
    ci_lo: float       # 95% CI lower
    ci_hi: float       # 95% CI upper
    p_value: float
    stage: int


def run_logistic(
    df: pd.DataFrame,
    outcome_col: str,
    stage: int,
    covariates: List[str] | None = None,
) -> List[RegressionResult]:
    """
    Run multivariable logistic regression predicting dropout at a cascade stage.
    Categorical variables are auto-detected (non-numeric columns).
    Returns list of RegressionResult for each covariate level.
    """
    if covariates is None:
        covariates = [
            c for c in df.columns
            if c != outcome_col and c not in _ID_COLUMN_BLOCKLIST
        ]

    # Build formula with C() for categoricals
    terms = []
    for col in covariates:
        if pd.api.types.is_numeric_dtype(df[col]):
            terms.append(col)
        else:
            terms.append(f"C({col})")

    if not terms:
        return []

    formula = f"{outcome_col} ~ " + " + ".join(terms)

    try:
        model = smf.logit(formula, data=df).fit(disp=False)
    except Exception:
        return []

    results = []
    params = model.params
    conf = model.conf_int()
    pvals = model.pvalues

    for name in params.index:
        if name == "Intercept":
            continue
        or_val = float(np.exp(params[name]))
        ci_lo = float(np.exp(conf.loc[name, 0]))
        ci_hi = float(np.exp(conf.loc[name, 1]))
        p_val = float(pvals[name])
        results.append(RegressionResult(
            covariate=name,
            or_val=round(or_val, 3),
            ci_lo=round(ci_lo, 3),
            ci_hi=round(ci_hi, 3),
            p_value=round(p_val, 4),
            stage=stage,
        ))

    return results
