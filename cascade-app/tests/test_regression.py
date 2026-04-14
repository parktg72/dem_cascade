import pandas as pd
import numpy as np
from backend.analysis.regression import RegressionResult, run_logistic

def test_regression_result_fields():
    r = RegressionResult(covariate="age_group", or_val=1.5,
                         ci_lo=1.1, ci_hi=2.0, p_value=0.01, stage=3)
    assert r.or_val == 1.5

def test_run_logistic_returns_results():
    np.random.seed(42)
    n = 500
    df = pd.DataFrame({
        "dropout": np.random.binomial(1, 0.4, n),
        "age_group": np.random.choice(["65-69","70-74","75-79","80+"], n),
        "sex": np.random.choice(["1","2"], n),
        "income_quintile": np.random.choice(["1","2","3","4","5"], n),
    })
    results = run_logistic(df, outcome_col="dropout", stage=3)
    assert isinstance(results, list)
    assert len(results) > 0
    assert all(isinstance(r, RegressionResult) for r in results)
    assert all(r.or_val > 0 for r in results)
