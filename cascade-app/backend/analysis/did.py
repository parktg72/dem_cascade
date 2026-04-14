from __future__ import annotations
from dataclasses import dataclass
import pandas as pd
import statsmodels.api as sm


@dataclass
class DIDResult:
    att: float        # Average Treatment Effect on Treated
    ci_lo: float      # 95% CI lower
    ci_hi: float      # 95% CI upper
    p_value: float
    stage: int


def run_did(
    df: pd.DataFrame,
    y_col: str,
    stage: int,
    treated_col: str = "treated",
    post_col: str = "post",
) -> DIDResult:
    """
    Difference-in-Differences model.
    Treated: low income (quintile 1-2) + rural
    Control: high income (quintile 9-10) + metropolitan

    df must have columns: y_col, treated (0/1), post (0/1)
    Interaction term treated*post gives the ATT.
    """
    df = df.copy()
    df["interaction"] = df[treated_col] * df[post_col]

    X = sm.add_constant(df[[post_col, treated_col, "interaction"]])
    y = df[y_col]
    model = sm.OLS(y, X).fit(cov_type="HC3")

    att = float(model.params.get("interaction", 0.0))
    conf = model.conf_int()
    ci_lo = float(conf.loc["interaction", 0]) if "interaction" in conf.index else 0.0
    ci_hi = float(conf.loc["interaction", 1]) if "interaction" in conf.index else 0.0
    p_val = float(model.pvalues.get("interaction", 1.0))

    return DIDResult(
        att=round(att, 3),
        ci_lo=round(ci_lo, 3),
        ci_hi=round(ci_hi, 3),
        p_value=round(p_val, 4),
        stage=stage,
    )
