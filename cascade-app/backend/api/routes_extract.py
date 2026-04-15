from __future__ import annotations
import asyncio
import json
import logging
import threading
import uuid
from fastapi import APIRouter, BackgroundTasks
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from typing import Callable, List, Optional
from backend.api.routes_db import get_client
from backend.config import settings
from backend.extractor.cohort import CohortCondition
from backend.extractor.monthly import extract_claims_monthly, extract_bfc_monthly
from backend.extractor.checkup_merge import extract_checkup_year
from backend.extractor.yearly import extract_yearly
from backend.extractor.full import extract_full

logger = logging.getLogger(__name__)
router = APIRouter(tags=["extract"])

# Progress state (single-user desktop) — guarded by lock because background
# tasks and SSE readers touch it from different threads.
_progress: dict = {
    "running": False, "done": 0, "total": 0, "current": "", "error": None,
}
_progress_lock = threading.Lock()


def _progress_update(**changes) -> None:
    with _progress_lock:
        _progress.update(changes)


def _progress_increment(field: str = "done", step: int = 1) -> None:
    with _progress_lock:
        _progress[field] = _progress.get(field, 0) + step


def _progress_snapshot() -> dict:
    with _progress_lock:
        return dict(_progress)


def _try_acquire(total: int, current: str) -> bool:
    """Atomically transition from idle to running. Returns False if busy."""
    with _progress_lock:
        if _progress.get("running"):
            return False
        _progress.update(
            running=True, done=0, total=total, current=current, error=None,
        )
        return True


def _run_guarded(job: Callable[[], None]) -> None:
    """Run a background extraction job with uniform error handling."""
    try:
        job()
        _progress_update(running=False, current="Done")
    except Exception:
        err_id = uuid.uuid4().hex[:8]
        logger.exception("extraction failed [ref=%s]", err_id)
        _progress_update(
            running=False,
            current=f"error (ref {err_id})",
            error=f"error (ref {err_id}) — see server log",
        )


class CohortRequest(BaseModel):
    age_min: int = 65
    age_max: int = 99
    sex: Optional[str] = None
    icd_codes: List[str] = []
    icd_match: str = "any"
    icd_positions: List[int] = [1, 2]
    insurance_types: Optional[List[str]] = None
    start_yyyymm: str = "200901"
    end_yyyymm: str = "202312"


def _months_range(start: str, end: str) -> List[str]:
    months = []
    sy, sm = int(start[:4]), int(start[4:])
    ey, em = int(end[:4]), int(end[4:])
    y, m = sy, sm
    while (y, m) <= (ey, em):
        months.append(f"{y}{m:02d}")
        m += 1
        if m > 12:
            m, y = 1, y + 1
    return months


@router.post("/cohort")
def extract_cohort(req: CohortRequest, background_tasks: BackgroundTasks):
    client = get_client()
    if not client:
        return {"success": False, "error": "Not connected to HANA"}
    condition = CohortCondition(
        age_min=req.age_min, age_max=req.age_max, sex=req.sex,
        icd_codes=req.icd_codes, icd_match=req.icd_match,
        icd_positions=req.icd_positions,
        insurance_types=req.insurance_types,
    )
    months = _months_range(req.start_yyyymm, req.end_yyyymm)
    if not _try_acquire(total=len(months) * 2, current="Starting BFC extraction"):
        return {"success": False, "error": "Another extraction is already running"}

    def job():
        for yyyymm in months:
            _progress_update(current=f"BFC {yyyymm}")
            extract_bfc_monthly(
                client, yyyymm, condition, settings.cascade_salt, settings.data_dir
            )
            _progress_increment()
        for yyyymm in months:
            for tbl in ["tbgjme20", "tbgjme30", "tbgjme40", "tbgjme60"]:
                _progress_update(current=f"claims/{tbl} {yyyymm}")
                extract_claims_monthly(client, tbl, yyyymm, condition, settings.data_dir)
            _progress_increment()

    background_tasks.add_task(_run_guarded, job)
    return {"success": True, "months": len(months)}


@router.post("/checkup")
def extract_checkup(background_tasks: BackgroundTasks,
                    start_year: int = 2002, end_year: int = 2023):
    client = get_client()
    if not client:
        return {"success": False, "error": "Not connected"}
    years = list(range(start_year, end_year + 1))
    if not _try_acquire(total=len(years), current="checkup"):
        return {"success": False, "error": "Another extraction is already running"}

    def job():
        for yr in years:
            _progress_update(current=f"checkup {yr}")
            extract_checkup_year(client, yr, settings.data_dir)
            _progress_increment()

    background_tasks.add_task(_run_guarded, job)
    return {"success": True, "years": len(years)}


@router.post("/full")
def extract_full_tables(background_tasks: BackgroundTasks):
    client = get_client()
    if not client:
        return {"success": False, "error": "Not connected"}
    tables = ["death", "ltc_billing", "ltc_institution", "ltc_assessment", "ltc_needs"]
    if not _try_acquire(total=len(tables), current="full tables"):
        return {"success": False, "error": "Another extraction is already running"}

    def job():
        for tbl in tables:
            _progress_update(current=f"{tbl}")
            extract_full(client, tbl, settings.data_dir)
            _progress_increment()

    background_tasks.add_task(_run_guarded, job)
    return {"success": True, "tables": tables}


@router.get("/status")
def extraction_status():
    return _progress_snapshot()


@router.get("/status/stream")
async def extraction_status_stream():
    """SSE endpoint for real-time progress streaming."""
    async def event_generator():
        while True:
            snap = _progress_snapshot()
            yield f"data: {json.dumps(snap)}\n\n"
            if not snap.get("running"):
                break
            await asyncio.sleep(0.5)
    return StreamingResponse(event_generator(), media_type="text/event-stream")
