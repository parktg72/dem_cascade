from __future__ import annotations
import logging
import threading
import uuid
from fastapi import APIRouter, BackgroundTasks
from pydantic import BaseModel
from backend.config import settings
from backend.analysis.cascade import compute_cascade_year
from backend.analysis.sensitivity import run_sensitivity

logger = logging.getLogger(__name__)
router = APIRouter(tags=["analysis"])

_analysis_results: dict = {"status": "idle", "cascade": [], "sensitivity": {}}
_analysis_lock = threading.Lock()


def _results_update(**changes) -> None:
    with _analysis_lock:
        _analysis_results.update(changes)


def _results_snapshot() -> dict:
    with _analysis_lock:
        return dict(_analysis_results)


class AnalysisRequest(BaseModel):
    year: int = 2022
    kdsq_cutoff: int = 6
    mpr_threshold: float = 0.80
    treatment_window_days: int = 180
    include_sensitivity: bool = False


@router.post("/run")
def run_analysis(req: AnalysisRequest, background_tasks: BackgroundTasks):
    _results_update(status="running")

    def run():
        try:
            cascade = compute_cascade_year(
                data_dir=settings.data_dir,
                year=req.year,
                kdsq_cutoff=req.kdsq_cutoff,
                mpr_threshold=req.mpr_threshold,
                treatment_window_days=req.treatment_window_days,
            )
            cascade_payload = [
                {"stage": r.stage, "label": r.label, "n": r.n,
                 "pct_prev": r.pct_prev, "pct_ci_lo": r.pct_ci_lo,
                 "pct_ci_hi": r.pct_ci_hi, "year": r.year}
                for r in cascade
            ]
            sens_payload: dict = {}
            if req.include_sensitivity:
                sens = run_sensitivity(settings.data_dir, req.year)
                sens_payload = {k: len(v) for k, v in sens.items()}
            _results_update(
                cascade=cascade_payload,
                sensitivity=sens_payload,
                status="done",
            )
        except Exception:
            err_id = uuid.uuid4().hex[:8]
            logger.exception("analysis failed [ref=%s]", err_id)
            _results_update(status=f"error (ref {err_id}) — see server log")

    background_tasks.add_task(run)
    return {"success": True, "message": "Analysis started"}


@router.get("/results")
def get_results():
    return _results_snapshot()
