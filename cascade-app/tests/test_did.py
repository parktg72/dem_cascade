import pandas as pd
import numpy as np
from backend.analysis.did import DIDResult, run_did


def test_did_result_fields():
    r = DIDResult(att=2.5, ci_lo=0.5, ci_hi=4.5, p_value=0.03, stage=5)
    assert r.att == 2.5


def test_run_did_returns_result():
    np.random.seed(42)
    n = 200
    post = np.random.binomial(1, 0.5, n)
    treated = np.random.binomial(1, 0.5, n)
    # Simple DID: outcome = 2 + 1*post + 3*treated + 2*post*treated + noise
    y = 2 + 1*post + 3*treated + 2*post*treated + np.random.normal(0, 1, n)
    df = pd.DataFrame({"y": y, "post": post, "treated": treated})
    result = run_did(df, y_col="y", stage=5)
    assert isinstance(result, DIDResult)
    assert result.att != 0.0
