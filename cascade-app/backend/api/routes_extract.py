from __future__ import annotations
import asyncio
import json
from fastapi import APIRouter, BackgroundTasks
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from typing import List, Optional
from backend.api.routes_db import get_client
from backend.config import settings
from backend.extractor.cohort import CohortCondition
from backend.extractor.monthly import extract_claims_monthly, extract_bfc_monthly
from backend.extractor.checkup_merge import extract_checkup_year
from backend.extractor.yearly import extract_yearly
from backend.extractor.full import extract_full

router = APIRouter(tags=["extract"])

# Progress state (single-user desktop)
_progress: dict = {"running": False, "done": 0, "total": 0, "current": ""}


class CohortRequest(BaseModel):
    age_min: int = 65
    age_max: int = 99
    sex: Optional[str] = None
    icd_codes: List[str] = []
    icd_match: str = "any"
    icd_positions: List[int] = [1, 2]
    insurance_types: Optional[List[str]] = None
    custom_sql: Optional[str] = None
    start_yyyymm: str = "200901"
    end_yyyymm: str = "202312"
    salt: str = "cascade_salt_2024"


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
        insurance_types=req.insurance_types, custom_sql=req.custom_sql,
    )
    months = _months_range(req.start_yyyymm, req.end_yyyymm)
    _progress.update({"running": True, "done": 0, "total": len(months) * 2, "current": "Starting BFC extraction"})

    def run():
        for yyyymm in months:
            _progress["current"] = f"BFC {yyyymm}"
            extract_bfc_monthly(client, yyyymm, condition, req.salt, settings.data_dir)
            _progress["done"] += 1
        for yyyymm in months:
            for tbl in ["tbgjme20", "tbgjme30", "tbgjme40", "tbgjme60"]:
                _progress["current"] = f"claims/{tbl} {yyyymm}"
                extract_claims_monthly(client, tbl, yyyymm, condition, settings.data_dir)
            _progress["done"] += 1
        _progress["running"] = False
        _progress["current"] = "Done"

    background_tasks.add_task(run)
    return {"success": True, "months": len(months)}


@router.post("/checkup")
def extract_checkup(background_tasks: BackgroundTasks,
                    start_year: int = 2002, end_year: int = 2023):
    client = get_client()
    if not client:
        return {"success": False, "error": "Not connected"}
    years = list(range(start_year, end_year + 1))
    _progress.update({"running": True, "done": 0, "total": len(years), "current": "checkup"})

    def run():
        for yr in years:
            _progress["current"] = f"checkup {yr}"
            extract_checkup_year(client, yr, settings.data_dir)
            _progress["done"] += 1
        _progress.update({"running": False, "current": "Done"})

    background_tasks.add_task(run)
    return {"success": True, "years": len(years)}


@router.post("/full")
def extract_full_tables(background_tasks: BackgroundTasks):
    client = get_client()
    if not client:
        return {"success": False, "error": "Not connected"}
    tables = ["death", "ltc_billing", "ltc_institution", "ltc_assessment", "ltc_needs"]
    _progress.update({"running": True, "done": 0, "total": len(tables), "current": "full tables"})

    def run():
        for tbl in tables:
            _progress["current"] = f"{tbl}"
            extract_full(client, tbl, settings.data_dir)
            _progress["done"] += 1
        _progress.update({"running": False, "current": "Done"})

    background_tasks.add_task(run)
    return {"success": True, "tables": tables}


@router.get("/status")
def extraction_status():
    return _progress


@router.get("/status/stream")
async def extraction_status_stream():
    """SSE endpoint for real-time progress streaming."""
    async def event_generator():
        while True:
            data = json.dumps(_progress)
            yield f"data: {data}\n\n"
            if not _progress.get("running"):
                break
            await asyncio.sleep(0.5)
    return StreamingResponse(event_generator(), media_type="text/event-stream")
