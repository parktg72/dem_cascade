from __future__ import annotations
import logging
from fastapi import APIRouter, BackgroundTasks
from pydantic import BaseModel, field_validator
from typing import List, Optional
from backend.config import settings
from backend.analysis.cascade import compute_cascade_year, CascadeResult
from backend.analysis.regression import run_logistic
from backend.analysis.sensitivity import run_sensitivity

router = APIRouter(tags=["analysis"])
logger = logging.getLogger(__name__)

_analysis_results: dict = {
    "status": "idle",
    "cascade": [],
    "sensitivity": {},
    "error_message": "",
}


class AnalysisRequest(BaseModel):
    year: int = 2022
    kdsq_cutoff: int = 6
    mpr_threshold: float = 0.80
    treatment_window_days: int = 180
    run_sensitivity: bool = False

    @field_validator("year")
    @classmethod
    def year_range(cls, v: int) -> int:
        if not (2002 <= v <= 2030):
            raise ValueError(f"분석 연도는 2002~2030 범위여야 합니다. (입력값: {v})")
        return v

    @field_validator("kdsq_cutoff")
    @classmethod
    def cutoff_range(cls, v: int) -> int:
        if not (1 <= v <= 15):
            raise ValueError("KDSQ-C cutoff은 1~15 범위여야 합니다.")
        return v


@router.post("/run")
def run_analysis(req: AnalysisRequest, background_tasks: BackgroundTasks):
    _analysis_results.update({
        "status": "running",
        "cascade": [],
        "sensitivity": {},
        "error_message": "",
    })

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
            if not cascade:
                _analysis_results["status"] = "done"
                _analysis_results["error_message"] = (
                    "분석 데이터가 없습니다. 해당 연도의 데이터가 추출되었는지 확인하세요."
                )
                return
            if req.run_sensitivity:
                sens = run_sensitivity(settings.data_dir, req.year)
                _analysis_results["sensitivity"] = {
                    k: len(v) for k, v in sens.items()
                }
            _analysis_results["status"] = "done"
        except Exception as e:
            logger.exception("Analysis failed for year=%s", req.year)
            _analysis_results["status"] = "error"
            _analysis_results["error_message"] = (
                "분석 중 오류가 발생했습니다. 추출 데이터를 확인하세요."
            )

    background_tasks.add_task(run)
    return {"success": True, "message": "분석을 시작합니다."}


@router.get("/results")
def get_results():
    return _analysis_results
