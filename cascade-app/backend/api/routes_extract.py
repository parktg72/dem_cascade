from __future__ import annotations
import asyncio
import json
import logging
import re
from fastapi import APIRouter, BackgroundTasks
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, field_validator, model_validator
from typing import List, Optional
from backend.api.routes_db import get_client
from backend.config import settings
from backend.extractor.cohort import CohortCondition
from backend.extractor.monthly import extract_claims_monthly, extract_bfc_monthly
from backend.extractor.checkup_merge import extract_checkup_year
from backend.extractor.yearly import extract_yearly
from backend.extractor.full import extract_full

router = APIRouter(tags=["extract"])
logger = logging.getLogger(__name__)

_progress: dict = {"running": False, "done": 0, "total": 0, "current": "", "error": ""}

YYYYMM_RE = re.compile(r"^\d{4}(0[1-9]|1[0-2])$")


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

    @field_validator("age_min", "age_max")
    @classmethod
    def age_range(cls, v: int) -> int:
        if not (0 <= v <= 120):
            raise ValueError("연령은 0~120 범위여야 합니다.")
        return v

    @model_validator(mode="after")
    def age_order(self):
        if self.age_min > self.age_max:
            raise ValueError(
                f"최소 연령({self.age_min})이 최대 연령({self.age_max})보다 클 수 없습니다."
            )
        return self

    @field_validator("start_yyyymm", "end_yyyymm")
    @classmethod
    def yyyymm_format(cls, v: str) -> str:
        if not YYYYMM_RE.match(v):
            raise ValueError(f"날짜 형식이 올바르지 않습니다: '{v}' (YYYYMM, 예: 200901)")
        return v

    @model_validator(mode="after")
    def date_order(self):
        if self.start_yyyymm > self.end_yyyymm:
            raise ValueError(
                f"시작일({self.start_yyyymm})이 종료일({self.end_yyyymm})보다 늦을 수 없습니다."
            )
        return self

    @field_validator("icd_codes")
    @classmethod
    def icd_format(cls, v: List[str]) -> List[str]:
        icd_re = re.compile(r"^[A-Z]\d{2,5}$")
        for code in v:
            if not icd_re.match(code):
                raise ValueError(f"유효하지 않은 ICD 코드: '{code}' (예: F00, G300)")
        return v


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
        return {"success": False, "error": "DB에 연결되어 있지 않습니다. 먼저 DB Connection에서 연결하세요."}
    condition = CohortCondition(
        age_min=req.age_min, age_max=req.age_max, sex=req.sex,
        icd_codes=req.icd_codes, icd_match=req.icd_match,
        icd_positions=req.icd_positions,
        insurance_types=req.insurance_types, custom_sql=req.custom_sql,
    )
    months = _months_range(req.start_yyyymm, req.end_yyyymm)
    _progress.update({"running": True, "done": 0, "total": len(months) * 2,
                      "current": "추출 준비 중...", "error": ""})

    def run():
        try:
            for yyyymm in months:
                _progress["current"] = f"BFC {yyyymm}"
                extract_bfc_monthly(client, yyyymm, condition, req.salt, settings.data_dir)
                _progress["done"] += 1
            for yyyymm in months:
                for tbl in ["tbgjme20", "tbgjme30", "tbgjme40", "tbgjme60"]:
                    _progress["current"] = f"claims/{tbl} {yyyymm}"
                    extract_claims_monthly(client, tbl, yyyymm, condition, settings.data_dir)
                _progress["done"] += 1
            _progress["current"] = "완료"
        except Exception as e:
            logger.exception("Cohort extraction failed")
            _progress["error"] = "추출 중 오류가 발생했습니다. DB 연결 상태를 확인하세요."
        finally:
            _progress["running"] = False

    background_tasks.add_task(run)
    return {"success": True, "months": len(months)}


@router.post("/checkup")
def extract_checkup(background_tasks: BackgroundTasks,
                    start_year: int = 2002, end_year: int = 2023):
    client = get_client()
    if not client:
        return {"success": False, "error": "DB에 연결되어 있지 않습니다."}
    years = list(range(start_year, end_year + 1))
    _progress.update({"running": True, "done": 0, "total": len(years),
                      "current": "건강검진 추출 시작", "error": ""})

    def run():
        try:
            for yr in years:
                _progress["current"] = f"건강검진 {yr}"
                extract_checkup_year(client, yr, settings.data_dir)
                _progress["done"] += 1
            _progress["current"] = "완료"
        except Exception as e:
            logger.exception("Checkup extraction failed")
            _progress["error"] = "건강검진 추출 중 오류가 발생했습니다. DB 연결을 확인하세요."
        finally:
            _progress["running"] = False

    background_tasks.add_task(run)
    return {"success": True, "years": len(years)}


@router.post("/full")
def extract_full_tables(background_tasks: BackgroundTasks):
    client = get_client()
    if not client:
        return {"success": False, "error": "DB에 연결되어 있지 않습니다."}
    tables = ["death", "ltc_billing", "ltc_institution", "ltc_assessment", "ltc_needs"]
    _progress.update({"running": True, "done": 0, "total": len(tables),
                      "current": "전체 테이블 추출 시작", "error": ""})

    def run():
        try:
            for tbl in tables:
                _progress["current"] = f"{tbl}"
                extract_full(client, tbl, settings.data_dir)
                _progress["done"] += 1
            _progress["current"] = "완료"
        except Exception as e:
            logger.exception("Full table extraction failed")
            _progress["error"] = "테이블 추출 중 오류가 발생했습니다. DB 연결을 확인하세요."
        finally:
            _progress["running"] = False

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
