from __future__ import annotations
from datetime import datetime
from fastapi import APIRouter, BackgroundTasks
from fastapi.responses import FileResponse
from pydantic import BaseModel
from typing import Optional
from backend.config import settings
from backend.analysis.cascade import CascadeResult
from backend.reporter.figures import fig_waterfall
from backend.reporter.tables import table_cascade
from backend.reporter.exporter import build_output_package

router = APIRouter(tags=["report"])

_last_output_dir: Optional[str] = None


class ReportRequest(BaseModel):
    journal: str = "jama"
    year: int = 2022
    cascade_results: list = []


@router.post("/build")
def build_report(req: ReportRequest, background_tasks: BackgroundTasks):
    global _last_output_dir

    def run():
        global _last_output_dir
        out_dir = build_output_package(
            settings.data_dir / "output",
            run_params={"journal": req.journal, "year": req.year,
                        "generated": datetime.now().isoformat()}
        )
        _last_output_dir = str(out_dir)

        # Convert cascade_results from dict to CascadeResult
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

    background_tasks.add_task(run)
    return {"success": True, "message": "Report build started"}


@router.get("/status")
def report_status():
    return {"output_dir": _last_output_dir}
