from __future__ import annotations
from dataclasses import dataclass
import pandas as pd
import statsmodels.api as sm


@dataclass
class ITSResult:
    breakpoint: str    # e.g. "2017-09"
    level_change: float
    trend_change: float
    p_level: float
    p_trend: float
    stage: int


def run_its(
    df: pd.DataFrame,
    y_col: str,
    breakpoint_label: str,
    stage: int,
    maxlags: int = 3,
) -> ITSResult:
    """
    Fit segmented regression ITS model with Newey-West HAC standard errors.

    Model: Y_t = β0 + β1·t + β2·D_t + β3·(t_after)·D_t + ε_t
    where:
      t      = time index
      D_t    = 1 after breakpoint, 0 before
      t_after = (t - T0) * D_t — slope change post-break

    df must have columns: t (int), D (0/1), t_after (int), y_col (float)
    """
    X = sm.add_constant(df[["t", "D", "t_after"]])
    y = df[y_col]
    ols = sm.OLS(y, X).fit(cov_type="HAC", cov_kwds={"maxlags": maxlags})

    level_change = float(ols.params.get("D", 0.0))
    trend_change = float(ols.params.get("t_after", 0.0))
    p_level = float(ols.pvalues.get("D", 1.0))
    p_trend = float(ols.pvalues.get("t_after", 1.0))

    return ITSResult(
        breakpoint=breakpoint_label,
        level_change=round(level_change, 3),
        trend_change=round(trend_change, 3),
        p_level=round(p_level, 4),
        p_trend=round(p_trend, 4),
        stage=stage,
    )
