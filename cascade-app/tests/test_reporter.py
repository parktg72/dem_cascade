import pytest
from pathlib import Path
from unittest.mock import patch
import pandas as pd
from backend.analysis.cascade import CascadeResult
from backend.reporter.figures import fig_waterfall, fig_timeseries

def make_results(n=5):
    return [
        CascadeResult(stage=i+1,
                      label=f"Stage {i+1}",
                      n=1000 - i*100,
                      pct_prev=100.0 - i*10,
                      pct_ci_lo=95.0 - i*10,
                      pct_ci_hi=100.0 - i*9,
                      year=2022,
                      pct_of_prior=90.0)
        for i in range(n)
    ]

def test_fig_waterfall_creates_file(tmp_path):
    results = make_results()
    out = tmp_path / "waterfall.png"
    fig_waterfall(results, out, journal="jama")
    assert out.exists()
    assert out.stat().st_size > 0

def test_fig_timeseries_creates_file(tmp_path):
    series = {
        2020: make_results(3),
        2021: make_results(3),
        2022: make_results(3),
    }
    out = tmp_path / "timeseries.png"
    fig_timeseries(series, out, journal="jama")
    assert out.exists()
    assert out.stat().st_size > 0
