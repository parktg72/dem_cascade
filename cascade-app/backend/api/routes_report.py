from __future__ import annotations
import logging
from datetime import datetime
from fastapi import APIRouter, BackgroundTasks
from fastapi.responses import FileResponse
from pydantic import BaseModel, field_validator
from typing import Optional
from backend.config import settings
from backend.analysis.cascade import CascadeResult
from backend.reporter.figures import fig_waterfall
from backend.reporter.tables import table_cascade
from backend.reporter.exporter import build_output_package

router = APIRouter(tags=["report"])
logger = logging.getLogger(__name__)

_report_state: dict = {"status": "idle", "output_dir": None, "error": ""}


class ReportRequest(BaseModel):
    journal: str = "jama"
    year: int = 2022
    cascade_results: list = []

    @field_validator("year")
    @classmethod
    def year_range(cls, v: int) -> int:
        if not (2002 <= v <= 2030):
            raise ValueError(f"보고서 연도는 2002~2030 범위여야 합니다. (입력값: {v})")
        return v


@router.post("/build")
def build_report(req: ReportRequest, background_tasks: BackgroundTasks):
    _report_state.update({"status": "building", "output_dir": None, "error": ""})

    def run():
        try:
            out_dir = build_output_package(
                settings.data_dir / "output",
                run_params={"journal": req.journal, "year": req.year,
                            "generated": datetime.now().isoformat()}
            )
            _report_state["output_dir"] = str(out_dir)

            cascade = [
                CascadeResult(
                    stage=r["stage"], label=r["label"], n=r["n"],
                    pct_prev=r["pct_prev"], pct_ci_lo=r["pct_ci_lo"],
                    pct_ci_hi=r["pct_ci_hi"], year=r["year"],
                )
                for r in req.cascade_results
            ] if req.cascade_results else []

            if cascade:
                fig_waterfall(cascade, out_dir / "figures" / "fig1_waterfall.png",
                             journal=req.journal)
                table_cascade(cascade, out_dir / "tables" / "table2_cascade.docx")

            _report_state["status"] = "done"
        except Exception as e:
            logger.exception("Report build failed")
            _report_state["status"] = "error"
            _report_state["error"] = "보고서 생성 중 오류가 발생했습니다. 분석 결과를 확인하세요."

    background_tasks.add_task(run)
    return {"success": True, "message": "보고서 생성을 시작합니다."}


@router.get("/status")
def report_status():
    return _report_state
