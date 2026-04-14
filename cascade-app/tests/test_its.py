import pandas as pd
import numpy as np
from backend.analysis.its import ITSResult, run_its


def test_its_result_fields():
    r = ITSResult(breakpoint="2017-09", level_change=5.2, trend_change=-0.3,
                  p_level=0.01, p_trend=0.05, stage=3)
    assert r.level_change == 5.2


def test_run_its_returns_result():
    np.random.seed(42)
    n = 60  # 5 years monthly
    time = list(range(n))
    # breakpoint at t=36 (2017-01 if starting 2012)
    bp = 36
    df = pd.DataFrame({
        "t": time,
        "D": [1 if t >= bp else 0 for t in time],
        "t_after": [max(0, t - bp) for t in time],
        "y": [50 + 0.1*t + (5 if t >= bp else 0) + np.random.normal(0, 2) for t in time],
    })
    result = run_its(df, y_col="y", breakpoint_label="2017-09", stage=3)
    assert isinstance(result, ITSResult)
    assert result.breakpoint == "2017-09"
