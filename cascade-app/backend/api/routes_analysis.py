from __future__ import annotations
from fastapi import APIRouter, BackgroundTasks
from pydantic import BaseModel
from typing import List, Optional
from backend.config import settings
from backend.analysis.cascade import compute_cascade_year, CascadeResult
from backend.analysis.regression import run_logistic
from backend.analysis.sensitivity import run_sensitivity

router = APIRouter(tags=["analysis"])

_analysis_results: dict = {"status": "idle", "cascade": [], "sensitivity": {}}


class AnalysisRequest(BaseModel):
    year: int = 2022
    kdsq_cutoff: int = 6
    mpr_threshold: float = 0.80
    treatment_window_days: int = 180
    run_sensitivity: bool = False


@router.post("/run")
def run_analysis(req: AnalysisRequest, background_tasks: BackgroundTasks):
    _analysis_results["status"] = "running"

    def run():
        try:
            cascade = compute_cascade_year(
                data_dir=settings.data_dir,
                year=req.year,
                kdsq_cutoff=req.kdsq_cutoff,
                mpr_threshold=req.mpr_threshold,
                treatment_window_days=req.treatment_window_days,
            )
            _analysis_results["cascade"] = [
                {"stage": r.stage, "label": r.label, "n": r.n,
                 "pct_prev": r.pct_prev, "pct_ci_lo": r.pct_ci_lo,
                 "pct_ci_hi": r.pct_ci_hi, "year": r.year}
                for r in cascade
            ]
            if req.run_sensitivity:
                sens = run_sensitivity(settings.data_dir, req.year)
                _analysis_results["sensitivity"] = {
                    k: len(v) for k, v in sens.items()
                }
            _analysis_results["status"] = "done"
        except Exception as e:
            _analysis_results["status"] = f"error: {e}"

    background_tasks.add_task(run)
    return {"success": True, "message": "Analysis started"}


@router.get("/results")
def get_results():
    return _analysis_results
